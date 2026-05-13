"""Generic Human-In-The-Loop (HITL) gate node.

Any workflow can call ``universal_manual_review_node`` to pause execution
and surface a review payload to the operator UI. On resume the workflow
receives a :class:`ManualGateResume` dict back from the interrupt.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

try:
    from langgraph.types import interrupt
except ImportError:
    # Fallback for older langgraph versions
    from langgraph.errors import GraphInterrupt

    def interrupt(value: Any) -> Any:  # type: ignore[misc]
        raise GraphInterrupt(value)


class ManualGatePayload(BaseModel):
    """Data surfaced to the human reviewer on interrupt."""

    gate_id: str
    title: str
    snapshot_md: str | None = None
    dimensions: list[dict[str, Any]] = []
    context: dict[str, Any] = {}


class ManualGateResume(BaseModel):
    """Data returned by the human reviewer on resume."""

    action: str = "APPROVE"
    comments: str | None = None
    edited_content_md: str | None = None
    next_key: str | None = None


def universal_manual_review_node(*, payload: ManualGatePayload) -> dict[str, Any]:
    """Raise a LangGraph interrupt, then return the resume value.

    LangGraph's ``interrupt()`` suspends execution and serialises
    ``payload`` into the checkpoint. When the run is resumed via
    ``Command(resume=...)`` LangGraph re-invokes the node; ``interrupt()``
    returns the resume value instead of raising this time.

    Returns a dict compatible with :class:`ManualGateResume`.
    """
    resume_value = interrupt(payload.model_dump())
    if isinstance(resume_value, dict):
        return ManualGateResume.model_validate(resume_value).model_dump()
    return ManualGateResume().model_dump()
