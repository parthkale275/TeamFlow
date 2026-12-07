
from datetime import datetime
from enum import Enum


class WorkspaceRole(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"


class Workspace:

    def __init__(
        self,
        workspace_id: int | None,
        name: str,
        created_by: int,
        created_at: datetime | None = None,
    ):
        self.workspace_id = workspace_id
        self.name = name
        self.created_by = created_by
        self.created_at = created_at

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, new_name: str) -> None:
        if not isinstance(new_name, str):
            raise TypeError("Workspace name must be a string")

        new_name = new_name.strip()

        if not new_name:
            raise ValueError("Workspace name cannot be empty")

        if len(new_name) > 100:
            raise ValueError("Workspace name cannot exceed 100 characters")

        self._name = new_name


class Membership:

    def __init__(
        self,
        membership_id: int | None,
        workspace_id: int,
        user_id: int,
        role: WorkspaceRole,
        created_at: datetime | None = None,
    ):
        if not isinstance(role, WorkspaceRole):
            raise TypeError("Role must be a WorkspaceRole")

        self.membership_id = membership_id
        self.workspace_id = workspace_id
        self.user_id = user_id
        self.role = role
        self.created_at = created_at
