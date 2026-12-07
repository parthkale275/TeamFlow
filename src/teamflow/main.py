
from teamflow.cli.app import run_cli
from teamflow.repositories.task_repository import TaskRepository
from teamflow.services.task_service import TaskService


def main():
    repository = TaskRepository()
    service = TaskService(repository, allow_legacy_access=True)

    run_cli(service)


if __name__ == "__main__":
    main()
