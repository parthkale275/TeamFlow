from fastapi import APIRouter, Depends, HTTPException, status, Response, Query
from teamflow.models.task import TaskStatus
from teamflow.api.dependencies import get_task_service, get_current_user
from teamflow.exceptions import TaskNotFoundError, ValidationError
from teamflow.models.user import User
from teamflow.services.task_service import TaskService
from teamflow.api.schemas.task import (
    TaskCreate,
    TaskResponse,
    TaskTitleUpdate,
    TaskStatusUpdate,
)

router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"],
    dependencies=[Depends(get_current_user)],
)



@router.get("", response_model=list[TaskResponse])
def get_all_tasks(
    task_status: TaskStatus | None = Query(default=None, alias="status"),
    workspace_id: int | None = Query(default=None, gt=0),
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: TaskService = Depends(get_task_service),
):
    return service.get_all_tasks(
        status=task_status,
        workspace_id=workspace_id,
        limit=limit,
        offset=offset,
    )



@router.get("/{task_id}", response_model=TaskResponse)
def get_task(
    task_id: int,
    service: TaskService = Depends(get_task_service)
):
    return service.get_task(task_id)

@router.post(
    "",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED
)
def create_task(
    task_data: TaskCreate,
    service: TaskService = Depends(get_task_service),
    current_user: User = Depends(get_current_user),
):
    return service.create_task(
        title=task_data.title,
        description=task_data.description,
        workspace_id=task_data.workspace_id,
        created_by=current_user.user_id,
    )


@router.patch("/{task_id}/title", response_model=TaskResponse)
def update_task_title(task_id: int, task_data: TaskTitleUpdate, service: TaskService = Depends(get_task_service)):
    return service.update_task_title(task_id, task_data.title)


@router.patch("/{task_id}/status", response_model=TaskResponse)
def update_task_status(
    task_id: int,
    task_data: TaskStatusUpdate,
    service: TaskService = Depends(get_task_service)
):
    return service.update_task_status(
        task_id,
        task_data.status
    )

@router.delete("/{task_id}", status_code=204)
def delete_task(
    task_id: int,
    service: TaskService = Depends(get_task_service)
):
    service.delete_task(task_id)
    return Response(status_code=204)