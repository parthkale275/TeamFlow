
from teamflow.exceptions import (
    AlreadyAMember,
    NotAWorkspaceMember,
    PermissionDenied,
    UserNotFoundError,
    WorkspaceNotFoundError,
)
from teamflow.models.workspace import (
    Membership,
    Workspace,
    WorkspaceRole,
)
from teamflow.repositories.user_repository import UserRepository
from teamflow.repositories.workspace_repository import WorkspaceRepository


class WorkspaceService:

    def __init__(
        self,
        workspace_repository: WorkspaceRepository,
        user_repository: UserRepository,
    ):
        self.workspace_repository = workspace_repository
        self.user_repository = user_repository

    # ---------- Helpers ----------

    def _require_workspace(self, workspace: Workspace | None) -> Workspace:
        if workspace is None:
            raise WorkspaceNotFoundError("Workspace not found")

        return workspace

    def _require_membership(
        self,
        workspace_id: int,
        user_id: int,
    ) -> Membership:
        membership = self.workspace_repository.get_membership(
            workspace_id,
            user_id,
        )

        if membership is None:
            raise NotAWorkspaceMember(
                "You are not a member of this workspace"
            )

        return membership

    def _require_role(
        self,
        membership: Membership,
        allowed_roles: set[WorkspaceRole],
    ) -> None:
        if membership.role not in allowed_roles:
            raise PermissionDenied(
                "You do not have permission to perform this action"
            )

    def _get_locked_workspace(self, workspace_id: int) -> Workspace:
        # This helper is used only for clarity in methods that already
        # hold the workspace lock.
        workspace = self.workspace_repository.get_by_id(workspace_id)
        return self._require_workspace(workspace)

    # ---------- Workspace operations ----------

    def create_workspace(
        self,
        name: str,
        user_id: int,
    ) -> Workspace:
        workspace = Workspace(
            workspace_id=None,
            name=name,
            created_by=user_id,
        )

        return self.workspace_repository.create(
            workspace,
            owner_id=user_id,
        )

    def list_workspaces(self, user_id: int) -> list[Workspace]:
        return self.workspace_repository.list_for_user(user_id)

    def get_workspace(
        self,
        workspace_id: int,
        user_id: int,
    ) -> Workspace:
        workspace = self._require_workspace(
            self.workspace_repository.get_by_id(workspace_id)
        )

        self._require_membership(workspace_id, user_id)

        return workspace

    def delete_workspace(
        self,
        workspace_id: int,
        actor_id: int,
    ) -> None:
        with self.workspace_repository.locked_workspace(
            workspace_id
        ) as workspace:
            self._require_workspace(workspace)

            actor_membership = self._require_membership(
                workspace_id,
                actor_id,
            )

            self._require_role(
                actor_membership,
                {WorkspaceRole.OWNER},
            )

            self.workspace_repository.delete_locked(workspace_id)

    # ---------- Member operations ----------

    def add_member(
        self,
        workspace_id: int,
        actor_id: int,
        email: str,
        role: WorkspaceRole = WorkspaceRole.MEMBER,
    ) -> Membership:
        with self.workspace_repository.locked_workspace(
            workspace_id
        ) as workspace:
            self._require_workspace(workspace)

            actor_membership = self._require_membership(
                workspace_id,
                actor_id,
            )

            self._require_role(
                actor_membership,
                {
                    WorkspaceRole.OWNER,
                    WorkspaceRole.ADMIN,
                },
            )

            # Owners can add admins, but only owners can grant
            # administrative privileges.
            if (
                role == WorkspaceRole.OWNER
                or (
                    role == WorkspaceRole.ADMIN
                    and actor_membership.role != WorkspaceRole.OWNER
                )
            ):
                raise PermissionDenied(
                    "You cannot grant this workspace role"
                )

            target_user = self.user_repository.get_by_email(
                email.strip().lower()
            )

            if target_user is None:
                raise UserNotFoundError("User not found")

            existing = self.workspace_repository.get_membership(
                workspace_id,
                target_user.user_id,
            )

            if existing is not None:
                raise AlreadyAMember(
                    "User is already a member of this workspace"
                )

            membership = Membership(
                membership_id=None,
                workspace_id=workspace_id,
                user_id=target_user.user_id,
                role=role,
            )

            return self.workspace_repository.add_member_locked(
                membership
            )

    def list_members(
        self,
        workspace_id: int,
        actor_id: int,
    ) -> list[Membership]:
        self.get_workspace(workspace_id, actor_id)

        return self.workspace_repository.list_members(workspace_id)

    def update_member_role(
        self,
        workspace_id: int,
        actor_id: int,
        target_user_id: int,
        new_role: WorkspaceRole,
    ) -> Membership:
        with self.workspace_repository.locked_workspace(
            workspace_id
        ) as workspace:
            self._require_workspace(workspace)

            actor_membership = self._require_membership(
                workspace_id,
                actor_id,
            )

            self._require_role(
                actor_membership,
                {WorkspaceRole.OWNER},
            )

            target_membership = self.workspace_repository.get_membership(
                workspace_id,
                target_user_id,
            )

            if target_membership is None:
                raise NotAWorkspaceMember(
                    "Target user is not a member of this workspace"
                )

            # Never allow a workspace to lose its final owner.
            if (
                target_membership.role == WorkspaceRole.OWNER
                and new_role != WorkspaceRole.OWNER
                and self.workspace_repository.count_owners(workspace_id) <= 1
            ):
                raise PermissionDenied(
                    "Cannot demote the last workspace owner"
                )

            updated = self.workspace_repository.update_role_locked(
                workspace_id,
                target_user_id,
                new_role,
            )

            if updated is None:
                raise NotAWorkspaceMember(
                    "Target user is not a member of this workspace"
                )

            return updated

    def remove_member(
        self,
        workspace_id: int,
        actor_id: int,
        target_user_id: int,
    ) -> None:
        with self.workspace_repository.locked_workspace(
            workspace_id
        ) as workspace:
            self._require_workspace(workspace)

            actor_membership = self._require_membership(
                workspace_id,
                actor_id,
            )

            self._require_role(
                actor_membership,
                {
                    WorkspaceRole.OWNER,
                    WorkspaceRole.ADMIN,
                },
            )

            target_membership = self.workspace_repository.get_membership(
                workspace_id,
                target_user_id,
            )

            if target_membership is None:
                raise NotAWorkspaceMember(
                    "Target user is not a member of this workspace"
                )

            # Admins can remove ordinary members, not other admins or owners.
            if (
                actor_membership.role == WorkspaceRole.ADMIN
                and target_membership.role != WorkspaceRole.MEMBER
            ):
                raise PermissionDenied(
                    "Admins can only remove ordinary members"
                )

            # Prevent the final owner from being removed.
            if (
                target_membership.role == WorkspaceRole.OWNER
                and self.workspace_repository.count_owners(workspace_id) <= 1
            ):
                raise PermissionDenied(
                    "Cannot remove the last workspace owner"
                )

            removed = self.workspace_repository.remove_member_locked(
                workspace_id,
                target_user_id,
            )

            if not removed:
                raise NotAWorkspaceMember(
                    "Target user is not a member of this workspace"
                )
