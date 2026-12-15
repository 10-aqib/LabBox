from datetime import datetime, timedelta, timezone
from flask import current_app
from app.extensions import db
from app.models.lab_session import LabSession
from app.services.docker_service import DockerService, DockerUnavailableError
from app.utils.security import record_activity, record_audit


def cleanup_idle_sessions(docker_service: DockerService | None = None) -> dict:
    service = docker_service or DockerService()
    now = datetime.now(timezone.utc)
    default_timeout = current_app.config.get("LAB_IDLE_TIMEOUT_MINUTES", 30)

    running_sessions = LabSession.query.filter_by(status="running").all()
    stopped_ids = []
    errors = []

    for session in running_sessions:
        timeout_mins = (
            session.template.idle_timeout_minutes
            if session.template and session.template.idle_timeout_minutes
            else default_timeout
        )
        last_active = session.last_activity_at
        if last_active.tzinfo is None:
            last_active = last_active.replace(tzinfo=timezone.utc)
        if now - last_active < timedelta(minutes=timeout_mins):
            continue

        container_ref = session.container_id or session.container_name
        try:
            if container_ref:
                service.stop_lab_container(container_ref)
            session.status = "stopped"
            session.stopped_at = now
            record_activity(
                session_id=session.id,
                user_id=session.user_id,
                event_type="idle_timeout_stopped",
                details=f"Session stopped after {timeout_mins} minutes of inactivity.",
            )
            record_audit(
                action="session.idle_cleanup",
                resource_type="lab_session",
                resource_id=session.id,
                actor_id=None,
                status="success",
                metadata={"timeout_minutes": timeout_mins},
            )
            stopped_ids.append(session.id)
        except DockerUnavailableError as exc:
            errors.append({"session_id": session.id, "error": str(exc)})
        except Exception as exc:
            errors.append({"session_id": session.id, "error": str(exc)})

    if stopped_ids:
        db.session.commit()

    return {
        "checked": len(running_sessions),
        "stopped_session_ids": stopped_ids,
        "errors": errors,
    }

