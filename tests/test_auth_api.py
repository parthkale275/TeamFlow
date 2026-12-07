from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy import delete

from teamflow.config.settings import settings
from teamflow.db.models import UserRow


def create_test_token(
    subject: str,
    secret: str | None = None,
    expires_delta: timedelta = timedelta(minutes=5),
):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": subject,
        "iat": now,
        "exp": now + expires_delta,
    }

    return jwt.encode(
        payload,
        secret or settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )


def test_register_user(real_auth_postgres_client):
    response = real_auth_postgres_client.post(
        "/auth/register",
        json={
            "email": "parth@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["user_id"] is not None
    assert data["email"] == "parth@example.com"
    assert "password_hash" not in data
    assert "password" not in data


def test_register_duplicate_email(real_auth_postgres_client):
    payload = {
        "email": "parth@example.com",
        "password": "password123",
    }

    first = real_auth_postgres_client.post("/auth/register", json=payload)
    second = real_auth_postgres_client.post(
        "/auth/register",
        json={**payload, "email": "PARTH@example.com"},
    )

    assert first.status_code == 201
    assert second.status_code == 409


def test_register_invalid_password(real_auth_postgres_client):
    response = real_auth_postgres_client.post(
        "/auth/register",
        json={
            "email": "parth@example.com",
            "password": "short",
        },
    )

    assert response.status_code == 422


def test_login_success(real_auth_postgres_client):
    real_auth_postgres_client.post(
        "/auth/register",
        json={
            "email": "parth@example.com",
            "password": "password123",
        },
    )

    response = real_auth_postgres_client.post(
        "/auth/login",
        json={
            "email": "PARTH@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["access_token"]
    assert data["token_type"] == "bearer"
    assert data["expires_in"] == 1800


def test_login_wrong_password(real_auth_postgres_client):
    real_auth_postgres_client.post(
        "/auth/register",
        json={
            "email": "parth@example.com",
            "password": "password123",
        },
    )

    response = real_auth_postgres_client.post(
        "/auth/login",
        json={
            "email": "parth@example.com",
            "password": "wrongpassword",
        },
    )

    assert response.status_code == 401


def test_login_unknown_email(real_auth_postgres_client):
    response = real_auth_postgres_client.post(
        "/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 401


def test_get_me_with_valid_token(real_auth_postgres_client):
    real_auth_postgres_client.post(
        "/auth/register",
        json={
            "email": "parth@example.com",
            "password": "password123",
        },
    )

    login_response = real_auth_postgres_client.post(
        "/auth/login",
        json={
            "email": "parth@example.com",
            "password": "password123",
        },
    )

    token = login_response.json()["access_token"]

    response = real_auth_postgres_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == "parth@example.com"
    assert "password_hash" not in response.json()


def test_get_me_without_token(real_auth_postgres_client):
    response = real_auth_postgres_client.get("/auth/me")

    assert response.status_code == 401


def test_get_me_with_invalid_token(real_auth_postgres_client):
    response = real_auth_postgres_client.get(
        "/auth/me",
        headers={"Authorization": "Bearer invalid.token.value"},
    )

    assert response.status_code == 401


def test_register_invalid_email(real_auth_postgres_client):
    response = real_auth_postgres_client.post(
        "/auth/register",
        json={
            "email": "not-an-email",
            "password": "password123",
        },
    )

    assert response.status_code == 422


def test_login_invalid_email(real_auth_postgres_client):
    response = real_auth_postgres_client.post(
        "/auth/login",
        json={
            "email": "not-an-email",
            "password": "password123",
        },
    )

    assert response.status_code == 422


def test_get_me_with_expired_token(real_auth_postgres_client):
    token = create_test_token(
        subject="1",
        expires_delta=timedelta(minutes=-5),
    )

    response = real_auth_postgres_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_get_me_with_wrong_signature(real_auth_postgres_client):
    token = create_test_token(
        subject="1",
        secret="this-is-a-completely-wrong-secret-key",
    )

    response = real_auth_postgres_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_get_me_with_non_numeric_subject(real_auth_postgres_client):
    token = create_test_token(subject="not-a-number")

    response = real_auth_postgres_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_get_me_with_deleted_user(
    real_auth_postgres_client,
    db_session,
):
    register_response = real_auth_postgres_client.post(
        "/auth/register",
        json={
            "email": "deleted@example.com",
            "password": "password123",
        },
    )

    assert register_response.status_code == 201

    user_id = register_response.json()["user_id"]
    token = create_test_token(subject=str(user_id))

    # Delete the user from the same test database transaction.
    db_session.execute(
        delete(UserRow).where(UserRow.user_id == user_id)
    )

    response = real_auth_postgres_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401