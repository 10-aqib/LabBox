from datetime import datetime, timezone
import bcrypt
from sqlalchemy import Boolean, CheckConstraint, DateTime, Integer, String
from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('student', 'instructor')", name="ck_users_role"),
    )

    id = db.Column(Integer, primary_key=True)
    email = db.Column(String(255), unique=True, nullable=False, index=True)
    full_name = db.Column(String(120), nullable=False)
    password_hash = db.Column(String(255), nullable=False)
    role = db.Column(String(20), nullable=False, default="student", index=True)
    is_active = db.Column(Boolean, nullable=False, default=True)
    max_concurrent_sessions = db.Column(Integer, nullable=False, default=2)
    created_at = db.Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )
    last_login_at = db.Column(DateTime(timezone=True), nullable=True)

    sessions = db.relationship(
        "LabSession", back_populates="user", lazy="dynamic", cascade="all, delete-orphan"
    )
    workspaces = db.relationship(
        "Workspace", back_populates="user", lazy="dynamic", cascade="all, delete-orphan"
    )

    def set_password(self, raw_password: str) -> None:
        salt = bcrypt.gensalt(rounds=12)
        self.password_hash = bcrypt.hashpw(
            raw_password.encode("utf-8"), salt
        ).decode("utf-8")

    def check_password(self, raw_password: str) -> bool:
        if not self.password_hash or not raw_password:
            return False
        try:
            return bcrypt.checkpw(
                raw_password.encode("utf-8"), self.password_hash.encode("utf-8")
            )
        except ValueError:
            return False

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "email": self.email,
            "full_name": self.full_name,
            "role": self.role,
            "is_active": self.is_active,
            "max_concurrent_sessions": self.max_concurrent_sessions,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_login_at": (
                self.last_login_at.isoformat() if self.last_login_at else None
            ),
        }

