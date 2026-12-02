from fastapi import APIRouter

from app.core.config import get_settings
from app.core.dependencies import CurrentUser
from app.core.rate_limit import RateLimiterDep
from app.modules.chat.dependencies import ChatServiceDep
from app.modules.chat.schemas.chat import ChatRequest
from app.modules.chat.schemas.reply import ChatResponse

router = APIRouter(prefix="/chat", tags=["assistant"])


@router.post("", response_model=ChatResponse)
async def chat(
    data: ChatRequest, user: CurrentUser, limiter: RateLimiterDep, service: ChatServiceDep
) -> ChatResponse:
    # protita prosne LLM er khoroch, tai user pichu limit
    limiter.check(f"chat:{user.id}", get_settings().rate_limit_chat, 60)
    return await service.reply(user, data)
