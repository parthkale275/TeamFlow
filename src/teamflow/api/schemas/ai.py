from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class AITaskParseRequest(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    text: str = Field(min_length=1, max_length=500)


class AITaskDraftResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    description: str = Field(max_length=5000)
    assignee_id: int | None = Field(default=None, gt=0)
    due_date: date | None = None
    warnings: list[str] = Field(default_factory=list)