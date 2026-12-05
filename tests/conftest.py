import pytest
from fastapi.testclient import TestClient

from teamflow.api.dependencies import get_task_service
from teamflow.api.main import app
from teamflow.repositories.task_repository import TaskRepository
from teamflow.services.task_service import TaskService


@pytest.fixture
def client(tmp_path):
    repository = TaskRepository(tmp_path / "tasks.json")
    service = TaskService(repository)

    app.dependency_overrides[get_task_service] = lambda: service

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()