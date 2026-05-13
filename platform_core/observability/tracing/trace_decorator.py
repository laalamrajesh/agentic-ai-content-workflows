"""``@traced`` decorator and trace-context propagation.

The decorator wraps an async function as a Langfuse span that nests under
whatever span is currently active in the caller's context. This is how
nested DSPy / tool / MCP / retrieval calls automatically appear inside
the right node, and the right node inside the right execution.

When Langfuse is disabled (no keys configured) the decorator becomes a
no-op so workflows can keep ``@traced`` annotations everywhere without
runtime cost.
"""

from __future__ import annotations

import contextvars
import functools
from collections.abc import Awaitable, Callable
from typing import Any, ParamSpec, TypeVar

from platform_core.observability.tracing.langfuse_tracer import get_langfuse_tracer
from platform_core.shared.enums import TraceKind
from platform_core.shared.utils import safe_json_dumps, truncate

P = ParamSpec("P")
R = TypeVar("R")

# Holds the currently active Langfuse trace or span. Async-safe via
# contextvars so nested coroutines inherit the right parent automatically.
_CURRENT_SPAN: contextvars.ContextVar[Any | None] = contextvars.ContextVar(
    "platform_current_span", default=None
)
_CURRENT_TRACE_ID: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "platform_current_trace_id", default=None
)


def current_trace_id() -> str | None:
    """Return the active Langfuse trace id, or ``None`` if not in a trace."""

    return _CURRENT_TRACE_ID.get()


def _serialize(value: Any) -> Any:
    """Truncate large values so traces don't carry megabytes of payload."""

    if isinstance(value, dict):
        return {k: _serialize(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_serialize(v) for v in value]
    if isinstance(value, (str, bytes)):
        text = value.decode("utf-8", "replace") if isinstance(value, bytes) else value
        return truncate(text, 4000)
    return value


def set_active_trace(trace: Any | None, trace_id: str | None) -> tuple[Any, Any]:
    """Bind ``trace`` as the current span. Returns tokens for resetting."""

    span_token = _CURRENT_SPAN.set(trace)
    id_token = _CURRENT_TRACE_ID.set(trace_id)
    return span_token, id_token


def reset_active_trace(tokens: tuple[Any, Any]) -> None:
    span_token, id_token = tokens
    _CURRENT_SPAN.reset(span_token)
    _CURRENT_TRACE_ID.reset(id_token)


def traced(
    *,
    name: str | None = None,
    kind: TraceKind = TraceKind.NODE,
    capture_args: bool = True,
    capture_result: bool = True,
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
    """Wrap an async function as a Langfuse span.

    The wrapped function may accept any signature; positional and keyword
    arguments are captured as the span's input when ``capture_args`` is
    true. The return value is captured as the span's output when
    ``capture_result`` is true.
    """

    def decorator(func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        span_name = name or f"{func.__module__}.{func.__qualname__}"

        @functools.wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            tracer = get_langfuse_tracer()
            if not tracer.enabled:
                return await func(*args, **kwargs)

            parent = _CURRENT_SPAN.get()
            input_payload = (
                _serialize({"args": list(args), "kwargs": dict(kwargs)})
                if capture_args
                else None
            )

            span = None
            tokens: tuple[Any, Any] | None = None
            try:
                if parent is not None:
                    span = parent.span(name=span_name, input=input_payload, metadata={"kind": kind.value})
                else:
                    span = tracer.trace(
                        name=span_name,
                        metadata={"kind": kind.value},
                    )
                    if span is not None and capture_args:
                        # ``Trace`` exposes ``update`` for input/output.
                        try:
                            span.update(input=input_payload)
                        except Exception:
                            pass

                trace_id = getattr(span, "trace_id", None) or getattr(span, "id", None)
                tokens = set_active_trace(span, trace_id)

                result = await func(*args, **kwargs)

                if span is not None and capture_result:
                    try:
                        span.update(output=_serialize(result))
                    except Exception:
                        pass

                return result
            except Exception as exc:
                if span is not None:
                    try:
                        span.update(level="ERROR", status_message=truncate(str(exc), 500))
                    except Exception:
                        pass
                raise
            finally:
                if span is not None:
                    try:
                        span.end()
                    except Exception:
                        # Older SDKs don't expose ``end`` on root traces.
                        pass
                if tokens is not None:
                    reset_active_trace(tokens)
                # Best-effort serialization; ignore JSON failures here.
                try:
                    safe_json_dumps(input_payload)
                except Exception:
                    pass

        return wrapper

    return decorator
