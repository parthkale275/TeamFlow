
def test_postgres_api_create_task(postgres_client):
    response = postgres_client.post(
        "/tasks",
        json={
            "title": "PostgreSQL API task",
            "description": "Created through FastAPI",
            "workspace_id": postgres_client.workspace_one_id,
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
            "workspace_id": postgres_client.workspace_one_id,
        },
    )

    assert create_response.status_code == 201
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
            "workspace_id": postgres_client.workspace_one_id,
        },
    )

    assert create_response.status_code == 201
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
            "workspace_id": postgres_client.workspace_one_id,
        },
    )

    assert create_response.status_code == 201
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
            "workspace_id": postgres_client.workspace_one_id,
        },
    )

    assert response.status_code == 422


def test_postgres_filter_tasks_by_status(postgres_client):
    pending_task = postgres_client.post(
        "/tasks",
        json={
            "title": "Pending task",
            "description": "",
            "workspace_id": postgres_client.workspace_one_id,
        },
    ).json()

    completed_task = postgres_client.post(
        "/tasks",
        json={
            "title": "Completed task",
            "description": "",
            "workspace_id": postgres_client.workspace_one_id,
        },
    ).json()

    postgres_client.patch(
        f"/tasks/{completed_task['task_id']}/status",
        json={"status": "completed"},
    )

    response = postgres_client.get("/tasks?status=pending")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["task_id"] == pending_task["task_id"]


def test_postgres_filter_tasks_by_workspace(postgres_client):
    postgres_client.post(
        "/tasks",
        json={
            "title": "Workspace 1 task",
            "description": "",
            "workspace_id": postgres_client.workspace_one_id,
        },
    )

    postgres_client.post(
        "/tasks",
        json={
            "title": "Workspace 2 task",
            "description": "",
            "workspace_id": postgres_client.workspace_two_id,
        },
    )

    response = postgres_client.get(
        f"/tasks?workspace_id={postgres_client.workspace_one_id}"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Workspace 1 task"


def test_postgres_filter_tasks_by_status_and_workspace(postgres_client):
    matching_task = postgres_client.post(
        "/tasks",
        json={
            "title": "Matching task",
            "description": "",
            "workspace_id": postgres_client.workspace_one_id,
        },
    ).json()

    other_workspace_task = postgres_client.post(
        "/tasks",
        json={
            "title": "Other workspace task",
            "description": "",
            "workspace_id": postgres_client.workspace_two_id,
        },
    ).json()

    postgres_client.patch(
        f"/tasks/{other_workspace_task['task_id']}/status",
        json={"status": "completed"},
    )

    response = postgres_client.get(
        f"/tasks?status=pending&workspace_id={postgres_client.workspace_one_id}"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["task_id"] == matching_task["task_id"]


def test_postgres_task_pagination(postgres_client):
    created_tasks = []

    for i in range(5):
        response = postgres_client.post(
            "/tasks",
            json={
                "title": f"Task {i}",
                "description": "",
                "workspace_id": postgres_client.workspace_one_id,
            },
        )

        assert response.status_code == 201
        created_tasks.append(response.json())

    response = postgres_client.get("/tasks?limit=2&offset=1")

    assert response.status_code == 200
    assert len(response.json()) == 2

    expected_ids = [
        created_tasks[1]["task_id"],
        created_tasks[2]["task_id"],
    ]

    actual_ids = [task["task_id"] for task in response.json()]

    assert actual_ids == expected_ids


def test_postgres_invalid_task_query_parameters(postgres_client):
    invalid_queries = [
        "/tasks?limit=0",
        "/tasks?limit=101",
        "/tasks?offset=-1",
        "/tasks?status=invalid",
        "/tasks?workspace_id=0",
    ]

    for query in invalid_queries:
        response = postgres_client.get(query)
        assert response.status_code == 422
