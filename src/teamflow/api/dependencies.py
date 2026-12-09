from functools import lru_cache

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from teamflow.config.settings import settings
from teamflow.db.session import get_db
from teamflow.repositories.postgres_task_repository import PostgresTaskRepository
from teamflow.repositories.user_repository import UserRepository
from teamflow.repositories.workspace_repository import WorkspaceRepository
from teamflow.security import decode_access_token
from teamflow.services.ai_task_parser import GeminiTaskParser
from teamflow.services.ai_task_service import AITaskService
from teamflow.services.auth_service import AuthService
from teamflow.services.task_service import TaskService
from teamflow.services.workspace_service import WorkspaceService

bearer_scheme = HTTPBearer(auto_error=False)


@lru_cache(maxsize=4)
def _get_gemini_task_parser(
    api_key: str,
    model: str,
) -> GeminiTaskParser:
    return GeminiTaskParser(api_key=api_key, model=model)


def get_task_service(db: Session = Depends(get_db)) -> TaskService:
    task_repository = PostgresTaskRepository(db)
    workspace_repository = WorkspaceRepository(db)

    return TaskService(
        task_repository,
        workspace_repository,
    )


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    repository = UserRepository(db)
    return AuthService(repository)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise unauthorized

    try:
        payload = decode_access_token(credentials.credentials)
        subject = payload.get("sub")

        if not isinstance(subject, str):
            raise unauthorized

        user_id = int(subject)

        if user_id <= 0:
            raise unauthorized

    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise unauthorized

    user = UserRepository(db).get_by_id(user_id)

    if user is None:
        raise unauthorized

    return user


def get_workspace_service(
    db: Session = Depends(get_db),
) -> WorkspaceService:
    workspace_repository = WorkspaceRepository(db)
    user_repository = UserRepository(db)

    return WorkspaceService(
        workspace_repository,
        user_repository,
    )


def get_ai_task_service(
    db: Session = Depends(get_db),
) -> AITaskService:
    parser = None

    if settings.GEMINI_API_KEY:
        parser = _get_gemini_task_parser(
            api_key=settings.GEMINI_API_KEY,
            model=settings.GEMINI_MODEL,
        )

    return AITaskService(
        parser=parser,
        workspace_repository=WorkspaceRepository(db),
        user_repository=UserRepository(db),
    )
