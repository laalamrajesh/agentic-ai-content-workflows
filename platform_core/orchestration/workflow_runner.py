"""LangGraph runner.

Builds a compiled LangGraph for a given execution context and invokes it
asynchronously. Supports both initial runs (``run``) and HITL resumes
(``resume``).

Tracing: every ``ainvoke`` is configured with the Langfuse v4 LangChain
``CallbackHandler``. LangGraph forwards callbacks to every node, so the
callback automatically opens an observation per node, captures the state
diff as input/output, and nests under the workflow root span established
by :class:`WorkflowExecutor`. Workflow authors therefore do not need to
add any ``@traced`` decorators to their nodes.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from platform_core.observability.tracing.langfuse_tracer import get_langfuse_tracer
from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind

if TYPE_CHECKING:  # pragma: no cover
    from langgraph.graph.state import CompiledStateGraph

    from apps.worker.execution.execution_context import ExecutionContext


class WorkflowRunner:
    """Invokes a compiled LangGraph and returns its final state."""

    @traced(name="platform.workflow_runner.run", kind=TraceKind.WORKFLOW)
    async def run(
        self,
        graph: "CompiledStateGraph",
        initial_state: dict[str, Any],
        ctx: "ExecutionContext",
    ) -> dict[str, Any]:
        result = await graph.ainvoke(
            initial_state,
            config=self._cfg(ctx),
        )
        return dict(result)

    @traced(name="platform.workflow_runner.resume", kind=TraceKind.WORKFLOW)
    async def resume(
        self,
        graph: "CompiledStateGraph",
        resume_payload: dict[str, Any],
        ctx: "ExecutionContext",
    ) -> dict[str, Any]:
        """Resume a HITL-interrupted graph run.

        LangGraph's ``Command(resume=...)`` re-enters the graph at the
        interrupted node, returning ``resume_payload`` from ``interrupt()``.
        """
        try:
            from langgraph.types import Command
        except ImportError:
            from langgraph.constants import Command  # type: ignore[no-redef]

        result = await graph.ainvoke(
            Command(resume=resume_payload),
            config=self._cfg(ctx),
        )
        return dict(result)

    def _cfg(self, ctx: "ExecutionContext") -> dict[str, Any]:
        configurable = {
            "thread_id": str(ctx.execution_id),
            "tenant_id": ctx.tenant_id,
            "workflow_name": ctx.workflow_name,
            "execution_id": str(ctx.execution_id),
        }
        cfg: dict[str, Any] = {"configurable": configurable}

        callbacks = self._build_callbacks()
        if callbacks:
            cfg["callbacks"] = callbacks
        return cfg

    @staticmethod
    def _build_callbacks() -> list[Any]:
        """Build per-invocation LangChain callbacks for Langfuse tracing.

        Returns an empty list when Langfuse is disabled so LangGraph
        doesn't waste time invoking a no-op handler. The handler reads
        the active OTel context, so it transparently nests every node
        observation under the workflow root span opened by
        :class:`WorkflowExecutor`.
        """

        if not get_langfuse_tracer().enabled:
            return []
        try:
            from langfuse.langchain import CallbackHandler

            return [CallbackHandler()]
        except Exception:
            return []
