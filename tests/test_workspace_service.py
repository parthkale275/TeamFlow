
import pytest

from teamflow.db.models import UserRow
from teamflow.exceptions import (
    AlreadyAMember,
    NotAWorkspaceMember,
    PermissionDenied,
    UserNotFoundError,
    WorkspaceNotFoundError,
)
from teamflow.models.workspace import WorkspaceRole
from teamflow.repositories.user_repository import UserRepository
from teamflow.repositories.workspace_repository import WorkspaceRepository
from teamflow.services.workspace_service import WorkspaceService


def create_user(db_session, email):
    user = UserRow(
        email=email,
        password_hash="test-hash",
    )

    db_session.add(user)
    db_session.flush()

    return user


def setup_workspace(db_session):
    owner = create_user(db_session, "owner@example.com")

    workspace_repository = WorkspaceRepository(db_session)
    user_repository = UserRepository(db_session)

    service = WorkspaceService(
        workspace_repository,
        user_repository,
    )

    workspace = service.create_workspace(
        name="TeamFlow",
        user_id=owner.user_id,
    )

    return service, workspace_repository, owner, workspace


def test_create_workspace_automatically_makes_creator_owner(db_session):
    service, repository, owner, workspace = setup_workspace(db_session)

    membership = repository.get_membership(
        workspace.workspace_id,
        owner.user_id,
    )

    assert membership is not None
    assert membership.role == WorkspaceRole.OWNER


def test_non_member_cannot_view_workspace(db_session):
    service, _, _, workspace = setup_workspace(db_session)

    outsider = create_user(db_session, "outsider@example.com")

    with pytest.raises(NotAWorkspaceMember):
        service.get_workspace(
            workspace.workspace_id,
            outsider.user_id,
        )


def test_missing_workspace_raises_not_found(db_session):
    service, _, owner, _ = setup_workspace(db_session)

    with pytest.raises(WorkspaceNotFoundError):
        service.get_workspace(
            999999,
            owner.user_id,
        )


def test_member_cannot_add_other_members(db_session):
    service, _, owner, workspace = setup_workspace(db_session)

    member = create_user(db_session, "member@example.com")
    new_user = create_user(db_session, "new@example.com")

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        member.email,
    )

    with pytest.raises(PermissionDenied):
        service.add_member(
            workspace.workspace_id,
            member.user_id,
            new_user.email,
        )


def test_owner_can_add_admin(db_session):
    service, repository, owner, workspace = setup_workspace(db_session)

    admin = create_user(db_session, "admin@example.com")

    membership = service.add_member(
        workspace.workspace_id,
        owner.user_id,
        admin.email,
        role=WorkspaceRole.ADMIN,
    )

    assert membership.user_id == admin.user_id
    assert membership.role == WorkspaceRole.ADMIN


def test_admin_can_add_member(db_session):
    service, repository, owner, workspace = setup_workspace(db_session)

    admin = create_user(db_session, "admin@example.com")
    member = create_user(db_session, "member@example.com")

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        admin.email,
        role=WorkspaceRole.ADMIN,
    )

    membership = service.add_member(
        workspace.workspace_id,
        admin.user_id,
        member.email,
    )

    assert membership.user_id == member.user_id
    assert membership.role == WorkspaceRole.MEMBER


def test_admin_cannot_add_another_admin(db_session):
    service, _, owner, workspace = setup_workspace(db_session)

    admin = create_user(db_session, "admin@example.com")
    another_admin = create_user(db_session, "another@example.com")

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        admin.email,
        role=WorkspaceRole.ADMIN,
    )

    with pytest.raises(PermissionDenied):
        service.add_member(
            workspace.workspace_id,
            admin.user_id,
            another_admin.email,
            role=WorkspaceRole.ADMIN,
        )


def test_admin_cannot_change_member_roles(db_session):
    service, _, owner, workspace = setup_workspace(db_session)

    admin = create_user(db_session, "admin@example.com")
    member = create_user(db_session, "member@example.com")

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        admin.email,
        role=WorkspaceRole.ADMIN,
    )

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        member.email,
    )

    with pytest.raises(PermissionDenied):
        service.update_member_role(
            workspace.workspace_id,
            admin.user_id,
            member.user_id,
            WorkspaceRole.ADMIN,
        )


def test_owner_can_change_member_role(db_session):
    service, repository, owner, workspace = setup_workspace(db_session)

    member = create_user(db_session, "member@example.com")

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        member.email,
    )

    updated = service.update_member_role(
        workspace.workspace_id,
        owner.user_id,
        member.user_id,
        WorkspaceRole.ADMIN,
    )

    assert updated.role == WorkspaceRole.ADMIN

    stored = repository.get_membership(
        workspace.workspace_id,
        member.user_id,
    )

    assert stored.role == WorkspaceRole.ADMIN


@pytest.mark.parametrize("operation", ["remove", "demote"])
def test_last_owner_cannot_be_removed_or_demoted(
    db_session,
    operation,
):
    service, repository, owner, workspace = setup_workspace(db_session)

    if operation == "remove":
        with pytest.raises(PermissionDenied):
            service.remove_member(
                workspace.workspace_id,
                owner.user_id,
                owner.user_id,
            )

    else:
        with pytest.raises(PermissionDenied):
            service.update_member_role(
                workspace.workspace_id,
                owner.user_id,
                owner.user_id,
                WorkspaceRole.MEMBER,
            )

    # The failed operation must not change the stored membership.
    membership = repository.get_membership(
        workspace.workspace_id,
        owner.user_id,
    )

    assert membership is not None
    assert membership.role == WorkspaceRole.OWNER


def test_owner_can_remove_another_owner_if_one_remains(db_session):
    service, repository, owner, workspace = setup_workspace(db_session)

    another_owner = create_user(
        db_session,
        "another-owner@example.com",
    )

    # Add a second owner directly to establish the initial state.
    from teamflow.models.workspace import Membership

    repository.add_member(
        Membership(
            membership_id=None,
            workspace_id=workspace.workspace_id,
            user_id=another_owner.user_id,
            role=WorkspaceRole.OWNER,
        )
    )

    service.remove_member(
        workspace.workspace_id,
        owner.user_id,
        another_owner.user_id,
    )

    assert repository.get_membership(
        workspace.workspace_id,
        another_owner.user_id,
    ) is None

    remaining_owner = repository.get_membership(
        workspace.workspace_id,
        owner.user_id,
    )

    assert remaining_owner.role == WorkspaceRole.OWNER


def test_admin_can_remove_ordinary_member(db_session):
    service, repository, owner, workspace = setup_workspace(db_session)

    admin = create_user(db_session, "admin@example.com")
    member = create_user(db_session, "member@example.com")

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        admin.email,
        role=WorkspaceRole.ADMIN,
    )

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        member.email,
    )

    service.remove_member(
        workspace.workspace_id,
        admin.user_id,
        member.user_id,
    )

    assert repository.get_membership(
        workspace.workspace_id,
        member.user_id,
    ) is None


def test_admin_cannot_remove_another_admin(db_session):
    service, repository, owner, workspace = setup_workspace(db_session)

    admin1 = create_user(db_session, "admin1@example.com")
    admin2 = create_user(db_session, "admin2@example.com")

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        admin1.email,
        role=WorkspaceRole.ADMIN,
    )

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        admin2.email,
        role=WorkspaceRole.ADMIN,
    )

    with pytest.raises(PermissionDenied):
        service.remove_member(
            workspace.workspace_id,
            admin1.user_id,
            admin2.user_id,
        )


def test_duplicate_member_cannot_be_added(db_session):
    service, _, owner, workspace = setup_workspace(db_session)

    member = create_user(db_session, "member@example.com")

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        member.email,
    )

    with pytest.raises(AlreadyAMember):
        service.add_member(
            workspace.workspace_id,
            owner.user_id,
            member.email,
        )


def test_nonexistent_user_cannot_be_added(db_session):
    service, _, owner, workspace = setup_workspace(db_session)

    with pytest.raises(UserNotFoundError):
        service.add_member(
            workspace.workspace_id,
            owner.user_id,
            "missing@example.com",
        )

import pytest

from teamflow.db.models import UserRow
from teamflow.exceptions import (
    AlreadyAMember,
    NotAWorkspaceMember,
    PermissionDenied,
    UserNotFoundError,
    WorkspaceNotFoundError,
)
from teamflow.models.workspace import WorkspaceRole
from teamflow.repositories.user_repository import UserRepository
from teamflow.repositories.workspace_repository import WorkspaceRepository
from teamflow.services.workspace_service import WorkspaceService


def create_user(db_session, email):
    user = UserRow(
        email=email,
        password_hash="test-hash",
    )

    db_session.add(user)
    db_session.flush()

    return user


def setup_workspace(db_session):
    owner = create_user(db_session, "owner@example.com")

    workspace_repository = WorkspaceRepository(db_session)
    user_repository = UserRepository(db_session)

    service = WorkspaceService(
        workspace_repository,
        user_repository,
    )

    workspace = service.create_workspace(
        name="TeamFlow",
        user_id=owner.user_id,
    )

    return service, workspace_repository, owner, workspace


def test_create_workspace_automatically_makes_creator_owner(db_session):
    service, repository, owner, workspace = setup_workspace(db_session)

    membership = repository.get_membership(
        workspace.workspace_id,
        owner.user_id,
    )

    assert membership is not None
    assert membership.role == WorkspaceRole.OWNER


def test_non_member_cannot_view_workspace(db_session):
    service, _, _, workspace = setup_workspace(db_session)

    outsider = create_user(db_session, "outsider@example.com")

    with pytest.raises(NotAWorkspaceMember):
        service.get_workspace(
            workspace.workspace_id,
            outsider.user_id,
        )


def test_missing_workspace_raises_not_found(db_session):
    service, _, owner, _ = setup_workspace(db_session)

    with pytest.raises(WorkspaceNotFoundError):
        service.get_workspace(
            999999,
            owner.user_id,
        )


def test_member_cannot_add_other_members(db_session):
    service, _, owner, workspace = setup_workspace(db_session)

    member = create_user(db_session, "member@example.com")
    new_user = create_user(db_session, "new@example.com")

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        member.email,
    )

    with pytest.raises(PermissionDenied):
        service.add_member(
            workspace.workspace_id,
            member.user_id,
            new_user.email,
        )


def test_owner_can_add_admin(db_session):
    service, repository, owner, workspace = setup_workspace(db_session)

    admin = create_user(db_session, "admin@example.com")

    membership = service.add_member(
        workspace.workspace_id,
        owner.user_id,
        admin.email,
        role=WorkspaceRole.ADMIN,
    )

    assert membership.user_id == admin.user_id
    assert membership.role == WorkspaceRole.ADMIN


def test_admin_can_add_member(db_session):
    service, repository, owner, workspace = setup_workspace(db_session)

    admin = create_user(db_session, "admin@example.com")
    member = create_user(db_session, "member@example.com")

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        admin.email,
        role=WorkspaceRole.ADMIN,
    )

    membership = service.add_member(
        workspace.workspace_id,
        admin.user_id,
        member.email,
    )

    assert membership.user_id == member.user_id
    assert membership.role == WorkspaceRole.MEMBER


def test_admin_cannot_add_another_admin(db_session):
    service, _, owner, workspace = setup_workspace(db_session)

    admin = create_user(db_session, "admin@example.com")
    another_admin = create_user(db_session, "another@example.com")

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        admin.email,
        role=WorkspaceRole.ADMIN,
    )

    with pytest.raises(PermissionDenied):
        service.add_member(
            workspace.workspace_id,
            admin.user_id,
            another_admin.email,
            role=WorkspaceRole.ADMIN,
        )


def test_admin_cannot_change_member_roles(db_session):
    service, _, owner, workspace = setup_workspace(db_session)

    admin = create_user(db_session, "admin@example.com")
    member = create_user(db_session, "member@example.com")

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        admin.email,
        role=WorkspaceRole.ADMIN,
    )

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        member.email,
    )

    with pytest.raises(PermissionDenied):
        service.update_member_role(
            workspace.workspace_id,
            admin.user_id,
            member.user_id,
            WorkspaceRole.ADMIN,
        )


def test_owner_can_change_member_role(db_session):
    service, repository, owner, workspace = setup_workspace(db_session)

    member = create_user(db_session, "member@example.com")

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        member.email,
    )

    updated = service.update_member_role(
        workspace.workspace_id,
        owner.user_id,
        member.user_id,
        WorkspaceRole.ADMIN,
    )

    assert updated.role == WorkspaceRole.ADMIN

    stored = repository.get_membership(
        workspace.workspace_id,
        member.user_id,
    )

    assert stored.role == WorkspaceRole.ADMIN


@pytest.mark.parametrize("operation", ["remove", "demote"])
def test_last_owner_cannot_be_removed_or_demoted(
    db_session,
    operation,
):
    service, repository, owner, workspace = setup_workspace(db_session)

    if operation == "remove":
        with pytest.raises(PermissionDenied):
            service.remove_member(
                workspace.workspace_id,
                owner.user_id,
                owner.user_id,
            )

    else:
        with pytest.raises(PermissionDenied):
            service.update_member_role(
                workspace.workspace_id,
                owner.user_id,
                owner.user_id,
                WorkspaceRole.MEMBER,
            )

    # The failed operation must not change the stored membership.
    membership = repository.get_membership(
        workspace.workspace_id,
        owner.user_id,
    )

    assert membership is not None
    assert membership.role == WorkspaceRole.OWNER


def test_owner_can_remove_another_owner_if_one_remains(db_session):
    service, repository, owner, workspace = setup_workspace(db_session)

    another_owner = create_user(
        db_session,
        "another-owner@example.com",
    )

    # Add a second owner directly to establish the initial state.
    from teamflow.models.workspace import Membership

    repository.add_member(
        Membership(
            membership_id=None,
            workspace_id=workspace.workspace_id,
            user_id=another_owner.user_id,
            role=WorkspaceRole.OWNER,
        )
    )

    service.remove_member(
        workspace.workspace_id,
        owner.user_id,
        another_owner.user_id,
    )

    assert repository.get_membership(
        workspace.workspace_id,
        another_owner.user_id,
    ) is None

    remaining_owner = repository.get_membership(
        workspace.workspace_id,
        owner.user_id,
    )

    assert remaining_owner.role == WorkspaceRole.OWNER


def test_admin_can_remove_ordinary_member(db_session):
    service, repository, owner, workspace = setup_workspace(db_session)

    admin = create_user(db_session, "admin@example.com")
    member = create_user(db_session, "member@example.com")

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        admin.email,
        role=WorkspaceRole.ADMIN,
    )

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        member.email,
    )

    service.remove_member(
        workspace.workspace_id,
        admin.user_id,
        member.user_id,
    )

    assert repository.get_membership(
        workspace.workspace_id,
        member.user_id,
    ) is None


def test_admin_cannot_remove_another_admin(db_session):
    service, repository, owner, workspace = setup_workspace(db_session)

    admin1 = create_user(db_session, "admin1@example.com")
    admin2 = create_user(db_session, "admin2@example.com")

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        admin1.email,
        role=WorkspaceRole.ADMIN,
    )

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        admin2.email,
        role=WorkspaceRole.ADMIN,
    )

    with pytest.raises(PermissionDenied):
        service.remove_member(
            workspace.workspace_id,
            admin1.user_id,
            admin2.user_id,
        )


def test_duplicate_member_cannot_be_added(db_session):
    service, _, owner, workspace = setup_workspace(db_session)

    member = create_user(db_session, "member@example.com")

    service.add_member(
        workspace.workspace_id,
        owner.user_id,
        member.email,
    )

    with pytest.raises(AlreadyAMember):
        service.add_member(
            workspace.workspace_id,
            owner.user_id,
            member.email,
        )


def test_nonexistent_user_cannot_be_added(db_session):
    service, _, owner, workspace = setup_workspace(db_session)

    with pytest.raises(UserNotFoundError):
        service.add_member(
            workspace.workspace_id,
            owner.user_id,
            "missing@example.com",
        )
