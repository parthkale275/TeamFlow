from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from teamflow.models.task import TaskStatus


class TaskCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)
    workspace_id: int = Field(gt=0)
    assignee_id: int | None = Field(default=None, gt=0)
    due_date: date | None = None


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    task_id: int
    title: str
    description: str
    status: TaskStatus
    workspace_id: int
    created_by: int
    assignee_id: int | None
    due_date: datetime | None


class TaskTitleUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(min_length=1, max_length=200)


class TaskStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: TaskStatus
