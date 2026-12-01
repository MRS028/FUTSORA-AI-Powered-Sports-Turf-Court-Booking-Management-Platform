"""A scripted LLM for tests: it returns prepared replies and remembers what it was sent."""

from collections.abc import Sequence

from app.integrations.llm.client import LLMClient
from app.integrations.llm.exceptions import LLMUnavailableError
from app.integrations.llm.schemas import LLMReply, Message, ToolSpec


class FakeLLM(LLMClient):
    def __init__(self) -> None:
        self.replies: list[LLMReply] = []
        self.calls: list[tuple[str, list[Message], list[ToolSpec]]] = []
        self.down = False

    async def generate(
        self,
        system_prompt: str,
        messages: Sequence[Message],
        tools: Sequence[ToolSpec] = (),
    ) -> LLMReply:
        if self.down:
            raise LLMUnavailableError()
        self.calls.append((system_prompt, list(messages), list(tools)))
        return self.replies.pop(0) if self.replies else LLMReply(text="Demo answer")
