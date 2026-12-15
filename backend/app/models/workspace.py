from datetime import datetime, timezone
from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Integer, String
from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class Workspace(db.Model):
    __tablename__ = "workspaces"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'archived', 'deleted')", name="ck_workspaces_status"
        ),
    )

    id = db.Column(Integer, primary_key=True)
    user_id = db.Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    template_id = db.Column(
        Integer,
        ForeignKey("lab_templates.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    volume_name = db.Column(String(128), unique=True, nullable=False, index=True)
    mount_path = db.Column(String(255), nullable=False, default="/home/coder/workspace")
    size_bytes = db.Column(BigInteger, nullable=False, default=0)
    status = db.Column(String(20), nullable=False, default="active")
    last_backup_at = db.Column(DateTime(timezone=True), nullable=True)
    created_at = db.Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    user = db.relationship("User", back_populates="workspaces")
    template = db.relationship("LabTemplate", back_populates="workspaces")
    sessions = db.relationship("LabSession", back_populates="workspace", lazy="dynamic")
    backups = db.relationship(
        "BackupRecord", back_populates="workspace", lazy="dynamic", cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "template_id": self.template_id,
            "volume_name": self.volume_name,
            "mount_path": self.mount_path,
            "size_bytes": self.size_bytes,
            "status": self.status,
            "last_backup_at": (
                self.last_backup_at.isoformat() if self.last_backup_at else None
            ),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

