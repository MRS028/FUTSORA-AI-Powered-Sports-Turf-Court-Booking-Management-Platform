from typing import Annotated

from fastapi import Depends

from app.core.config import get_settings
from app.core.dependencies import DbSession, OptionalUser
from app.core.exceptions import AppError, ForbiddenError
from app.integrations.embeddings.client import EmbeddingClient
from app.integrations.embeddings.exceptions import EmbeddingNotConfiguredError
from app.integrations.embeddings.factory import build_embedding_client
from app.integrations.llm.client import LLMClient
from app.integrations.llm.factory import build_llm_client
from app.modules.app_settings.services.runtime_settings import RuntimeSettings
from app.modules.chat.services.chat_service import ChatService


class AssistantOffError(AppError):
    status_code = 503
    code = "ASSISTANT_OFF"
    default_message = "The assistant is turned off right now"


async def get_runtime_settings(session: DbSession) -> RuntimeSettings:
    return await RuntimeSettings.load(session)


RuntimeSettingsDep = Annotated[RuntimeSettings, Depends(get_runtime_settings)]


def check_assistant_is_on(runtime: RuntimeSettingsDep, user: OptionalUser) -> RuntimeSettings:
    # checked before the LLM client is built, so an admin can switch it off even without a key
    if not runtime.get("assistant_enabled"):
        raise AssistantOffError()
    if user is None and not runtime.get("assistant_guests_allowed"):
        raise ForbiddenError("Please sign in to use the assistant", code="LOGIN_REQUIRED")
    return runtime


def get_llm_client(
    runtime: Annotated[RuntimeSettings, Depends(check_assistant_is_on)],
) -> LLMClient:
    return build_llm_client(get_settings(), runtime.get("assistant_model") or None)


def get_embedding_client() -> EmbeddingClient | None:
    try:
        return build_embedding_client(get_settings())
    except EmbeddingNotConfiguredError:
        return None  # chat chole, shudhu knowledge search ta thake na


def get_chat_service(
    session: DbSession,
    llm: Annotated[LLMClient, Depends(get_llm_client)],
    embedder: Annotated[EmbeddingClient | None, Depends(get_embedding_client)],
    runtime: Annotated[RuntimeSettings, Depends(check_assistant_is_on)],
) -> ChatService:
    return ChatService(session, llm, embedder, runtime)


ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]
