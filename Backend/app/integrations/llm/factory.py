"""Picks the provider from the settings. A new provider only needs a new branch here."""

from app.core.config import Settings
from app.integrations.llm.client import LLMClient
from app.integrations.llm.exceptions import LLMNotConfiguredError
from app.integrations.llm.gemini import GeminiClient
from app.integrations.llm.openrouter import OpenRouterClient

DEFAULT_MODELS = {"gemini": "gemini-3.5-flash-lite"}


def build_llm_client(settings: Settings) -> LLMClient:
    provider = (settings.llm_provider or "").lower()
    if not provider or settings.llm_api_key is None:
        raise LLMNotConfiguredError()

    if provider == "gemini":
        return GeminiClient(
            api_key=settings.llm_api_key.get_secret_value(),
            model=settings.llm_model or DEFAULT_MODELS[provider],
            timeout=settings.llm_timeout,
        )
    if provider == "openrouter":
        if not settings.llm_model:
            raise LLMNotConfiguredError("LLM_MODEL is required for OpenRouter")
        return OpenRouterClient(
            api_key=settings.llm_api_key.get_secret_value(),
            model=settings.llm_model,
            timeout=settings.llm_timeout,
        )
    raise LLMNotConfiguredError(f"Unknown LLM provider: {provider}")
