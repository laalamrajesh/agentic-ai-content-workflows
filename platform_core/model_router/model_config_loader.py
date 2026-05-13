"""Resolve per-agent model configuration from PostgreSQL.

The ``agent_configs`` row stores a JSONB ``model_config`` blob. This module
turns that blob (plus platform defaults from settings) into a typed object
that both LiteLLM and the DSPy adapter consume.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.shared.exceptions import ConfigurationError
from platform_core.shared.settings import settings
from platform_core.storage.postgres.repositories.agent_config_repository import (
    AgentConfigRepository,
)


@dataclass(slots=True, frozen=True)
class ResolvedModelConfig:
    """Concrete kwargs ready to pass to LiteLLM or :class:`dspy.LM`."""

    model: str
    temperature: float = 0.2
    max_tokens: int | None = None
    top_p: float | None = None
    timeout: int = 60
    num_retries: int = 2
    extra: dict[str, Any] = None  # type: ignore[assignment]

    def to_litellm_kwargs(self) -> dict[str, Any]:
        kwargs: dict[str, Any] = {
            "model": self.model,
            "temperature": self.temperature,
            "timeout": self.timeout,
            "num_retries": self.num_retries,
        }
        if self.max_tokens is not None:
            kwargs["max_tokens"] = self.max_tokens
        if self.top_p is not None:
            kwargs["top_p"] = self.top_p
        if self.extra:
            kwargs.update(self.extra)
        return kwargs


def _build(blob: dict[str, Any]) -> ResolvedModelConfig:
    if not blob.get("model"):
        # Falling back to the platform default keeps boilerplate-friendly
        # tests runnable without requiring tenants to seed every field.
        blob = dict(blob)
        blob["model"] = settings.LITELLM_DEFAULT_MODEL

    known = {"model", "temperature", "max_tokens", "top_p", "timeout", "num_retries"}
    extra = {k: v for k, v in blob.items() if k not in known}

    return ResolvedModelConfig(
        model=str(blob["model"]),
        temperature=float(blob.get("temperature", 0.2)),
        max_tokens=blob.get("max_tokens"),
        top_p=blob.get("top_p"),
        timeout=int(blob.get("timeout", settings.LITELLM_TIMEOUT_SECONDS)),
        num_retries=int(blob.get("num_retries", settings.LITELLM_NUM_RETRIES)),
        extra=extra or None,
    )


async def load_model_config(
    *,
    session: AsyncSession,
    tenant_id: str,
    workflow_name: str,
    agent_name: str,
) -> ResolvedModelConfig:
    """Look up the agent_configs row and convert to a :class:`ResolvedModelConfig`.

    Raises :class:`ConfigurationError` only when a row exists but the JSON
    is malformed; missing rows surface as :class:`AgentConfigNotFoundError`
    from the underlying repository.
    """

    repo = AgentConfigRepository(session)
    row = await repo.get(
        tenant_id=tenant_id,
        workflow_name=workflow_name,
        agent_name=agent_name,
    )
    blob = row.model_config_json or {}
    if not isinstance(blob, dict):
        raise ConfigurationError(
            f"agent_configs.model_config must be an object: tenant={tenant_id} "
            f"workflow={workflow_name} agent={agent_name}"
        )
    return _build(blob)
