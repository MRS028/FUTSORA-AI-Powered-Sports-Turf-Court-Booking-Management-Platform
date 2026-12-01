"""The Gemini client against a fake HTTP server. No real key or network is used."""

import json
import logging

import httpx
import pytest

from app.integrations.llm.exceptions import LLMBlockedError, LLMUnavailableError
from app.integrations.llm.gemini import GeminiClient
from app.integrations.llm.schemas import Message, ToolResult, ToolSpec

API_KEY = "fake-gemini-key"


def answer(*parts: dict) -> dict:
    return {
        "candidates": [{"content": {"role": "model", "parts": list(parts)}, "finishReason": "STOP"}]
    }


class FakeGemini:
    def __init__(self, *responses: tuple[int, dict]) -> None:
        self.responses = list(responses)
        self.requests: list[httpx.Request] = []
        self.waits: list[float] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        status, body = self.responses.pop(0)
        return httpx.Response(status, json=body)

    def client(self) -> GeminiClient:
        async def no_sleep(seconds: float) -> None:
            self.waits.append(seconds)

        return GeminiClient(
            API_KEY,
            "test-model",
            timeout=5,
            transport=httpx.MockTransport(self.handle),
            sleep=no_sleep,
        )

    def sent(self, index: int = 0) -> dict:
        return json.loads(self.requests[index].content)


QUESTION = [Message(role="user", content="hello")]


async def test_request_carries_prompt_history_and_key_in_header():
    fake = FakeGemini((200, answer({"text": "Hi!"})))
    history = [
        Message(role="user", content="first"),
        Message(role="assistant", content="second"),
        Message(role="user", content="third"),
    ]

    reply = await fake.client().generate("Be helpful", history)

    assert reply.text == "Hi!"
    request = fake.requests[0]
    assert request.url.path.endswith("/models/test-model:generateContent")
    assert request.headers["x-goog-api-key"] == API_KEY
    assert API_KEY not in str(request.url)
    body = fake.sent()
    assert body["systemInstruction"]["parts"][0]["text"] == "Be helpful"
    assert [item["role"] for item in body["contents"]] == ["user", "model", "user"]
    assert "tools" not in body


async def test_tool_call_and_its_result_round_trip():
    call_part = {
        "functionCall": {"name": "free_slots", "args": {"court_id": 1}, "id": "c1"},
        "thoughtSignature": "SIGNATURE",
    }
    fake = FakeGemini((200, answer(call_part)), (200, answer({"text": "One slot is free."})))
    client = fake.client()
    tool = ToolSpec(name="free_slots", description="d", parameters={"type": "object"})

    first = await client.generate("p", QUESTION, [tool])
    call = first.tool_calls[0]
    assert (call.name, call.arguments, call.id) == ("free_slots", {"court_id": 1}, "c1")
    assert fake.sent()["tools"][0]["functionDeclarations"][0]["name"] == "free_slots"

    messages = [
        *QUESTION,
        Message(role="assistant", provider_data=first.provider_data),
        Message(role="tool", tool_results=[ToolResult(call=call, result={"free": 1})]),
    ]
    second = await client.generate("p", messages, [tool])

    contents = fake.sent(1)["contents"]
    # the model's parts are returned unchanged, including the thought signature
    assert contents[1] == {"role": "model", "parts": [call_part]}
    assert contents[2]["parts"][0]["functionResponse"] == {
        "name": "free_slots",
        "response": {"free": 1},
        "id": "c1",
    }
    assert second.text == "One slot is free."


async def test_thought_parts_are_not_shown():
    fake = FakeGemini((200, answer({"text": "thinking...", "thought": True}, {"text": "Answer"})))

    assert (await fake.client().generate("p", QUESTION)).text == "Answer"


async def test_temporary_errors_are_retried():
    fake = FakeGemini((503, {}), (429, {}), (200, answer({"text": "ok"})))

    reply = await fake.client().generate("p", QUESTION)

    assert reply.text == "ok"
    assert fake.waits == [1, 2]


@pytest.mark.parametrize("status, calls", [(400, 1), (403, 1), (500, 3)])
async def test_failure_after_allowed_attempts(status, calls):
    fake = FakeGemini(*[(status, {"error": "x"})] * 3)

    with pytest.raises(LLMUnavailableError):
        await fake.client().generate("p", QUESTION)

    assert len(fake.requests) == calls


async def test_blocked_prompt_is_reported():
    fake = FakeGemini((200, {"promptFeedback": {"blockReason": "SAFETY"}}))

    with pytest.raises(LLMBlockedError):
        await fake.client().generate("p", QUESTION)


async def test_api_key_is_not_logged(caplog):
    fake = FakeGemini((401, {}))

    with caplog.at_level(logging.DEBUG), pytest.raises(LLMUnavailableError):
        await fake.client().generate("p", QUESTION)

    assert API_KEY not in caplog.text
