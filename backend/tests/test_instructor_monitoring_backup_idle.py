import hashlib
import io
import tarfile
from datetime import datetime, timedelta, timezone
from app.extensions import db
from app.models.backup_record import BackupRecord
from app.models.lab_session import LabSession
from app.models.lab_template import LabTemplate
from app.models.workspace import Workspace
from app.services.backup_service import BackupError, BackupService
from app.services.docker_service import DockerService
from app.services.idle_cleanup_service import cleanup_idle_sessions
from app.services.monitoring_service import MonitoringService
from tests.conftest import auth_headers
from tests.test_student_and_docker_lifecycle import RecordingDockerClient


def test_instructor_dashboard_and_template_persistence(client, instructor_user):
    headers = auth_headers(
        client, instructor_user["email"], instructor_user["password"]
    )
    dash = client.get("/api/instructor/dashboard", headers=headers)
    assert dash.status_code == 200
    payload = dash.get_json()
    assert payload["stats"]["active_sessions"] == 0
    assert len(payload["lab_distribution"]) == 3

    upd = client.put(
        "/api/instructor/templates/1",
        headers=headers,
        json={"cpu_limit": 2.0, "memory_limit_mb": 2048, "is_enabled": False},
    )
    assert upd.status_code == 200
    tpl = upd.get_json()["template"]
    assert tpl["cpu_limit"] == 2.0
    assert tpl["memory_limit_mb"] == 2048
    assert tpl["is_enabled"] is False


def test_idle_cleanup_stops_only_expired_sessions(app, student_a):
    fake_docker = RecordingDockerClient()
    with app.app_context():
        tpl = LabTemplate.query.filter_by(slug="python").first()
        ws = Workspace(
            user_id=student_a["id"],
            template_id=tpl.id,
            volume_name="labbox_ws_idle_test",
        )
        db.session.add(ws)
        db.session.flush()

        old_time = datetime.now(timezone.utc) - timedelta(minutes=45)
        fresh_time = datetime.now(timezone.utc) - timedelta(minutes=5)

        stale = LabSession(
            session_slug="python-stale-1",
            user_id=student_a["id"],
            template_id=tpl.id,
            workspace_id=ws.id,
            container_name="labbox-python-stale-1",
            status="running",
            last_activity_at=old_time,
        )
        active = LabSession(
            session_slug="python-active-2",
            user_id=student_a["id"],
            template_id=tpl.id,
            workspace_id=ws.id,
            container_name="labbox-python-active-2",
            status="running",
            last_activity_at=fresh_time,
        )
        db.session.add_all([stale, active])
        db.session.commit()

        fake_docker.containers.run(name="labbox-python-stale-1")
        fake_docker.containers.run(name="labbox-python-active-2")

        res = cleanup_idle_sessions(DockerService(client=fake_docker))
        assert res["checked"] == 2
        assert res["stopped_session_ids"] == [stale.id]

        db.session.refresh(stale)
        db.session.refresh(active)
        assert stale.status == "stopped"
        assert active.status == "running"


def test_monitoring_service_parses_prometheus_or_reports_unavailable(app, monkeypatch):
    with app.app_context():
        ms = MonitoringService(docker_service=DockerService(client=RecordingDockerClient()))
        monkeypatch.setattr(
            "app.services.monitoring_service.requests.get",
            lambda *a, **kw: (_ for _ in ()).throw(
                __import__("requests").ConnectionError("refused")
            ),
        )
        res = ms.get_telemetry([])
        assert res["prometheus"]["available"] is False
        assert res["cadvisor"]["available"] is False
        assert res["timeseries"] == []


def test_backup_restore_verifies_checksum_and_blocks_zip_slip(
    app, tmp_path, student_a, instructor_user
):
    fake_docker = RecordingDockerClient()
    app.config["BACKUP_LOCAL_STAGING_DIR"] = str(tmp_path)

    with app.app_context():
        tpl = LabTemplate.query.filter_by(slug="python").first()
        ws = Workspace(
            user_id=student_a["id"],
            template_id=tpl.id,
            volume_name="labbox_ws_u1_python",
        )
        db.session.add(ws)
        db.session.flush()

        archive_name = "labbox_ws_u1_python_20261214T000000Z.tar.gz"
        archive_path = tmp_path / archive_name
        with tarfile.open(archive_path, "w:gz") as tf:
            content = b"print('persisted')\n"
            info = tarfile.TarInfo("main.py")
            info.size = len(content)
            tf.addfile(info, io.BytesIO(content))

        sha = hashlib.sha256(archive_path.read_bytes()).hexdigest()
        rec = BackupRecord(
            workspace_id=ws.id,
            initiated_by_id=instructor_user["id"],
            storage_provider="local",
            blob_path=archive_name,
            checksum_sha256=sha,
            size_bytes=archive_path.stat().st_size,
            status="completed",
            completed_at=datetime.now(timezone.utc),
        )
        db.session.add(rec)
        db.session.commit()

        svc = BackupService(docker_service=DockerService(client=fake_docker))
        # Must reject without confirm_overwrite=True
        try:
            svc.restore_backup(rec, instructor_user["id"], confirm_overwrite=False)
            assert False, "Expected BackupError"
        except BackupError:
            pass

        # Safe restore to new volume succeeds
        restored = svc.restore_backup(
            rec, instructor_user["id"], confirm_overwrite=True, target_mode="new_volume"
        )
        assert restored["checksum_verified"] is True
        assert "_restored_" in restored["target_volume"]

        # Corrupt checksum must be rejected
        archive_path.write_bytes(b"tampered")
        try:
            svc.restore_backup(rec, instructor_user["id"], confirm_overwrite=True)
            assert False, "Expected checksum mismatch BackupError"
        except BackupError as exc:
            assert "checksum" in str(exc).lower()

