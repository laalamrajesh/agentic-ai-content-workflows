"""Process-wide workflow registry."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover
    from langgraph.graph.state import CompiledStateGraph
    from apps.worker.execution.execution_context import ExecutionContext

WorkflowBuilder = Callable[[Any], "CompiledStateGraph"]


def _build_workflow_one(ctx: "ExecutionContext") -> "CompiledStateGraph":
    from workflows.workflow_one.workflow import build_graph
    return build_graph(ctx)


def _build_dsa_question_generation(ctx: "ExecutionContext") -> "CompiledStateGraph":
    from workflows.dsa_question_generation.workflow import build_graph
    return build_graph(ctx)


WORKFLOW_REGISTRY: dict[str, WorkflowBuilder] = {
    "workflow_one": _build_workflow_one,
    "dsa_question_generation": _build_dsa_question_generation,
}
