from pydantic import BaseModel, Field


class ChatResponse(BaseModel):
    answer: str
    tools_used: list[str] = Field(default_factory=list)
