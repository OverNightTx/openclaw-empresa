"""
Tests for JWT authentication module.
"""

import pytest
from unittest.mock import patch

from backend.app.auth.models import User, UserRole, TokenPayload, TokenResponse
from backend.app.auth.password import hash_password, verify_password
from backend.app.auth.jwt import create_access_token, create_refresh_token, verify_token
from backend.app.auth.in_memory_store import UserStore


# ==================== Password Tests ====================

class TestPassword:
    def test_hash_and_verify(self):
        hashed = hash_password("mypassword")
        assert verify_password("mypassword", hashed)
        assert not verify_password("wrongpassword", hashed)

    def test_hashes_are_unique(self):
        h1 = hash_password("same")
        h2 = hash_password("same")
        assert h1 != h2  # bcrypt salts differ


# ==================== JWT Tests ====================

class TestJWT:
    def _make_payload(self):
        return TokenPayload(
            sub="usr-001",
            username="testuser",
            roles=["admin", "auditor"],
        )

    def test_create_and_verify_access_token(self):
        payload = self._make_payload()
        token = create_access_token(payload)
        decoded = verify_token(token, expected_type="access")

        assert decoded is not None
        assert decoded.sub == "usr-001"
        assert decoded.username == "testuser"
        assert "admin" in decoded.roles

    def test_create_and_verify_refresh_token(self):
        payload = self._make_payload()
        token = create_refresh_token(payload)
        decoded = verify_token(token, expected_type="refresh")

        assert decoded is not None
        assert decoded.sub == "usr-001"
        assert decoded.type == "refresh"

    def test_wrong_type_returns_none(self):
        payload = self._make_payload()
        access = create_access_token(payload)
        assert verify_token(access, expected_type="refresh") is None

    def test_invalid_token_returns_none(self):
        assert verify_token("garbage.token.here") is None

    def test_empty_token_returns_none(self):
        assert verify_token("") is None


# ==================== Models Tests ====================

class TestModels:
    def test_user_to_dict(self):
        user = User(
            user_id="u1",
            username="test",
            email="test@x.com",
            hashed_password="xxx",
            roles=[UserRole.ADMIN, UserRole.VIEWER],
        )
        d = user.to_dict()
        assert d["user_id"] == "u1"
        assert "admin" in d["roles"]
        assert "hashed_password" not in d

    def test_token_response_to_dict(self):
        resp = TokenResponse(access_token="a", refresh_token="r")
        d = resp.to_dict()
        assert d["access_token"] == "a"
        assert d["token_type"] == "bearer"


# ==================== UserStore Tests ====================

class TestUserStore:
    def test_default_users_exist(self):
        from backend.app.auth.in_memory_store import USER_STORE
        assert USER_STORE.get_by_username("admin") is not None
        assert USER_STORE.get_by_username("auditor") is not None
        assert USER_STORE.get_by_username("viewer") is not None

    def test_get_nonexistent_user(self):
        store = UserStore()
        assert store.get_by_username("nobody") is None
        assert store.get_by_id("no-id") is None

    def test_admin_has_all_roles(self):
        from backend.app.auth.in_memory_store import USER_STORE
        admin = USER_STORE.get_by_username("admin")
        roles = {r.value for r in admin.roles}
        assert roles == {"admin", "auditor", "viewer"}

    def test_viewer_has_only_viewer_role(self):
        from backend.app.auth.in_memory_store import USER_STORE
        viewer = USER_STORE.get_by_username("viewer")
        roles = {r.value for r in viewer.roles}
        assert roles == {"viewer"}

    def test_default_passwords_work(self):
        from backend.app.auth.in_memory_store import USER_STORE
        admin = USER_STORE.get_by_username("admin")
        assert verify_password("admin123", admin.hashed_password)
        assert not verify_password("wrong", admin.hashed_password)


# ==================== Integration (FastAPI) Tests ====================

class TestAuthEndpoints:
    """Integration tests using FastAPI TestClient."""

    @pytest.fixture
    def client(self):
        from fastapi.testclient import TestClient
        from backend.app.main import app
        with TestClient(app) as c:
            yield c

    def test_login_success(self, client):
        resp = client.post("/api/v1/auth/login", json={
            "username": "admin",
            "password": "admin123",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    def test_login_wrong_password(self, client):
        resp = client.post("/api/v1/auth/login", json={
            "username": "admin",
            "password": "wrongpass",
        })
        assert resp.status_code == 401

    def test_login_nonexistent_user(self, client):
        resp = client.post("/api/v1/auth/login", json={
            "username": "nobody",
            "password": "pass",
        })
        assert resp.status_code == 401

    def test_me_with_valid_token(self, client):
        # Login first
        login_resp = client.post("/api/v1/auth/login", json={
            "username": "admin",
            "password": "admin123",
        })
        token = login_resp.json()["access_token"]

        # Get /me
        resp = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["username"] == "admin"
        assert "admin" in data["roles"]

    def test_me_without_token(self, client):
        resp = client.get("/api/v1/auth/me")
        assert resp.status_code in (401, 403)  # HTTPBearer returns 403 when no creds

    def test_me_with_invalid_token(self, client):
        resp = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer invalid.token.here"},
        )
        assert resp.status_code == 401

    def test_refresh_token(self, client):
        # Login
        login_resp = client.post("/api/v1/auth/login", json={
            "username": "auditor",
            "password": "auditor123",
        })
        refresh = login_resp.json()["refresh_token"]

        # Refresh
        resp = client.post("/api/v1/auth/refresh", json={
            "refresh_token": refresh,
        })
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    def test_refresh_with_access_token_fails(self, client):
        login_resp = client.post("/api/v1/auth/login", json={
            "username": "admin",
            "password": "admin123",
        })
        access = login_resp.json()["access_token"]

        resp = client.post("/api/v1/auth/refresh", json={
            "refresh_token": access,  # wrong type
        })
        assert resp.status_code == 401

    def test_refresh_with_invalid_token_fails(self, client):
        resp = client.post("/api/v1/auth/refresh", json={
            "refresh_token": "bad.token",
        })
        assert resp.status_code == 401
