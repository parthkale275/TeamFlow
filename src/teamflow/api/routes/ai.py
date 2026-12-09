from fastapi import APIRouter, Depends, HTTPException, status

from teamflow.api.dependencies import (
    get_ai_task_service,
    get_current_user,
)
from teamflow.api.schemas.ai import (
    AITaskDraftResponse,
    AITaskParseRequest,
)
from teamflow.models.user import User
from teamflow.rate_limit import rate_limit
from teamflow.services.ai_task_parser import AIServiceError
from teamflow.services.ai_task_service import AITaskService

router = APIRouter(
    prefix="/workspaces",
    tags=["AI Task Parsing"],
    dependencies=[Depends(get_current_user)],
)


@router.post(
    "/{workspace_id}/tasks/parse",
    response_model=AITaskDraftResponse,
    dependencies=[
        Depends(
            rate_limit(
                "ai_parse",
                10,
                60,
                key_dependency=get_current_user,
                key_builder=lambda user: user.user_id,
            )
        )
    ],
)
def parse_task(
    workspace_id: int,
    request: AITaskParseRequest,
    service: AITaskService = Depends(get_ai_task_service),
    current_user: User = Depends(get_current_user),
):
    try:
        draft = service.parse_task(
            text=request.text,
            workspace_id=workspace_id,
            user_id=current_user.user_id,
            timezone=request.timezone,
        )

        return AITaskDraftResponse(
            title=draft.title,
            description=draft.description,
            assignee_id=draft.assignee_id,
            due_date=draft.due_date,
            warnings=draft.warnings,
        )
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
