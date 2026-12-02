"""Documents -> chunks -> embeddings -> database. Safe to run again and again."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.embeddings.client import EmbeddingClient
from app.modules.knowledge.models import KnowledgeChunk
from app.modules.knowledge.repositories.knowledge_repository import KnowledgeRepository
from app.modules.knowledge.schemas.knowledge import IngestReport
from app.modules.knowledge.services.chunker import document_title, split_document
from app.modules.knowledge.services.document_loader import Document


class IngestionService:
    def __init__(self, session: AsyncSession, embedder: EmbeddingClient) -> None:
        self.session = session
        self.embedder = embedder
        self.chunks = KnowledgeRepository(session)

    async def ingest(self, documents: list[Document]) -> IngestReport:
        report = IngestReport()
        for document in documents:
            await self._ingest_one(document, report)

        # je file ar nai tar chunk o muche dei
        current = {document.source for document in documents}
        for source in await self.chunks.all_sources():
            if source not in current:
                report.removed += await self.chunks.delete_source(source)

        await self.session.commit()
        return report

    async def _ingest_one(self, document: Document, report: IngestReport) -> None:
        title = document_title(document.text, document.source)
        new_texts = split_document(document.text, title)
        old = {chunk.chunk_index: chunk for chunk in await self.chunks.chunks_of(document.source)}

        # shudhu bodlano ba notun chunk er embedding banai
        changed = [i for i, text in enumerate(new_texts) if i not in old or old[i].content != text]
        report.unchanged += len(new_texts) - len(changed)
        vectors = await self.embedder.embed_passages([new_texts[i] for i in changed])

        for index, vector in zip(changed, vectors, strict=True):
            if index in old:
                old[index].title = title
                old[index].content = new_texts[index]
                old[index].embedding = vector
                report.updated += 1
            else:
                self.chunks.add(
                    KnowledgeChunk(
                        source=document.source,
                        title=title,
                        chunk_index=index,
                        content=new_texts[index],
                        embedding=vector,
                    )
                )
                report.added += 1

        report.removed += await self.chunks.delete_from_index(document.source, len(new_texts))
