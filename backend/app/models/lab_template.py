from datetime import datetime, timezone
from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, Integer, String, Text
from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class LabTemplate(db.Model):
    __tablename__ = "lab_templates"
    __table_args__ = (
        CheckConstraint("cpu_limit > 0 AND cpu_limit <= 4.0", name="ck_template_cpu_range"),
        CheckConstraint(
            "memory_limit_mb >= 128 AND memory_limit_mb <= 8192",
            name="ck_template_memory_range",
        ),
        CheckConstraint(
            "max_sessions_per_user >= 1 AND max_sessions_per_user <= 5",
            name="ck_template_quota_range",
        ),
    )

    id = db.Column(Integer, primary_key=True)
    slug = db.Column(String(50), unique=True, nullable=False, index=True)
    name = db.Column(String(100), nullable=False)
    language = db.Column(String(50), nullable=False)
    version = db.Column(String(40), nullable=False)
    description = db.Column(Text, nullable=False)
    docker_image = db.Column(String(255), nullable=False)
    default_port = db.Column(Integer, nullable=False, default=8080)
    is_enabled = db.Column(Boolean, nullable=False, default=True)
    cpu_limit = db.Column(Float, nullable=False, default=1.0)
    memory_limit_mb = db.Column(Integer, nullable=False, default=1024)
    max_sessions_per_user = db.Column(Integer, nullable=False, default=1)
    idle_timeout_minutes = db.Column(Integer, nullable=False, default=30)
    updated_by_id = db.Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = db.Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    sessions = db.relationship("LabSession", back_populates="template", lazy="dynamic")
    workspaces = db.relationship("Workspace", back_populates="template", lazy="dynamic")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "slug": self.slug,
            "name": self.name,
            "language": self.language,
            "version": self.version,
            "description": self.description,
            "docker_image": self.docker_image,
            "default_port": self.default_port,
            "is_enabled": self.is_enabled,
            "cpu_limit": self.cpu_limit,
            "memory_limit_mb": self.memory_limit_mb,
            "max_sessions_per_user": self.max_sessions_per_user,
            "idle_timeout_minutes": self.idle_timeout_minutes,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

