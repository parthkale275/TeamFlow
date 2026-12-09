from dataclasses import dataclass
from datetime import date


@dataclass
class TaskDraft:
    title: str
    description: str
    assignee_id: int | None
    due_date: date | None
    warnings: list[str]
