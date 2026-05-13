"""LangGraph runner.

Builds a compiled LangGraph for a given execution context and invokes it
asynchronously. The compiled graph is intentionally rebuilt per execution
because each node closure captures the per-execution
:class:`ExecutionContext`; this trades a bit of compile cost for a much
simpler programming model in workflows.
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
        graph: CompiledStateGraph,
        initial_state: dict[str, Any],
        ctx: ExecutionContext,
    ) -> dict[str, Any]:
        # ``ctx`` is provided as a closure to nodes via the workflow's own
        # ``build_graph(ctx)`` function (see workflows/workflow_one/workflow.py)
        # so we don't need to pass it through ``ainvoke``'s config here.
        # That said, we still hand it through ``configurable`` so a workflow
        # can opt to read context off ``RunnableConfig`` instead of closure.
        result = await graph.ainvoke(
            initial_state,
            config={
                "configurable": {
                    "tenant_id": ctx.tenant_id,
                    "workflow_name": ctx.workflow_name,
                    "execution_id": str(ctx.execution_id),
                }
            },
        )
        return dict(result)
