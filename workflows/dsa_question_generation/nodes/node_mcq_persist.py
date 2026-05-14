"""UC-MCQ: Persist MCQ pack artefacts stub."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="dsa_question_generation.mcq_persist", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "mcq_persist", {})
    question_ulid = (state.get("output") or {}).get("question_ulid", "")
    arts = state.get("artefacts") or {}
    mcq_kinds = ["mcq", "mmcq", "textual_q", "mcq_answer_key_check"]
    if question_ulid:
        try:
            from platform_core.memory.embeddings.embedding_service import EmbeddingService
            from platform_core.memory.embeddings.artefact_embedding import maybe_embed_artefact_text
            from platform_core.storage.postgres.repositories.vector_entity_store import VectorEntityStore
            from workflows.dsa_question_generation.vector_doc_ids import ARTEFACT_DOC_ID
            import ulid as _ulid
            store = VectorEntityStore(
                ctx.exec.session,
                tenant_id=ctx.exec.tenant_id,
                workflow_name=ctx.exec.workflow_name,
                doc_id=ARTEFACT_DOC_ID,
            )
            for kind in mcq_kinds:
                blob = arts.get(kind)
                if not isinstance(blob, dict):
                    continue
                content = str(blob.get("content_md", ""))
                if not content.strip():
                    continue
                emb = await maybe_embed_artefact_text(kind=kind, content_md=content)
                await store.upsert(
                    ulid=str(_ulid.new()),
                    content=content,
                    embedding=emb,
                    metadata={
                        "kind": kind,
                        "question_id": question_ulid,
                        "produced_by": blob.get("produced_by", ""),
                        "created_by_run_id": state.get("run_id", ""),
                    },
                )
        except Exception:
            pass
    await ctx.exec.emit_event("run.completed", "mcq_persist", {"question_ulid": question_ulid})
    await ctx.exec.emit_event("node.completed", "mcq_persist", {})
    return {"final_status": "COMPLETED", "output": {"question_ulid": question_ulid}}
