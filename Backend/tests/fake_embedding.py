"""A fake embedding model for tests: words are hashed into a 384 wide vector.

Texts that share words get a high cosine score, so ranking and thresholds can be tested
without the real model.
"""

import math
import re
import zlib

from app.integrations.embeddings.client import EmbeddingClient
from app.integrations.embeddings.exceptions import EmbeddingUnavailableError
from app.modules.knowledge.models import EMBEDDING_DIMENSION


def vector_of(text: str) -> list[float]:
    vector = [0.0] * EMBEDDING_DIMENSION
    for word in re.findall(r"\w+", text.lower()):
        vector[zlib.crc32(word.encode()) % EMBEDDING_DIMENSION] += 1.0
    length = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / length for value in vector]


class FakeEmbedding(EmbeddingClient):
    def __init__(self) -> None:
        self.passages_embedded = 0
        self.queries: list[str] = []
        self.down = False

    async def embed_passages(self, texts: list[str]) -> list[list[float]]:
        if self.down:
            raise EmbeddingUnavailableError()
        self.passages_embedded += len(texts)
        return [vector_of(text) for text in texts]

    async def embed_query(self, text: str) -> list[float]:
        if self.down:
            raise EmbeddingUnavailableError()
        self.queries.append(text)
        return vector_of(text)
