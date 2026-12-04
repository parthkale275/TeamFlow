
import pytest

from teamflow.models.task import TaskStatus
from teamflow.repositories.task_repository import TaskRepository
from teamflow.services.task_service import TaskService


@pytest.fixture
def service(tmp_path):
    file_path = tmp_path / "tasks.json"
    repository = TaskRepository(str(file_path))
    return TaskService(repository)


def test_create_task(service):
    task = service.create_task(
        "Learn Python",
        "Prepare for internship",
        1,
        101
    )

    assert task.task_id == 1
    assert task.title == "Learn Python"
    assert task.status == TaskStatus.PENDING


def test_task_ids_increment(service):
    first = service.create_task("Task 1", "", 1, 101)
    second = service.create_task("Task 2", "", 1, 101)

    assert first.task_id == 1
    assert second.task_id == 2


def test_get_task(service):
    created = service.create_task("Task 1", "", 1, 101)

    found = service.get_task(created.task_id)

    assert found is not None
    assert found.title == "Task 1"


def test_update_title(service):
    task = service.create_task("Old title", "", 1, 101)

    result = service.update_task_title(task.task_id, "New title")

    assert result is True
    assert service.get_task(task.task_id).title == "New title"


def test_update_status(service):
    task = service.create_task("Task 1", "", 1, 101)

    result = service.update_task_status(
        task.task_id,
        TaskStatus.COMPLETED
    )

    assert result is True
    assert service.get_task(task.task_id).status == TaskStatus.COMPLETED


def test_delete_task(service):
    task = service.create_task("Task 1", "", 1, 101)

    result = service.delete_task(task.task_id)

    assert result is True
    assert service.get_task(task.task_id) is None


def test_update_nonexistent_task(service):
    assert service.update_task_title(999, "New title") is False


def test_delete_nonexistent_task(service):
    assert service.delete_task(999) is False


def test_invalid_workspace(service):
    with pytest.raises(ValueError):
        service.create_task("Task", "", 0, 101)


def test_empty_title(service):
    with pytest.raises(ValueError):
        service.create_task("", "", 1, 101)
