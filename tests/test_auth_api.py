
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
