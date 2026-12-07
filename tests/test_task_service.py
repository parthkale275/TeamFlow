
import pytest

from teamflow.exceptions import StorageError, TaskNotFoundError
from teamflow.models.task import TaskStatus
from teamflow.repositories.task_repository import TaskRepository
from teamflow.services.task_service import TaskService


@pytest.fixture
def service(tmp_path):
    file_path = tmp_path / "tasks.json"
    repository = TaskRepository(str(file_path))
    return TaskService(repository, allow_legacy_access=True)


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
    assert result.title == "New title"
    assert service.get_task(task.task_id).title == "New title"


def test_update_status(service):
    task = service.create_task("Task 1", "", 1, 101)
    result = service.update_task_status(task.task_id, TaskStatus.COMPLETED)
    assert result.status == TaskStatus.COMPLETED
    assert service.get_task(task.task_id).status == TaskStatus.COMPLETED


def test_delete_task(service):
    task = service.create_task("Task 1", "", 1, 101)
    service.delete_task(task.task_id)
    with pytest.raises(TaskNotFoundError):
        service.get_task(task.task_id)


def test_update_nonexistent_task(service):
    with pytest.raises(TaskNotFoundError):
        service.update_task_title(999, "New title")


def test_delete_nonexistent_task(service):
    with pytest.raises(TaskNotFoundError):
        service.delete_task(999)


def test_invalid_workspace(service):
    with pytest.raises(ValueError):
        service.create_task("Task", "", 0, 101)


def test_empty_title(service):
    with pytest.raises(ValueError):
        service.create_task("", "", 1, 101)

def test_ids_are_not_reused_after_delete(service):
    first = service.create_task("Task 1", "", 1, 101)
    second = service.create_task("Task 2", "", 1, 101)
    service.delete_task(second.task_id)

    third = service.create_task("Task 3", "", 1, 101)

    assert first.task_id == 1
    assert third.task_id == 3


def test_data_persists_across_repository_instances(tmp_path):
    path = str(tmp_path / "tasks.json")
    TaskService(TaskRepository(path), allow_legacy_access=True).create_task("Persist me", "", 1, 101)

    reloaded = TaskService(TaskRepository(path), allow_legacy_access=True)

    assert reloaded.get_task(1).title == "Persist me"


def test_corrupt_file_raises_storage_error(tmp_path):
    path = tmp_path / "tasks.json"
    path.write_text("{not valid json", encoding="utf-8")

    with pytest.raises(StorageError):
        TaskService(TaskRepository(str(path)), allow_legacy_access=True).get_all_tasks()


def test_old_list_format_is_still_readable(tmp_path):
    path = tmp_path / "tasks.json"
    path.write_text(
        '[{"task_id": 5, "title": "old", "description": "", "status": "pending",'
        ' "workspace_id": 1, "created_by": 1, "assignee_id": null, "due_date": null}]',
        encoding="utf-8",
    )
    service = TaskService(TaskRepository(str(path)), allow_legacy_access=True)

    assert service.get_task(5).title == "old"
    assert service.create_task("new", "", 1, 1).task_id == 6
