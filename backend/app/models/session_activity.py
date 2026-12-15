from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class SessionActivity(db.Model):
    __tablename__ = "session_activities"

    id = db.Column(Integer, primary_key=True)
    session_id = db.Column(
        Integer,
        ForeignKey("lab_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = db.Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type = db.Column(String(64), nullable=False, index=True)
    details = db.Column(Text, nullable=True)
    ip_address = db.Column(String(64), nullable=True)
    created_at = db.Column(
        DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )

    session = db.relationship("LabSession", back_populates="activities")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "session_id": self.session_id,
            "user_id": self.user_id,
            "event_type": self.event_type,
            "details": self.details,
            "ip_address": self.ip_address,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "lab_name": (
                self.session.template.name
                if self.session and self.session.template
                else None
            ),
        }

