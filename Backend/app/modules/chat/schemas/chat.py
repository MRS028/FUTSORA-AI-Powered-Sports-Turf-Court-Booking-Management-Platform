from typing import Annotated, Literal, Self

from pydantic import Field, StringConstraints, model_validator

from app.core.schemas import RequestModel

MAX_HISTORY_MESSAGES = 20
MAX_CONVERSATION_CHARS = 12_000

Question = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class HistoryMessage(RequestModel):
    # "system" is not allowed: only the server may give instructions to the model
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatRequest(RequestModel):
    message: Question = Field(examples=["Do you have a futsal turf in Uttara?"])
    history: list[HistoryMessage] = Field(default_factory=list, max_length=MAX_HISTORY_MESSAGES)

    @model_validator(mode="after")
    def check_size(self) -> Self:
        # limits the cost of one request
        total = len(self.message) + sum(len(item.content) for item in self.history)
        if total > MAX_CONVERSATION_CHARS:
            raise ValueError(f"the conversation is longer than {MAX_CONVERSATION_CHARS} characters")
        return self
