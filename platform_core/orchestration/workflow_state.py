"""Default LangGraph state TypedDict.

Workflows are encouraged to extend this with their own keys (LangGraph
auto-merges TypedDict subclasses) but the core ``input``/``output``/
``errors`` fields are reserved for the platform.
"""

from __future__ import annotations

from typing import Any, TypedDict


class WorkflowState(TypedDict, total=False):
    """Shared state contract for all workflows.

    - ``input``: the JSON payload provided to the trigger API.
    - ``output``: the workflow's terminal result; the worker persists this
      back to the ``workflow_executions`` row on success.
    - ``errors``: optional error breadcrumbs that nodes append to.
    - ``trace``: per-node debug breadcrumbs (intermediate values, hit
      counts) useful when inspecting a run.
    """

    input: dict[str, Any]
    output: dict[str, Any]
    errors: list[str]
    trace: list[dict[str, Any]]

    # Generic HITL capability keys (workflows opt in by setting these)
    human_required: bool
    resume_continue_key: str | None
    human_gate_payload: dict[str, Any] | None
    last_node: str | None
