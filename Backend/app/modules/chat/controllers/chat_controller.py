from fastapi import APIRouter, Request

from app.core.config import get_settings
from app.core.dependencies import OptionalUser
from app.core.rate_limit import RateLimiterDep, client_ip
from app.modules.chat.dependencies import ChatServiceDep
from app.modules.chat.schemas.chat import ChatRequest
from app.modules.chat.schemas.reply import ChatResponse

router = APIRouter(prefix="/chat", tags=["assistant"])


@router.post("", response_model=ChatResponse)
async def chat(
    data: ChatRequest,
    request: Request,
    user: OptionalUser,
    limiter: RateLimiterDep,
    service: ChatServiceDep,
) -> ChatResponse:
    # Anyone can ask for information. Booking needs a login, the assistant only asks for it.
    # Every question costs money, so the limit is per user, or per IP for a guest.
    who = f"user:{user.id}" if user else f"ip:{client_ip(request)}"
    await limiter.check(f"chat:{who}", get_settings().rate_limit_chat, 60)
    return await service.reply(user, data)
