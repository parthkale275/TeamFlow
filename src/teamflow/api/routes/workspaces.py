
from fastapi import APIRouter, Depends, Response, status

from teamflow.api.dependencies import (
    get_current_user,
    get_workspace_service,
)
from teamflow.api.schemas.workspace import (
    AddMemberRequest,
    MembershipResponse,
    UpdateMemberRoleRequest,
    WorkspaceCreate,
    WorkspaceResponse,
)
from teamflow.models.user import User
from teamflow.services.workspace_service import WorkspaceService


router = APIRouter(
    prefix="/workspaces",
    tags=["Workspaces"],
    dependencies=[Depends(get_current_user)],
)


@router.post(
    "",
    response_model=WorkspaceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_workspace(
    workspace_data: WorkspaceCreate,
    service: WorkspaceService = Depends(get_workspace_service),
    current_user: User = Depends(get_current_user),
):
    return service.create_workspace(
        name=workspace_data.name,
        user_id=current_user.user_id,
    )


@router.get(
    "",
    response_model=list[WorkspaceResponse],
)
def list_workspaces(
    service: WorkspaceService = Depends(get_workspace_service),
    current_user: User = Depends(get_current_user),
):
    return service.list_workspaces(current_user.user_id)


@router.get(
    "/{workspace_id}",
    response_model=WorkspaceResponse,
)
def get_workspace(
    workspace_id: int,
    service: WorkspaceService = Depends(get_workspace_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_workspace(
        workspace_id,
        current_user.user_id,
    )


@router.delete(
    "/{workspace_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_workspace(
    workspace_id: int,
    service: WorkspaceService = Depends(get_workspace_service),
    current_user: User = Depends(get_current_user),
):
    service.delete_workspace(
        workspace_id,
        current_user.user_id,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{workspace_id}/members",
    response_model=MembershipResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    workspace_id: int,
    member_data: AddMemberRequest,
    service: WorkspaceService = Depends(get_workspace_service),
    current_user: User = Depends(get_current_user),
):
    return service.add_member(
        workspace_id=workspace_id,
        actor_id=current_user.user_id,
        email=member_data.email,
        role=member_data.role,
    )


@router.get(
    "/{workspace_id}/members",
    response_model=list[MembershipResponse],
)
def list_members(
    workspace_id: int,
    service: WorkspaceService = Depends(get_workspace_service),
    current_user: User = Depends(get_current_user),
):
    return service.list_members(
        workspace_id,
        current_user.user_id,
    )


@router.patch(
    "/{workspace_id}/members/{user_id}",
    response_model=MembershipResponse,
)
def update_member_role(
    workspace_id: int,
    user_id: int,
    role_data: UpdateMemberRoleRequest,
    service: WorkspaceService = Depends(get_workspace_service),
    current_user: User = Depends(get_current_user),
):
    return service.update_member_role(
        workspace_id=workspace_id,
        actor_id=current_user.user_id,
        target_user_id=user_id,
        new_role=role_data.role,
    )


@router.delete(
    "/{workspace_id}/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_member(
    workspace_id: int,
    user_id: int,
    service: WorkspaceService = Depends(get_workspace_service),
    current_user: User = Depends(get_current_user),
):
    service.remove_member(
        workspace_id=workspace_id,
        actor_id=current_user.user_id,
        target_user_id=user_id,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
