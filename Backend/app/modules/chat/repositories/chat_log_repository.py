from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.chat.models import ChatLog


class ChatLogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def add(self, user_id: int, question: str, tools_used: list[str]) -> None:
        self.session.add(ChatLog(user_id=user_id, question=question, tools_used=tools_used))
