from datetime import datetime, timezone
from flask import Blueprint, g, jsonify, request
from sqlalchemy import func
from app.extensions import db
from app.middleware.auth import require_role
from app.models.audit_log import AuditLog
from app.models.backup_record import BackupRecord
from app.models.lab_session import LabSession
from app.models.lab_template import LabTemplate
from app.models.resource_config import ResourceConfiguration
from app.models.session_activity import SessionActivity
from app.models.user import User
from app.models.workspace import Workspace
from app.schemas import (
    BackupCreateSchema,
    ResourceConfigUpdateSchema,
    RestoreBackupSchema,
    TemplateCreateSchema,
    TemplateUpdateSchema,
)
from app.services.backup_service import BackupError, BackupService
from app.services.docker_service import (
    ContainerOperationError,
    DockerService,
    DockerUnavailableError,
)
from app.services.idle_cleanup_service import cleanup_idle_sessions
from app.services.monitoring_service import MonitoringService
from app.utils.errors import api_error
from app.utils.security import record_activity, record_audit

instructor_bp = Blueprint("instructor", __name__, url_prefix="/api/instructor")

template_create_schema = TemplateCreateSchema()
template_update_schema = TemplateUpdateSchema()
backup_create_schema = BackupCreateSchema()
restore_backup_schema = RestoreBackupSchema()
resource_config_schema = ResourceConfigUpdateSchema()


@instructor_bp.get("/dashboard")
@require_role("instructor")
def dashboard():
    running_sessions = (
        LabSession.query.filter_by(status="running")
        .order_by(LabSession.created_at.desc())
        .all()
    )
    active_sessions_count = LabSession.query.filter(
        LabSession.status.in_(["creating", "running", "restarting"])
    ).count()
    total_students = User.query.filter_by(role="student", is_active=True).count()

    dist_rows = (
        db.session.query(LabTemplate.name, LabTemplate.slug, func.count(LabSession.id))
        .outerjoin(
            LabSession,
            (LabSession.template_id == LabTemplate.id)
            & (LabSession.status != "deleted"),
        )
        .group_by(LabTemplate.id, LabTemplate.name, LabTemplate.slug)
        .all()
    )
    lab_distribution = [
        {"name": name, "slug": slug, "count": count}
        for name, slug, count in dist_rows
    ]

    telemetry = MonitoringService().get_telemetry(running_sessions)
    recent_events = (
        AuditLog.query.order_by(AuditLog.created_at.desc()).limit(10).all()
    )

    return (
        jsonify(
            {
                "stats": {
                    "active_sessions": active_sessions_count,
                    "running_containers": telemetry["summary"]["running_containers"],
                    "avg_cpu_percent": telemetry["summary"]["avg_cpu_percent"],
                    "total_memory_mb": telemetry["summary"]["total_memory_mb"],
                    "total_students": total_students,
                },
                "telemetry": telemetry,
                "lab_distribution": lab_distribution,
                "active_sessions": [s.to_dict(include_user=True) for s in running_sessions],
                "recent_events": [e.to_dict() for e in recent_events],
            }
        ),
        200,
    )


@instructor_bp.get("/sessions")
@require_role("instructor")
def list_sessions():
    page = max(int(request.args.get("page", 1)), 1)
    per_page = min(max(int(request.args.get("per_page", 20)), 1), 100)
    status_filter = request.args.get("status")
    search = (request.args.get("q") or "").strip().lower()

    query = LabSession.query.filter(LabSession.status != "deleted")
    if status_filter:
        query = query.filter(LabSession.status == status_filter)
    if search:
        query = query.join(User).filter(
            (func.lower(User.full_name).contains(search))
            | (func.lower(User.email).contains(search))
            | (func.lower(LabSession.session_slug).contains(search))
        )

    pagination = query.order_by(LabSession.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    docker_service = DockerService()
    docker_ok = docker_service.health_check()["available"]
    sessions_data = []
    for sess in pagination.items:
        item = sess.to_dict(include_user=True)
        item["live_stats"] = (
            docker_service.get_container_stats(sess.container_id or sess.container_name)
            if docker_ok and sess.status == "running"
            else None
        )
        sessions_data.append(item)

    return (
        jsonify(
            {
                "sessions": sessions_data,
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


@instructor_bp.post("/sessions/<int:session_id>/stop")
@require_role("instructor")
def stop_student_session(session_id: int):
    session = db.session.get(LabSession, session_id)
    if not session or session.status == "deleted":
        return api_error("NOT_FOUND", "Lab session not found.", 404)

    try:
        if session.container_id or session.container_name:
            DockerService().stop_lab_container(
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
        user_id=session.user_id,
        event_type="instructor_stopped",
        details=f"Session stopped by instructor {g.current_user.full_name}.",
    )
    record_audit(
        action="instructor.session_stopped",
        resource_type="lab_session",
        resource_id=session.id,
        actor_id=g.current_user.id,
        status="success",
    )
    db.session.commit()
    return jsonify({"session": session.to_dict(include_user=True)}), 200


@instructor_bp.post("/sessions/<int:session_id>/restart")
@require_role("instructor")
def restart_student_session(session_id: int):
    session = db.session.get(LabSession, session_id)
    if not session or session.status == "deleted":
        return api_error("NOT_FOUND", "Lab session not found.", 404)

    docker_service = DockerService()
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
    record_activity(
        session_id=session.id,
        user_id=session.user_id,
        event_type="instructor_restarted",
        details=f"Session restarted by instructor {g.current_user.full_name}.",
    )
    record_audit(
        action="instructor.session_restarted",
        resource_type="lab_session",
        resource_id=session.id,
        actor_id=g.current_user.id,
        status="success",
    )
    db.session.commit()
    return jsonify({"session": session.to_dict(include_user=True)}), 200


@instructor_bp.post("/sessions/cleanup-idle")
@require_role("instructor")
def trigger_idle_cleanup():
    result = cleanup_idle_sessions()
    record_audit(
        action="instructor.idle_cleanup_triggered",
        resource_type="system",
        actor_id=g.current_user.id,
        status="success",
        metadata=result,
    )
    db.session.commit()
    return jsonify(result), 200


@instructor_bp.get("/users")
@require_role("instructor")
def list_users():
    page = max(int(request.args.get("page", 1)), 1)
    per_page = min(max(int(request.args.get("per_page", 25)), 1), 100)
    pagination = User.query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    users_payload = []
    for u in pagination.items:
        item = u.to_dict()
        item["active_sessions_count"] = LabSession.query.filter_by(
            user_id=u.id, status="running"
        ).count()
        users_payload.append(item)
    return (
        jsonify(
            {
                "users": users_payload,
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


@instructor_bp.get("/templates")
@require_role("instructor")
def get_templates():
    templates = LabTemplate.query.order_by(LabTemplate.id.asc()).all()
    return jsonify({"templates": [t.to_dict() for t in templates]}), 200


@instructor_bp.post("/templates")
@require_role("instructor")
def create_template():
    data = template_create_schema.load(request.get_json(silent=True) or {})
    if LabTemplate.query.filter_by(slug=data["slug"]).first():
        return api_error("TEMPLATE_EXISTS", "Template slug already exists.", 409)
    tpl = LabTemplate(**data, updated_by_id=g.current_user.id)
    db.session.add(tpl)
    db.session.flush()
    record_audit(
        action="template.created",
        resource_type="lab_template",
        resource_id=tpl.id,
        actor_id=g.current_user.id,
        status="success",
        metadata={"slug": tpl.slug},
    )
    db.session.commit()
    return jsonify({"template": tpl.to_dict()}), 201


@instructor_bp.put("/templates/<int:template_id>")
@require_role("instructor")
def update_template(template_id: int):
    tpl = db.session.get(LabTemplate, template_id)
    if not tpl:
        return api_error("NOT_FOUND", "Lab template not found.", 404)
    data = template_update_schema.load(request.get_json(silent=True) or {})
    for field, value in data.items():
        setattr(tpl, field, value)
    tpl.updated_by_id = g.current_user.id
    record_audit(
        action="template.updated",
        resource_type="lab_template",
        resource_id=tpl.id,
        actor_id=g.current_user.id,
        status="success",
        metadata=data,
    )
    db.session.commit()
    return jsonify({"template": tpl.to_dict()}), 200


@instructor_bp.get("/monitoring")
@require_role("instructor")
def monitoring():
    running_sessions = LabSession.query.filter_by(status="running").all()
    telemetry = MonitoringService().get_telemetry(running_sessions)
    recent_activities = (
        SessionActivity.query.order_by(SessionActivity.created_at.desc())
        .limit(15)
        .all()
    )
    recent_audits = (
        AuditLog.query.order_by(AuditLog.created_at.desc()).limit(15).all()
    )
    return (
        jsonify(
            {
                "telemetry": telemetry,
                "recent_activities": [a.to_dict() for a in recent_activities],
                "recent_audits": [a.to_dict() for a in recent_audits],
            }
        ),
        200,
    )


@instructor_bp.get("/backups")
@require_role("instructor")
def list_backups():
    backups = BackupRecord.query.order_by(BackupRecord.created_at.desc()).limit(50).all()
    workspaces = Workspace.query.filter_by(status="active").all()
    summary = BackupService().get_status_summary()
    return (
        jsonify(
            {
                "summary": summary,
                "backups": [b.to_dict() for b in backups],
                "workspaces": [
                    {
                        **w.to_dict(),
                        "student_name": w.user.full_name if w.user else None,
                        "lab_name": w.template.name if w.template else None,
                    }
                    for w in workspaces
                ],
            }
        ),
        200,
    )


@instructor_bp.post("/backups")
@require_role("instructor")
def create_backup():
    data = backup_create_schema.load(request.get_json(silent=True) or {})
    workspace = db.session.get(Workspace, data["workspace_id"])
    if not workspace or workspace.status != "active":
        return api_error("NOT_FOUND", "Workspace not found.", 404)

    try:
        record = BackupService().create_backup(workspace, g.current_user.id)
        return jsonify({"backup": record.to_dict()}), 201
    except BackupError as exc:
        return api_error("BACKUP_FAILED", str(exc), 502)


@instructor_bp.post("/backups/<int:backup_id>/restore")
@require_role("instructor")
def restore_backup(backup_id: int):
    record = db.session.get(BackupRecord, backup_id)
    if not record:
        return api_error("NOT_FOUND", "Backup record not found.", 404)
    data = restore_backup_schema.load(request.get_json(silent=True) or {})

    try:
        result = BackupService().restore_backup(
            record,
            actor_id=g.current_user.id,
            confirm_overwrite=data["confirm_overwrite"],
            target_mode=data["target_mode"],
        )
        return jsonify(result), 200
    except BackupError as exc:
        return api_error("RESTORE_FAILED", str(exc), 400)


@instructor_bp.get("/config")
@require_role("instructor")
def get_config():
    cfg = ResourceConfiguration.query.filter_by(key="global").first()
    return jsonify({"config": cfg.to_dict() if cfg else None}), 200


@instructor_bp.put("/config")
@require_role("instructor")
def update_config():
    cfg = ResourceConfiguration.query.filter_by(key="global").first()
    if not cfg:
        return api_error("NOT_FOUND", "Global configuration missing.", 404)
    data = resource_config_schema.load(request.get_json(silent=True) or {})
    for field, value in data.items():
        setattr(cfg, field, value)
    cfg.updated_by_id = g.current_user.id
    record_audit(
        action="config.updated",
        resource_type="resource_configuration",
        resource_id=cfg.id,
        actor_id=g.current_user.id,
        status="success",
        metadata=data,
    )
    db.session.commit()
    return jsonify({"config": cfg.to_dict()}), 200

