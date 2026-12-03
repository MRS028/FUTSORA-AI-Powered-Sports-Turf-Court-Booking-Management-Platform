from typing import Any

from pydantic import BaseModel, Field

from app.core.schemas import RequestModel


class SettingResponse(BaseModel):
    key: str
    group: str
    label: str
    description: str
    kind: str
    value: Any
    default: Any
    is_default: bool
    minimum: float | None = None
    maximum: float | None = None
    max_length: int | None = None


class SettingsUpdate(RequestModel):
    # key -> new value; null puts the default back
    values: dict[str, Any] = Field(min_length=1, max_length=20)


class SystemStatus(BaseModel):
    """Which parts are set up. Only yes/no and public names, never a key or a password."""

    environment: str
    llm_provider: str | None
    llm_configured: bool
    embedding_configured: bool
    email_configured: bool
    payments_configured: bool
    payments_mode: str
    storage_configured: bool
    frontend_url: str | None
