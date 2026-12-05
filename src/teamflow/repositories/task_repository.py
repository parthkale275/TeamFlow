import json
import os
from datetime import datetime
from pathlib import Path

from teamflow.exceptions import StorageError
from teamflow.models.task import Task, TaskStatus

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def default_data_file() -> Path:
    env_value = os.environ.get("TEAMFLOW_DATA_FILE")
    if env_value:
        return Path(env_value)
    return PROJECT_ROOT / "data" / "tasks.json"


class TaskRepository:
    def __init__(self, file_path: str | Path | None = None):
        self.file_path = Path(file_path) if file_path else default_data_file()
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

        if not self.file_path.exists():
            self._write({"next_id": 1, "tasks": []})

    # ---------- low-level file helpers ----------
    def _read(self) -> dict:
        try:
            with open(self.file_path, "r", encoding="utf-8") as file:
                raw = json.load(file)
        except json.JSONDecodeError as error:
            raise StorageError(f"{self.file_path} is corrupt: {error}") from error

        # Old format was a plain list of tasks
        if isinstance(raw, list):
            next_id = max((item["task_id"] for item in raw), default=0) + 1
            raw = {"next_id": next_id, "tasks": raw}
        return raw

    def _write(self, state: dict) -> None:
        # Write to a temp file first, then swap, so a crash can't truncate the data
        temp_path = self.file_path.with_suffix(".tmp")
        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(state, file, indent=4)
        os.replace(temp_path, self.file_path)

    # ---------- conversion ----------
    def _task_to_dict(self, task: Task) -> dict:
        return {
            "task_id": task.task_id,
            "title": task.title,
            "description": task.description,
            "status": task.status.value,
            "workspace_id": task.workspace_id,
            "created_by": task.created_by,
            "assignee_id": task.assignee_id,
            "due_date": task.due_date.isoformat() if task.due_date else None,
        }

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
            status=TaskStatus(data["status"]),
        )

    # ---------- public API ----------
    def add(self, task: Task) -> Task:
        """Assign a never-reused ID, save the task, and return it."""
        state = self._read()
        task.task_id = state["next_id"]
        state["next_id"] += 1
        state["tasks"].append(self._task_to_dict(task))
        self._write(state)
        return task


    def get_all(
        self,
        status: TaskStatus | None = None,
        workspace_id: int | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[Task]:
        tasks = self._read()["tasks"]

        if status is not None:
            tasks = [
                task for task in tasks
                if task["status"] == status.value
            ]

        if workspace_id is not None:
            tasks = [
                task for task in tasks
                if task["workspace_id"] == workspace_id
            ]

        tasks = tasks[offset:]

        if limit is not None:
            tasks = tasks[:limit]

        return [self._dict_to_task(item) for item in tasks]


    def get_by_id(self, task_id: int) -> Task | None:
        for item in self._read()["tasks"]:
            if item["task_id"] == task_id:
                return self._dict_to_task(item)
        return None

    def update(self, updated_task: Task) -> bool:
        state = self._read()
        for index, item in enumerate(state["tasks"]):
            if item["task_id"] == updated_task.task_id:
                state["tasks"][index] = self._task_to_dict(updated_task)
                self._write(state)
                return True
        return False

    def delete(self, task_id: int) -> bool:
        state = self._read()
        remaining = [t for t in state["tasks"] if t["task_id"] != task_id]
        if len(remaining) == len(state["tasks"]):
            return False
        state["tasks"] = remaining
        self._write(state)
        return True