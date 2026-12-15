from datetime import datetime, timezone
import jwt
from flask import Blueprint, g, jsonify, request
from app.extensions import db, limiter
from app.middleware.auth import extract_bearer_token, require_auth
from app.models.token_blocklist import TokenBlocklist
from app.models.user import User
from app.schemas import LoginSchema, ProfileUpdateSchema, RegisterSchema
from app.utils.errors import api_error
from app.utils.security import create_token, decode_token, record_audit

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

register_schema = RegisterSchema()
login_schema = LoginSchema()
profile_schema = ProfileUpdateSchema()


@auth_bp.post("/register")
@limiter.limit("10 per minute")
def register():
    payload = request.get_json(silent=True) or {}
    # Reject any attempt to supply a privileged role on public registration
    if "role" in payload and payload["role"] != "student":
        record_audit(
            action="auth.register_role_escalation_blocked",
            resource_type="user",
            status="denied",
            metadata={"attempted_role": str(payload.get("role"))},
        )
        db.session.commit()
        return api_error(
            "FORBIDDEN_ROLE",
            "Instructor accounts cannot be created via public registration.",
            403,
        )

    clean_input = {
        k: payload[k] for k in ("email", "full_name", "password") if k in payload
    }
    data = register_schema.load(clean_input)
    email = data["email"].strip().lower()

    if User.query.filter_by(email=email).first():
        return api_error(
            "EMAIL_EXISTS", "An account with this email address already exists.", 409
        )

    user = User(
        email=email,
        full_name=data["full_name"].strip(),
        role="student",
        is_active=True,
    )
    user.set_password(data["password"])
    db.session.add(user)
    db.session.flush()

    access_token, _, _ = create_token(user.id, user.role, "access")
    refresh_token, _, _ = create_token(user.id, user.role, "refresh")

    record_audit(
        action="auth.register",
        resource_type="user",
        resource_id=user.id,
        actor_id=user.id,
        status="success",
    )
    db.session.commit()

    return (
        jsonify(
            {
                "message": "Student account registered successfully.",
                "user": user.to_dict(),
                "access_token": access_token,
                "refresh_token": refresh_token,
            }
        ),
        201,
    )


@auth_bp.post("/login")
@limiter.limit("10 per minute")
def login():
    data = login_schema.load(request.get_json(silent=True) or {})
    email = data["email"].strip().lower()
    user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(data["password"]):
        record_audit(
            action="auth.login_failed",
            resource_type="user",
            resource_id=user.id if user else None,
            actor_id=user.id if user else None,
            status="failure",
            metadata={"email": email},
        )
        db.session.commit()
        return api_error("INVALID_CREDENTIALS", "Invalid email or password.", 401)

    if not user.is_active:
        return api_error("ACCOUNT_DISABLED", "This account has been deactivated.", 403)

    portal = data.get("portal")
    if portal and portal != user.role:
        record_audit(
            action="auth.portal_role_mismatch",
            resource_type="user",
            resource_id=user.id,
            actor_id=user.id,
            status="denied",
            metadata={"portal": portal, "actual_role": user.role},
        )
        db.session.commit()
        return api_error(
            "ROLE_MISMATCH",
            f"This account is registered as '{user.role}'. Please sign in using the {user.role.title()} tab.",
            403,
        )

    user.last_login_at = datetime.now(timezone.utc)
    access_token, _, _ = create_token(user.id, user.role, "access")
    refresh_token, _, _ = create_token(user.id, user.role, "refresh")

    record_audit(
        action="auth.login",
        resource_type="user",
        resource_id=user.id,
        actor_id=user.id,
        status="success",
    )
    db.session.commit()

    return (
        jsonify(
            {
                "user": user.to_dict(),
                "access_token": access_token,
                "refresh_token": refresh_token,
            }
        ),
        200,
    )


@auth_bp.post("/refresh")
def refresh():
    body = request.get_json(silent=True) or {}
    token = body.get("refresh_token")
    if not token:
        return api_error("BAD_REQUEST", "refresh_token is required.", 400)
    try:
        payload = decode_token(token)
    except jwt.ExpiredSignatureError:
        return api_error("TOKEN_EXPIRED", "Refresh token has expired.", 401)
    except jwt.InvalidTokenError:
        return api_error("INVALID_TOKEN", "Invalid refresh token.", 401)

    if payload.get("type") != "refresh":
        return api_error("INVALID_TOKEN_TYPE", "Refresh token required.", 401)

    jti = payload.get("jti")
    if jti and TokenBlocklist.query.filter_by(jti=jti).first():
        return api_error("TOKEN_REVOKED", "Refresh token has been revoked.", 401)

    user = db.session.get(User, int(payload["sub"]))
    if not user or not user.is_active:
        return api_error("UNAUTHORIZED", "Account not found or inactive.", 401)

    access_token, _, _ = create_token(user.id, user.role, "access")
    return jsonify({"access_token": access_token, "user": user.to_dict()}), 200


@auth_bp.post("/logout")
@require_auth
def logout():
    payload = g.token_payload
    jti = payload.get("jti")
    exp_ts = payload.get("exp")
    if jti and not TokenBlocklist.query.filter_by(jti=jti).first():
        expires_at = datetime.fromtimestamp(exp_ts, tz=timezone.utc)
        db.session.add(
            TokenBlocklist(
                jti=jti,
                token_type=payload.get("type", "access"),
                user_id=g.current_user.id,
                expires_at=expires_at,
            )
        )

    body = request.get_json(silent=True) or {}
    refresh_token = body.get("refresh_token")
    if refresh_token:
        try:
            r_payload = decode_token(refresh_token)
            r_jti = r_payload.get("jti")
            if r_jti and not TokenBlocklist.query.filter_by(jti=r_jti).first():
                db.session.add(
                    TokenBlocklist(
                        jti=r_jti,
                        token_type="refresh",
                        user_id=g.current_user.id,
                        expires_at=datetime.fromtimestamp(
                            r_payload["exp"], tz=timezone.utc
                        ),
                    )
                )
        except jwt.InvalidTokenError:
            pass

    record_audit(
        action="auth.logout",
        resource_type="user",
        resource_id=g.current_user.id,
        actor_id=g.current_user.id,
        status="success",
    )
    db.session.commit()
    return jsonify({"message": "Logged out successfully."}), 200


@auth_bp.get("/me")
@require_auth
def me():
    return jsonify({"user": g.current_user.to_dict()}), 200


@auth_bp.put("/me")
@require_auth
def update_profile():
    data = profile_schema.load(request.get_json(silent=True) or {})
    g.current_user.full_name = data["full_name"].strip()
    record_audit(
        action="auth.profile_updated",
        resource_type="user",
        resource_id=g.current_user.id,
        actor_id=g.current_user.id,
        status="success",
    )
    db.session.commit()
    return jsonify({"user": g.current_user.to_dict()}), 200

