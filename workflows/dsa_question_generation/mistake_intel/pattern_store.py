"""Mistake-pattern upserts and guideline lookups using vector_documents."""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.storage.postgres.repositories.vector_entity_store import VectorEntityStore

MISTAKE_PATTERN = "mistake_pattern"
REPEAT_THRESHOLD = 3


async def upsert_after_failure(
    session: AsyncSession,
    *,
    tenant_id: str,
    workflow_name: str,
    signature: tuple[str, str, str],
    repeat_threshold: int = REPEAT_THRESHOLD,
) -> dict[str, Any]:
    """Upsert a mistake pattern row and return its metadata."""
    import ulid as _ulid

    kind, dim, snippet = signature
    store = VectorEntityStore(
        session, tenant_id=tenant_id, workflow_name=workflow_name, doc_id=MISTAKE_PATTERN
    )
    # Find existing pattern with the same signature.
    rows = await store.list(
        where={"artefact_kind": kind, "failing_dimension": dim}, limit=5
    )
    existing = next(
        (r for r in rows if r.metadata.get("snippet", "")[:50] == snippet[:50]),
        None,
    )
    if existing:
        count = int(existing.metadata.get("occurrence_count", 1)) + 1
        updated_meta = {**existing.metadata, "occurrence_count": count}
        if count >= repeat_threshold:
            updated_meta["guideline_injection"] = (
                f"[severity] Observed {count}x near-identical failures on "
                f"{kind} ({dim}). Require a rubric checklist before shipping."
            )
        await store.upsert(
            ulid=existing.ulid,
            content=snippet,
            embedding=None,
            metadata=updated_meta,
        )
        return updated_meta
    else:
        new_ulid = str(_ulid.new())
        meta = {
            "artefact_kind": kind,
            "failing_dimension": dim,
            "snippet": snippet,
            "occurrence_count": 1,
            "guideline_injection": (
                "[auto] Repeated failures detected — tighten authoring for "
                f"{kind}/{dim}."
            ),
        }
        await store.upsert(ulid=new_ulid, content=snippet, embedding=None, metadata=meta)
        return meta


async def guidelines_for(
    session: AsyncSession,
    *,
    tenant_id: str,
    workflow_name: str,
    artefact_kind: str,
    threshold: int = REPEAT_THRESHOLD,
) -> list[str]:
    """Return guideline strings for frequently-failing patterns."""
    store = VectorEntityStore(
        session, tenant_id=tenant_id, workflow_name=workflow_name, doc_id=MISTAKE_PATTERN
    )
    rows = await store.list(where={"artefact_kind": artefact_kind}, limit=20)
    texts: list[str] = []
    for row in rows:
        count = int(row.metadata.get("occurrence_count", 0))
        if count >= threshold:
            g = row.metadata.get("guideline_injection")
            if g:
                texts.append(str(g))
    return texts[:8]
