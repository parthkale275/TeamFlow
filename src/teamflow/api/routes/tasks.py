from fastapi import APIRouter, Depends, HTTPException, status, Response

from teamflow.api.dependencies import get_task_service
from teamflow.exceptions import TaskNotFoundError, ValidationError
from teamflow.services.task_service import TaskService
from teamflow.api.schemas.task import (
    TaskCreate,
    TaskResponse,
    TaskTitleUpdate,
    TaskStatusUpdate,
)

router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"]
)


@router.get("", response_model=list[TaskResponse])
def get_all_tasks(
    service: TaskService = Depends(get_task_service)
):
    return service.get_all_tasks()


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
    service: TaskService = Depends(get_task_service)
):
    try:
        return service.create_task(
            title=task_data.title,
            description=task_data.description,
            workspace_id=task_data.workspace_id,
            created_by=task_data.created_by
        )
    except ValidationError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error


@router.patch("/{task_id}/title", response_model=TaskResponse)
def update_task_title(
    task_id: int,
    task_data: TaskTitleUpdate,
    service: TaskService = Depends(get_task_service)
):
    try:
        return service.update_task_title(
            task_id,
            task_data.title
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error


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