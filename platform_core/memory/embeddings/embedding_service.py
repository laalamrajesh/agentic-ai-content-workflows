"""Embedding generation through the LiteLLM router.

Workflows never call providers directly; they go through this service so
embedding traffic shares the same observability and retry policies as
chat completions.
"""

from __future__ import annotations

from typing import Any

from platform_core.model_router.litellm_router import LiteLLMRouter, get_litellm_router
from platform_core.observability.tracing import observed, update_current_observation
from platform_core.shared.settings import settings


class EmbeddingService:
    def __init__(self, *, model: str | None = None, router: LiteLLMRouter | None = None) -> None:
        self._model = model or settings.EMBEDDING_MODEL
        self._router = router or get_litellm_router()

    @property
    def model(self) -> str:
        return self._model

    @property
    def dimensions(self) -> int:
        return settings.EMBEDDING_DIMENSIONS

    @observed(name="embed", as_type="embedding")
    async def embed(self, texts: list[str]) -> list[list[float]]:
        """Return a list of embedding vectors aligned with ``texts``."""

        update_current_observation(
            input={"text_count": len(texts)},
            metadata={"model": self._model},
        )
        if not texts:
            return []
        response: Any = await self._router.aembedding(model=self._model, inputs=texts)
        # LiteLLM returns an object with a ``data`` attribute that is a list
        # of dicts containing ``embedding``.
        data = getattr(response, "data", None) or response["data"]
        return [list(item["embedding"]) for item in data]

    async def embed_one(self, text: str) -> list[float]:
        result = await self.embed([text])
        return result[0]
