
import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from teamflow.db.models import (
    MembershipRow,
    UserRow,
    WorkspaceRow,
)
from teamflow.exceptions import StorageError
from teamflow.models.workspace import (
    Membership,
    Workspace,
    WorkspaceRole,
)
from teamflow.repositories.workspace_repository import (
    WorkspaceRepository,
)


def create_user(db_session, email):
    user = UserRow(
        email=email,
        password_hash="test-hash",
    )

    db_session.add(user)
    db_session.flush()

    return user


def test_create_workspace_creates_owner_membership(db_session):
    user = create_user(db_session, "owner@example.com")

    repository = WorkspaceRepository(db_session)

    workspace = Workspace(
        workspace_id=None,
        name="TeamFlow",
        created_by=user.user_id,
    )

    created = repository.create(
        workspace,
        owner_id=user.user_id,
    )

    assert created.workspace_id is not None
    assert created.name == "TeamFlow"
    assert created.created_by == user.user_id

    membership = repository.get_membership(
        created.workspace_id,
        user.user_id,
    )

    assert membership is not None
    assert membership.role == WorkspaceRole.OWNER


def test_create_workspace_with_invalid_owner_rolls_back(db_session):
    repository = WorkspaceRepository(db_session)

    workspace = Workspace(
        workspace_id=None,
        name="Invalid Workspace",
        created_by=999999,
    )

    with pytest.raises(IntegrityError):
        repository.create(
            workspace,
            owner_id=999999,
        )

    workspace_count = db_session.scalar(
        select(func.count()).select_from(WorkspaceRow)
    )

    membership_count = db_session.scalar(
        select(func.count()).select_from(MembershipRow)
    )

    assert workspace_count == 0
    assert membership_count == 0


def test_get_workspace(db_session):
    user = create_user(db_session, "owner@example.com")

    repository = WorkspaceRepository(db_session)

    created = repository.create(
        Workspace(None, "TeamFlow", user.user_id),
        owner_id=user.user_id,
    )

    fetched = repository.get_by_id(created.workspace_id)

    assert fetched is not None
    assert fetched.workspace_id == created.workspace_id
    assert fetched.name == "TeamFlow"


def test_get_missing_workspace_returns_none(db_session):
    repository = WorkspaceRepository(db_session)

    assert repository.get_by_id(999999) is None


def test_list_for_user_returns_only_their_workspaces(db_session):
    user1 = create_user(db_session, "user1@example.com")
    user2 = create_user(db_session, "user2@example.com")

    repository = WorkspaceRepository(db_session)

    workspace1 = repository.create(
        Workspace(None, "Workspace One", user1.user_id),
        owner_id=user1.user_id,
    )

    workspace2 = repository.create(
        Workspace(None, "Workspace Two", user2.user_id),
        owner_id=user2.user_id,
    )

    workspaces = repository.list_for_user(user1.user_id)

    assert len(workspaces) == 1
    assert workspaces[0].workspace_id == workspace1.workspace_id
    assert workspaces[0].workspace_id != workspace2.workspace_id


def test_add_member(db_session):
    owner = create_user(db_session, "owner@example.com")
    member = create_user(db_session, "member@example.com")

    repository = WorkspaceRepository(db_session)

    workspace = repository.create(
        Workspace(None, "TeamFlow", owner.user_id),
        owner_id=owner.user_id,
    )

    membership = repository.add_member(
        Membership(
            membership_id=None,
            workspace_id=workspace.workspace_id,
            user_id=member.user_id,
            role=WorkspaceRole.MEMBER,
        )
    )

    assert membership.membership_id is not None
    assert membership.user_id == member.user_id
    assert membership.role == WorkspaceRole.MEMBER


def test_add_duplicate_member_violates_unique_constraint(db_session):
    owner = create_user(db_session, "owner@example.com")
    repository = WorkspaceRepository(db_session)

    workspace = repository.create(
        Workspace(None, "TeamFlow", owner.user_id),
        owner_id=owner.user_id,
    )

    duplicate = Membership(
        membership_id=None,
        workspace_id=workspace.workspace_id,
        user_id=owner.user_id,
        role=WorkspaceRole.MEMBER,
    )

    with pytest.raises(IntegrityError):
        repository.add_member(duplicate)


def test_remove_member(db_session):
    owner = create_user(db_session, "owner@example.com")
    member = create_user(db_session, "member@example.com")

    repository = WorkspaceRepository(db_session)

    workspace = repository.create(
        Workspace(None, "TeamFlow", owner.user_id),
        owner_id=owner.user_id,
    )

    repository.add_member(
        Membership(
            None,
            workspace.workspace_id,
            member.user_id,
            WorkspaceRole.MEMBER,
        )
    )

    removed = repository.remove_member(
        workspace.workspace_id,
        member.user_id,
    )

    assert removed is True

    assert repository.get_membership(
        workspace.workspace_id,
        member.user_id,
    ) is None


def test_remove_nonexistent_member_returns_false(db_session):
    repository = WorkspaceRepository(db_session)

    assert repository.remove_member(999999, 999999) is False


def test_update_member_role(db_session):
    owner = create_user(db_session, "owner@example.com")
    member = create_user(db_session, "member@example.com")

    repository = WorkspaceRepository(db_session)

    workspace = repository.create(
        Workspace(None, "TeamFlow", owner.user_id),
        owner_id=owner.user_id,
    )

    repository.add_member(
        Membership(
            None,
            workspace.workspace_id,
            member.user_id,
            WorkspaceRole.MEMBER,
        )
    )

    updated = repository.update_role(
        workspace.workspace_id,
        member.user_id,
        WorkspaceRole.ADMIN,
    )

    assert updated is not None
    assert updated.role == WorkspaceRole.ADMIN


def test_update_missing_member_returns_none(db_session):
    repository = WorkspaceRepository(db_session)

    updated = repository.update_role(
        999999,
        999999,
        WorkspaceRole.ADMIN,
    )

    assert updated is None


def test_list_members(db_session):
    owner = create_user(db_session, "owner@example.com")
    member1 = create_user(db_session, "member1@example.com")
    member2 = create_user(db_session, "member2@example.com")

    repository = WorkspaceRepository(db_session)

    workspace = repository.create(
        Workspace(None, "TeamFlow", owner.user_id),
        owner_id=owner.user_id,
    )

    repository.add_member(
        Membership(
            None,
            workspace.workspace_id,
            member1.user_id,
            WorkspaceRole.MEMBER,
        )
    )

    repository.add_member(
        Membership(
            None,
            workspace.workspace_id,
            member2.user_id,
            WorkspaceRole.ADMIN,
        )
    )

    members = repository.list_members(workspace.workspace_id)

    assert len(members) == 3

    user_ids = {member.user_id for member in members}

    assert user_ids == {
        owner.user_id,
        member1.user_id,
        member2.user_id,
    }


def test_delete_workspace(db_session):
    owner = create_user(db_session, "owner@example.com")

    repository = WorkspaceRepository(db_session)

    workspace = repository.create(
        Workspace(None, "TeamFlow", owner.user_id),
        owner_id=owner.user_id,
    )

    deleted = repository.delete(workspace.workspace_id)

    assert deleted is True
    assert repository.get_by_id(workspace.workspace_id) is None

    # Memberships are removed through ON DELETE CASCADE.
    membership = repository.get_membership(
        workspace.workspace_id,
        owner.user_id,
    )

    assert membership is None


def test_delete_missing_workspace_returns_false(db_session):
    repository = WorkspaceRepository(db_session)

    assert repository.delete(999999) is False
