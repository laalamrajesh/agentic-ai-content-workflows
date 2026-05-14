"""Tenant-scoped domain retrieval helpers for the DSA question generation workflow.

These helpers wrap VectorEntityStore and VectorReviewPointRepository so workflow
nodes don't have to know about table internals. They are called from workflow
nodes as:

    hits = await similar_questions(ctx.exec.session, tenant_id=ctx.tenant_id,
                                   workflow_name=ctx.workflow_name, query=desc, k=3)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.memory.embeddings.embedding_service import EmbeddingService
from platform_core.storage.postgres.repositories.competitor_concept_map_repository import (
    CompetitorConceptMapRepository,
)
from platform_core.storage.postgres.repositories.vector_entity_store import VectorEntityStore
from platform_core.storage.postgres.repositories.vector_review_point_repository import (
    VectorReviewPointRepository,
)

QUESTION = "question"
ARTEFACT = "artefact"
FEEDBACK = "feedback"
MISTAKE_PATTERN = "mistake_pattern"
COMPETITOR_QUESTION = "competitor_question"


@dataclass
class RetrievalHit:
    ulid: str
    content: str
    metadata: dict[str, Any]
    score: float = 0.0


def _get_embeddings() -> EmbeddingService:
    return EmbeddingService()


async def similar_questions(
    session: AsyncSession,
    *,
    tenant_id: str,
    workflow_name: str,
    query: str,
    k: int = 3,
) -> list[RetrievalHit]:
    """Find the k most semantically similar questions to ``query``."""
    emb = await _get_embeddings().embed_one(query)
    store = VectorEntityStore(
        session, tenant_id=tenant_id, workflow_name=workflow_name, doc_id=QUESTION
    )
    rows = await store.search(query_embedding=emb, k=k)
    return [
        RetrievalHit(
            ulid=r.metadata.get("ulid", ""),
            content=r.content,
            metadata=r.metadata,
            score=r.score or 0.0,
        )
        for r in rows
    ]


async def similar_artefacts(
    session: AsyncSession,
    *,
    tenant_id: str,
    workflow_name: str,
    artefact_kind: str,
    query: str,
    k: int = 3,
) -> list[RetrievalHit]:
    """Find the k most semantically similar artefacts of a given kind."""
    emb = await _get_embeddings().embed_one(query)
    store = VectorEntityStore(
        session, tenant_id=tenant_id, workflow_name=workflow_name, doc_id=ARTEFACT
    )
    rows = await store.search(query_embedding=emb, where={"kind": artefact_kind}, k=k)
    return [
        RetrievalHit(
            ulid=r.metadata.get("ulid", ""),
            content=r.content,
            metadata=r.metadata,
            score=r.score or 0.0,
        )
        for r in rows
    ]


async def recent_feedback(
    session: AsyncSession,
    *,
    tenant_id: str,
    workflow_name: str,
    artefact_kind: str,
    k: int = 5,
) -> list[dict[str, Any]]:
    """Return the k most recent feedback records for a given artefact kind."""
    store = VectorEntityStore(
        session, tenant_id=tenant_id, workflow_name=workflow_name, doc_id=FEEDBACK
    )
    rows = await store.list(where={"artefact_kind": artefact_kind}, limit=k)
    return [r.metadata for r in rows]


async def rubric_history(
    session: AsyncSession,
    *,
    tenant_id: str,
    workflow_name: str,
    node_name: str,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Return past review points for a given node (artefact kind) for rubric history RAG."""
    repo = VectorReviewPointRepository(session)
    rows = await repo.list_for_node(
        tenant_id=tenant_id,
        workflow_name=workflow_name,
        node_name=node_name,
        limit=limit,
    )
    return [
        {
            "verdict": r.doc_metadata.get("verdict"),
            "scores": r.doc_metadata.get("scores"),
            "content_md": r.content,
            "ts": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


async def competitor_examples(
    session: AsyncSession,
    *,
    tenant_id: str,
    workflow_name: str,
    concept_slug: str | None,
    k: int = 2,
) -> list[dict[str, Any]]:
    """Return competitor questions tagged with the given concept slug."""
    if not concept_slug:
        return []
    ulids = await CompetitorConceptMapRepository(session).list_ulids_for_concept(
        tenant_id=tenant_id, concept_slug=concept_slug, limit=k
    )
    if not ulids:
        return []
    store = VectorEntityStore(
        session,
        tenant_id=tenant_id,
        workflow_name=workflow_name,
        doc_id=COMPETITOR_QUESTION,
    )
    results = []
    for ulid in ulids:
        entity = await store.get(ulid=ulid)
        if entity:
            results.append(entity.metadata)
    return results
