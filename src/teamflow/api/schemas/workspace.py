
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from teamflow.models.workspace import WorkspaceRole


class WorkspaceCreate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    name: str = Field(min_length=1, max_length=100)


class WorkspaceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    workspace_id: int
    name: str
    created_by: int
    created_at: datetime


class AddMemberRequest(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    email: str = Field(min_length=3, max_length=254)
    role: WorkspaceRole = WorkspaceRole.MEMBER


class MembershipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    membership_id: int
    workspace_id: int
    user_id: int
    role: WorkspaceRole
    created_at: datetime


class UpdateMemberRoleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: WorkspaceRole
