from pydantic import BaseModel


class KnowledgeHit(BaseModel):
    """One chunk found for a question, with where it came from."""

    source: str
    title: str
    content: str
    score: float  # cosine similarity, 1 means the same direction


class IngestReport(BaseModel):
    added: int = 0
    updated: int = 0
    unchanged: int = 0
    removed: int = 0
