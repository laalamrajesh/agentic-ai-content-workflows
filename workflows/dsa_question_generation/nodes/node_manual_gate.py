"""Manual gate node - wraps platform's HITL interrupt."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind
from platform_core.orchestration.hitl.manual_gate import (
    ManualGatePayload,
    ManualGateResume,
    universal_manual_review_node,
)

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


def _utcnow_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()


@traced(name="dsa_question_generation.manual_gate", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext" = None) -> dict[str, Any]:
    payload = ManualGatePayload.model_validate(state.get("human_gate_payload") or {})
    resume = universal_manual_review_node(payload=payload)
    parsed = ManualGateResume.model_validate(resume)
    artefact_kind = state.get("manual_gate_artefact_kind", "")
    patch: dict[str, Any] = {
        "human_required": False,
        "human_gate_payload": None,
        "resume_continue_key": parsed.next_key,
    }
    if parsed.action == "EDIT" and parsed.edited_content_md:
        artefacts = dict(state.get("artefacts") or {})
        existing = dict(artefacts.get(artefact_kind) or {})
        existing["content_md"] = parsed.edited_content_md
        existing["produced_by"] = "manual_edit"
        artefacts[artefact_kind] = existing
        patch["artefacts"] = artefacts
    if parsed.comments:
        patch["feedback_log"] = (state.get("feedback_log") or []) + [{
            "artefact_kind": artefact_kind,
            "comments": parsed.comments,
            "action": parsed.action,
            "ts": _utcnow_iso(),
        }]
    if ctx:
        await ctx.exec.emit_event("human.resumed", "manual_gate", {"action": parsed.action})
    return patch
