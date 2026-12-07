
import pytest

from teamflow.models.workspace import (
    Membership,
    Workspace,
    WorkspaceRole,
)


def test_create_workspace():
    workspace = Workspace(
        workspace_id=None,
        name="TeamFlow",
        created_by=1,
    )

    assert workspace.name == "TeamFlow"
    assert workspace.workspace_id is None
    assert workspace.created_by == 1


def test_workspace_name_is_trimmed():
    workspace = Workspace(
        workspace_id=None,
        name="  TeamFlow  ",
        created_by=1,
    )

    assert workspace.name == "TeamFlow"


def test_workspace_name_cannot_be_empty():
    with pytest.raises(ValueError):
        Workspace(
            workspace_id=None,
            name="   ",
            created_by=1,
        )


def test_workspace_name_must_be_string():
    with pytest.raises(TypeError):
        Workspace(
            workspace_id=None,
            name=123,
            created_by=1,
        )


def test_workspace_name_max_length():
    with pytest.raises(ValueError):
        Workspace(
            workspace_id=None,
            name="A" * 101,
            created_by=1,
        )


@pytest.mark.parametrize(
    "role",
    [
        WorkspaceRole.OWNER,
        WorkspaceRole.ADMIN,
        WorkspaceRole.MEMBER,
    ],
)
def test_create_membership_with_valid_role(role):
    membership = Membership(
        membership_id=None,
        workspace_id=1,
        user_id=10,
        role=role,
    )

    assert membership.role == role
    assert membership.workspace_id == 1
    assert membership.user_id == 10


def test_membership_rejects_invalid_role():
    with pytest.raises(TypeError):
        Membership(
            membership_id=None,
            workspace_id=1,
            user_id=10,
            role="owner",
        )
