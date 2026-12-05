from fastapi import Depends
from sqlalchemy.orm import Session

from teamflow.db.session import get_db
from teamflow.repositories.postgres_task_repository import PostgresTaskRepository
from teamflow.services.task_service import TaskService


def get_task_service(db: Session = Depends(get_db)) -> TaskService:
    repository = PostgresTaskRepository(db)
    return TaskService(repository)