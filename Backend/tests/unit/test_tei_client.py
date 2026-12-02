"""The embedding client against a fake HTTP server. No real model is used."""

import json

import httpx
import pytest

from app.core.config import get_settings
from app.integrations.embeddings.exceptions import (
    EmbeddingNotConfiguredError,
    EmbeddingUnavailableError,
)
from app.integrations.embeddings.factory import build_embedding_client
from app.integrations.embeddings.tei import BATCH_SIZE, TeiEmbeddingClient

DIMENSION = 4


def client_with(handler, model: str = "intfloat/multilingual-e5-small") -> TeiEmbeddingClient:
    return TeiEmbeddingClient(
        "http://embedding", model, DIMENSION, transport=httpx.MockTransport(handler)
    )


def echo(requests: list[dict]):
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        requests.append(body)
        return httpx.Response(200, json=[[0.5] * DIMENSION for _ in body["inputs"]])

    return handler


async def test_e5_texts_get_the_query_and_passage_prefix():
    sent: list[dict] = []
    client = client_with(echo(sent))

    await client.embed_passages(["rules"])
    await client.embed_query("parking?")

    assert sent[0]["inputs"] == ["passage: rules"]
    assert sent[1]["inputs"] == ["query: parking?"]
    assert sent[1]["normalize"] is True


async def test_other_models_get_no_prefix():
    sent: list[dict] = []

    await client_with(echo(sent), "some/other-model").embed_query("parking?")

    assert sent[0]["inputs"] == ["parking?"]


async def test_many_passages_are_sent_in_batches():
    sent: list[dict] = []

    vectors = await client_with(echo(sent)).embed_passages(["text"] * (BATCH_SIZE + 5))

    assert len(vectors) == BATCH_SIZE + 5
    assert [len(body["inputs"]) for body in sent] == [BATCH_SIZE, 5]


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500, text="boom"),
        httpx.Response(200, text="not json"),
        httpx.Response(200, json=[[0.1, 0.2]]),  # wrong dimension
        httpx.Response(200, json=[]),  # wrong count
    ],
)
async def test_bad_answers_become_one_clear_error(response):
    client = client_with(lambda request: response)

    with pytest.raises(EmbeddingUnavailableError):
        await client.embed_query("parking?")


async def test_unreachable_service_becomes_the_same_error():
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    with pytest.raises(EmbeddingUnavailableError):
        await client_with(refuse).embed_query("parking?")


def test_factory_needs_the_url_and_the_right_dimension(monkeypatch):
    settings = get_settings()

    monkeypatch.setattr(settings, "embedding_service_url", None)
    with pytest.raises(EmbeddingNotConfiguredError):
        build_embedding_client(settings)

    monkeypatch.setattr(settings, "embedding_service_url", "http://embedding")
    monkeypatch.setattr(settings, "embedding_model", "intfloat/multilingual-e5-small")
    monkeypatch.setattr(settings, "embedding_dimension", 768)
    with pytest.raises(EmbeddingNotConfiguredError):
        build_embedding_client(settings)
