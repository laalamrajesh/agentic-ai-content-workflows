"""LangGraph runner.

Builds a compiled LangGraph for a given execution context and invokes it
asynchronously. Supports both initial runs (``run``) and HITL resumes
(``resume``).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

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
        return {
            "configurable": {
                "thread_id": str(ctx.execution_id),
                "tenant_id": ctx.tenant_id,
                "workflow_name": ctx.workflow_name,
                "execution_id": str(ctx.execution_id),
            }
        }
