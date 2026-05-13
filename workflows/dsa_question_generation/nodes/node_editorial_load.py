"""UC-EDITORIAL: Load existing question for editorial generation stub."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="dsa_question_generation.editorial_load", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "editorial_load", {})
    payload = state.get("input_payload") or state.get("input") or {}
    question_ulid = str(payload.get("question_ulid") or "")
    description_md = str(payload.get("description_md") or "")
    solution_md = str(payload.get("solution_md") or "")
    if question_ulid and not description_md:
        try:
            from platform_core.storage.postgres.repositories.vector_entity_store import VectorEntityStore
            from workflows.dsa_question_generation.vector_doc_ids import ARTEFACT_DOC_ID
            store = VectorEntityStore(
                ctx.exec.session,
                tenant_id=ctx.exec.tenant_id,
                workflow_name=ctx.exec.workflow_name,
                doc_id=ARTEFACT_DOC_ID,
            )
            records = await store.list_by_metadata({"question_id": question_ulid})
            for rec in records:
                kind = (rec.metadata or {}).get("kind", "")
                if kind == "description":
                    description_md = rec.content or ""
                elif kind == "solution":
                    solution_md = rec.content or ""
        except Exception:
            pass
    artefacts = dict(state.get("artefacts") or {})
    if description_md:
        artefacts["description"] = {"content_md": description_md, "produced_by": "loaded"}
    if solution_md:
        artefacts["solution"] = {"content_md": solution_md, "produced_by": "loaded"}
    patch: dict[str, Any] = {
        "artefacts": artefacts,
        "editorial_question_ulid": question_ulid,
    }
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "editorial_load", {"question_ulid": question_ulid})
    return patch
