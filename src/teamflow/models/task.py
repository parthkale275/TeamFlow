
from enum import Enum
from datetime import datetime


class TaskStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class Task:
    def __init__(
        self,
        task_id: int | None,
        title: str,
        description: str,
        workspace_id: int,
        created_by: int,
        assignee_id: int | None = None,
        due_date: datetime | None = None,
        status: TaskStatus = TaskStatus.PENDING
    ):
        self.task_id = task_id
        self.title = title
        self.description = description
        self.workspace_id = workspace_id
        self.created_by = created_by
        self.assignee_id = assignee_id
        self.due_date = due_date
        self.status = status

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, new_title: str) -> None:
        if not isinstance(new_title, str):
            raise TypeError("Title must be a string")

        if not new_title.strip():
            raise ValueError("Task title cannot be empty")

        self._title = new_title

    @property
    def status(self) -> TaskStatus:
        return self._status

    @status.setter
    def status(self, new_status: TaskStatus) -> None:
        if not isinstance(new_status, TaskStatus):
            raise TypeError("Invalid task status")

        self._status = new_status

    def mark_completed(self) -> None:
        self.status = TaskStatus.COMPLETED

    def mark_in_progress(self) -> None:
        self.status = TaskStatus.IN_PROGRESS
