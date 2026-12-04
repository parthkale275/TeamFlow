
import json
from pathlib import Path
from datetime import datetime

from teamflow.models.task import Task, TaskStatus


class TaskRepository:
    def __init__(self, file_path: str = "data/tasks.json"):
        self.file_path = Path(file_path)

        # Create the parent directory if it doesn't exist
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

        # Create an empty JSON file if this is the first run
        if not self.file_path.exists():
            self.file_path.write_text("[]", encoding="utf-8")

    # Convert Task object into a JSON-compatible dictionary
    def _task_to_dict(self, task: Task) -> dict:
        return {
            "task_id": task.task_id,
            "title": task.title,
            "description": task.description,
            "status": task.status.value,
            "workspace_id": task.workspace_id,
            "created_by": task.created_by,
            "assignee_id": task.assignee_id,
            "due_date": (
                task.due_date.isoformat()
                if task.due_date is not None
                else None
            )
        }

    # Convert dictionary back into a Task object
    def _dict_to_task(self, data: dict) -> Task:
        due_date = (
            datetime.fromisoformat(data["due_date"])
            if data["due_date"] is not None
            else None
        )

        return Task(
            task_id=data["task_id"],
            title=data["title"],
            description=data["description"],
            workspace_id=data["workspace_id"],
            created_by=data["created_by"],
            assignee_id=data["assignee_id"],
            due_date=due_date,
            status=TaskStatus(data["status"])
        )

    # Read all tasks from JSON
    def get_all(self) -> list[Task]:
        with open(self.file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        return [self._dict_to_task(item) for item in data]

    # Save all tasks to JSON
    def _save_all(self, tasks: list[Task]) -> None:
        data = [self._task_to_dict(task) for task in tasks]

        with open(self.file_path, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)

    # Add a new task
    def add(self, task: Task) -> None:
        tasks = self.get_all()

        if any(existing.task_id == task.task_id for existing in tasks):
            raise ValueError("Task ID already exists")

        tasks.append(task)
        self._save_all(tasks)

    # Retrieve a task by ID
    def get_by_id(self, task_id: int) -> Task | None:
        tasks = self.get_all()

        for task in tasks:
            if task.task_id == task_id:
                return task

        return None

    # Update an existing task
    def update(self, updated_task: Task) -> bool:
        tasks = self.get_all()

        for index, task in enumerate(tasks):
            if task.task_id == updated_task.task_id:
                tasks[index] = updated_task
                self._save_all(tasks)
                return True

        return False

    # Delete a task
    def delete(self, task_id: int) -> bool:
        tasks = self.get_all()

        updated_tasks = [
            task for task in tasks
            if task.task_id != task_id
        ]

        if len(updated_tasks) == len(tasks):
            return False

        self._save_all(updated_tasks)
        return True
