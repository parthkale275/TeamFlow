class TeamFlowError(Exception):
    """Base class for all TeamFlow errors."""


class ValidationError(TeamFlowError, ValueError):
    """Input failed validation (also a ValueError, so older code still catches it)."""


class TaskNotFoundError(TeamFlowError):
    def __init__(self, task_id: int):
        super().__init__(f"Task {task_id} not found")
        self.task_id = task_id


class StorageError(TeamFlowError):
    """The data file is unreadable or corrupt."""

class EmailAlreadyRegistered(TeamFlowError):
    """An account with this email already exists."""


class InvalidCredentials(TeamFlowError):
    """Email or password is incorrect."""