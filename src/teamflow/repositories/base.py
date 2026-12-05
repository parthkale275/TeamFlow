
from typing import Protocol

from teamflow.models.task import Task, TaskStatus


class TaskRepositoryProtocol(Protocol):
    def add(self, task: Task) -> Task: ...

    def get_all(
        self,
        status: TaskStatus | None = None,
        workspace_id: int | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[Task]: ...

    def get_by_id(self, task_id: int) -> Task | None: ...

    def update(self, task: Task) -> bool: ...

    def delete(self, task_id: int) -> bool: ...
