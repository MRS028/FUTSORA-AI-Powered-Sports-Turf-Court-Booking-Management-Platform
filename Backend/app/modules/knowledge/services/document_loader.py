"""Reads the knowledge documents from a folder. Markdown and plain text files are supported."""

from dataclasses import dataclass
from pathlib import Path

SUPPORTED_SUFFIXES = {".md", ".txt"}


@dataclass(frozen=True)
class Document:
    source: str  # file name, shown to the user as the source
    text: str


def load_documents(directory: Path) -> list[Document]:
    if not directory.is_dir():
        raise FileNotFoundError(f"Knowledge folder not found: {directory}")

    documents = []
    for path in sorted(directory.iterdir()):
        if path.suffix.lower() not in SUPPORTED_SUFFIXES or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8").replace("\r\n", "\n").strip()
        if text:
            documents.append(Document(source=path.name, text=text))
    return documents
