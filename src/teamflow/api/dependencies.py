
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
import jwt

from teamflow.db.session import get_db
from teamflow.repositories.postgres_task_repository import PostgresTaskRepository
from teamflow.repositories.user_repository import UserRepository
from teamflow.services.task_service import TaskService
from teamflow.services.auth_service import AuthService
from teamflow.security import decode_access_token


bearer_scheme = HTTPBearer(auto_error=False)


def get_task_service(db: Session = Depends(get_db)) -> TaskService:
    repository = PostgresTaskRepository(db)
    return TaskService(repository)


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
