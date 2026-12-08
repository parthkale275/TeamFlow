
from fastapi import APIRouter, Depends, status

from teamflow.api.dependencies import get_auth_service, get_current_user
from teamflow.api.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from teamflow.config.settings import settings
from teamflow.models.user import User
from teamflow.rate_limit import rate_limit
from teamflow.security import create_access_token
from teamflow.services.auth_service import AuthService

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("register", 5, 60))],
)
def register(
    user_data: RegisterRequest,
    service: AuthService = Depends(get_auth_service),
):
    return service.register(
        email=user_data.email,
        password=user_data.password,
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(rate_limit("login", 10, 60))],
)
def login(
    credentials: LoginRequest,
    service: AuthService = Depends(get_auth_service),
):
    user = service.login(
        email=credentials.email,
        password=credentials.password,
    )

    token = create_access_token(user.user_id)

    return TokenResponse(
        access_token=token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
