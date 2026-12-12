"""Authentication API tests (integration)."""

from datetime import timedelta

from freezegun import freeze_time

from app.core.auth import create_access_token
from tests.conftest import auth_header_for, login_user, make_user


def test_register_success(client):
    r = client.post("/auth/register", json={"email": "olga@example.com", "password": "password123"})
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "olga@example.com"
    assert "id" in body
    assert "created_at" in body
    assert "password" not in body
    assert "password_hash" not in body


def test_register_duplicate_email(client):
    make_user(client, "dup@example.com")
    r = client.post("/auth/register", json={"email": "dup@example.com", "password": "password123"})
    assert r.status_code == 409


def test_register_invalid_input(client):
    # invalid email
    r = client.post("/auth/register", json={"email": "not-an-email", "password": "password123"})
    assert r.status_code == 422
    # short password
    r = client.post("/auth/register", json={"email": "ok@example.com", "password": "short"})
    assert r.status_code == 422
    # missing fields
    r = client.post("/auth/register", json={"email": "ok@example.com"})
    assert r.status_code == 422


def test_login_success_returns_token(client):
    make_user(client, "nick@example.com")
    r = client.post("/auth/login", json={"email": "nick@example.com", "password": "password123"})
    assert r.status_code == 200
    body = r.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"


def test_login_incorrect_password(client):
    make_user(client, "mary@example.com")
    r = client.post("/auth/login", json={"email": "mary@example.com", "password": "wrongpass"})
    assert r.status_code == 401


def test_login_unknown_user(client):
    r = client.post("/auth/login", json={"email": "nobody@example.com", "password": "password123"})
    assert r.status_code == 401


def test_me_requires_auth(client):
    r = client.get("/auth/me")
    assert r.status_code == 401


def test_me_with_valid_token(client):
    headers = auth_header_for(client, "nestor@example.com")
    r = client.get("/auth/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["email"] == "nestor@example.com"


def test_invalid_token_rejected(client):
    r = client.get("/auth/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert r.status_code == 401


def test_expired_token_rejected(client):
    make_user(client, "expired@example.com")
    with freeze_time("2026-01-01 12:00:00+00:00"):
        token = create_access_token({"sub": 1}, expires_delta=timedelta(minutes=5))
        # token valid now
        r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200

    # after expiry
    with freeze_time("2026-01-01 12:06:00+00:00"):
        r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 401
