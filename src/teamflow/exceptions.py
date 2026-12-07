
class TeamFlowError(Exception):
    """Base class for all TeamFlow errors."""


class ValidationError(TeamFlowError, ValueError):
    """Input failed validation."""


class TaskNotFoundError(TeamFlowError):
    def __init__(self, task_id: int):
        super().__init__(f"Task {task_id} not found")
        self.task_id = task_id


class WorkspaceNotFoundError(TeamFlowError):
    """Workspace does not exist."""


class NotAWorkspaceMember(TeamFlowError):
    """User does not belong to the requested workspace."""


class PermissionDenied(TeamFlowError):
    """User does not have permission to perform this action."""


class AlreadyAMember(TeamFlowError):
    """User is already a member of the workspace."""


class UserNotFoundError(TeamFlowError):
    """User does not exist."""


class StorageError(TeamFlowError):
    """A database or storage operation failed."""


class EmailAlreadyRegistered(TeamFlowError):
    """An account with this email already exists."""


class InvalidCredentials(TeamFlowError):
    """Email or password is incorrect."""
