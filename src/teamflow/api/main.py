from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from teamflow.api.routes.ai import router as ai_router
from teamflow.api.routes.auth import router as auth_router
from teamflow.api.routes.tasks import router as tasks_router
from teamflow.api.routes.workspaces import router as workspaces_router
from teamflow.db.session import get_db
from teamflow.exceptions import (
    AlreadyAMember,
    EmailAlreadyRegistered,
    InvalidCredentials,
    NotAWorkspaceMember,
    PermissionDenied,
    StorageError,
    TaskNotFoundError,
    UserNotFoundError,
    ValidationError,
    WorkspaceNotFoundError,
)

app = FastAPI(
    title="TeamFlow API",
    description="A collaborative team task management API",
    version="0.1.0",
)


@app.exception_handler(TaskNotFoundError)
async def task_not_found_handler(request: Request, exc: TaskNotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(WorkspaceNotFoundError)
async def workspace_not_found_handler(request: Request, exc: WorkspaceNotFoundError):
    return JSONResponse(status_code=404, content={"detail": "Workspace not found"})


@app.exception_handler(NotAWorkspaceMember)
async def not_a_member_handler(request: Request, exc: NotAWorkspaceMember):
    return JSONResponse(status_code=404, content={"detail": "Workspace not found"})


@app.exception_handler(UserNotFoundError)
async def user_not_found_handler(request: Request, exc: UserNotFoundError):
    return JSONResponse(status_code=404, content={"detail": "User not found"})


@app.exception_handler(PermissionDenied)
async def permission_denied_handler(request: Request, exc: PermissionDenied):
    return JSONResponse(status_code=403, content={"detail": "Permission denied"})


@app.exception_handler(AlreadyAMember)
async def already_member_handler(request: Request, exc: AlreadyAMember):
    return JSONResponse(
        status_code=409,
        content={"detail": "User is already a member of this workspace"},
    )


@app.exception_handler(ValidationError)
async def validation_error_handler(request: Request, exc: ValidationError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(StorageError)
async def storage_error_handler(request: Request, exc: StorageError):
    return JSONResponse(status_code=503, content={"detail": "Storage unavailable"})


@app.exception_handler(EmailAlreadyRegistered)
async def email_already_registered_handler(
    request: Request,
    exc: EmailAlreadyRegistered,
):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(InvalidCredentials)
async def invalid_credentials_handler(
    request: Request,
    exc: InvalidCredentials,
):
    return JSONResponse(
        status_code=401,
        content={"detail": "Invalid email or password"},
        headers={"WWW-Authenticate": "Bearer"},
    )


@app.get("/", tags=["Health"])
def health_check():
    return {
        "message": "TeamFlow API is running",
        "status": "healthy",
    }


@app.get("/health/ready", tags=["Health"])
def readiness_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        ) from None

    return {
        "status": "ready",
        "database": "connected",
    }


app.include_router(tasks_router)
app.include_router(auth_router)
app.include_router(workspaces_router)
app.include_router(ai_router)