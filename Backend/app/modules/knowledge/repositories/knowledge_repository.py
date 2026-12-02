"""Database queries for the knowledge chunks."""

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.knowledge.models import KnowledgeChunk


class KnowledgeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def chunks_of(self, source: str) -> list[KnowledgeChunk]:
        statement = (
            select(KnowledgeChunk)
            .where(KnowledgeChunk.source == source)
            .order_by(KnowledgeChunk.chunk_index)
        )
        return list(await self.session.scalars(statement))

    async def all_sources(self) -> list[str]:
        return list(await self.session.scalars(select(KnowledgeChunk.source).distinct()))

    def add(self, chunk: KnowledgeChunk) -> None:
        self.session.add(chunk)

    async def delete_from_index(self, source: str, first_index: int) -> int:
        """Remove the chunks at the end of a document that became shorter."""
        result = await self.session.execute(
            delete(KnowledgeChunk).where(
                KnowledgeChunk.source == source, KnowledgeChunk.chunk_index >= first_index
            )
        )
        return result.rowcount or 0  # type: ignore[attr-defined]

    async def delete_source(self, source: str) -> int:
        return await self.delete_from_index(source, 0)

    async def search(
        self, embedding: list[float], limit: int
    ) -> list[tuple[KnowledgeChunk, float]]:
        """The closest chunks first. Score = 1 - cosine distance."""
        distance = KnowledgeChunk.embedding.cosine_distance(embedding)
        statement = (
            select(KnowledgeChunk, (1 - distance).label("score")).order_by(distance).limit(limit)
        )
        rows = await self.session.execute(statement)
        return [(chunk, float(score)) for chunk, score in rows.all()]
