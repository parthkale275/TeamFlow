def test_health_check(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_get_all_tasks(client):
    response = client.get("/tasks")

    assert response.status_code == 200
    assert response.json() == []


def test_create_task(client):
    response = client.post(
        "/tasks",
        json={
            "title": "Complete assignment",
            "description": "Finish backend work",
            "workspace_id": 1,
            "created_by": 1
        }
    )

    assert response.status_code == 201
    assert response.json()["task_id"] == 1
    assert response.json()["title"] == "Complete assignment"
    assert response.json()["status"] == "pending"


def test_create_task_invalid_data(client):
    response = client.post(
        "/tasks",
        json={
            "title": "",
            "description": "Invalid task",
            "workspace_id": -1,
            "created_by": 1
        }
    )

    assert response.status_code == 422


def test_get_nonexistent_task(client):
    response = client.get("/tasks/999")

    assert response.status_code == 404


def test_update_task_status(client):
    create_response = client.post(
        "/tasks",
        json={
            "title": "Test task",
            "description": "Testing status update",
            "workspace_id": 1,
            "created_by": 1
        }
    )

    task_id = create_response.json()["task_id"]

    response = client.patch(
        f"/tasks/{task_id}/status",
        json={"status": "completed"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "completed"


def test_update_task_title(client):
    create_response = client.post(
        "/tasks",
        json={
            "title": "Old title",
            "description": "Testing title update",
            "workspace_id": 1,
            "created_by": 1
        }
    )

    task_id = create_response.json()["task_id"]

    response = client.patch(
        f"/tasks/{task_id}/title",
        json={"title": "New title"}
    )

    assert response.status_code == 200
    assert response.json()["title"] == "New title"


def test_delete_task(client):
    create_response = client.post(
        "/tasks",
        json={
            "title": "Task to delete",
            "description": "Testing deletion",
            "workspace_id": 1,
            "created_by": 1
        }
    )

    task_id = create_response.json()["task_id"]

    response = client.delete(f"/tasks/{task_id}")

    assert response.status_code == 204

    get_response = client.get(f"/tasks/{task_id}")
    assert get_response.status_code == 404

def test_update_nonexistent_task(client):
    response = client.patch(
        "/tasks/999/title",
        json={"title": "Updated title"}
    )

    assert response.status_code == 404


def test_delete_nonexistent_task(client):
    response = client.delete("/tasks/999")

    assert response.status_code == 404

def test_create_task_whitespace_title(client):
    response = client.post(
        "/tasks",
        json={"title": "   ", "description": "", "workspace_id": 1, "created_by": 1},
    )
    assert response.status_code == 422


def test_create_task_title_is_trimmed(client):
    response = client.post(
        "/tasks",
        json={"title": "  Trim me  ", "description": "", "workspace_id": 1, "created_by": 1},
    )
    assert response.status_code == 201
    assert response.json()["title"] == "Trim me"


def test_update_title_whitespace_rejected(client):
    task = client.post(
        "/tasks",
        json={"title": "Old", "description": "", "workspace_id": 1, "created_by": 1},
    ).json()
    response = client.patch(f"/tasks/{task['task_id']}/title", json={"title": "   "})
    assert response.status_code == 422


def test_unknown_field_rejected(client):
    response = client.post(
        "/tasks",
        json={"title": "x", "description": "", "workspace_id": 1, "created_by": 1, "foo": 1},
    )
    assert response.status_code == 422