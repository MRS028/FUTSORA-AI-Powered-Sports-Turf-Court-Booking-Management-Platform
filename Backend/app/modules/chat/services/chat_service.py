"""One chat turn: question, tool calls the model asks for, then the final answer."""

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.integrations.embeddings.client import EmbeddingClient
from app.integrations.llm.client import LLMClient
from app.integrations.llm.schemas import LLMReply, Message, ToolResult
from app.modules.app_settings.services.runtime_settings import RuntimeSettings
from app.modules.chat.repositories.chat_log_repository import ChatLogRepository
from app.modules.chat.schemas.chat import ChatRequest
from app.modules.chat.schemas.reply import BookingProposal, ChatResponse
from app.modules.chat.services.system_prompt import build_system_prompt
from app.modules.chat.services.tool_executor import ToolExecutor
from app.modules.users.models import User

NO_ANSWER = "Sorry, I could not prepare an answer. Please ask again."
MAX_CALLS_PER_ROUND = 5


class ChatService:
    def __init__(
        self,
        session: AsyncSession,
        llm: LLMClient,
        embedder: EmbeddingClient | None = None,
        runtime: RuntimeSettings | None = None,
    ) -> None:
        self.session = session
        self.runtime = runtime or RuntimeSettings({})
        self.llm = llm
        self.embedder = embedder
        self.logs = ChatLogRepository(session)

    async def reply(self, user: User | None, request: ChatRequest) -> ChatResponse:
        now = datetime.now(get_settings().timezone)
        system_prompt = build_system_prompt(now, user.role if user else "guest", request.message)
        extra = str(self.runtime.get("assistant_instructions"))
        if extra:
            # written by an admin, so it is trusted like the rest of the rules
            system_prompt += "\n\nExtra instructions from the venue owner:\n" + extra
        messages = [Message(role=item.role, content=item.content) for item in request.history]
        messages.append(Message(role="user", content=request.message))

        tools = ToolExecutor(self.session, user, self.embedder)
        answer = await self._ask_with_tools(system_prompt, messages, tools)

        used = list(dict.fromkeys(tools.used))
        if user is not None:  # guests are not stored
            self.logs.add(user.id, request.message, used)
        await self.session.commit()
        return ChatResponse(
            answer=answer.text or NO_ANSWER,
            tools_used=used,
            login_required=tools.login_required,
            booking_proposal=BookingProposal(**tools.proposal) if tools.proposal else None,
        )

    async def _ask_with_tools(
        self, system_prompt: str, messages: list[Message], tools: ToolExecutor
    ) -> LLMReply:
        max_rounds = int(self.runtime.get("assistant_max_tool_rounds"))
        for round_number in range(max_rounds + 1):
            reply = await self.llm.generate(system_prompt, messages, tools.specs())
            # shesh bar eo tool chaile ar chalabo na, loop ta sima te thakbe
            if not reply.tool_calls or round_number == max_rounds:
                break

            results = []
            for position, call in enumerate(reply.tool_calls):
                if position < MAX_CALLS_PER_ROUND:
                    result = await tools.execute(call)
                else:
                    result = {"error": "Too many tool calls at once"}
                results.append(ToolResult(call=call, result=result))
            # LLM er uttorer opekkhay database transaction khola rakhbo na
            await self.session.commit()

            messages.append(Message(role="assistant", provider_data=reply.provider_data))
            messages.append(Message(role="tool", tool_results=results))

        if reply.tool_calls:
            return LLMReply()  # unfinished answer, the caller sends the fallback text
        return reply
