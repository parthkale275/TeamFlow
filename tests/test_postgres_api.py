
def test_postgres_api_create_task(postgres_client):
    response = postgres_client.post(
        "/tasks",
        json={
            "title": "PostgreSQL API task",
            "description": "Created through FastAPI",
            "workspace_id": 1,
            "created_by": 1,
        },
    )

    assert response.status_code == 201

    data = response.json()
    assert data["task_id"] is not None
    assert data["title"] == "PostgreSQL API task"
    assert data["status"] == "pending"


def test_postgres_api_get_tasks(postgres_client):
    create_response = postgres_client.post(
        "/tasks",
        json={
            "title": "Fetch me",
            "description": "",
            "workspace_id": 1,
            "created_by": 1,
        },
    )

    task_id = create_response.json()["task_id"]

    response = postgres_client.get("/tasks")

    assert response.status_code == 200
    assert any(task["task_id"] == task_id for task in response.json())


def test_postgres_api_update_task(postgres_client):
    create_response = postgres_client.post(
        "/tasks",
        json={
            "title": "Original title",
            "description": "",
            "workspace_id": 1,
            "created_by": 1,
        },
    )

    task_id = create_response.json()["task_id"]

    response = postgres_client.patch(
        f"/tasks/{task_id}/title",
        json={"title": "Updated title"},
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Updated title"


def test_postgres_api_delete_task(postgres_client):
    create_response = postgres_client.post(
        "/tasks",
        json={
            "title": "Delete me",
            "description": "",
            "workspace_id": 1,
            "created_by": 1,
        },
    )

    task_id = create_response.json()["task_id"]

    response = postgres_client.delete(f"/tasks/{task_id}")

    assert response.status_code == 204

    get_response = postgres_client.get(f"/tasks/{task_id}")
    assert get_response.status_code == 404


def test_postgres_api_invalid_task(postgres_client):
    response = postgres_client.post(
        "/tasks",
        json={
            "title": "   ",
            "description": "",
            "workspace_id": 1,
            "created_by": 1,
        },
    )

    assert response.status_code == 422
