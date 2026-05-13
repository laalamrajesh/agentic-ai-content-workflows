"""Light registry of supported LiteLLM provider prefixes.

LiteLLM auto-routes based on the ``provider/model`` prefix string (e.g.
``openai/gpt-4o-mini``). We don't need to enumerate every model, but
keeping a registry of expected prefixes lets the platform validate config
before the first call and report a friendly error.
"""

from __future__ import annotations

from collections.abc import Iterable


class ProviderRegistry:
    DEFAULT_PROVIDERS: tuple[str, ...] = (
        "openai",
        "anthropic",
        "azure",
        "bedrock",
        "vertex_ai",
        "gemini",
        "cohere",
        "mistral",
        "groq",
        "together_ai",
        "ollama",
        "openrouter",
    )

    def __init__(self, providers: Iterable[str] | None = None) -> None:
        self._providers: set[str] = set(providers or self.DEFAULT_PROVIDERS)

    def register(self, provider: str) -> None:
        self._providers.add(provider)

    def is_supported(self, model: str) -> bool:
        if "/" not in model:
            return False
        provider = model.split("/", 1)[0]
        return provider in self._providers

    def split(self, model: str) -> tuple[str, str]:
        provider, name = model.split("/", 1)
        return provider, name
