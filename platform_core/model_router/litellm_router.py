"""LiteLLM router and DSPy adapter.

All model traffic in the platform flows through this module, so any future
concerns (rate limiting, budget tracking, fallback chains) can be added in
exactly one place.

The DSPy adapter constructs ``dspy.LM`` instances that delegate to LiteLLM,
ensuring DSPy modules and ``litellm.acompletion`` calls share the same
provider configuration.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import litellm

from platform_core.model_router.model_config_loader import ResolvedModelConfig
from platform_core.shared.exceptions import ModelInvocationError


class LiteLLMRouter:
    """Async wrapper around ``litellm.acompletion`` and ``litellm.aembedding``.

    Centralized so observability and resilience policy live in one place.
    """

    def __init__(self) -> None:
        # Drop noisy logs unless the application bumps log level explicitly.
        litellm.suppress_debug_info = True

    async def acompletion(
        self,
        *,
        model_config: ResolvedModelConfig,
        messages: list[dict[str, Any]],
        **overrides: Any,
    ) -> Any:
        """Call a chat-completion model. Returns the LiteLLM response object."""

        kwargs = {**model_config.to_litellm_kwargs(), **overrides, "messages": messages}
        try:
            return await litellm.acompletion(**kwargs)
        except Exception as exc:  # pragma: no cover - integration error path
            raise ModelInvocationError(f"litellm.acompletion failed: {exc}") from exc

    async def aembedding(self, *, model: str, inputs: list[str], **overrides: Any) -> Any:
        try:
            return await litellm.aembedding(model=model, input=inputs, **overrides)
        except Exception as exc:  # pragma: no cover - integration error path
            raise ModelInvocationError(f"litellm.aembedding failed: {exc}") from exc


@lru_cache(maxsize=1)
def get_litellm_router() -> LiteLLMRouter:
    return LiteLLMRouter()


def make_dspy_lm(model_config: ResolvedModelConfig) -> Any:
    """Build a ``dspy.LM`` configured against LiteLLM.

    ``dspy.LM`` already uses LiteLLM internally for routing, so we just
    forward the resolved config. This is a function (not a factory class)
    so workflows can call it inline:

    .. code-block:: python

        with dspy.context(lm=make_dspy_lm(cfg)):
            result = my_module(...)
    """

    import dspy

    kwargs = model_config.to_litellm_kwargs()
    model = kwargs.pop("model")
    return dspy.LM(model=model, **kwargs)
