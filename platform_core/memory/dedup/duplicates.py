"""Duplicate question detection via cosine similarity."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.memory.embeddings.embedding_service import EmbeddingService
from platform_core.storage.postgres.repositories.vector_entity_store import VectorEntityStore

QUESTION = "question"


@dataclass
class DupHit:
    question_ulid: str
    distance: float
    metadata: dict[str, Any] = field(default_factory=dict)


async def find_duplicates(
    session: AsyncSession,
    *,
    tenant_id: str,
    workflow_name: str,
    title: str,
    excerpt: str,
    threshold: float = 0.12,
    limit: int = 10,
) -> list[DupHit]:
    """Return existing questions that are very close to ``title + excerpt``.

    A distance <= ``threshold`` (cosine distance, lower = more similar) is
    treated as a duplicate. Caller should surface the hits to the user and
    optionally abort the run.
    """
    query = f"{title}\n\n{excerpt[:4000]}"
    emb = await EmbeddingService().embed_one(query)
    store = VectorEntityStore(
        session, tenant_id=tenant_id, workflow_name=workflow_name, doc_id=QUESTION
    )
    rows = await store.search(query_embedding=emb, k=limit)
    hits: list[DupHit] = []
    for entity in rows:
        # store.search returns score in [0, 1] where 1 = identical.
        # Convert to distance in [0, 1] for the threshold check.
        distance = 1.0 - (entity.score or 0.0)
        if distance <= threshold:
            hits.append(
                DupHit(
                    question_ulid=entity.metadata.get("ulid", ""),
                    distance=distance,
                    metadata=entity.metadata,
                )
            )
    return hits
