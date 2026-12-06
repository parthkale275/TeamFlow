
def test_create_task_without_token_returns_401(real_auth_postgres_client):
    response = real_auth_postgres_client.post(
        "/tasks",
        json={
            "title": "Unauthenticated task",
            "description": "Should not be created",
            "workspace_id": 1,
        },
    )

    assert response.status_code == 401



def test_create_task_rejects_client_supplied_created_by(real_auth_postgres_client):
    # Register a user.
    real_auth_postgres_client.post(
        "/auth/register",
        json={
            "email": "clienttest@example.com",
            "password": "password123",
        },
    )

    # Log in.
    login_response = real_auth_postgres_client.post(
        "/auth/login",
        json={
            "email": "clienttest@example.com",
            "password": "password123",
        },
    )

    token = login_response.json()["access_token"]

    # Try to create a task while supplying our own created_by.
    response = real_auth_postgres_client.post(
        "/tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Client controlled task",
            "description": "Should be rejected",
            "workspace_id": 1,
            "created_by": 999,
        },
    )

    assert response.status_code == 422



def test_create_task_uses_authenticated_user(real_auth_postgres_client):
    # Register a user.
    register_response = real_auth_postgres_client.post(
        "/auth/register",
        json={
            "email": "taskowner@example.com",
            "password": "password123",
        },
    )

    assert register_response.status_code == 201
    registered_user_id = register_response.json()["user_id"]

    # Log in and obtain a real JWT.
    login_response = real_auth_postgres_client.post(
        "/auth/login",
        json={
            "email": "taskowner@example.com",
            "password": "password123",
        },
    )

    assert login_response.status_code == 200
    token = login_response.json()["access_token"]

    # Create a task using that JWT.
    task_response = real_auth_postgres_client.post(
        "/tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "My authenticated task",
            "description": "Created using JWT authentication",
            "workspace_id": 1,
        },
    )

    assert task_response.status_code == 201
    assert task_response.json()["created_by"] == registered_user_id


def test_all_task_endpoints_require_authentication(real_auth_postgres_client):
    requests = [
        ("GET", "/tasks"),
        ("GET", "/tasks/1"),
        ("PATCH", "/tasks/1/title"),
        ("PATCH", "/tasks/1/status"),
        ("DELETE", "/tasks/1"),
    ]

    for method, url in requests:
        response = real_auth_postgres_client.request(method, url)

        assert response.status_code == 401, (
            f"{method} {url} should require authentication, "
            f"but returned {response.status_code}"
        )