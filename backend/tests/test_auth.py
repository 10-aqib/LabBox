from app.models.user import User
from tests.conftest import auth_headers


def test_student_registration_hashes_password_and_issues_jwt(client, app):
    resp = client.post(
        "/api/auth/register",
        json={
            "email": "aqib@labbox.edu",
            "full_name": "Muhammad Aqib",
            "password": "Password123",
        },
    )
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["user"]["role"] == "student"
    assert "access_token" in data
    assert "refresh_token" in data

    with app.app_context():
        user = User.query.filter_by(email="aqib@labbox.edu").first()
        assert user is not None
        assert user.password_hash != "Password123"
        assert user.check_password("Password123")


def test_public_registration_blocks_instructor_role_injection(client):
    resp = client.post(
        "/api/auth/register",
        json={
            "email": "attacker@labbox.edu",
            "full_name": "Attacker",
            "password": "Password123",
            "role": "instructor",
        },
    )
    assert resp.status_code == 403
    assert resp.get_json()["error"]["code"] == "FORBIDDEN_ROLE"


def test_weak_password_and_duplicate_email_rejected(client, student_a):
    weak = client.post(
        "/api/auth/register",
        json={
            "email": "weak@labbox.edu",
            "full_name": "Weak User",
            "password": "123",
        },
    )
    assert weak.status_code == 422

    dup = client.post(
        "/api/auth/register",
        json={
            "email": student_a["email"],
            "full_name": "Duplicate",
            "password": "Password123",
        },
    )
    assert dup.status_code == 409


def test_portal_role_mismatch_and_invalid_credentials(client, student_a, instructor_user):
    bad_pw = client.post(
        "/api/auth/login",
        json={"email": student_a["email"], "password": "WrongPassword1"},
    )
    assert bad_pw.status_code == 401

    student_on_instructor = client.post(
        "/api/auth/login",
        json={
            "email": student_a["email"],
            "password": student_a["password"],
            "portal": "instructor",
        },
    )
    assert student_on_instructor.status_code == 403
    assert student_on_instructor.get_json()["error"]["code"] == "ROLE_MISMATCH"

    instructor_ok = client.post(
        "/api/auth/login",
        json={
            "email": instructor_user["email"],
            "password": instructor_user["password"],
            "portal": "instructor",
        },
    )
    assert instructor_ok.status_code == 200
    assert instructor_ok.get_json()["user"]["role"] == "instructor"


def test_logout_revokes_token_and_profile_updates(client, student_a):
    login_res = client.post(
        "/api/auth/login",
        json={"email": student_a["email"], "password": student_a["password"]},
    ).get_json()
    headers = {"Authorization": f"Bearer {login_res['access_token']}"}

    upd = client.put("/api/auth/me", headers=headers, json={"full_name": "Aqib Updated"})
    assert upd.status_code == 200
    assert upd.get_json()["user"]["full_name"] == "Aqib Updated"

    out = client.post(
        "/api/auth/logout",
        headers=headers,
        json={"refresh_token": login_res["refresh_token"]},
    )
    assert out.status_code == 200

    after = client.get("/api/auth/me", headers=headers)
    assert after.status_code == 401
    assert after.get_json()["error"]["code"] == "TOKEN_REVOKED"

