from fastapi import APIRouter, BackgroundTasks, Request, status

from app.core.config import get_settings
from app.core.dependencies import CurrentUser
from app.core.rate_limit import RateLimiterDep, client_ip
from app.modules.auth.dependencies import AuthServiceDep
from app.modules.auth.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    MessageResponse,
    ProfileUpdate,
    RegisterRequest,
    ResendVerificationRequest,
    TokenResponse,
    VerifyEmailRequest,
)
from app.modules.auth.services.email_flow import send_verification_email
from app.modules.users.models import User
from app.modules.users.schemas.user import UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    data: RegisterRequest,
    request: Request,
    limiter: RateLimiterDep,
    service: AuthServiceDep,
    background: BackgroundTasks,
) -> User:
    await limiter.check(f"register:{client_ip(request)}", get_settings().rate_limit_register, 3600)
    user = await service.register(data)
    # the mail is sent after the response, so a slow mail server does not slow registration
    background.add_task(send_verification_email, user.id, user.email, user.name)
    return user


@router.post("/login", response_model=TokenResponse)
async def login(
    data: LoginRequest, request: Request, limiter: RateLimiterDep, service: AuthServiceDep
) -> TokenResponse:
    # password guess thamate: ek IP theke ek email e 5 minute e limit
    key = f"login:{client_ip(request)}:{data.email.lower()}"
    await limiter.check(key, get_settings().rate_limit_login, 300)
    return await service.login(data)


@router.get("/me", response_model=UserResponse)
async def me(user: CurrentUser) -> User:
    return user


@router.patch("/me", response_model=UserResponse)
async def update_me(data: ProfileUpdate, user: CurrentUser, service: AuthServiceDep) -> User:
    return await service.update_profile(user, data)


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    data: ChangePasswordRequest,
    user: CurrentUser,
    limiter: RateLimiterDep,
    service: AuthServiceDep,
) -> MessageResponse:
    # someone with a stolen token must not be able to guess the current password
    await limiter.check(f"password:{user.id}", 5, 300)
    await service.change_password(user, data)
    return MessageResponse(message="Your password is changed.")


@router.post("/verify-email", response_model=MessageResponse)
async def verify_email(data: VerifyEmailRequest, service: AuthServiceDep) -> MessageResponse:
    await service.verify_email(data.token)
    return MessageResponse(message="Your email is confirmed. You can log in now.")


@router.post(
    "/resend-verification", response_model=MessageResponse, status_code=status.HTTP_202_ACCEPTED
)
async def resend_verification(
    data: ResendVerificationRequest,
    request: Request,
    limiter: RateLimiterDep,
    service: AuthServiceDep,
    background: BackgroundTasks,
) -> MessageResponse:
    # 3 mails an hour for one email from one IP, so this cannot be used to spam someone
    await limiter.check(f"resend:{client_ip(request)}:{data.email}", 3, 3600)
    user = await service.find_unverified(data.email)
    if user is not None:
        background.add_task(send_verification_email, user.id, user.email, user.name)
    # same answer whether or not the email exists
    return MessageResponse(message="If this email needs confirming, we sent a new link.")
