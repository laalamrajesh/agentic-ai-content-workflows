"""Persist UC-A results into vector_documents."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind
from platform_core.memory.embeddings.embedding_service import EmbeddingService
from platform_core.memory.embeddings.artefact_embedding import maybe_embed_artefact_text
from platform_core.storage.postgres.repositories.vector_entity_store import VectorEntityStore
from workflows.dsa_question_generation.vector_doc_ids import QUESTION_DOC_ID, ARTEFACT_DOC_ID

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext

import ulid as _ulid


@traced(name="dsa_question_generation.persist_uc_a", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "persist", {})
    plan = state.get("plan") or {}
    arts = state.get("artefacts") or {}
    desc_md = str((arts.get("description") or {}).get("content_md", ""))
    title = str(plan.get("problem_name") or "Untitled")
    q_ulid = str(_ulid.new())
    svc = EmbeddingService()
    try:
        q_emb = await svc.embed_one(f"{title}\n\n{desc_md[:500]}")
    except Exception:
        q_emb = None
    q_store = VectorEntityStore(
        ctx.exec.session,
        tenant_id=ctx.exec.tenant_id,
        workflow_name=ctx.exec.workflow_name,
        doc_id=QUESTION_DOC_ID,
    )
    await q_store.upsert(
        ulid=q_ulid,
        content=desc_md or title,
        embedding=q_emb,
        metadata={
            "title": title,
            "source": "generated",
            "source_id": state.get("run_id", ""),
            "created_by_run_id": state.get("run_id", ""),
            "concept_slugs": state.get("concept_slugs", []),
        },
    )
    art_store = VectorEntityStore(
        ctx.exec.session,
        tenant_id=ctx.exec.tenant_id,
        workflow_name=ctx.exec.workflow_name,
        doc_id=ARTEFACT_DOC_ID,
    )
    for kind, blob in arts.items():
        if not isinstance(blob, dict):
            continue
        content = str(blob.get("content_md", ""))
        if not content.strip():
            continue
        art_emb = await maybe_embed_artefact_text(kind=kind, content_md=content)
        await art_store.upsert(
            ulid=str(_ulid.new()),
            content=content,
            embedding=art_emb,
            metadata={
                "kind": kind,
                "question_id": q_ulid,
                "structured": blob.get("structured"),
                "produced_by": blob.get("produced_by", ""),
                "created_by_run_id": state.get("run_id", ""),
            },
        )
    concept_slugs = state.get("concept_slugs") or []
    if concept_slugs:
        from platform_core.storage.postgres.repositories.question_concept_map_repository import QuestionConceptMapRepository
        qcm_repo = QuestionConceptMapRepository(ctx.exec.session)
        for slug in concept_slugs:
            try:
                await qcm_repo.upsert(tenant_id=ctx.exec.tenant_id, question_ulid=q_ulid, concept_slug=slug)
            except Exception:
                pass
    await ctx.exec.emit_event(
        "run.completed", "persist", {"question_ulid": q_ulid, "cost_usd": state.get("cost_usd", 0.0)}
    )
    await ctx.exec.emit_event("node.completed", "persist", {})
    return {"final_status": "COMPLETED", "output": {"question_ulid": q_ulid}}
