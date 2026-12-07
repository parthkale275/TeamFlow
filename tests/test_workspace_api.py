
from teamflow.api.dependencies import get_current_user
from teamflow.db.models import UserRow
from teamflow.models.user import User
from teamflow.models.workspace import Membership, Workspace, WorkspaceRole
from teamflow.repositories.workspace_repository import WorkspaceRepository


def create_user(db_session, email):
    user = UserRow(
        email=email,
        password_hash="test-hash",
    )
    db_session.add(user)
    db_session.flush()
    return user


def create_workspace(db_session, owner, name="Test Workspace"):
    return WorkspaceRepository(db_session).create(
        Workspace(
            workspace_id=None,
            name=name,
            created_by=owner.user_id,
        ),
        owner_id=owner.user_id,
    )

def get_owner_id(db_session, workspace_id):
    workspace = WorkspaceRepository(db_session).get_by_id(workspace_id)
    return workspace.created_by

def authenticate_as(postgres_client, user_row):
    user = User(
        user_id=user_row.user_id,
        email=user_row.email,
        password_hash=user_row.password_hash,
    )
    from teamflow.api.main import app

    app.dependency_overrides[get_current_user] = lambda: user
    return app


# ---------- Workspace operations ----------


def test_create_workspace(postgres_client, db_session):
    response = postgres_client.post(
        "/workspaces",
        json={"name": "  My New Workspace  "},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "My New Workspace"
    assert data["created_by"] is not None

    membership = WorkspaceRepository(db_session).get_membership(
        data["workspace_id"],
        data["created_by"],
    )
    assert membership is not None
    assert membership.role == WorkspaceRole.OWNER


def test_create_workspace_rejects_empty_name(postgres_client):
    response = postgres_client.post(
        "/workspaces",
        json={"name": "   "},
    )
    assert response.status_code == 422


def test_create_workspace_rejects_extra_fields(postgres_client):
    response = postgres_client.post(
        "/workspaces",
        json={"name": "Workspace", "created_by": 999},
    )
    assert response.status_code == 422


def test_list_workspaces_returns_only_memberships(postgres_client, db_session):
    outsider = create_user(db_session, "outsider-list@example.com")
    create_workspace(db_session, outsider, "Outsider Workspace")

    response = postgres_client.get("/workspaces")

    assert response.status_code == 200
    assert {item["name"] for item in response.json()} == {
        "API Test Workspace One",
        "API Test Workspace Two",
    }


def test_get_workspace_as_member(postgres_client):
    workspace_id = postgres_client.workspace_one_id
    response = postgres_client.get(f"/workspaces/{workspace_id}")

    assert response.status_code == 200
    assert response.json()["workspace_id"] == workspace_id


def test_non_member_cannot_get_workspace(postgres_client, db_session):
    outsider = create_user(db_session, "outsider-get@example.com")
    workspace = create_workspace(db_session, outsider)

    response = postgres_client.get(
        f"/workspaces/{workspace.workspace_id}"
    )
    assert response.status_code == 404


def test_get_nonexistent_workspace_returns_404(postgres_client):
    response = postgres_client.get("/workspaces/999999")
    assert response.status_code == 404


# ---------- Member operations ----------


def test_owner_can_add_member(postgres_client, db_session):
    user = create_user(db_session, "new-member@example.com")
    workspace_id = postgres_client.workspace_one_id

    response = postgres_client.post(
        f"/workspaces/{workspace_id}/members",
        json={"email": user.email},
    )

    assert response.status_code == 201
    assert response.json()["user_id"] == user.user_id
    assert response.json()["role"] == "member"


def test_owner_can_add_admin(postgres_client, db_session):
    user = create_user(db_session, "new-admin@example.com")

    response = postgres_client.post(
        f"/workspaces/{postgres_client.workspace_one_id}/members",
        json={"email": user.email, "role": "admin"},
    )

    assert response.status_code == 201
    assert response.json()["role"] == "admin"


def test_add_member_rejects_nonexistent_user(postgres_client):
    response = postgres_client.post(
        f"/workspaces/{postgres_client.workspace_one_id}/members",
        json={"email": "missing@example.com"},
    )
    assert response.status_code == 404


def test_add_member_rejects_duplicate_member(postgres_client, db_session):
    user = create_user(db_session, "duplicate-member@example.com")
    url = f"/workspaces/{postgres_client.workspace_one_id}/members"

    first = postgres_client.post(url, json={"email": user.email})
    second = postgres_client.post(url, json={"email": user.email})

    assert first.status_code == 201
    assert second.status_code == 409


def test_owner_cannot_add_another_owner_directly(postgres_client, db_session):
    user = create_user(db_session, "new-owner@example.com")

    response = postgres_client.post(
        f"/workspaces/{postgres_client.workspace_one_id}/members",
        json={"email": user.email, "role": "owner"},
    )
    assert response.status_code == 403


def test_list_members(postgres_client, db_session):
    user = create_user(db_session, "listed-member@example.com")
    workspace_id = postgres_client.workspace_one_id

    added = postgres_client.post(
        f"/workspaces/{workspace_id}/members",
        json={"email": user.email},
    )
    assert added.status_code == 201

    response = postgres_client.get(
        f"/workspaces/{workspace_id}/members"
    )

    assert response.status_code == 200
    owner_id = get_owner_id(db_session, workspace_id)

    assert {m["user_id"] for m in response.json()} == {
        owner_id,
        user.user_id,
    }


def test_non_member_cannot_list_members(postgres_client, db_session):
    outsider = create_user(db_session, "outsider-members@example.com")
    workspace = create_workspace(db_session, outsider)

    response = postgres_client.get(
        f"/workspaces/{workspace.workspace_id}/members"
    )
    assert response.status_code == 404


# ---------- Role management ----------


def test_owner_can_update_member_role(postgres_client, db_session):
    user = create_user(db_session, "role-update@example.com")
    workspace_id = postgres_client.workspace_one_id

    added = postgres_client.post(
        f"/workspaces/{workspace_id}/members",
        json={"email": user.email},
    )
    assert added.status_code == 201

    response = postgres_client.patch(
        f"/workspaces/{workspace_id}/members/{user.user_id}",
        json={"role": "admin"},
    )

    assert response.status_code == 200
    assert response.json()["role"] == "admin"


def test_admin_cannot_update_member_role(postgres_client, db_session):
    admin = create_user(db_session, "role-admin@example.com")
    target = create_user(db_session, "role-target@example.com")
    workspace_id = postgres_client.workspace_one_id

    repository = WorkspaceRepository(db_session)
    repository.add_member(
        Membership(None, workspace_id, admin.user_id, WorkspaceRole.ADMIN)
    )
    repository.add_member(
        Membership(None, workspace_id, target.user_id, WorkspaceRole.MEMBER)
    )

    app = authenticate_as(postgres_client, admin)
    try:
        response = postgres_client.patch(
            f"/workspaces/{workspace_id}/members/{target.user_id}",
            json={"role": "admin"},
        )
        assert response.status_code == 403
    finally:
        app.dependency_overrides.pop(get_current_user, None)


def test_update_role_rejects_non_member_target(postgres_client, db_session):
    outsider = create_user(db_session, "role-outsider@example.com")

    response = postgres_client.patch(
        f"/workspaces/{postgres_client.workspace_one_id}/members/{outsider.user_id}",
        json={"role": "admin"},
    )
    assert response.status_code == 404


# ---------- Member removal ----------


def test_owner_can_remove_member(postgres_client, db_session):
    user = create_user(db_session, "remove-member@example.com")
    workspace_id = postgres_client.workspace_one_id

    added = postgres_client.post(
        f"/workspaces/{workspace_id}/members",
        json={"email": user.email},
    )
    assert added.status_code == 201

    response = postgres_client.delete(
        f"/workspaces/{workspace_id}/members/{user.user_id}"
    )

    assert response.status_code == 204
    assert WorkspaceRepository(db_session).get_membership(
        workspace_id,
        user.user_id,
    ) is None


def test_owner_cannot_remove_last_owner(postgres_client, db_session):
    workspace_id = postgres_client.workspace_one_id
    owner_id = get_owner_id(db_session, workspace_id)

    response = postgres_client.delete(
        f"/workspaces/{workspace_id}/members/{owner_id}"
    )

    assert response.status_code == 403


def test_admin_cannot_remove_another_admin(postgres_client, db_session):
    admin = create_user(db_session, "remove-admin-one@example.com")
    another_admin = create_user(db_session, "remove-admin-two@example.com")
    workspace_id = postgres_client.workspace_one_id

    repository = WorkspaceRepository(db_session)
    repository.add_member(
        Membership(None, workspace_id, admin.user_id, WorkspaceRole.ADMIN)
    )
    repository.add_member(
        Membership(
            None,
            workspace_id,
            another_admin.user_id,
            WorkspaceRole.ADMIN,
        )
    )

    app = authenticate_as(postgres_client, admin)
    try:
        response = postgres_client.delete(
            f"/workspaces/{workspace_id}/members/{another_admin.user_id}"
        )
        assert response.status_code == 403
    finally:
        app.dependency_overrides.pop(get_current_user, None)


# ---------- Workspace deletion ----------


def test_owner_can_delete_workspace(postgres_client, db_session):
    workspace_id = postgres_client.workspace_one_id

    response = postgres_client.delete(f"/workspaces/{workspace_id}")

    assert response.status_code == 204
    assert WorkspaceRepository(db_session).get_by_id(workspace_id) is None


def test_non_owner_cannot_delete_workspace(postgres_client, db_session):
    member = create_user(db_session, "delete-member@example.com")
    workspace_id = postgres_client.workspace_one_id

    WorkspaceRepository(db_session).add_member(
        Membership(None, workspace_id, member.user_id, WorkspaceRole.MEMBER)
    )

    app = authenticate_as(postgres_client, member)
    try:
        response = postgres_client.delete(f"/workspaces/{workspace_id}")
        assert response.status_code == 403
    finally:
        app.dependency_overrides.pop(get_current_user, None)


# ---------- Authentication ----------


def test_workspace_endpoints_require_authentication(
    real_auth_postgres_client,
):
    requests = [
        ("GET", "/workspaces"),
        ("POST", "/workspaces"),
        ("GET", "/workspaces/1"),
        ("DELETE", "/workspaces/1"),
        ("GET", "/workspaces/1/members"),
        ("POST", "/workspaces/1/members"),
        ("PATCH", "/workspaces/1/members/1"),
        ("DELETE", "/workspaces/1/members/1"),
    ]

    for method, url in requests:
        response = real_auth_postgres_client.request(
            method,
            url,
            json={} if method in {"POST", "PATCH"} else None,
        )
        assert response.status_code == 401, (
            f"{method} {url} should require authentication, "
            f"but returned {response.status_code}"
        )
