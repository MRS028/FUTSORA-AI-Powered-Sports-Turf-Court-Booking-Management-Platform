"""Builds the embedding client from the settings."""

from app.core.config import Settings
from app.integrations.embeddings.client import EmbeddingClient
from app.integrations.embeddings.exceptions import EmbeddingNotConfiguredError
from app.integrations.embeddings.tei import TeiEmbeddingClient
from app.modules.knowledge.models import EMBEDDING_DIMENSION


def build_embedding_client(settings: Settings) -> EmbeddingClient:
    if not (settings.embedding_service_url and settings.embedding_model):
        raise EmbeddingNotConfiguredError()
    # database column er size r model er size milte hobe
    if settings.embedding_dimension != EMBEDDING_DIMENSION:
        raise EmbeddingNotConfiguredError(
            f"EMBEDDING_DIMENSION must be {EMBEDDING_DIMENSION}, the size of the database column"
        )
    return TeiEmbeddingClient(
        base_url=settings.embedding_service_url,
        model=settings.embedding_model,
        dimension=settings.embedding_dimension,
    )
