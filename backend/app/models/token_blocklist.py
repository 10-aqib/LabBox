from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String
from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class TokenBlocklist(db.Model):
    __tablename__ = "token_blocklist"

    id = db.Column(Integer, primary_key=True)
    jti = db.Column(String(64), unique=True, nullable=False, index=True)
    token_type = db.Column(String(20), nullable=False, default="access")
    user_id = db.Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    expires_at = db.Column(DateTime(timezone=True), nullable=False)
    created_at = db.Column(DateTime(timezone=True), nullable=False, default=utcnow)

