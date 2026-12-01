"""POST with timeout and retry, shared by all LLM providers."""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any

import httpx

from app.integrations.llm.exceptions import LLMUnavailableError

logger = logging.getLogger(__name__)

RETRY_STATUS_CODES = {408, 429, 500, 502, 503, 504}
MAX_RETRIES = 2

Sleep = Callable[[float], Awaitable[None]]


async def post_json(
    url: str,
    body: dict[str, Any],
    headers: dict[str, str],
    timeout: float,
    transport: httpx.AsyncBaseTransport | None = None,
    sleep: Sleep = asyncio.sleep,
) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=timeout, transport=transport) as client:
        for attempt in range(MAX_RETRIES + 1):
            try:
                response = await client.post(url, json=body, headers=headers)
            except httpx.HTTPError as error:
                # shudhu error er type log kori, header e key thake
                logger.warning("LLM request failed: %s", type(error).__name__)
            else:
                if response.status_code == 200:
                    return _read_json(response)
                logger.warning("LLM answered with HTTP %s", response.status_code)
                if response.status_code not in RETRY_STATUS_CODES:
                    break

            if attempt < MAX_RETRIES:
                await sleep(2**attempt)  # 1s, then 2s

    raise LLMUnavailableError()


def _read_json(response: httpx.Response) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        raise LLMUnavailableError() from None
    if not isinstance(data, dict):
        raise LLMUnavailableError()
    return data
