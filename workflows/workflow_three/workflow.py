"""``workflow_three`` skeleton."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from langgraph.graph.state import CompiledStateGraph

    from apps.worker.execution.execution_context import ExecutionContext


def build_graph(ctx: ExecutionContext) -> CompiledStateGraph:  # noqa: ARG001
    raise NotImplementedError(
        "workflow_three is a skeleton. Implement build_graph() and register the "
        "workflow in workflows/workflow_registry.py."
    )
