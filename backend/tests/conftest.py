import pytest
from app import create_app
from app.extensions import db
from app.models.user import User
from app.services.seed_service import ensure_default_data


@pytest.fixture()
def app():
    application = create_app("testing")
    with application.app_context():
        db.create_all()
        ensure_default_data(application)
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def student_a(app):
    with app.app_context():
        user = User(
            email="student.a@labbox.edu",
            full_name="Student Alpha",
            role="student",
            is_active=True,
            max_concurrent_sessions=2,
        )
        user.set_password("StrongPass123")
        db.session.add(user)
        db.session.commit()
        return {"id": user.id, "email": user.email, "password": "StrongPass123"}


@pytest.fixture()
def student_b(app):
    with app.app_context():
        user = User(
            email="student.b@labbox.edu",
            full_name="Student Beta",
            role="student",
            is_active=True,
            max_concurrent_sessions=2,
        )
        user.set_password("StrongPass123")
        db.session.add(user)
        db.session.commit()
        return {"id": user.id, "email": user.email, "password": "StrongPass123"}


@pytest.fixture()
def instructor_user(app):
    with app.app_context():
        user = User(
            email="dr.ahmed@labbox.edu",
            full_name="Dr. Ahmed",
            role="instructor",
            is_active=True,
            max_concurrent_sessions=5,
        )
        user.set_password("InstructorPass123")
        db.session.add(user)
        db.session.commit()
        return {"id": user.id, "email": user.email, "password": "InstructorPass123"}


def auth_headers(client, email: str, password: str, portal: str | None = None) -> dict:
    payload = {"email": email, "password": password}
    if portal:
        payload["portal"] = portal
    resp = client.post("/api/auth/login", json=payload)
    assert resp.status_code == 200, resp.get_json()
    token = resp.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

