from fastapi import APIRouter

from app.core.dependencies import CurrentUser
from app.modules.chat.dependencies import ChatServiceDep
from app.modules.chat.schemas.chat import ChatRequest
from app.modules.chat.schemas.reply import ChatResponse

router = APIRouter(prefix="/chat", tags=["assistant"])


@router.post("", response_model=ChatResponse)
async def chat(data: ChatRequest, user: CurrentUser, service: ChatServiceDep) -> ChatResponse:
    return await service.reply(user, data)
