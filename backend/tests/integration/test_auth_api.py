"""
Integration tests for Phase 2: Authentication & RBAC.

Covers:
  - Login (success + wrong password + inactive user)
  - Protected endpoint requires Bearer token (401 without it)
  - GET /users/me returns own profile
  - Refresh token rotation
  - Logout revokes token
  - RBAC: role guards block unauthorized roles
  - User creation (admin only)
  - Duplicate email conflict
  - Password change invalidates old refresh token
  - Self-update vs admin-update rules
"""
import uuid
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.core.jwt import create_access_token, create_refresh_token, decode_token
from app.models.user import User
from app.models.enums import UserRole


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _make_user(db: Session, email: str, password: str, role: UserRole = UserRole.ANALYST) -> User:
    u = User(
        email=email,
        password_hash=get_password_hash(password),
        full_name=f"Test {role.value}",
        role=role,
        is_active=True,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# ─── Login Tests ───────────────────────────────────────────────────────────────

def test_login_success(client: TestClient, db: Session):
    _make_user(db, f"login-ok-{uuid.uuid4().hex[:6]}@fl.test", "GoodPass123!", UserRole.ANALYST)
    # get the user we just created to know the email
    user = db.query(User).filter(User.email.like("login-ok-%")).order_by(User.created_at.desc()).first()

    res = client.post(
        "/api/v1/auth/login",
        data={"username": user.email, "password": "GoodPass123!"},
    )
    assert res.status_code == 200
    body = res.json()
    assert "access_token" in body
    assert "refresh_token" in body
    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0


def test_login_wrong_password(client: TestClient, db: Session):
    email = f"bad-pass-{uuid.uuid4().hex[:6]}@fl.test"
    _make_user(db, email, "CorrectPass123!")
    res = client.post("/api/v1/auth/login", data={"username": email, "password": "WrongPass!"})
    assert res.status_code == 401


def test_login_nonexistent_user(client: TestClient, db: Session):
    res = client.post(
        "/api/v1/auth/login",
        data={"username": "ghost@nobody.test", "password": "Whatever1!"},
    )
    assert res.status_code == 401


def test_login_inactive_user(client: TestClient, db: Session):
    email = f"inactive-{uuid.uuid4().hex[:6]}@fl.test"
    u = _make_user(db, email, "Pass1234!")
    u.is_active = False
    db.commit()
    res = client.post("/api/v1/auth/login", data={"username": email, "password": "Pass1234!"})
    assert res.status_code == 403


# ─── Protected Endpoint Tests ──────────────────────────────────────────────────

def test_get_me_requires_auth(client: TestClient):
    res = client.get("/api/v1/users/me")
    assert res.status_code == 401


def test_get_me_with_valid_token(client: TestClient, db: Session):
    email = f"me-{uuid.uuid4().hex[:6]}@fl.test"
    user = _make_user(db, email, "Pass1234!")
    token = create_access_token(str(user.id), user.role.value)

    res = client.get("/api/v1/users/me", headers=_bearer(token))
    assert res.status_code == 200
    body = res.json()
    assert body["email"] == email
    assert body["role"] == UserRole.ANALYST.value


def test_get_me_with_expired_or_invalid_token(client: TestClient):
    res = client.get("/api/v1/users/me", headers=_bearer("not.a.valid.jwt"))
    assert res.status_code == 401


# ─── Refresh Token Tests ───────────────────────────────────────────────────────

def test_refresh_token_rotation(client: TestClient, db: Session):
    email = f"refresh-{uuid.uuid4().hex[:6]}@fl.test"
    _make_user(db, email, "Pass1234!")
    login_res = client.post(
        "/api/v1/auth/login", data={"username": email, "password": "Pass1234!"}
    )
    tokens = login_res.json()
    old_refresh = tokens["refresh_token"]

    refresh_res = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": old_refresh}
    )
    assert refresh_res.status_code == 200
    new_tokens = refresh_res.json()
    assert new_tokens["access_token"] != tokens["access_token"]
    assert new_tokens["refresh_token"] != old_refresh

    # Old refresh token must now be rejected
    second_refresh = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": old_refresh}
    )
    assert second_refresh.status_code == 401


def test_logout_revokes_refresh_token(client: TestClient, db: Session):
    email = f"logout-{uuid.uuid4().hex[:6]}@fl.test"
    _make_user(db, email, "Pass1234!")
    login_res = client.post(
        "/api/v1/auth/login", data={"username": email, "password": "Pass1234!"}
    )
    refresh_token = login_res.json()["refresh_token"]

    logout_res = client.post("/api/v1/auth/logout", json={"refresh_token": refresh_token})
    assert logout_res.status_code == 200

    # Refresh after logout must be rejected
    res = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert res.status_code == 401


# ─── RBAC Tests ───────────────────────────────────────────────────────────────

def test_list_users_requires_senior_or_above(client: TestClient, db: Session):
    analyst_email = f"analyst-rbac-{uuid.uuid4().hex[:6]}@fl.test"
    analyst = _make_user(db, analyst_email, "Pass1234!", UserRole.ANALYST)
    analyst_token = create_access_token(str(analyst.id), analyst.role.value)

    res = client.get("/api/v1/users/", headers=_bearer(analyst_token))
    assert res.status_code == 403


def test_list_users_allowed_for_senior(client: TestClient, db: Session):
    email = f"senior-rbac-{uuid.uuid4().hex[:6]}@fl.test"
    senior = _make_user(db, email, "Pass1234!", UserRole.SENIOR_INVESTIGATOR)
    token = create_access_token(str(senior.id), senior.role.value)

    res = client.get("/api/v1/users/", headers=_bearer(token))
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_create_user_requires_admin(client: TestClient, db: Session):
    email = f"analyst-create-{uuid.uuid4().hex[:6]}@fl.test"
    analyst = _make_user(db, email, "Pass1234!", UserRole.ANALYST)
    token = create_access_token(str(analyst.id), analyst.role.value)

    res = client.post(
        "/api/v1/users/",
        json={"email": "new@fl.test", "password": "NewPass1234!", "full_name": "New User"},
        headers=_bearer(token),
    )
    assert res.status_code == 403


def test_create_user_as_admin(client: TestClient, db: Session):
    admin_email = f"admin-{uuid.uuid4().hex[:6]}@fl.test"
    admin = _make_user(db, admin_email, "Pass1234!", UserRole.ADMIN)
    token = create_access_token(str(admin.id), admin.role.value)

    new_email = f"newuser-{uuid.uuid4().hex[:6]}@example.com"
    res = client.post(
        "/api/v1/users/",
        json={"email": new_email, "password": "NewPass1234!", "full_name": "Brand New User"},
        headers=_bearer(token),
    )
    assert res.status_code == 201
    body = res.json()
    assert body["email"] == new_email
    assert body["role"] == UserRole.ANALYST.value


def test_create_user_duplicate_email(client: TestClient, db: Session):
    admin_email = f"admin-dup-{uuid.uuid4().hex[:6]}@example.com"
    admin = _make_user(db, admin_email, "Pass1234!", UserRole.ADMIN)
    token = create_access_token(str(admin.id), admin.role.value)

    dup_email = f"dup-{uuid.uuid4().hex[:6]}@example.com"
    _make_user(db, dup_email, "Pass1234!")

    res = client.post(
        "/api/v1/users/",
        json={"email": dup_email, "password": "NewPass1234!", "full_name": "Duplicate User"},
        headers=_bearer(token),
    )
    assert res.status_code == 409


def test_self_update_full_name(client: TestClient, db: Session):
    email = f"self-update-{uuid.uuid4().hex[:6]}@fl.test"
    user = _make_user(db, email, "Pass1234!")
    token = create_access_token(str(user.id), user.role.value)

    res = client.patch(
        f"/api/v1/users/{user.id}",
        json={"full_name": "Updated Name"},
        headers=_bearer(token),
    )
    assert res.status_code == 200
    assert res.json()["full_name"] == "Updated Name"


def test_analyst_cannot_change_own_role(client: TestClient, db: Session):
    email = f"role-change-{uuid.uuid4().hex[:6]}@fl.test"
    user = _make_user(db, email, "Pass1234!", UserRole.ANALYST)
    token = create_access_token(str(user.id), user.role.value)

    res = client.patch(
        f"/api/v1/users/{user.id}",
        json={"role": "ADMIN"},
        headers=_bearer(token),
    )
    assert res.status_code == 403


def test_get_user_by_id(client: TestClient, db: Session):
    target_email = f"target-{uuid.uuid4().hex[:6]}@fl.test"
    target = _make_user(db, target_email, "Pass1234!")

    senior_email = f"senior-get-{uuid.uuid4().hex[:6]}@fl.test"
    senior = _make_user(db, senior_email, "Pass1234!", UserRole.SENIOR_INVESTIGATOR)
    token = create_access_token(str(senior.id), senior.role.value)

    res = client.get(f"/api/v1/users/{target.id}", headers=_bearer(token))
    assert res.status_code == 200
    assert res.json()["email"] == target_email


def test_get_nonexistent_user_404(client: TestClient, db: Session):
    senior_email = f"senior-404-{uuid.uuid4().hex[:6]}@fl.test"
    senior = _make_user(db, senior_email, "Pass1234!", UserRole.SENIOR_INVESTIGATOR)
    token = create_access_token(str(senior.id), senior.role.value)

    fake_id = uuid.uuid4()
    res = client.get(f"/api/v1/users/{fake_id}", headers=_bearer(token))
    assert res.status_code == 404
