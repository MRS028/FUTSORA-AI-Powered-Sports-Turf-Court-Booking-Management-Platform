"""Provider independent shapes. The chat service only knows these, not Gemini's JSON."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class ToolSpec(BaseModel):
    """A tool the model may ask us to run."""

    name: str
    description: str
    parameters: dict[str, Any]  # JSON schema of the arguments


class ToolCall(BaseModel):
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    id: str | None = None


class ToolResult(BaseModel):
    call: ToolCall
    result: dict[str, Any]


class Message(BaseModel):
    # "tool" carries the results of the tools back to the model
    role: Literal["user", "assistant", "tool"]
    content: str = ""
    tool_results: list[ToolResult] = Field(default_factory=list)
    # the provider's original answer, sent back unchanged in the next request
    provider_data: Any = None


class LLMReply(BaseModel):
    text: str = ""
    tool_calls: list[ToolCall] = Field(default_factory=list)
    provider_data: Any = None
