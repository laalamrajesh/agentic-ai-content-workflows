"""Langfuse v4 client singleton + framework integrations.

The platform always imports this module, but the underlying SDK is only
initialised when keys are configured. When disabled, every consumer in
the codebase keeps using ``@observe`` / ``@traced`` decorators and
``start_as_current_observation`` blocks — they all become no-ops because
the Langfuse v4 SDK itself short-circuits when keys are missing.

This module is also responsible for the **one-time process-wide setup**
of framework integrations:

* LiteLLM ``langfuse_otel`` callback so every ``litellm.acompletion`` (and
  every DSPy LM call, since DSPy delegates to LiteLLM) emits a properly
  typed ``generation`` observation under the active span automatically.
* OTEL exporter env vars consumed by the LiteLLM integration (``LANGFUSE_OTEL_HOST``,
  ``OTEL_EXPORTER_OTLP_*``) so it points at the same Langfuse host.

Workflow / node code never touches this module — it just calls
``ctx.exec.<thing>``, and the platform's auto-instrumentation produces
the trace tree.
"""

from __future__ import annotations

import base64
import logging
import os
import re
from functools import lru_cache
from typing import Any

from platform_core.shared.settings import settings

log = logging.getLogger(__name__)

# Keys whose values we never want to ship to Langfuse, even if a workflow
# happens to drop them into a span input/output dict.
_SENSITIVE_KEY_RE = re.compile(r"(password|secret|api[_-]?key|token|authorization)", re.IGNORECASE)
_MAX_STR = 4000


def _mask(data: Any) -> Any:
    """Drop sensitive keys and truncate giant strings before export.

    Called by the v4 SDK on every span input/output. Must be defensive:
    a raise here would drop the whole span.
    """

    try:
        if isinstance(data, dict):
            return {
                k: ("[REDACTED]" if _SENSITIVE_KEY_RE.search(str(k)) else _mask(v))
                for k, v in data.items()
            }
        if isinstance(data, (list, tuple)):
            return [_mask(v) for v in data]
        if isinstance(data, bytes):
            text = data.decode("utf-8", "replace")
            return text if len(text) <= _MAX_STR else text[:_MAX_STR] + "...[truncated]"
        if isinstance(data, str):
            return data if len(data) <= _MAX_STR else data[:_MAX_STR] + "...[truncated]"
        return data
    except Exception:
        return "[mask-error]"


class LangfuseTracer:
    """Initialises the v4 Langfuse client + LiteLLM callback exactly once.

    The v4 SDK exposes the active client through ``langfuse.get_client()``;
    this class merely owns the lifecycle (build at startup, flush at
    shutdown) and the integration wiring. Application code should call
    ``langfuse.get_client()`` directly rather than going through this
    facade — it remains for the legacy ``get_langfuse_tracer()`` import
    path used at app boot.
    """

    def __init__(self) -> None:
        self._client: Any | None = None
        self._enabled = bool(
            settings.LANGFUSE_ENABLED
            and settings.LANGFUSE_PUBLIC_KEY
            and settings.LANGFUSE_SECRET_KEY
        )
        if not self._enabled:
            return

        try:
            self._configure_litellm_otel_env()
            self._client = self._build_client()
            self._register_litellm_callback()
        except Exception as exc:
            log.warning("langfuse.init_failed: %s", exc)
            self._client = None
            self._enabled = False

    def _build_client(self) -> Any:
        from langfuse import Langfuse
        from langfuse.span_filter import is_default_export_span

        environment = settings.LANGFUSE_TRACING_ENVIRONMENT or settings.APP_ENV

        return Langfuse(
            public_key=settings.LANGFUSE_PUBLIC_KEY,
            secret_key=settings.LANGFUSE_SECRET_KEY,
            host=settings.LANGFUSE_HOST,
            tracing_enabled=True,
            environment=environment,
            release=settings.LANGFUSE_RELEASE,
            debug=settings.LANGFUSE_DEBUG,
            sample_rate=settings.LANGFUSE_SAMPLE_RATE,
            mask=_mask,
            should_export_span=lambda span: is_default_export_span(span),
        )

    def _configure_litellm_otel_env(self) -> None:
        """Point the LiteLLM OTEL exporter at the same Langfuse host.

        The ``langfuse_otel`` LiteLLM callback reads ``LANGFUSE_OTEL_HOST``
        (or falls back to US cloud) and submits OTLP/HTTP to
        ``<host>/api/public/otel`` with Basic-Auth built from the public/
        secret keys. We mirror our ``LANGFUSE_HOST`` into it so a
        self-hosted or EU-region deployment is honoured automatically.
        """

        os.environ.setdefault("LANGFUSE_OTEL_HOST", settings.LANGFUSE_HOST)
        os.environ.setdefault("LANGFUSE_PUBLIC_KEY", settings.LANGFUSE_PUBLIC_KEY or "")
        os.environ.setdefault("LANGFUSE_SECRET_KEY", settings.LANGFUSE_SECRET_KEY or "")

        endpoint = f"{settings.LANGFUSE_HOST.rstrip('/')}/api/public/otel"
        os.environ.setdefault("OTEL_EXPORTER_OTLP_ENDPOINT", endpoint)
        if settings.LANGFUSE_PUBLIC_KEY and settings.LANGFUSE_SECRET_KEY:
            auth = base64.b64encode(
                f"{settings.LANGFUSE_PUBLIC_KEY}:{settings.LANGFUSE_SECRET_KEY}".encode()
            ).decode()
            os.environ.setdefault(
                "OTEL_EXPORTER_OTLP_HEADERS",
                f"Authorization=Basic {auth},x-langfuse-ingestion-version=4",
            )

    def _register_litellm_callback(self) -> None:
        """Enable LiteLLM's langfuse_otel callback (v4 path).

        After this, every ``litellm.acompletion`` call — including the
        ones DSPy makes through ``dspy.LM`` — emits an OTel span with
        ``gen_ai.*`` attributes (model, prompt, response, tokens, cost,
        latency). Those spans inherit our active OpenTelemetry context
        and therefore nest under whichever workflow/node observation is
        currently active.
        """

        try:
            import litellm

            current = list(getattr(litellm, "callbacks", []) or [])
            if "langfuse_otel" not in current:
                current.append("langfuse_otel")
                litellm.callbacks = current
        except Exception as exc:
            log.warning("langfuse.litellm_callback_register_failed: %s", exc)

    @property
    def enabled(self) -> bool:
        return self._enabled

    @property
    def client(self) -> Any | None:
        return self._client

    def flush(self) -> None:
        if self._client is not None:
            try:
                self._client.flush()
            except Exception as exc:
                log.warning("langfuse.flush_failed: %s", exc)

    def shutdown(self) -> None:
        """Flush + drain background threads. Call before process exit."""

        if self._client is not None:
            try:
                self._client.shutdown()
            except Exception as exc:
                log.warning("langfuse.shutdown_failed: %s", exc)


@lru_cache(maxsize=1)
def get_langfuse_tracer() -> LangfuseTracer:
    return LangfuseTracer()
