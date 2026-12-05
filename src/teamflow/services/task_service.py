from teamflow.exceptions import TaskNotFoundError, ValidationError
from teamflow.models.task import Task, TaskStatus
from teamflow.repositories.base import TaskRepositoryProtocol


class TaskService:
    def __init__(self, repository: TaskRepositoryProtocol):
        self.repository = repository

    def create_task(
        self,
        title: str,
        description: str,
        workspace_id: int,
        created_by: int,
    ) -> Task:
        if workspace_id <= 0:
            raise ValidationError("Invalid workspace ID")
        if created_by <= 0:
            raise ValidationError("Invalid creator ID")

        task = Task(
            task_id=None,  # the repository assigns the real ID
            title=title,
            description=description,
            workspace_id=workspace_id,
            created_by=created_by,
        )
        return self.repository.add(task)


    def get_all_tasks(
        self,
        status: TaskStatus | None = None,
        workspace_id: int | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Task]:
        return self.repository.get_all(
            status=status,
            workspace_id=workspace_id,
            limit=limit,
            offset=offset,
        )


    def get_task(self, task_id: int) -> Task:
        task = self.repository.get_by_id(task_id)
        if task is None:
            raise TaskNotFoundError(task_id)
        return task

    def update_task_title(self, task_id: int, new_title: str) -> Task:
        task = self.get_task(task_id)
        task.title = new_title
        self.repository.update(task)
        return task

    def update_task_status(self, task_id: int, new_status: TaskStatus) -> Task:
        task = self.get_task(task_id)
        task.status = new_status
        self.repository.update(task)
        return task

    def delete_task(self, task_id: int) -> None:
        if not self.repository.delete(task_id):
            raise TaskNotFoundError(task_id)