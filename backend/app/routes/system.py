from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import text
from app.extensions import db
from app.models.lab_session import LabSession
from app.services.backup_service import BackupService
from app.services.docker_service import DockerService
from app.services.monitoring_service import MonitoringService
from app.utils.errors import api_error
from app.utils.security import decode_token

system_bp = Blueprint("system", __name__, url_prefix="/api")


@system_bp.get("/health")
def health():
    db_ok = False
    db_err = None
    try:
        db.session.execute(text("SELECT 1"))
        db_ok = True
    except Exception as exc:
        db_err = str(exc)

    status_code = 200 if db_ok else 503
    return (
        jsonify(
            {
                "status": "healthy" if db_ok else "degraded",
                "database": {"connected": db_ok, "error": db_err},
            }
        ),
        status_code,
    )


@system_bp.get("/system/status")
def system_status():
    db_ok = False
    try:
        db.session.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    docker_health = DockerService().health_check()
    monitoring = MonitoringService().get_telemetry([])
    backup_summary = BackupService().get_status_summary()

    return (
        jsonify(
            {
                "database": {"connected": db_ok},
                "docker": docker_health,
                "prometheus": monitoring["prometheus"],
                "cadvisor": monitoring["cadvisor"],
                "grafana": monitoring["grafana"],
                "azure_backup": {
                    "configured": backup_summary["azure_configured"],
                    "container_name": backup_summary["container_name"],
                },
                "idle_timeout_minutes": current_app.config.get(
                    "LAB_IDLE_TIMEOUT_MINUTES", 30
                ),
            }
        ),
        200,
    )


@system_bp.get("/traefik/verify-session")
def verify_traefik_session():
    """Traefik ForwardAuth endpoint verifying that the caller owns the requested lab session."""
    forwarded_host = request.headers.get("X-Forwarded-Host", "")
    session_slug = forwarded_host.split(".")[0] if forwarded_host else ""
    if not session_slug:
        return api_error("BAD_REQUEST", "Missing session host header.", 400)

    token = request.cookies.get("labbox_token") or ""
    auth_header = request.headers.get("Authorization", "")
    if not token and auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
    if not token:
        return api_error("UNAUTHORIZED", "Session authentication required.", 401)

    try:
        payload = decode_token(token)
        user_id = int(payload["sub"])
    except Exception:
        return api_error("UNAUTHORIZED", "Invalid session token.", 401)

    session = LabSession.query.filter_by(
        session_slug=session_slug, status="running"
    ).first()
    if not session:
        return api_error("NOT_FOUND", "Active session not found.", 404)

    if session.user_id != user_id and payload.get("role") != "instructor":
        return api_error("FORBIDDEN", "Not authorized for this lab session.", 403)

    return jsonify({"authorized": True, "session_slug": session_slug}), 200

