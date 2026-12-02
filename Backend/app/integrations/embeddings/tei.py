"""Client for Hugging Face text-embeddings-inference, the embedding container in Compose."""

import logging

import httpx

from app.integrations.embeddings.client import EmbeddingClient
from app.integrations.embeddings.exceptions import EmbeddingUnavailableError

logger = logging.getLogger(__name__)

# 8 chunks of at most 512 tokens fit in the service limit (--max-batch-tokens 4096)
BATCH_SIZE = 8


class TeiEmbeddingClient(EmbeddingClient):
    def __init__(
        self,
        base_url: str,
        model: str,
        dimension: int,
        timeout: float = 30,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.dimension = dimension
        self.timeout = timeout
        self.transport = transport
        # e5 model e text er age "query: " ba "passage: " lage, na hole result kharap hoy
        self.is_e5 = "e5" in model.lower()

    async def embed_passages(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), BATCH_SIZE):
            batch = [self._prefix("passage", text) for text in texts[start : start + BATCH_SIZE]]
            vectors.extend(await self._embed(batch))
        return vectors

    async def embed_query(self, text: str) -> list[float]:
        return (await self._embed([self._prefix("query", text)]))[0]

    def _prefix(self, kind: str, text: str) -> str:
        return f"{kind}: {text}" if self.is_e5 else text

    async def _embed(self, inputs: list[str]) -> list[list[float]]:
        body = {"inputs": inputs, "normalize": True, "truncate": True}
        try:
            async with httpx.AsyncClient(timeout=self.timeout, transport=self.transport) as client:
                response = await client.post(f"{self.base_url}/embed", json=body)
            response.raise_for_status()
            vectors = response.json()
        except (httpx.HTTPError, ValueError) as error:
            logger.warning("Embedding request failed: %s", type(error).__name__)
            raise EmbeddingUnavailableError() from None

        valid = (
            isinstance(vectors, list)
            and len(vectors) == len(inputs)
            and all(isinstance(item, list) and len(item) == self.dimension for item in vectors)
        )
        if not valid:
            # model ba dimension bhul hole database e dhukanor age dhori
            logger.error("Embedding service returned an unexpected shape")
            raise EmbeddingUnavailableError()
        return vectors
