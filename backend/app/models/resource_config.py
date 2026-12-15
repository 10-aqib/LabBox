from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String
from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class ResourceConfiguration(db.Model):
    __tablename__ = "resource_configurations"

    id = db.Column(Integer, primary_key=True)
    key = db.Column(String(64), unique=True, nullable=False, default="global")
    max_total_containers = db.Column(Integer, nullable=False, default=30)
    default_max_sessions_per_student = db.Column(Integer, nullable=False, default=2)
    default_cpu_limit = db.Column(Float, nullable=False, default=1.0)
    default_memory_limit_mb = db.Column(Integer, nullable=False, default=1024)
    default_idle_timeout_minutes = db.Column(Integer, nullable=False, default=30)
    preserve_workspace_on_delete = db.Column(Boolean, nullable=False, default=True)
    updated_by_id = db.Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    updated_at = db.Column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "key": self.key,
            "max_total_containers": self.max_total_containers,
            "default_max_sessions_per_student": self.default_max_sessions_per_student,
            "default_cpu_limit": self.default_cpu_limit,
            "default_memory_limit_mb": self.default_memory_limit_mb,
            "default_idle_timeout_minutes": self.default_idle_timeout_minutes,
            "preserve_workspace_on_delete": self.preserve_workspace_on_delete,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

