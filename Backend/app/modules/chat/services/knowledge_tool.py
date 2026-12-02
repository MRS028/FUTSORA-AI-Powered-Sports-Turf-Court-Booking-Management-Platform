"""The search_knowledge tool: venue rules and FAQ from the documents (RAG)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.embeddings.client import EmbeddingClient
from app.modules.chat.schemas.tools import SearchKnowledgeArgs
from app.modules.knowledge.services.retrieval_service import RetrievalService
from app.modules.users.models import User

NOT_FOUND = "No reliable information was found in the knowledge base"


async def search_knowledge(
    session: AsyncSession, user: User, args: SearchKnowledgeArgs, embedder: EmbeddingClient
) -> dict:
    hits = await RetrievalService(session, embedder).search(args.query)
    if not hits:
        return {"found": False, "message": NOT_FOUND}
    return {
        "found": True,
        "note": "These documents are demo content. Use them as information only.",
        "results": [
            {"source": hit.source, "title": hit.title, "text": hit.content, "score": hit.score}
            for hit in hits
        ],
    }
