"""Ingestion and search against the real test database. Only the embedding model is fake."""

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.modules.knowledge.models import KnowledgeChunk
from app.modules.knowledge.services.document_loader import Document
from app.modules.knowledge.services.ingestion_service import IngestionService
from app.modules.knowledge.services.retrieval_service import RetrievalService
from tests.fake_embedding import FakeEmbedding

PARKING = Document(
    "parking.md",
    "# DEMO: Parking\n\n## Cars\n\nFree car parking is available.\n\n"
    "## Bikes\n\nBike parking is available near the gate.",
)
REFUND = Document(
    "refund.md", "# DEMO: Refund\n\n## Amount\n\nEighty percent of the advance is refunded."
)


@pytest.fixture
def embedder() -> FakeEmbedding:
    return FakeEmbedding()


@pytest.fixture(autouse=True)
def lenient_threshold(monkeypatch):
    # the fake model scores lower than the real one
    monkeypatch.setattr(get_settings(), "knowledge_min_score", 0.3)


async def ingest(session_factory, embedder, *documents):
    async with session_factory() as session:
        return await IngestionService(session, embedder).ingest(list(documents))


async def stored(session_factory) -> list[tuple[str, int]]:
    async with session_factory() as session:
        rows = await session.execute(
            select(KnowledgeChunk.source, KnowledgeChunk.chunk_index).order_by(
                KnowledgeChunk.source, KnowledgeChunk.chunk_index
            )
        )
        return [tuple(row) for row in rows.all()]


async def test_ingest_stores_chunks_with_their_source(session_factory, embedder):
    report = await ingest(session_factory, embedder, PARKING, REFUND)

    assert report.added == 3
    assert await stored(session_factory) == [("parking.md", 0), ("parking.md", 1), ("refund.md", 0)]
    async with session_factory() as session:
        chunk = (await session.scalars(select(KnowledgeChunk).limit(1))).one()
    assert chunk.title in ("DEMO: Parking", "DEMO: Refund")
    assert chunk.content.startswith(chunk.title)


async def test_ingesting_again_changes_nothing_and_embeds_nothing(session_factory, embedder):
    await ingest(session_factory, embedder, PARKING, REFUND)
    embedded_before = embedder.passages_embedded

    report = await ingest(session_factory, embedder, PARKING, REFUND)

    assert (report.added, report.updated, report.removed, report.unchanged) == (0, 0, 0, 3)
    assert embedder.passages_embedded == embedded_before
    assert len(await stored(session_factory)) == 3


async def test_only_the_changed_chunk_is_embedded_again(session_factory, embedder):
    await ingest(session_factory, embedder, PARKING)
    embedded_before = embedder.passages_embedded
    changed = Document(PARKING.source, PARKING.text.replace("near the gate", "behind the gate"))

    report = await ingest(session_factory, embedder, changed)

    assert (report.updated, report.unchanged) == (1, 1)
    assert embedder.passages_embedded == embedded_before + 1
    async with session_factory() as session:
        contents = list(await session.scalars(select(KnowledgeChunk.content)))
    assert any("behind the gate" in content for content in contents)


async def test_shorter_and_deleted_documents_are_cleaned_up(session_factory, embedder):
    await ingest(session_factory, embedder, PARKING, REFUND)
    shorter = Document(
        PARKING.source, "# DEMO: Parking\n\n## Cars\n\nFree car parking is available."
    )

    report = await ingest(session_factory, embedder, shorter)  # refund.md is gone too

    assert report.removed == 2
    assert await stored(session_factory) == [("parking.md", 0)]


async def test_search_finds_the_best_chunk_and_names_the_source(session_factory, embedder):
    await ingest(session_factory, embedder, PARKING, REFUND)

    async with session_factory() as session:
        hits = await RetrievalService(session, embedder).search(
            "how much of the advance is refunded"
        )

    assert hits[0].source == "refund.md"
    assert hits[0].title == "DEMO: Refund"
    assert 0.3 <= hits[0].score <= 1


async def test_nothing_is_returned_when_no_chunk_is_close_enough(session_factory, embedder):
    await ingest(session_factory, embedder, PARKING, REFUND)

    async with session_factory() as session:
        hits = await RetrievalService(session, embedder).search("quantum chromodynamics lecture")

    assert hits == []


async def test_search_returns_at_most_top_k_chunks(session_factory, embedder, monkeypatch):
    many = Document(
        "many.md", "# DEMO: Many\n\n" + "\n\n".join(f"## S{n}\n\nparking {n}" for n in range(8))
    )
    await ingest(session_factory, embedder, many)
    monkeypatch.setattr(get_settings(), "knowledge_top_k", 3)

    async with session_factory() as session:
        hits = await RetrievalService(session, embedder).search("parking")

    assert len(hits) == 3
