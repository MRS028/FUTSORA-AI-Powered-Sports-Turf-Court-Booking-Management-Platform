from fastapi import APIRouter, Request, status

from app.core.config import get_settings
from app.core.dependencies import CurrentUser
from app.core.rate_limit import RateLimiterDep, client_ip
from app.modules.auth.dependencies import AuthServiceDep
from app.modules.auth.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.modules.users.models import User
from app.modules.users.schemas.user import UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    data: RegisterRequest, request: Request, limiter: RateLimiterDep, service: AuthServiceDep
) -> User:
    limiter.check(f"register:{client_ip(request)}", get_settings().rate_limit_register, 3600)
    return await service.register(data)


@router.post("/login", response_model=TokenResponse)
async def login(
    data: LoginRequest, request: Request, limiter: RateLimiterDep, service: AuthServiceDep
) -> TokenResponse:
    # password guess thamate: ek IP theke ek email e 5 minute e limit
    key = f"login:{client_ip(request)}:{data.email.lower()}"
    limiter.check(key, get_settings().rate_limit_login, 300)
    return await service.login(data)


@router.get("/me", response_model=UserResponse)
async def me(user: CurrentUser) -> User:
    return user
