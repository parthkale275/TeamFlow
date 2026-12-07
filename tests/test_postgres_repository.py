
from teamflow.models.task import Task, TaskStatus


def make_task(workspace_id, created_by, title="Test PostgreSQL task"):
    return Task(
        task_id=None,
        title=title,
        description="Testing PostgreSQL storage",
        workspace_id=workspace_id,
        created_by=created_by,
        status=TaskStatus.PENDING,
    )


def test_add_task(postgres_task_context):
    repository = postgres_task_context["repository"]
    task = repository.add(
        make_task(
            postgres_task_context["workspace_id"],
            postgres_task_context["user_id"],
        )
    )

    assert task.task_id is not None
    assert task.title == "Test PostgreSQL task"
    assert task.status == TaskStatus.PENDING


def test_get_all_tasks(postgres_task_context):
    repository = postgres_task_context["repository"]
    workspace_id = postgres_task_context["workspace_id"]
    user_id = postgres_task_context["user_id"]

    first = repository.add(make_task(workspace_id, user_id, "First"))
    second = repository.add(make_task(workspace_id, user_id, "Second"))

    tasks = repository.get_all()

    assert len(tasks) == 2
    assert tasks[0].task_id == first.task_id
    assert tasks[1].task_id == second.task_id


def test_get_task_by_id(postgres_task_context):
    repository = postgres_task_context["repository"]
    task = repository.add(
        make_task(
            postgres_task_context["workspace_id"],
            postgres_task_context["user_id"],
        )
    )

    fetched = repository.get_by_id(task.task_id)

    assert fetched is not None
    assert fetched.task_id == task.task_id
    assert fetched.title == task.title


def test_get_nonexistent_task(postgres_task_context):
    repository = postgres_task_context["repository"]

    assert repository.get_by_id(-1) is None


def test_update_task(postgres_task_context):
    repository = postgres_task_context["repository"]
    task = repository.add(
        make_task(
            postgres_task_context["workspace_id"],
            postgres_task_context["user_id"],
        )
    )

    task.title = "Updated title"
    task.status = TaskStatus.COMPLETED

    result = repository.update(task)

    assert result is True

    updated = repository.get_by_id(task.task_id)

    assert updated.title == "Updated title"
    assert updated.status == TaskStatus.COMPLETED


def test_update_nonexistent_task(postgres_task_context):
    repository = postgres_task_context["repository"]
    task = make_task(
        postgres_task_context["workspace_id"],
        postgres_task_context["user_id"],
    )
    task.task_id = -1

    assert repository.update(task) is False


def test_delete_task(postgres_task_context):
    repository = postgres_task_context["repository"]
    task = repository.add(
        make_task(
            postgres_task_context["workspace_id"],
            postgres_task_context["user_id"],
        )
    )

    result = repository.delete(task.task_id)

    assert result is True
    assert repository.get_by_id(task.task_id) is None


def test_delete_nonexistent_task(postgres_task_context):
    repository = postgres_task_context["repository"]

    assert repository.delete(-1) is False
