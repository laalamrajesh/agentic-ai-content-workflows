"""``workflow_two`` skeleton.

Replace this with your own LangGraph topology. Wire it into
``workflows.workflow_registry.WORKFLOW_REGISTRY`` once it builds.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from langgraph.graph.state import CompiledStateGraph

    from apps.worker.execution.execution_context import ExecutionContext


def build_graph(ctx: ExecutionContext) -> CompiledStateGraph:  # noqa: ARG001
    raise NotImplementedError(
        "workflow_two is a skeleton. Implement build_graph() and register the "
        "workflow in workflows/workflow_registry.py."
    )
