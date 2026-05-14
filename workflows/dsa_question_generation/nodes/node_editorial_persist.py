"""UC-EDITORIAL: Persist editorial artefacts stub."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="dsa_question_generation.editorial_persist", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "editorial_persist", {})
    question_ulid = state.get("editorial_question_ulid") or ""
    arts = state.get("artefacts") or {}
    editorial_solution_md = str((arts.get("editorial_solution") or {}).get("content_md", ""))
    if editorial_solution_md and question_ulid:
        try:
            from platform_core.memory.embeddings.embedding_service import EmbeddingService
            from platform_core.storage.postgres.repositories.vector_entity_store import VectorEntityStore
            from workflows.dsa_question_generation.vector_doc_ids import ARTEFACT_DOC_ID
            import ulid as _ulid
            svc = EmbeddingService()
            emb = await svc.embed_one(editorial_solution_md[:500])
            store = VectorEntityStore(
                ctx.exec.session,
                tenant_id=ctx.exec.tenant_id,
                workflow_name=ctx.exec.workflow_name,
                doc_id=ARTEFACT_DOC_ID,
            )
            await store.upsert(
                ulid=str(_ulid.new()),
                content=editorial_solution_md,
                embedding=emb,
                metadata={
                    "kind": "editorial_solution",
                    "question_id": question_ulid,
                    "produced_by": "editorial_solution_worker",
                    "created_by_run_id": state.get("run_id", ""),
                },
            )
        except Exception:
            pass
    await ctx.exec.emit_event("run.completed", "editorial_persist", {"question_ulid": question_ulid})
    await ctx.exec.emit_event("node.completed", "editorial_persist", {})
    return {"final_status": "COMPLETED", "output": {"question_ulid": question_ulid}}
