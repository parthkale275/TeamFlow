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
        json={"title": "   ", "description": "", "workspace_id": 1},
    )
    assert response.status_code == 422


def test_create_task_title_is_trimmed(client):
    response = client.post(
        "/tasks",
        json={"title": "  Trim me  ", "description": "", "workspace_id": 1},
    )
    assert response.status_code == 201
    assert response.json()["title"] == "Trim me"


def test_update_title_whitespace_rejected(client):
    task = client.post(
        "/tasks",
        json={"title": "Old", "description": "", "workspace_id": 1},
    ).json()
    response = client.patch(f"/tasks/{task['task_id']}/title", json={"title": "   "})
    assert response.status_code == 422


def test_unknown_field_rejected(client):
    response = client.post(
        "/tasks",
        json={"title": "x", "description": "", "workspace_id": 1, "foo": 1},
    )
    assert response.status_code == 422


def test_filter_tasks_by_status(client):
    pending_task = client.post(
        "/tasks",
        json={
            "title": "Pending task",
            "description": "",
            "workspace_id": 1,
        },
    ).json()

    completed_task = client.post(
        "/tasks",
        json={
            "title": "Completed task",
            "description": "",
            "workspace_id": 1,
        },
    ).json()

    client.patch(
        f"/tasks/{completed_task['task_id']}/status",
        json={"status": "completed"},
    )

    response = client.get("/tasks?status=pending")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["task_id"] == pending_task["task_id"]


def test_filter_tasks_by_workspace(client):
    client.post(
        "/tasks",
        json={
            "title": "Workspace 1 task",
            "description": "",
            "workspace_id": 1,
        },
    )

    client.post(
        "/tasks",
        json={
            "title": "Workspace 2 task",
            "description": "",
            "workspace_id": 2,
        },
    )

    response = client.get("/tasks?workspace_id=1")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Workspace 1 task"


def test_filter_tasks_by_status_and_workspace(client):
    task = client.post(
        "/tasks",
        json={
            "title": "Matching task",
            "description": "",
            "workspace_id": 1,
        },
    ).json()

    client.post(
        "/tasks",
        json={
            "title": "Different workspace",
            "description": "",
            "workspace_id": 2,
        },
    )

    response = client.get(
        "/tasks?status=pending&workspace_id=1"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["task_id"] == task["task_id"]


def test_task_pagination(client):
    created_tasks = []

    for i in range(5):
        response = client.post(
            "/tasks",
            json={
                "title": f"Task {i}",
                "description": "",
                "workspace_id": 1,
            },
        )
        created_tasks.append(response.json())

    response = client.get("/tasks?limit=2&offset=1")

    assert response.status_code == 200
    assert len(response.json()) == 2

    expected_ids = [
        created_tasks[1]["task_id"],
        created_tasks[2]["task_id"],
    ]

    actual_ids = [task["task_id"] for task in response.json()]

    assert actual_ids == expected_ids


def test_invalid_task_query_parameters(client):
    invalid_queries = [
        "/tasks?limit=0",
        "/tasks?limit=101",
        "/tasks?offset=-1",
        "/tasks?status=invalid",
        "/tasks?workspace_id=0",
    ]

    for query in invalid_queries:
        response = client.get(query)
        assert response.status_code == 422
