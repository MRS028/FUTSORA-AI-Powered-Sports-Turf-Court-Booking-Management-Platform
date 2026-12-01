"""OpenRouter (OpenAI style chat completions). One key gives access to many models."""

import asyncio
import json
import logging
from collections.abc import Sequence
from typing import Any

import httpx

from app.integrations.llm.client import LLMClient
from app.integrations.llm.exceptions import LLMBlockedError, LLMUnavailableError
from app.integrations.llm.http import Sleep, post_json
from app.integrations.llm.schemas import LLMReply, Message, ToolCall, ToolSpec

logger = logging.getLogger(__name__)

CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"
MAX_OUTPUT_TOKENS = 2048


class OpenRouterClient(LLMClient):
    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: float,
        transport: httpx.AsyncBaseTransport | None = None,  # for tests
        sleep: Sleep = asyncio.sleep,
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
        chat: list[dict[str, Any]] = [{"role": "system", "content": system_prompt}]
        for message in messages:
            chat.extend(self._to_chat_messages(message))

        body: dict[str, Any] = {
            "model": self.model,
            "messages": chat,
            "max_tokens": MAX_OUTPUT_TOKENS,
        }
        if tools:
            body["tools"] = [{"type": "function", "function": tool.model_dump()} for tool in tools]

        data = await post_json(
            CHAT_URL,
            body,
            {"Authorization": f"Bearer {self.api_key}"},
            self.timeout,
            self.transport,
            self.sleep,
        )
        return self._to_reply(data)

    def _to_chat_messages(self, message: Message) -> list[dict[str, Any]]:
        if message.role == "tool":
            # every tool result is a separate message here
            return [
                {
                    "role": "tool",
                    "tool_call_id": item.call.id,
                    "content": json.dumps(item.result, ensure_ascii=False),
                }
                for item in message.tool_results
            ]
        if message.role == "assistant" and message.provider_data:
            return [message.provider_data]
        return [{"role": message.role, "content": message.content}]

    def _to_reply(self, data: dict[str, Any]) -> LLMReply:
        choices = data.get("choices") or []
        # OpenRouter can report an error even with HTTP 200
        error = data.get("error") or (choices[0].get("error") if choices else None)
        if error or not choices:
            logger.warning("OpenRouter error code: %s", (error or {}).get("code"))
            raise LLMUnavailableError()

        choice = choices[0]
        if choice.get("finish_reason") == "content_filter":
            raise LLMBlockedError()

        message = choice.get("message") or {}
        text = (message.get("content") or "").strip()
        raw_calls = message.get("tool_calls") or []
        if not text and not raw_calls:
            logger.warning("OpenRouter empty answer: %s", choice.get("finish_reason"))
            raise LLMUnavailableError()

        provider_data = {"role": "assistant", "content": message.get("content")}
        if raw_calls:
            provider_data["tool_calls"] = raw_calls
        return LLMReply(
            text=text,
            tool_calls=[self._to_tool_call(call) for call in raw_calls],
            provider_data=provider_data,
        )

    def _to_tool_call(self, call: dict[str, Any]) -> ToolCall:
        function = call.get("function") or {}
        try:
            # arguments come as a JSON string, not an object
            arguments = json.loads(function.get("arguments") or "{}")
        except ValueError:
            arguments = {}
        return ToolCall(
            name=function.get("name") or "",
            arguments=arguments if isinstance(arguments, dict) else {},
            id=call.get("id"),
        )
