"""``@traced`` — thin facade over the Langfuse v4 ``@observe`` decorator.

In v4, the SDK uses OpenTelemetry context for parent/child propagation,
which is async-safe out of the box and shared with framework
integrations (LangChain, LiteLLM, OpenAI, etc.). That replaces the
bespoke ``contextvars``-based plumbing we had on v2.

This wrapper exists for two reasons:
* Workflows already in the tree (``workflow_one``, ``dsa_question_generation``)
  import ``@traced`` and we don't want to churn ~40 files for a rename.
* The wrapper defaults ``capture_args=False``: workflow node functions
  are called by LangGraph as ``node(state, *, ctx)``, and ``ctx`` carries
  a live SQLAlchemy session and an executor — neither serialisable nor
  appropriate to dump into Langfuse. Authors that genuinely want to
  capture inputs can pass ``capture_args=True`` and the SDK's mask
  function will scrub sensitive keys.

Authors of *new* workflows do not need this decorator at all — the
LangGraph callback handler attached by ``WorkflowRunner._cfg(ctx)``
auto-instruments every node.
"""

from __future__ import annotations

import functools
from collections.abc import Awaitable, Callable
from typing import Any, Literal, ParamSpec, TypeVar

from platform_core.shared.enums import TraceKind

P = ParamSpec("P")
R = TypeVar("R")

ObservationType = Literal[
    "span", "generation", "embedding", "agent", "tool", "chain", "retriever", "evaluator", "guardrail"
]


def current_trace_id() -> str | None:
    """Return the active Langfuse trace id, or ``None`` if not in a trace.

    Backed by ``langfuse.get_client().get_current_trace_id()`` which
    reads the active OpenTelemetry context. Safe to call from anywhere —
    returns ``None`` when Langfuse is disabled or no span is active.
    """

    try:
        from langfuse import get_client

        return get_client().get_current_trace_id()
    except Exception:
        return None


def traced(
    *,
    name: str | None = None,
    kind: TraceKind = TraceKind.NODE,
    capture_args: bool = False,
    capture_result: bool = False,
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
    """Wrap an async function as a Langfuse v4 observation.

    The wrapped function nests under whichever observation is currently
    active in the OTel context (workflow root span, LangGraph node span,
    etc.). Authored as a passthrough decorator so the tracer can no-op
    completely when Langfuse is missing/disabled.
    """

    def decorator(func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        try:
            from langfuse import get_client
        except Exception:
            return func

        observation_name = name or f"{func.__module__}.{func.__qualname__}"

        @functools.wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            # Tracer setup failures must never break the workflow. If we
            # can't even build the span, fall through to plain execution.
            try:
                langfuse = get_client()
                input_payload: Any = (
                    {"args": list(args), "kwargs": dict(kwargs)}
                    if capture_args
                    else None
                )
                cm = langfuse.start_as_current_observation(
                    name=observation_name,
                    as_type="span",
                    input=input_payload,
                    metadata={"kind": kind.value},
                )
            except Exception:
                return await func(*args, **kwargs)

            with cm as span:
                try:
                    result = await func(*args, **kwargs)
                except Exception as exc:
                    try:
                        span.update(level="ERROR", status_message=str(exc)[:500])
                    except Exception:
                        pass
                    raise
                if capture_result:
                    try:
                        span.update(output=result)
                    except Exception:
                        pass
                return result

        return wrapper

    return decorator


def observed(
    *,
    name: str,
    as_type: ObservationType = "span",
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
    """Mark a platform-layer async helper as a typed Langfuse observation.

    Inputs/outputs are NOT auto-captured — the method body should call
    ``platform_core.observability.tracing.update_current_observation``
    with an explicit, scrubbed payload (e.g. retriever: input ``{"query":
    q, "k": k}``, output ``{"hit_count": n}``). This satisfies the
    skill's guidance to expose only relevant data on traces.

    Use ``@traced`` for workflow nodes; use ``@observed`` for typed
    platform helpers (retriever, tool, mcp, generation, etc.).
    """

    def decorator(func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        @functools.wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            try:
                from langfuse import get_client

                cm = get_client().start_as_current_observation(
                    name=name,
                    as_type=as_type,
                )
            except Exception:
                return await func(*args, **kwargs)

            with cm as span:
                try:
                    return await func(*args, **kwargs)
                except Exception as exc:
                    try:
                        span.update(level="ERROR", status_message=str(exc)[:500])
                    except Exception:
                        pass
                    raise

        return wrapper

    return decorator


def update_current_observation(**kwargs: Any) -> None:
    """Set attributes on the currently active Langfuse observation.

    Thin wrapper around ``langfuse.update_current_observation`` that
    silently no-ops when Langfuse is disabled or no observation is
    active. Use to attach explicit ``input`` / ``output`` / ``metadata``
    /``model`` /``usage_details`` /``level`` / ``status_message`` from
    inside a function decorated with ``@observed`` or ``@traced``.
    """

    try:
        from langfuse import get_client

        get_client().update_current_observation(**kwargs)
    except Exception:
        pass
