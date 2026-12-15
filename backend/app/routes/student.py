from datetime import datetime, timezone
from flask import Blueprint, g, jsonify, request
from app.extensions import db
from app.middleware.auth import require_role
from app.models.lab_session import LabSession
from app.models.lab_template import LabTemplate
from app.models.resource_config import ResourceConfiguration
from app.models.session_activity import SessionActivity
from app.models.workspace import Workspace
from app.schemas import CreateLabSchema
from app.services.docker_service import (
    ContainerOperationError,
    DockerService,
    DockerUnavailableError,
)
from app.utils.errors import api_error
from app.utils.security import (
    derive_session_password,
    generate_session_slug,
    hash_value,
    record_activity,
    record_audit,
)

student_bp = Blueprint("student", __name__, url_prefix="/api/student")
create_lab_schema = CreateLabSchema()


def _get_docker_service() -> DockerService:
    return DockerService()


def _get_owned_session(session_id: int) -> LabSession | None:
    session = db.session.get(LabSession, session_id)
    if not session or session.status == "deleted":
        return None
    if session.user_id != g.current_user.id:
        return None
    return session


@student_bp.get("/dashboard")
@require_role("student", "instructor")
def dashboard():
    templates = LabTemplate.query.order_by(LabTemplate.id.asc()).all()
    sessions = (
        LabSession.query.filter(
            LabSession.user_id == g.current_user.id,
            LabSession.status != "deleted",
        )
        .order_by(LabSession.created_at.desc())
        .all()
    )
    activities = (
        SessionActivity.query.filter_by(user_id=g.current_user.id)
        .order_by(SessionActivity.created_at.desc())
        .limit(10)
        .all()
    )
    docker_health = _get_docker_service().health_check()

    return (
        jsonify(
            {
                "user": g.current_user.to_dict(),
                "templates": [t.to_dict() for t in templates],
                "sessions": [s.to_dict() for s in sessions],
                "recent_activity": [a.to_dict() for a in activities],
                "infrastructure": {"docker": docker_health},
            }
        ),
        200,
    )


@student_bp.get("/labs")
@require_role("student", "instructor")
def list_labs():
    page = max(int(request.args.get("page", 1)), 1)
    per_page = min(max(int(request.args.get("per_page", 20)), 1), 100)
    status_filter = request.args.get("status")

    query = LabSession.query.filter(
        LabSession.user_id == g.current_user.id,
        LabSession.status != "deleted",
    )
    if status_filter:
        query = query.filter_by(status=status_filter)

    pagination = query.order_by(LabSession.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    templates = LabTemplate.query.order_by(LabTemplate.id.asc()).all()

    return (
        jsonify(
            {
                "sessions": [s.to_dict() for s in pagination.items],
                "templates": [t.to_dict() for t in templates],
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total": pagination.total,
                    "pages": pagination.pages,
                },
            }
        ),
        200,
    )


@student_bp.post("/labs")
@require_role("student", "instructor")
def create_lab():
    data = create_lab_schema.load(request.get_json(silent=True) or {})
    template = LabTemplate.query.filter_by(slug=data["template_slug"]).first()
    if not template:
        return api_error("TEMPLATE_NOT_FOUND", "Lab template not found.", 404)
    if not template.is_enabled:
        return api_error(
            "TEMPLATE_DISABLED",
            f"The {template.name} lab is currently disabled by your instructor.",
            403,
        )

    global_cfg = ResourceConfiguration.query.filter_by(key="global").first()
    max_total = global_cfg.max_total_containers if global_cfg else 30

    total_running = LabSession.query.filter_by(status="running").count()
    if total_running >= max_total:
        return api_error(
            "SYSTEM_CAPACITY_REACHED",
            "Maximum system container capacity has been reached. Please try again later.",
            429,
        )

    user_active_count = LabSession.query.filter(
        LabSession.user_id == g.current_user.id,
        LabSession.status.in_(["creating", "running", "restarting"]),
    ).count()
    if user_active_count >= g.current_user.max_concurrent_sessions:
        return api_error(
            "QUOTA_EXCEEDED",
            f"You have reached your concurrent lab quota ({g.current_user.max_concurrent_sessions}). Stop an active session first.",
            429,
        )

    per_tpl_count = LabSession.query.filter(
        LabSession.user_id == g.current_user.id,
        LabSession.template_id == template.id,
        LabSession.status != "deleted",
    ).count()
    if per_tpl_count >= template.max_sessions_per_user:
        return api_error(
            "TEMPLATE_QUOTA_EXCEEDED",
            f"You can have at most {template.max_sessions_per_user} {template.name} lab session(s). Open or delete your existing session.",
            409,
        )

    # Reuse existing active workspace volume per student + template for true persistence
    workspace = Workspace.query.filter_by(
        user_id=g.current_user.id, template_id=template.id, status="active"
    ).first()
    if not workspace:
        volume_name = f"labbox_ws_u{g.current_user.id}_{template.slug}"
        workspace = Workspace(
            user_id=g.current_user.id,
            template_id=template.id,
            volume_name=volume_name,
            mount_path="/home/coder/workspace",
            status="active",
        )
        db.session.add(workspace)
        db.session.flush()

    session_slug = generate_session_slug(template.slug, g.current_user.id)
    session_secret = derive_session_password(session_slug)
    session = LabSession(
        session_slug=session_slug,
        user_id=g.current_user.id,
        template_id=template.id,
        workspace_id=workspace.id,
        container_name=f"labbox-{session_slug}",
        status="stopped",
        access_token_hash=hash_value(session_secret),
        cpu_limit=template.cpu_limit,
        memory_limit_mb=template.memory_limit_mb,
    )
    db.session.add(session)
    db.session.flush()

    record_activity(
        session_id=session.id,
        user_id=g.current_user.id,
        event_type="lab_created",
        details=f"Created {template.name} lab session ({session.session_slug}).",
    )
    record_audit(
        action="lab.created",
        resource_type="lab_session",
        resource_id=session.id,
        actor_id=g.current_user.id,
        status="success",
        metadata={"template": template.slug},
    )

    if data.get("auto_start", True):
        docker_service = _get_docker_service()
        try:
            runtime = docker_service.start_lab_container(session, template, workspace)
            now = datetime.now(timezone.utc)
            session.container_id = runtime["container_id"]
            session.container_name = runtime["container_name"]
            session.status = "running"
            session.ide_url = runtime["ide_url"]
            session.started_at = now
            session.last_activity_at = now
            session.error_message = None
            record_activity(
                session_id=session.id,
                user_id=g.current_user.id,
                event_type="lab_started",
                details=f"Started {template.name} container.",
            )
            db.session.commit()
            return (
                jsonify(
                    {
                        "session": session.to_dict(),
                        "ide_password": session_secret,
                    }
                ),
                201,
            )
        except DockerUnavailableError as exc:
            session.status = "error"
            session.error_message = str(exc)
            db.session.commit()
            return api_error(
                "DOCKER_UNAVAILABLE",
                f"Lab session record was created, but Docker Engine is unavailable to start the container: {exc}",
                503,
                details={"session": session.to_dict()},
            )
        except ContainerOperationError as exc:
            session.status = "error"
            session.error_message = str(exc)
            db.session.commit()
            return api_error(
                "CONTAINER_START_FAILED",
                str(exc),
                502,
                details={"session": session.to_dict()},
            )

    db.session.commit()
    return jsonify({"session": session.to_dict()}), 201


@student_bp.get("/labs/<int:session_id>")
@require_role("student", "instructor")
def get_lab(session_id: int):
    session = db.session.get(LabSession, session_id)
    if not session or session.status == "deleted":
        return api_error("NOT_FOUND", "Lab session not found.", 404)
    if session.user_id != g.current_user.id and g.current_user.role != "instructor":
        record_audit(
            action="lab.unauthorized_access",
            resource_type="lab_session",
            resource_id=session_id,
            actor_id=g.current_user.id,
            status="denied",
        )
        db.session.commit()
        return api_error("FORBIDDEN", "Access to this lab session is denied.", 403)

    activities = (
        SessionActivity.query.filter_by(session_id=session.id)
        .order_by(SessionActivity.created_at.desc())
        .limit(20)
        .all()
    )
    stats = None
    if session.status == "running" and (session.container_id or session.container_name):
        stats = _get_docker_service().get_container_stats(
            session.container_id or session.container_name
        )

    return (
        jsonify(
            {
                "session": session.to_dict(),
                "workspace": session.workspace.to_dict() if session.workspace else None,
                "activities": [a.to_dict() for a in activities],
                "live_stats": stats,
                "ide_password": derive_session_password(session.session_slug),
            }
        ),
        200,
    )


@student_bp.post("/labs/<int:session_id>/start")
@require_role("student", "instructor")
def start_lab(session_id: int):
    session = db.session.get(LabSession, session_id)
    if not session or session.status == "deleted":
        return api_error("NOT_FOUND", "Lab session not found.", 404)
    if session.user_id != g.current_user.id:
        return api_error("FORBIDDEN", "You can only start your own lab sessions.", 403)

    if not session.template.is_enabled:
        return api_error("TEMPLATE_DISABLED", "This lab template is disabled.", 403)

    docker_service = _get_docker_service()
    try:
        runtime = docker_service.start_lab_container(
            session, session.template, session.workspace
        )
        now = datetime.now(timezone.utc)
        session.container_id = runtime["container_id"]
        session.container_name = runtime["container_name"]
        session.status = "running"
        session.ide_url = runtime["ide_url"]
        session.started_at = now
        session.last_activity_at = now
        session.error_message = None
        record_activity(
            session_id=session.id,
            user_id=g.current_user.id,
            event_type="lab_started",
            details=f"Started {session.template.name} lab.",
        )
        record_audit(
            action="lab.started",
            resource_type="lab_session",
            resource_id=session.id,
            actor_id=g.current_user.id,
            status="success",
        )
        db.session.commit()
        return jsonify({"session": session.to_dict()}), 200
    except DockerUnavailableError as exc:
        session.status = "error"
        session.error_message = str(exc)
        db.session.commit()
        return api_error("DOCKER_UNAVAILABLE", str(exc), 503)
    except ContainerOperationError as exc:
        session.status = "error"
        session.error_message = str(exc)
        db.session.commit()
        return api_error("CONTAINER_START_FAILED", str(exc), 502)


@student_bp.post("/labs/<int:session_id>/stop")
@require_role("student", "instructor")
def stop_lab(session_id: int):
    session = db.session.get(LabSession, session_id)
    if not session or session.status == "deleted":
        return api_error("NOT_FOUND", "Lab session not found.", 404)
    if session.user_id != g.current_user.id:
        return api_error("FORBIDDEN", "You can only stop your own lab sessions.", 403)

    docker_service = _get_docker_service()
    try:
        if session.container_id or session.container_name:
            docker_service.stop_lab_container(
                session.container_id or session.container_name
            )
    except DockerUnavailableError as exc:
        return api_error("DOCKER_UNAVAILABLE", str(exc), 503)
    except ContainerOperationError as exc:
        return api_error("CONTAINER_STOP_FAILED", str(exc), 502)

    session.status = "stopped"
    session.stopped_at = datetime.now(timezone.utc)
    record_activity(
        session_id=session.id,
        user_id=g.current_user.id,
        event_type="lab_stopped",
        details=f"Stopped {session.template.name} lab. Workspace preserved.",
    )
    record_audit(
        action="lab.stopped",
        resource_type="lab_session",
        resource_id=session.id,
        actor_id=g.current_user.id,
        status="success",
    )
    db.session.commit()
    return jsonify({"session": session.to_dict()}), 200


@student_bp.post("/labs/<int:session_id>/restart")
@require_role("student", "instructor")
def restart_lab(session_id: int):
    session = db.session.get(LabSession, session_id)
    if not session or session.status == "deleted":
        return api_error("NOT_FOUND", "Lab session not found.", 404)
    if session.user_id != g.current_user.id:
        return api_error("FORBIDDEN", "You can only restart your own lab sessions.", 403)

    docker_service = _get_docker_service()
    try:
        if session.container_id or session.container_name:
            runtime = docker_service.restart_lab_container(
                session.container_id or session.container_name
            )
            session.container_id = runtime["container_id"]
        else:
            runtime = docker_service.start_lab_container(
                session, session.template, session.workspace
            )
            session.container_id = runtime["container_id"]
    except DockerUnavailableError as exc:
        return api_error("DOCKER_UNAVAILABLE", str(exc), 503)
    except ContainerOperationError as exc:
        return api_error("CONTAINER_RESTART_FAILED", str(exc), 502)

    now = datetime.now(timezone.utc)
    session.status = "running"
    session.last_activity_at = now
    session.error_message = None
    record_activity(
        session_id=session.id,
        user_id=g.current_user.id,
        event_type="lab_restarted",
        details=f"Restarted {session.template.name} lab.",
    )
    record_audit(
        action="lab.restarted",
        resource_type="lab_session",
        resource_id=session.id,
        actor_id=g.current_user.id,
        status="success",
    )
    db.session.commit()
    return jsonify({"session": session.to_dict()}), 200


@student_bp.post("/labs/<int:session_id>/heartbeat")
@require_role("student", "instructor")
def heartbeat(session_id: int):
    session = _get_owned_session(session_id)
    if not session:
        return api_error("NOT_FOUND", "Lab session not found.", 404)
    body = request.get_json(silent=True) or {}
    if not body.get("active_interaction", True):
        return jsonify({"updated": False, "session": session.to_dict()}), 200
    session.last_activity_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({"updated": True, "session": session.to_dict()}), 200


@student_bp.delete("/labs/<int:session_id>")
@require_role("student", "instructor")
def delete_lab(session_id: int):
    session = db.session.get(LabSession, session_id)
    if not session or session.status == "deleted":
        return api_error("NOT_FOUND", "Lab session not found.", 404)
    if session.user_id != g.current_user.id:
        return api_error("FORBIDDEN", "You can only delete your own lab sessions.", 403)

    docker_service = _get_docker_service()
    container_removed = False
    try:
        if session.container_id or session.container_name:
            container_removed = docker_service.remove_lab_container(
                session.container_id or session.container_name
            )
    except DockerUnavailableError:
        # Allow DB cleanup if container was never created or Docker is offline, but record notice
        container_removed = False
    except ContainerOperationError as exc:
        return api_error("CONTAINER_DELETE_FAILED", str(exc), 502)

    global_cfg = ResourceConfiguration.query.filter_by(key="global").first()
    preserve_ws = global_cfg.preserve_workspace_on_delete if global_cfg else True

    session.status = "deleted"
    session.stopped_at = datetime.now(timezone.utc)
    record_activity(
        session_id=session.id,
        user_id=g.current_user.id,
        event_type="lab_deleted",
        details=(
            "Deleted lab session. Persistent workspace preserved."
            if preserve_ws
            else "Deleted lab session and workspace."
        ),
    )
    record_audit(
        action="lab.deleted",
        resource_type="lab_session",
        resource_id=session.id,
        actor_id=g.current_user.id,
        status="success",
        metadata={
            "container_removed": container_removed,
            "workspace_preserved": preserve_ws,
        },
    )
    db.session.commit()
    return (
        jsonify(
            {
                "message": "Lab session deleted.",
                "workspace_preserved": preserve_ws,
            }
        ),
        200,
    )


@student_bp.get("/history")
@require_role("student", "instructor")
def history():
    page = max(int(request.args.get("page", 1)), 1)
    per_page = min(max(int(request.args.get("per_page", 20)), 1), 100)

    sessions_q = LabSession.query.filter_by(user_id=g.current_user.id).order_by(
        LabSession.created_at.desc()
    )
    sessions_page = sessions_q.paginate(page=page, per_page=per_page, error_out=False)

    activities = (
        SessionActivity.query.filter_by(user_id=g.current_user.id)
        .order_by(SessionActivity.created_at.desc())
        .limit(50)
        .all()
    )

    return (
        jsonify(
            {
                "sessions": [s.to_dict() for s in sessions_page.items],
                "activities": [a.to_dict() for a in activities],
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total": sessions_page.total,
                    "pages": sessions_page.pages,
                },
            }
        ),
        200,
    )

