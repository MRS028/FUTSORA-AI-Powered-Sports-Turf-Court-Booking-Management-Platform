from pathlib import Path

import pytest

from app.modules.knowledge.services.chunker import (
    MAX_CHUNK_CHARS,
    document_title,
    split_document,
)
from app.modules.knowledge.services.document_loader import load_documents

TEXT = """# DEMO: Rules

> demo note

## Shoes

Wear flat shoes.

## Water

Bring water."""


def test_title_comes_from_the_first_heading():
    assert document_title(TEXT, "rules.md") == "DEMO: Rules"
    assert document_title("no heading here", "rules.md") == "rules.md"


def test_each_section_is_a_chunk_that_starts_with_the_title():
    chunks = split_document(TEXT, "DEMO: Rules")

    assert len(chunks) == 3
    assert all(chunk.startswith("DEMO: Rules\n") for chunk in chunks)
    assert "demo note" in chunks[0]
    assert "Wear flat shoes." in chunks[1]
    assert "# DEMO: Rules" not in chunks[0]  # title is not repeated twice


def test_long_section_is_split_without_cutting_a_paragraph():
    paragraphs = [f"Paragraph {number}. " + "word " * 60 for number in range(6)]
    text = "# Long\n\n## Section\n\n" + "\n\n".join(paragraphs)

    chunks = split_document(text, "Long")

    assert len(chunks) > 1
    assert all(len(chunk) <= MAX_CHUNK_CHARS + len("Long\n") for chunk in chunks)
    assert "".join(chunks).count("Paragraph") == 6


def test_a_title_only_document_has_no_chunks():
    assert split_document("# Only a title", "Only a title") == []


def test_loader_reads_supported_files_only(tmp_path: Path):
    (tmp_path / "b.md").write_text("# B\r\n\r\ntext", encoding="utf-8")
    (tmp_path / "a.txt").write_text("plain text", encoding="utf-8")
    (tmp_path / "image.png").write_bytes(b"not text")
    (tmp_path / "empty.md").write_text("  \n", encoding="utf-8")

    documents = load_documents(tmp_path)

    assert [document.source for document in documents] == ["a.txt", "b.md"]
    assert "\r" not in documents[1].text


def test_loader_reports_a_missing_folder(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        load_documents(tmp_path / "nothing")
