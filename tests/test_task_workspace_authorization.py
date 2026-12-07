from contextlib import contextmanager

from teamflow.api.dependencies import get_current_user
from teamflow.api.main import app
from teamflow.db.models import UserRow
from teamflow.models.user import User
from teamflow.models.workspace import Membership, WorkspaceRole
from teamflow.repositories.workspace_repository import WorkspaceRepository


def create_user(db_session, email):
    user = UserRow(email=email, password_hash="test-hash")
    db_session.add(user)
    db_session.flush()
    return user


def add_member(db_session, workspace_id, user_id, role=WorkspaceRole.MEMBER):
    repository = WorkspaceRepository(db_session)
    return repository.add_member(
        Membership(
            membership_id=None,
            workspace_id=workspace_id,
            user_id=user_id,
            role=role,
        )
    )


@contextmanager
def authenticated_as(user_row):
    previous_override = app.dependency_overrides.get(get_current_user)

    user = User(
        user_id=user_row.user_id,
        email=user_row.email,
        password_hash=user_row.password_hash,
    )
    app.dependency_overrides[get_current_user] = lambda: user

    try:
        yield
    finally:
        if previous_override is None:
            app.dependency_overrides.pop(get_current_user, None)
        else:
            app.dependency_overrides[get_current_user] = previous_override


def create_task(client, workspace_id, title="Test task", assignee_id=None):
    payload = {
        "title": title,
        "description": "Workspace authorization test",
        "workspace_id": workspace_id,
    }

    if assignee_id is not None:
        payload["assignee_id"] = assignee_id

    return client.post("/tasks", json=payload)


def test_non_member_cannot_list_or_fetch_workspace_tasks(
    postgres_client,
    db_session,
):
    workspace_one = postgres_client.workspace_one_id
    workspace_two = postgres_client.workspace_two_id

    task_one = create_task(postgres_client, workspace_one, "Visible task")
    task_two = create_task(postgres_client, workspace_two, "Hidden task")

    assert task_one.status_code == 201
    assert task_two.status_code == 201

    outsider = create_user(db_session, "task-outsider@example.com")

    with authenticated_as(outsider):
        # The outsider belongs to neither workspace.
        assert postgres_client.get("/tasks").json() == []

        assert postgres_client.get(
            f"/tasks/{task_one.json()['task_id']}"
        ).status_code == 404

        assert postgres_client.get(
            f"/tasks/{task_two.json()['task_id']}"
        ).status_code == 404

        assert postgres_client.get(
            f"/tasks?workspace_id={workspace_one}"
        ).status_code == 404


def test_member_only_sees_tasks_from_workspaces_they_belong_to(
    postgres_client,
    db_session,
):
    workspace_one = postgres_client.workspace_one_id
    workspace_two = postgres_client.workspace_two_id

    task_one = create_task(postgres_client, workspace_one, "Member task")
    task_two = create_task(postgres_client, workspace_two, "Other workspace task")

    assert task_one.status_code == 201
    assert task_two.status_code == 201

    member = create_user(db_session, "task-member@example.com")
    add_member(db_session, workspace_one, member.user_id)

    with authenticated_as(member):
        response = postgres_client.get("/tasks")

        assert response.status_code == 200
        assert {
            task["task_id"] for task in response.json()
        } == {task_one.json()["task_id"]}

        assert postgres_client.get(
            f"/tasks/{task_one.json()['task_id']}"
        ).status_code == 200

        assert postgres_client.get(
            f"/tasks/{task_two.json()['task_id']}"
        ).status_code == 404

        assert postgres_client.get(
            f"/tasks?workspace_id={workspace_two}"
        ).status_code == 404


def test_workspace_member_can_create_task(
    postgres_client,
    db_session,
):
    workspace_id = postgres_client.workspace_one_id
    member = create_user(db_session, "task-creator-member@example.com")
    add_member(db_session, workspace_id, member.user_id)

    with authenticated_as(member):
        response = create_task(
            postgres_client,
            workspace_id,
            "Created by regular member",
        )

    assert response.status_code == 201
    assert response.json()["created_by"] == member.user_id


def test_non_member_cannot_create_task_in_workspace(
    postgres_client,
    db_session,
):
    outsider = create_user(db_session, "task-create-outsider@example.com")

    with authenticated_as(outsider):
        response = create_task(
            postgres_client,
            postgres_client.workspace_one_id,
            "Should not be created",
        )

    assert response.status_code == 404


def test_assignee_must_be_workspace_member(
    postgres_client,
    db_session,
):
    workspace_id = postgres_client.workspace_one_id
    outsider = create_user(db_session, "task-assignee-outsider@example.com")

    # The workspace owner cannot assign a task to a non-member.
    response = create_task(
        postgres_client,
        workspace_id,
        "Invalid assignment",
        assignee_id=outsider.user_id,
    )
    assert response.status_code == 404

    add_member(db_session, workspace_id, outsider.user_id)

    # Once the assignee joins the workspace, assignment is allowed.
    response = create_task(
        postgres_client,
        workspace_id,
        "Valid assignment",
        assignee_id=outsider.user_id,
    )

    assert response.status_code == 201
    assert response.json()["assignee_id"] == outsider.user_id


def test_regular_member_cannot_update_or_delete_another_members_task(
    postgres_client,
    db_session,
):
    workspace_id = postgres_client.workspace_one_id
    task = create_task(postgres_client, workspace_id, "Owner's task")
    assert task.status_code == 201

    member = create_user(db_session, "task-limited-member@example.com")
    add_member(db_session, workspace_id, member.user_id)

    task_id = task.json()["task_id"]

    with authenticated_as(member):
        update_response = postgres_client.patch(
            f"/tasks/{task_id}/title",
            json={"title": "Unauthorized update"},
        )
        delete_response = postgres_client.delete(f"/tasks/{task_id}")

    assert update_response.status_code == 403
    assert delete_response.status_code == 403


def test_task_creator_can_update_and_delete_their_task(
    postgres_client,
    db_session,
):
    workspace_id = postgres_client.workspace_one_id
    creator = create_user(db_session, "task-own-creator@example.com")
    add_member(db_session, workspace_id, creator.user_id)

    with authenticated_as(creator):
        task = create_task(postgres_client, workspace_id, "Creator's task")
        assert task.status_code == 201

        task_id = task.json()["task_id"]

        update_response = postgres_client.patch(
            f"/tasks/{task_id}/title",
            json={"title": "Updated by creator"},
        )
        assert update_response.status_code == 200
        assert update_response.json()["title"] == "Updated by creator"

        delete_response = postgres_client.delete(f"/tasks/{task_id}")
        assert delete_response.status_code == 204


def test_workspace_admin_can_update_and_delete_another_members_task(
    postgres_client,
    db_session,
):
    workspace_id = postgres_client.workspace_one_id
    task = create_task(postgres_client, workspace_id, "Member's task")
    assert task.status_code == 201

    admin = create_user(db_session, "task-admin@example.com")
    add_member(
        db_session,
        workspace_id,
        admin.user_id,
        role=WorkspaceRole.ADMIN,
    )

    task_id = task.json()["task_id"]

    with authenticated_as(admin):
        update_response = postgres_client.patch(
            f"/tasks/{task_id}/title",
            json={"title": "Updated by admin"},
        )
        assert update_response.status_code == 200
        assert update_response.json()["title"] == "Updated by admin"

        delete_response = postgres_client.delete(f"/tasks/{task_id}")
        assert delete_response.status_code == 204
