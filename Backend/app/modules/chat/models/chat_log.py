"""History of questions asked to the assistant."""

from sqlalchemy import ForeignKey, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.model_utils import CreatedAtMixin


class ChatLog(CreatedAtMixin, Base):
    __tablename__ = "chat_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    question: Mapped[str] = mapped_column(Text)
    tools_used: Mapped[list[str]] = mapped_column(JSONB, server_default=text("'[]'::jsonb"))
