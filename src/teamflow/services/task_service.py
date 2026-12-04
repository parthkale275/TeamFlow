
from teamflow.models.task import Task, TaskStatus
from teamflow.repositories.task_repository import TaskRepository


class TaskService:
    def __init__(self, repository: TaskRepository):
        self.repository = repository

    def create_task(
        self,
        title: str,
        description: str,
        workspace_id: int,
        created_by: int
    ) -> Task:

        if workspace_id <= 0:
            raise ValueError("Invalid workspace ID")

        if created_by <= 0:
            raise ValueError("Invalid creator ID")

        tasks = self.repository.get_all()

        if tasks:
            new_id = max(task.task_id for task in tasks) + 1
        else:
            new_id = 1

        task = Task(
            task_id=new_id,
            title=title,
            description=description,
            workspace_id=workspace_id,
            created_by=created_by
        )

        self.repository.add(task)
        return task

    def get_all_tasks(self) -> list[Task]:
        return self.repository.get_all()

    def get_task(self, task_id: int) -> Task | None:
        return self.repository.get_by_id(task_id)

    def update_task_title(self, task_id: int, new_title: str) -> bool:
        task = self.repository.get_by_id(task_id)

        if task is None:
            return False

        task.title = new_title
        return self.repository.update(task)

    def update_task_status(
        self,
        task_id: int,
        new_status: TaskStatus
    ) -> bool:

        task = self.repository.get_by_id(task_id)

        if task is None:
            return False

        task.status = new_status
        return self.repository.update(task)

    def delete_task(self, task_id: int) -> bool:
        return self.repository.delete(task_id)
