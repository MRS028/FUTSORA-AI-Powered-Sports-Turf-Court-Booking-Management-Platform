"""The OpenRouter client against a fake HTTP server. No real key or network is used."""

import json
import logging

import httpx
import pytest

from app.integrations.llm.exceptions import LLMBlockedError, LLMUnavailableError
from app.integrations.llm.openrouter import OpenRouterClient
from app.integrations.llm.schemas import Message, ToolResult, ToolSpec

API_KEY = "fake-openrouter-key"
QUESTION = [Message(role="user", content="hello")]


def answer(content: str | None, finish_reason: str = "stop", **message) -> dict:
    return {
        "choices": [
            {
                "message": {"role": "assistant", "content": content, **message},
                "finish_reason": finish_reason,
            }
        ]
    }


class FakeOpenRouter:
    def __init__(self, *responses: tuple[int, dict]) -> None:
        self.responses = list(responses)
        self.requests: list[httpx.Request] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        status, body = self.responses.pop(0)
        return httpx.Response(status, json=body)

    def client(self) -> OpenRouterClient:
        async def no_sleep(seconds: float) -> None:
            pass

        return OpenRouterClient(
            API_KEY,
            "vendor/model",
            timeout=5,
            transport=httpx.MockTransport(self.handle),
            sleep=no_sleep,
        )

    def sent(self, index: int = 0) -> dict:
        return json.loads(self.requests[index].content)


async def test_request_format_and_text_reply():
    fake = FakeOpenRouter((200, answer("Hi!")))
    history = [
        Message(role="user", content="first"),
        Message(role="assistant", content="second"),
        Message(role="user", content="third"),
    ]

    reply = await fake.client().generate("Be helpful", history)

    assert reply.text == "Hi!"
    request = fake.requests[0]
    assert str(request.url) == "https://openrouter.ai/api/v1/chat/completions"
    assert request.headers["Authorization"] == f"Bearer {API_KEY}"
    body = fake.sent()
    assert body["model"] == "vendor/model"
    assert [item["role"] for item in body["messages"]] == [
        "system",
        "user",
        "assistant",
        "user",
    ]
    assert "tools" not in body


async def test_tool_call_and_its_result_round_trip():
    raw_call = {
        "id": "call_1",
        "type": "function",
        "function": {"name": "free_slots", "arguments": '{"court_id": 1}'},
    }
    fake = FakeOpenRouter(
        (200, answer(None, "tool_calls", tool_calls=[raw_call])),
        (200, answer("One slot is free.")),
    )
    client = fake.client()
    tool = ToolSpec(name="free_slots", description="d", parameters={"type": "object"})

    first = await client.generate("p", QUESTION, [tool])
    call = first.tool_calls[0]
    assert (call.name, call.arguments, call.id) == ("free_slots", {"court_id": 1}, "call_1")
    assert fake.sent()["tools"][0]["function"]["name"] == "free_slots"

    messages = [
        *QUESTION,
        Message(role="assistant", provider_data=first.provider_data),
        Message(role="tool", tool_results=[ToolResult(call=call, result={"free": 1})]),
    ]
    second = await client.generate("p", messages, [tool])

    sent = fake.sent(1)["messages"]
    assert sent[2]["tool_calls"] == [raw_call]
    assert sent[3] == {"role": "tool", "tool_call_id": "call_1", "content": '{"free": 1}'}
    assert second.text == "One slot is free."


async def test_broken_tool_arguments_become_empty():
    raw_call = {"id": "c", "function": {"name": "free_slots", "arguments": "not json"}}
    fake = FakeOpenRouter((200, answer(None, "tool_calls", tool_calls=[raw_call])))

    reply = await fake.client().generate("p", QUESTION)

    assert reply.tool_calls[0].arguments == {}


@pytest.mark.parametrize(
    "body",
    [
        {"error": {"code": 502, "message": "provider down"}},
        {"choices": []},
        answer("", "length"),
    ],
)
async def test_failures_reported_with_http_200(body):
    fake = FakeOpenRouter((200, body))

    with pytest.raises(LLMUnavailableError):
        await fake.client().generate("p", QUESTION)


async def test_content_filter_is_reported_as_blocked():
    fake = FakeOpenRouter((200, answer("", "content_filter")))

    with pytest.raises(LLMBlockedError):
        await fake.client().generate("p", QUESTION)


@pytest.mark.parametrize("status, calls", [(401, 1), (402, 1), (429, 3)])
async def test_retry_only_temporary_errors(status, calls):
    fake = FakeOpenRouter(*[(status, {"error": {"code": status}})] * 3)

    with pytest.raises(LLMUnavailableError):
        await fake.client().generate("p", QUESTION)

    assert len(fake.requests) == calls


async def test_api_key_is_not_logged(caplog):
    fake = FakeOpenRouter((401, {}))

    with caplog.at_level(logging.DEBUG), pytest.raises(LLMUnavailableError):
        await fake.client().generate("p", QUESTION)

    assert API_KEY not in caplog.text
