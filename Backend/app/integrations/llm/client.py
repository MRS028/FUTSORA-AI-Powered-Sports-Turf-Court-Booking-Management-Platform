"""The interface every LLM provider implements."""

from abc import ABC, abstractmethod
from collections.abc import Sequence

from app.integrations.llm.schemas import LLMReply, Message, ToolSpec


class LLMClient(ABC):
    @abstractmethod
    async def generate(
        self,
        system_prompt: str,
        messages: Sequence[Message],
        tools: Sequence[ToolSpec] = (),
    ) -> LLMReply:
        """Send the conversation and return text and/or tool calls."""
