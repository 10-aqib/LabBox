from datetime import datetime, timezone
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class AuditLog(db.Model):
    __tablename__ = "audit_logs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('success', 'failure', 'denied')", name="ck_audit_status"
        ),
    )

    id = db.Column(Integer, primary_key=True)
    actor_id = db.Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action = db.Column(String(100), nullable=False, index=True)
    resource_type = db.Column(String(64), nullable=False)
    resource_id = db.Column(String(128), nullable=True)
    status = db.Column(String(20), nullable=False, default="success")
    ip_address = db.Column(String(64), nullable=True)
    metadata_json = db.Column(Text, nullable=True)
    created_at = db.Column(
        DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )

    actor = db.relationship("User", foreign_keys=[actor_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "actor_id": self.actor_id,
            "actor_email": self.actor.email if self.actor else None,
            "action": self.action,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "status": self.status,
            "ip_address": self.ip_address,
            "metadata_json": self.metadata_json,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

