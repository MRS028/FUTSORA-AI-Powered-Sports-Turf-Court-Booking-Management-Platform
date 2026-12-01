"""Google Gemini over its generateContent REST API."""

import asyncio
import logging
from collections.abc import Awaitable, Callable, Sequence
from typing import Any

import httpx

from app.integrations.llm.client import LLMClient
from app.integrations.llm.exceptions import LLMBlockedError, LLMUnavailableError
from app.integrations.llm.schemas import LLMReply, Message, ToolCall, ToolSpec

logger = logging.getLogger(__name__)

BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
RETRY_STATUS_CODES = {408, 429, 500, 502, 503, 504}
MAX_RETRIES = 2
MAX_OUTPUT_TOKENS = 2048


class GeminiClient(LLMClient):
    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: float,
        transport: httpx.AsyncBaseTransport | None = None,  # for tests
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.transport = transport
        self.sleep = sleep

    async def generate(
        self,
        system_prompt: str,
        messages: Sequence[Message],
        tools: Sequence[ToolSpec] = (),
    ) -> LLMReply:
        body: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [self._to_content(message) for message in messages],
            "generationConfig": {"maxOutputTokens": MAX_OUTPUT_TOKENS},
        }
        if tools:
            body["tools"] = [{"functionDeclarations": [tool.model_dump() for tool in tools]}]
        return self._to_reply(await self._post(body))

    def _to_content(self, message: Message) -> dict[str, Any]:
        if message.role == "tool":
            parts = []
            for item in message.tool_results:
                response: dict[str, Any] = {"name": item.call.name, "response": item.result}
                if item.call.id:
                    response["id"] = item.call.id
                parts.append({"functionResponse": response})
            return {"role": "user", "parts": parts}

        if message.role == "assistant":
            # Gemini er original parts (thoughtSignature soho) hubohu ferot pathate hoy
            if message.provider_data:
                return message.provider_data
            return {"role": "model", "parts": [{"text": message.content}]}

        return {"role": "user", "parts": [{"text": message.content}]}

    def _to_reply(self, data: dict[str, Any]) -> LLMReply:
        candidates = data.get("candidates") or []
        if not candidates:
            reason = (data.get("promptFeedback") or {}).get("blockReason")
            logger.warning("Gemini returned no answer, block reason: %s", reason)
            if reason:
                raise LLMBlockedError()
            raise LLMUnavailableError()

        content = candidates[0].get("content") or {}
        parts = content.get("parts") or []
        finish_reason = candidates[0].get("finishReason")
        if not parts:
            logger.warning("Gemini returned an empty answer: %s", finish_reason)
            if finish_reason in ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "RECITATION"):
                raise LLMBlockedError()
            raise LLMUnavailableError()

        # "thought" parts are the model's internal reasoning, not part of the answer
        text = "".join(part.get("text", "") for part in parts if not part.get("thought"))
        tool_calls = [
            ToolCall(
                name=part["functionCall"]["name"],
                arguments=part["functionCall"].get("args") or {},
                id=part["functionCall"].get("id"),
            )
            for part in parts
            if "functionCall" in part
        ]
        return LLMReply(
            text=text.strip(),
            tool_calls=tool_calls,
            provider_data={"role": "model", "parts": parts},
        )

    async def _post(self, body: dict[str, Any]) -> dict[str, Any]:
        url = f"{BASE_URL}/models/{self.model}:generateContent"
        # key goes in a header, never in the URL, so it cannot appear in logs
        headers = {"x-goog-api-key": self.api_key}

        async with httpx.AsyncClient(timeout=self.timeout, transport=self.transport) as client:
            for attempt in range(MAX_RETRIES + 1):
                try:
                    response = await client.post(url, json=body, headers=headers)
                except httpx.HTTPError as error:
                    logger.warning("Gemini request failed: %s", type(error).__name__)
                else:
                    if response.status_code == 200:
                        return self._read_json(response)
                    logger.warning("Gemini answered with HTTP %s", response.status_code)
                    if response.status_code not in RETRY_STATUS_CODES:
                        break

                if attempt < MAX_RETRIES:
                    await self.sleep(2**attempt)  # 1s, then 2s

        raise LLMUnavailableError()

    def _read_json(self, response: httpx.Response) -> dict[str, Any]:
        try:
            data = response.json()
        except ValueError:
            raise LLMUnavailableError() from None
        if not isinstance(data, dict):
            raise LLMUnavailableError()
        return data
