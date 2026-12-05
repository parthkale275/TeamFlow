
from teamflow.models.task import Task, TaskStatus


def make_task(title="Test PostgreSQL task"):
    return Task(
        task_id=None,
        title=title,
        description="Testing PostgreSQL storage",
        workspace_id=1,
        created_by=1,
        status=TaskStatus.PENDING,
    )


def test_add_task(postgres_repository):
    task = postgres_repository.add(make_task())

    assert task.task_id is not None
    assert task.title == "Test PostgreSQL task"
    assert task.status == TaskStatus.PENDING


def test_get_all_tasks(postgres_repository):
    first = postgres_repository.add(make_task("First"))
    second = postgres_repository.add(make_task("Second"))

    tasks = postgres_repository.get_all()

    assert len(tasks) == 2
    assert tasks[0].task_id == first.task_id
    assert tasks[1].task_id == second.task_id


def test_get_task_by_id(postgres_repository):
    created = postgres_repository.add(make_task())

    task = postgres_repository.get_by_id(created.task_id)

    assert task is not None
    assert task.task_id == created.task_id
    assert task.title == created.title


def test_get_nonexistent_task(postgres_repository):
    assert postgres_repository.get_by_id(-1) is None


def test_update_task(postgres_repository):
    task = postgres_repository.add(make_task())

    task.title = "Updated title"
    task.status = TaskStatus.COMPLETED

    result = postgres_repository.update(task)

    assert result is True

    updated = postgres_repository.get_by_id(task.task_id)

    assert updated.title == "Updated title"
    assert updated.status == TaskStatus.COMPLETED


def test_update_nonexistent_task(postgres_repository):
    task = make_task()
    task.task_id = -1

    assert postgres_repository.update(task) is False


def test_delete_task(postgres_repository):
    task = postgres_repository.add(make_task())

    result = postgres_repository.delete(task.task_id)

    assert result is True
    assert postgres_repository.get_by_id(task.task_id) is None


def test_delete_nonexistent_task(postgres_repository):
    assert postgres_repository.delete(-1) is False
