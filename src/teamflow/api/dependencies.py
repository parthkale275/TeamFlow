from teamflow.repositories.task_repository import TaskRepository
from teamflow.services.task_service import TaskService


def get_task_service() -> TaskService:
    repository = TaskRepository()
    return TaskService(repository)