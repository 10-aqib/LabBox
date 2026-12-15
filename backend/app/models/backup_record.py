from datetime import datetime, timezone
from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class BackupRecord(db.Model):
    __tablename__ = "backup_records"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'completed', 'failed', 'restored')",
            name="ck_backup_status",
        ),
        CheckConstraint(
            "storage_provider IN ('azure_blob', 'local')",
            name="ck_backup_provider",
        ),
    )

    id = db.Column(Integer, primary_key=True)
    workspace_id = db.Column(
        Integer,
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    initiated_by_id = db.Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    storage_provider = db.Column(String(32), nullable=False, default="azure_blob")
    blob_path = db.Column(String(512), nullable=False)
    checksum_sha256 = db.Column(String(64), nullable=True)
    size_bytes = db.Column(BigInteger, nullable=False, default=0)
    status = db.Column(String(20), nullable=False, default="pending", index=True)
    error_message = db.Column(Text, nullable=True)
    created_at = db.Column(
        DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )
    completed_at = db.Column(DateTime(timezone=True), nullable=True)
    restored_at = db.Column(DateTime(timezone=True), nullable=True)

    workspace = db.relationship("Workspace", back_populates="backups")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "workspace_id": self.workspace_id,
            "volume_name": self.workspace.volume_name if self.workspace else None,
            "student_name": (
                self.workspace.user.full_name
                if self.workspace and self.workspace.user
                else None
            ),
            "lab_name": (
                self.workspace.template.name
                if self.workspace and self.workspace.template
                else None
            ),
            "initiated_by_id": self.initiated_by_id,
            "storage_provider": self.storage_provider,
            "blob_path": self.blob_path,
            "checksum_sha256": self.checksum_sha256,
            "size_bytes": self.size_bytes,
            "status": self.status,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "completed_at": (
                self.completed_at.isoformat() if self.completed_at else None
            ),
            "restored_at": self.restored_at.isoformat() if self.restored_at else None,
        }

