
from teamflow.repositories.task_repository import TaskRepository
from teamflow.services.task_service import TaskService
from teamflow.cli.app import run_cli


def test_complete_cli_workflow(tmp_path, monkeypatch, capsys):

    repository = TaskRepository(str(tmp_path / "tasks.json"))
    service = TaskService(repository)

    user_inputs = iter([
        "1",                  # Create task
        "Learn Python",       # Title
        "Prepare for internship",  # Description
        "1",                  # Workspace ID
        "101",                # Creator ID

        "2",                  # View tasks

        "3",                  # Update title
        "1",                  # Task ID
        "Learn Python properly",

        "4",                  # Update status
        "1",                  # Task ID
        "completed",

        "5",                  # Delete task
        "1",                  # Task ID

        "6"                   # Exit
    ])

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(user_inputs)
    )

    run_cli(service)

    output = capsys.readouterr().out

    assert "Task created successfully!" in output
    assert "Learn Python" in output
    assert "Task title updated successfully." in output
    assert "Task status updated successfully." in output
    assert "Task deleted successfully." in output

    assert service.get_all_tasks() == []
