from functools import wraps
import jwt
from flask import g, request
from app.extensions import db
from app.models.token_blocklist import TokenBlocklist
from app.models.user import User
from app.utils.errors import api_error
from app.utils.security import decode_token, record_audit


def extract_bearer_token() -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        return token or None
    return None


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = extract_bearer_token()
        if not token:
            return api_error("UNAUTHORIZED", "Authentication token is required.", 401)
        try:
            payload = decode_token(token)
        except jwt.ExpiredSignatureError:
            return api_error("TOKEN_EXPIRED", "Authentication token has expired.", 401)
        except jwt.InvalidTokenError:
            return api_error("INVALID_TOKEN", "Invalid authentication token.", 401)

        if payload.get("type") != "access":
            return api_error("INVALID_TOKEN_TYPE", "Access token required.", 401)

        jti = payload.get("jti")
        if jti and TokenBlocklist.query.filter_by(jti=jti).first():
            return api_error("TOKEN_REVOKED", "Session token has been revoked.", 401)

        try:
            user_id = int(payload["sub"])
        except (KeyError, TypeError, ValueError):
            return api_error("INVALID_TOKEN", "Malformed token subject.", 401)

        user = db.session.get(User, user_id)
        if not user or not user.is_active:
            return api_error("UNAUTHORIZED", "Account not found or inactive.", 401)

        g.current_user = user
        g.token_payload = payload
        return fn(*args, **kwargs)

    return wrapper


def require_role(*allowed_roles: str):
    def decorator(fn):
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            user: User = g.current_user
            # Never trust role claims alone; verify against database user.role
            if user.role not in allowed_roles:
                record_audit(
                    action="authorization.denied",
                    resource_type="endpoint",
                    resource_id=request.path,
                    actor_id=user.id,
                    status="denied",
                    metadata={"required_roles": list(allowed_roles), "user_role": user.role},
                )
                db.session.commit()
                return api_error(
                    "FORBIDDEN",
                    "You do not have permission to perform this action.",
                    403,
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator

