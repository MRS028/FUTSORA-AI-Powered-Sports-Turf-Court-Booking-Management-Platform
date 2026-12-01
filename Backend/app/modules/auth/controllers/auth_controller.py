from fastapi import APIRouter, status

from app.core.dependencies import CurrentUser
from app.modules.auth.dependencies import AuthServiceDep
from app.modules.auth.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.modules.users.models import User
from app.modules.users.schemas.user import UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest, service: AuthServiceDep) -> User:
    return await service.register(data)


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, service: AuthServiceDep) -> TokenResponse:
    return await service.login(data)


@router.get("/me", response_model=UserResponse)
async def me(user: CurrentUser) -> User:
    return user
