import hashlib
import hmac
import json
import re
import secrets
import uuid
from datetime import datetime, timezone
import jwt
from flask import current_app, request
from app.extensions import db
from app.models.audit_log import AuditLog
from app.models.session_activity import SessionActivity


PASSWORD_POLICY_REGEX = re.compile(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{8,128}$")


def validate_password_strength(password: str) -> str | None:
    if not password or not PASSWORD_POLICY_REGEX.match(password):
        return (
            "Password must be 8-128 characters and include uppercase, "
            "lowercase, and numeric characters."
        )
    return None


def create_token(user_id: int, role: str, token_type: str = "access") -> tuple[str, str, datetime]:
    now = datetime.now(timezone.utc)
    if token_type == "refresh":
        delta = current_app.config["JWT_REFRESH_TOKEN_EXPIRES"]
    else:
        delta = current_app.config["JWT_ACCESS_TOKEN_EXPIRES"]
    expires_at = now + delta
    jti = str(uuid.uuid4())
    payload = {
        "sub": str(user_id),
        "role": role,
        "type": token_type,
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(
        payload,
        current_app.config["JWT_SECRET_KEY"],
        algorithm=current_app.config["JWT_ALGORITHM"],
    )
    return token, jti, expires_at


def decode_token(token: str) -> dict:
    return jwt.decode(
        token,
        current_app.config["JWT_SECRET_KEY"],
        algorithms=[current_app.config["JWT_ALGORITHM"]],
    )


def derive_session_password(session_slug: str) -> str:
    secret = current_app.config["LAB_CODE_SERVER_PASSWORD_SECRET"].encode("utf-8")
    digest = hmac.new(secret, session_slug.encode("utf-8"), hashlib.sha256).hexdigest()
    return digest[:24]


def hash_value(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def generate_session_slug(language_slug: str, user_id: int) -> str:
    clean_lang = re.sub(r"[^a-z0-9]", "", language_slug.lower())[:12] or "lab"
    rand = secrets.token_hex(4)
    return f"{clean_lang}-u{user_id}-{rand}"


def get_client_ip() -> str | None:
    try:
        forwarded = request.headers.get("X-Forwarded-For", "")
        if forwarded:
            return forwarded.split(",")[0].strip()[:64]
        return (request.remote_addr or "")[:64] or None
    except RuntimeError:
        return None


def record_audit(
    action: str,
    resource_type: str,
    resource_id: str | int | None = None,
    actor_id: int | None = None,
    status: str = "success",
    metadata: dict | None = None,
) -> None:
    entry = AuditLog(
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        status=status,
        ip_address=get_client_ip(),
        metadata_json=json.dumps(metadata) if metadata else None,
    )
    db.session.add(entry)


def record_activity(
    session_id: int,
    user_id: int,
    event_type: str,
    details: str | None = None,
) -> None:
    activity = SessionActivity(
        session_id=session_id,
        user_id=user_id,
        event_type=event_type,
        details=details,
        ip_address=get_client_ip(),
    )
    db.session.add(activity)

