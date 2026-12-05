
from fastapi import APIRouter, Depends, HTTPException, status

from teamflow.api.dependencies import get_auth_service, get_current_user
from teamflow.api.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from teamflow.config.settings import settings
from teamflow.exceptions import EmailAlreadyRegistered, InvalidCredentials
from teamflow.models.user import User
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
)
def register(
    user_data: RegisterRequest,
    service: AuthService = Depends(get_auth_service),
):
    try:
        return service.register(
            email=user_data.email,
            password=user_data.password,
        )
    except EmailAlreadyRegistered as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.post("/login", response_model=TokenResponse)
def login(
    credentials: LoginRequest,
    service: AuthService = Depends(get_auth_service),
):
    try:
        user = service.login(
            email=credentials.email,
            password=credentials.password,
        )
    except InvalidCredentials as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    token = create_access_token(user.user_id)

    return TokenResponse(
        access_token=token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
