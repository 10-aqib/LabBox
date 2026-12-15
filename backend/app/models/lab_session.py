from datetime import datetime, timezone
from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Integer, String, Text
from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class LabSession(db.Model):
    __tablename__ = "lab_sessions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('creating', 'running', 'stopped', 'restarting', 'error', 'deleted')",
            name="ck_lab_sessions_status",
        ),
    )

    id = db.Column(Integer, primary_key=True)
    session_slug = db.Column(String(64), unique=True, nullable=False, index=True)
    user_id = db.Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    template_id = db.Column(
        Integer,
        ForeignKey("lab_templates.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    workspace_id = db.Column(
        Integer,
        ForeignKey("workspaces.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    container_id = db.Column(String(128), nullable=True, index=True)
    container_name = db.Column(String(128), nullable=True, unique=True)
    status = db.Column(String(20), nullable=False, default="stopped", index=True)
    ide_url = db.Column(String(512), nullable=True)
    access_token_hash = db.Column(String(128), nullable=True)
    cpu_limit = db.Column(Float, nullable=False, default=1.0)
    memory_limit_mb = db.Column(Integer, nullable=False, default=1024)
    last_activity_at = db.Column(DateTime(timezone=True), nullable=False, default=utcnow)
    started_at = db.Column(DateTime(timezone=True), nullable=True)
    stopped_at = db.Column(DateTime(timezone=True), nullable=True)
    error_message = db.Column(Text, nullable=True)
    created_at = db.Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    user = db.relationship("User", back_populates="sessions")
    template = db.relationship("LabTemplate", back_populates="sessions")
    workspace = db.relationship("Workspace", back_populates="sessions")
    activities = db.relationship(
        "SessionActivity",
        back_populates="session",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    def to_dict(self, include_user: bool = False) -> dict:
        data = {
            "id": self.id,
            "session_slug": self.session_slug,
            "user_id": self.user_id,
            "template_id": self.template_id,
            "template_slug": self.template.slug if self.template else None,
            "template_name": self.template.name if self.template else None,
            "language": self.template.language if self.template else None,
            "workspace_id": self.workspace_id,
            "volume_name": self.workspace.volume_name if self.workspace else None,
            "container_id": self.container_id,
            "container_name": self.container_name,
            "status": self.status,
            "ide_url": self.ide_url,
            "cpu_limit": self.cpu_limit,
            "memory_limit_mb": self.memory_limit_mb,
            "last_activity_at": (
                self.last_activity_at.isoformat() if self.last_activity_at else None
            ),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "stopped_at": self.stopped_at.isoformat() if self.stopped_at else None,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_user and self.user:
            data["student"] = {
                "id": self.user.id,
                "full_name": self.user.full_name,
                "email": self.user.email,
            }
        return data

