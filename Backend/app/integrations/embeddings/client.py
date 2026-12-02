"""The interface of the embedding service. Chat and ingestion only know this."""

from abc import ABC, abstractmethod


class EmbeddingClient(ABC):
    @abstractmethod
    async def embed_passages(self, texts: list[str]) -> list[list[float]]:
        """Vectors for the document chunks we store."""

    @abstractmethod
    async def embed_query(self, text: str) -> list[float]:
        """Vector for a user question."""
