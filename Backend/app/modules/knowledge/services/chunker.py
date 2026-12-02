"""Cuts a document into chunks. One `##` section is one chunk, long sections are split."""

import re

MAX_CHUNK_CHARS = 800


def document_title(text: str, fallback: str) -> str:
    match = re.match(r"\s*#\s+(.+)", text)
    return match.group(1).strip() if match else fallback


def split_document(text: str, title: str) -> list[str]:
    """Chunks that start with the document title, so each one makes sense alone."""
    chunks = []
    for section in re.split(r"\n(?=## )", text):
        # sudhu title line ta thakle oita chunk na
        body = re.sub(r"^# .+\n?", "", section.strip()).strip()
        if not body:
            continue
        for part in _split_long(body):
            chunks.append(f"{title}\n{part}")
    return chunks


def _split_long(section: str) -> list[str]:
    if len(section) <= MAX_CHUNK_CHARS:
        return [section]

    parts: list[str] = []
    current = ""
    for paragraph in re.split(r"\n\s*\n", section):
        if current and len(current) + len(paragraph) + 2 > MAX_CHUNK_CHARS:
            parts.append(current)
            current = paragraph
        else:
            current = f"{current}\n\n{paragraph}" if current else paragraph
    if current:
        parts.append(current)
    return parts
