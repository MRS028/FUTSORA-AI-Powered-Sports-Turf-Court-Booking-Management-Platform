"""One chat turn: system prompt, previous messages, new question, answer."""

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.integrations.llm.client import LLMClient
from app.integrations.llm.schemas import Message
from app.modules.chat.repositories.chat_log_repository import ChatLogRepository
from app.modules.chat.schemas.chat import ChatRequest
from app.modules.chat.schemas.reply import ChatResponse
from app.modules.chat.services.system_prompt import build_system_prompt
from app.modules.users.models import User

NO_ANSWER = "Sorry, I could not prepare an answer. Please ask again."


class ChatService:
    def __init__(self, session: AsyncSession, llm: LLMClient) -> None:
        self.session = session
        self.llm = llm
        self.logs = ChatLogRepository(session)

    async def reply(self, user: User, request: ChatRequest) -> ChatResponse:
        now = datetime.now(get_settings().timezone)
        system_prompt = build_system_prompt(now, user.role, request.message)
        messages = [Message(role=item.role, content=item.content) for item in request.history]
        messages.append(Message(role="user", content=request.message))

        answer = await self.llm.generate(system_prompt, messages)

        self.logs.add(user.id, request.message, [])
        await self.session.commit()
        return ChatResponse(answer=answer.text or NO_ANSWER)
