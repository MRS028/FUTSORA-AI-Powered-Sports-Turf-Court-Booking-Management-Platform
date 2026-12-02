"""Load the knowledge documents into the database (RAG).

Safe to run many times: unchanged chunks are skipped, changed ones are embedded again and
documents that were deleted from the folder are removed from the database.

Run from the repository root, with the embedding service up (`docker compose up -d`):
    uv run --directory Backend python -m scripts.ingest
    uv run --directory Backend python -m scripts.ingest --directory path/to/documents
"""

import argparse
import asyncio
import sys
from pathlib import Path

from app.core.config import get_settings
from app.core.database import close_database, get_session_factory
from app.core.exceptions import AppError
from app.integrations.embeddings.factory import build_embedding_client
from app.models import Base  # noqa: F401  (loads all models before the first query)
from app.modules.knowledge.services.document_loader import load_documents
from app.modules.knowledge.services.ingestion_service import IngestionService

DEFAULT_DIRECTORY = Path(__file__).resolve().parents[2] / "knowledge"


async def main() -> int:
    parser = argparse.ArgumentParser(description="Load knowledge documents for the assistant.")
    parser.add_argument("--directory", type=Path, default=DEFAULT_DIRECTORY)
    arguments = parser.parse_args()

    try:
        documents = load_documents(arguments.directory)
        if not documents:
            print(f"No .md or .txt documents in {arguments.directory}")
            return 1
        embedder = build_embedding_client(get_settings())
        async with get_session_factory()() as session:
            report = await IngestionService(session, embedder).ingest(documents)
    except (AppError, FileNotFoundError) as error:
        print(f"Ingest failed: {error}")
        return 1
    finally:
        await close_database()

    print(f"{len(documents)} documents read from {arguments.directory}")
    print(
        f"chunks: {report.added} added, {report.updated} updated, "
        f"{report.unchanged} unchanged, {report.removed} removed"
    )
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
