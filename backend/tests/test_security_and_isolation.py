from app.extensions import db
from app.models.lab_session import LabSession
from app.models.lab_template import LabTemplate
from app.models.workspace import Workspace
from tests.conftest import auth_headers


def test_unauthenticated_and_cross_role_access_denied(client, student_a):
    assert client.get("/api/student/dashboard").status_code == 401
    assert client.get("/api/instructor/dashboard").status_code == 401

    headers = auth_headers(client, student_a["email"], student_a["password"])
    for path in [
        "/api/instructor/dashboard",
        "/api/instructor/sessions",
        "/api/instructor/templates",
        "/api/instructor/monitoring",
        "/api/instructor/backups",
        "/api/instructor/users",
        "/api/instructor/config",
    ]:
        resp = client.get(path, headers=headers)
        assert resp.status_code == 403, f"Expected 403 for {path}, got {resp.status_code}"


def test_cross_student_session_idor_prevention(client, app, student_a, student_b):
    with app.app_context():
        tpl = LabTemplate.query.filter_by(slug="python").first()
        ws = Workspace(
            user_id=student_b["id"],
            template_id=tpl.id,
            volume_name="labbox_ws_u2_python",
        )
        db.session.add(ws)
        db.session.flush()
        sess_b = LabSession(
            session_slug="python-u2-deadbeef",
            user_id=student_b["id"],
            template_id=tpl.id,
            workspace_id=ws.id,
            status="running",
        )
        db.session.add(sess_b)
        db.session.commit()
        sess_b_id = sess_b.id

    headers_a = auth_headers(client, student_a["email"], student_a["password"])
    assert client.get(f"/api/student/labs/{sess_b_id}", headers=headers_a).status_code == 403
    assert client.post(f"/api/student/labs/{sess_b_id}/start", headers=headers_a).status_code == 403
    assert client.post(f"/api/student/labs/{sess_b_id}/stop", headers=headers_a).status_code == 403
    assert client.post(f"/api/student/labs/{sess_b_id}/restart", headers=headers_a).status_code == 403
    assert client.delete(f"/api/student/labs/{sess_b_id}", headers=headers_a).status_code == 403


def test_traefik_forward_auth_enforces_session_ownership(
    client, app, student_a, student_b
):
    with app.app_context():
        tpl = LabTemplate.query.filter_by(slug="python").first()
        sess_a = LabSession(
            session_slug="python-u1-cafe1234",
            user_id=student_a["id"],
            template_id=tpl.id,
            status="running",
        )
        db.session.add(sess_a)
        db.session.commit()

    headers_a = auth_headers(client, student_a["email"], student_a["password"])
    headers_b = auth_headers(client, student_b["email"], student_b["password"])

    ok = client.get(
        "/api/traefik/verify-session",
        headers={**headers_a, "X-Forwarded-Host": "python-u1-cafe1234.labs.localhost"},
    )
    assert ok.status_code == 200

    denied = client.get(
        "/api/traefik/verify-session",
        headers={**headers_b, "X-Forwarded-Host": "python-u1-cafe1234.labs.localhost"},
    )
    assert denied.status_code == 403


def test_template_image_allowlist_and_security_headers(client, instructor_user):
    headers = auth_headers(
        client, instructor_user["email"], instructor_user["password"]
    )
    resp = client.put(
        "/api/instructor/templates/1",
        headers=headers,
        json={"docker_image": "evil/arbitrary-privileged-image:latest"},
    )
    assert resp.status_code == 422

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.headers.get("X-Content-Type-Options") == "nosniff"
    assert health.headers.get("X-Frame-Options") == "SAMEORIGIN"

