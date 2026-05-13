"""Process-wide workflow registry.

Each workflow registers a builder function ``build_graph(ctx)`` that
returns a compiled LangGraph. The trigger API validates that a request's
``workflow_name`` is a key in :data:`WORKFLOW_REGISTRY` before enqueueing,
and the worker resolves the same map at execution time.

To register a new workflow:

.. code-block:: python

    from workflows.my_workflow.workflow import build_graph as build_my_workflow

    WORKFLOW_REGISTRY["my_workflow"] = build_my_workflow

Keep the import inline (next to the registry entry) so removing a
workflow folder doesn't break unrelated workflows.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover
    from langgraph.graph.state import CompiledStateGraph

    from apps.worker.execution.execution_context import ExecutionContext

WorkflowBuilder = Callable[[Any], "CompiledStateGraph"]


def _build_workflow_one(ctx: ExecutionContext) -> CompiledStateGraph:
    from workflows.workflow_one.workflow import build_graph

    return build_graph(ctx)


WORKFLOW_REGISTRY: dict[str, WorkflowBuilder] = {
    "workflow_one": _build_workflow_one,
}
