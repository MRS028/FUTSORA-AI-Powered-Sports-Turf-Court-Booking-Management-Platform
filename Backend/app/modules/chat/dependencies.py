from typing import Annotated

from fastapi import Depends

from app.core.config import get_settings
from app.core.dependencies import DbSession
from app.integrations.embeddings.client import EmbeddingClient
from app.integrations.embeddings.exceptions import EmbeddingNotConfiguredError
from app.integrations.embeddings.factory import build_embedding_client
from app.integrations.llm.client import LLMClient
from app.integrations.llm.factory import build_llm_client
from app.modules.chat.services.chat_service import ChatService


def get_llm_client() -> LLMClient:
    return build_llm_client(get_settings())


def get_embedding_client() -> EmbeddingClient | None:
    try:
        return build_embedding_client(get_settings())
    except EmbeddingNotConfiguredError:
        return None  # chat chole, shudhu knowledge search ta thake na


def get_chat_service(
    session: DbSession,
    llm: Annotated[LLMClient, Depends(get_llm_client)],
    embedder: Annotated[EmbeddingClient | None, Depends(get_embedding_client)],
) -> ChatService:
    return ChatService(session, llm, embedder)


ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]
