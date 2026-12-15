import hashlib
import os
import re
import tarfile
from datetime import datetime, timezone
from pathlib import Path
from flask import current_app
from app.extensions import db
from app.models.backup_record import BackupRecord
from app.models.workspace import Workspace
from app.services.docker_service import DockerService, DockerUnavailableError
from app.utils.security import record_audit

SAFE_VOLUME_RE = re.compile(r"^[a-zA-Z0-9_.-]{3,128}$")


class BackupError(RuntimeError):
    pass


class BackupService:
    def __init__(self, docker_service: DockerService | None = None):
        self.docker_service = docker_service or DockerService()

    def _azure_configured(self) -> bool:
        conn_str = current_app.config.get("AZURE_STORAGE_CONNECTION_STRING", "")
        acct = current_app.config.get("AZURE_STORAGE_ACCOUNT_NAME", "")
        sas = current_app.config.get("AZURE_STORAGE_SAS_TOKEN", "")
        return bool(conn_str or (acct and sas))

    def _get_blob_service_client(self):
        from azure.storage.blob import BlobServiceClient

        conn_str = current_app.config.get("AZURE_STORAGE_CONNECTION_STRING", "")
        if conn_str:
            return BlobServiceClient.from_connection_string(conn_str)
        acct = current_app.config.get("AZURE_STORAGE_ACCOUNT_NAME", "")
        sas = current_app.config.get("AZURE_STORAGE_SAS_TOKEN", "")
        if acct and sas:
            account_url = f"https://{acct}.blob.core.windows.net"
            return BlobServiceClient(account_url=account_url, credential=sas)
        raise BackupError("Azure Blob Storage credentials are not configured.")

    def get_status_summary(self) -> dict:
        last_success = (
            BackupRecord.query.filter(BackupRecord.status.in_(["completed", "restored"]))
            .order_by(BackupRecord.completed_at.desc())
            .first()
        )
        return {
            "azure_configured": self._azure_configured(),
            "container_name": current_app.config.get("AZURE_STORAGE_CONTAINER_NAME"),
            "staging_dir": current_app.config.get("BACKUP_LOCAL_STAGING_DIR"),
            "last_successful_backup": (
                last_success.to_dict() if last_success else None
            ),
        }

    @staticmethod
    def _compute_sha256(file_path: Path) -> str:
        digest = hashlib.sha256()
        with open(file_path, "rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def create_backup(self, workspace: Workspace, actor_id: int) -> BackupRecord:
        if not SAFE_VOLUME_RE.match(workspace.volume_name):
            raise BackupError("Invalid workspace volume identifier.")

        staging_dir = Path(current_app.config["BACKUP_LOCAL_STAGING_DIR"]).resolve()
        staging_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        archive_name = f"{workspace.volume_name}_{timestamp}.tar.gz"
        local_archive = (staging_dir / archive_name).resolve()
        if local_archive.parent != staging_dir:
            raise BackupError("Invalid backup destination path.")

        provider = "azure_blob" if self._azure_configured() else "local"
        record = BackupRecord(
            workspace_id=workspace.id,
            initiated_by_id=actor_id,
            storage_provider=provider,
            blob_path=archive_name,
            status="pending",
        )
        db.session.add(record)
        db.session.flush()

        try:
            # Export real Docker volume to tar.gz using an ephemeral helper container
            client = self.docker_service._get_client()
            client.volumes.get(workspace.volume_name)
            backup_mount = (
                current_app.config.get("BACKUP_STAGING_VOLUME_NAME") or str(staging_dir)
            )
            client.containers.run(
                image="alpine:3.20",
                command=f"tar -czf /backup/{archive_name} -C /source .",
                remove=True,
                volumes={
                    workspace.volume_name: {"bind": "/source", "mode": "ro"},
                    backup_mount: {"bind": "/backup", "mode": "rw"},
                },
                cap_drop=["ALL"],
                security_opt=["no-new-privileges:true"],
            )

            if not local_archive.exists():
                raise BackupError("Archive file was not created from Docker volume.")

            checksum = self._compute_sha256(local_archive)
            size_bytes = local_archive.stat().st_size

            if provider == "azure_blob":
                blob_service = self._get_blob_service_client()
                container_name = current_app.config["AZURE_STORAGE_CONTAINER_NAME"]
                blob_client = blob_service.get_blob_client(
                    container=container_name, blob=archive_name
                )
                with open(local_archive, "rb") as data:
                    blob_client.upload_blob(data, overwrite=True)
                props = blob_client.get_blob_properties()
                if props.size != size_bytes:
                    raise BackupError("Uploaded Azure blob size verification failed.")
                record.blob_path = f"{container_name}/{archive_name}"

            now = datetime.now(timezone.utc)
            record.checksum_sha256 = checksum
            record.size_bytes = size_bytes
            record.status = "completed"
            record.completed_at = now
            workspace.last_backup_at = now
            workspace.size_bytes = size_bytes

            record_audit(
                action="backup.created",
                resource_type="backup",
                resource_id=record.id,
                actor_id=actor_id,
                status="success",
                metadata={"provider": provider, "size_bytes": size_bytes},
            )
            db.session.commit()
            return record

        except Exception as exc:
            record.status = "failed"
            record.error_message = str(exc)
            record_audit(
                action="backup.failed",
                resource_type="backup",
                resource_id=record.id,
                actor_id=actor_id,
                status="failure",
                metadata={"error": str(exc)},
            )
            db.session.commit()
            if isinstance(exc, DockerUnavailableError):
                raise BackupError(
                    f"Cannot snapshot Docker volume because Docker Engine is unavailable: {exc}"
                ) from exc
            raise BackupError(str(exc)) from exc

    def restore_backup(
        self,
        record: BackupRecord,
        actor_id: int,
        confirm_overwrite: bool,
        target_mode: str = "new_volume",
    ) -> dict:
        if not confirm_overwrite:
            raise BackupError("Explicit restore confirmation is required.")
        if record.status not in ("completed", "restored"):
            raise BackupError("Only completed backups can be restored.")

        staging_dir = Path(current_app.config["BACKUP_LOCAL_STAGING_DIR"]).resolve()
        staging_dir.mkdir(parents=True, exist_ok=True)
        archive_filename = os.path.basename(record.blob_path)
        local_archive = (staging_dir / archive_filename).resolve()
        if local_archive.parent != staging_dir:
            raise BackupError("Unsafe archive path detected.")

        if record.storage_provider == "azure_blob":
            blob_service = self._get_blob_service_client()
            container_name = current_app.config["AZURE_STORAGE_CONTAINER_NAME"]
            blob_client = blob_service.get_blob_client(
                container=container_name, blob=archive_filename
            )
            with open(local_archive, "wb") as fh:
                stream = blob_client.download_blob()
                stream.readinto(fh)

        if not local_archive.exists():
            raise BackupError("Backup archive file is missing from storage.")

        if record.checksum_sha256:
            actual_sha = self._compute_sha256(local_archive)
            if actual_sha != record.checksum_sha256:
                raise BackupError(
                    "Backup integrity check failed: SHA-256 checksum mismatch."
                )

        # Validate tar archive members to prevent path traversal (Zip Slip)
        with tarfile.open(local_archive, "r:gz") as tf:
            for member in tf.getmembers():
                if member.name.startswith("/") or ".." in Path(member.name).parts:
                    raise BackupError(
                        f"Unsafe archive entry detected: {member.name}"
                    )

        client = self.docker_service._get_client()
        workspace = record.workspace
        if target_mode == "new_volume":
            ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
            target_volume = f"{workspace.volume_name}_restored_{ts}"
        else:
            # Take safety pre-restore backup before overwriting in place
            self.create_backup(workspace, actor_id)
            target_volume = workspace.volume_name

        client.volumes.create(
            name=target_volume,
            labels={
                "labbox.managed": "true",
                "labbox.restored_from": str(record.id),
                "labbox.user_id": str(workspace.user_id),
            },
        )
        backup_mount = (
            current_app.config.get("BACKUP_STAGING_VOLUME_NAME") or str(staging_dir)
        )
        client.containers.run(
            image="alpine:3.20",
            command=f"tar -xzf /backup/{archive_filename} -C /target",
            remove=True,
            volumes={
                target_volume: {"bind": "/target", "mode": "rw"},
                backup_mount: {"bind": "/backup", "mode": "ro"},
            },
            cap_drop=["ALL"],
            security_opt=["no-new-privileges:true"],
        )

        record.status = "restored"
        record.restored_at = datetime.now(timezone.utc)
        record_audit(
            action="backup.restored",
            resource_type="backup",
            resource_id=record.id,
            actor_id=actor_id,
            status="success",
            metadata={"target_volume": target_volume, "target_mode": target_mode},
        )
        db.session.commit()
        return {
            "backup_id": record.id,
            "target_volume": target_volume,
            "target_mode": target_mode,
            "checksum_verified": True,
        }

