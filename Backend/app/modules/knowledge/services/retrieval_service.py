"""Finds the chunks that answer a question."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.integrations.embeddings.client import EmbeddingClient
from app.modules.app_settings.services.runtime_settings import RuntimeSettings
from app.modules.knowledge.repositories.knowledge_repository import KnowledgeRepository
from app.modules.knowledge.schemas.knowledge import KnowledgeHit


class RetrievalService:
    def __init__(self, session: AsyncSession, embedder: EmbeddingClient) -> None:
        self.session = session
        self.embedder = embedder
        self.chunks = KnowledgeRepository(session)

    async def search(self, question: str) -> list[KnowledgeHit]:
        settings = get_settings()
        # the admin can change the threshold in the settings page
        min_score = float((await RuntimeSettings.load(self.session)).get("knowledge_min_score"))
        vector = await self.embedder.embed_query(question)
        found = await self.chunks.search(vector, settings.knowledge_top_k)
        # threshold er niche hole "pawa jay ni", tai shudhu dhoribhabe milte jaoa chunk dei
        return [
            KnowledgeHit(
                source=chunk.source, title=chunk.title, content=chunk.content, score=round(score, 3)
            )
            for chunk, score in found
            if score >= min_score
        ]
