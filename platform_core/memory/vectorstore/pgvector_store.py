"""Tenant-scoped pgvector store.

Combines :class:`EmbeddingService` (for query encoding and ingestion) with
:class:`VectorDocumentRepository` (raw SQL). Indexing helpers for batch
ingestion live here too so workflow teams aren't forced to drop down to
the repository layer for routine knowledge-base updates.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.memory.embeddings.embedding_service import EmbeddingService
from platform_core.shared.types import RetrievalHit
from platform_core.storage.postgres.repositories.vector_document_repository import (
    VectorDocumentRepository,
)


class PgVectorStore:
    """High-level vector ops scoped to ``(tenant_id, workflow_name)``.

    The same instance can be reused across calls; both ingestion and
    retrieval respect the tenant boundary.
    """

    def __init__(
        self,
        *,
        session: AsyncSession,
        tenant_id: str,
        workflow_name: str | None,
        embeddings: EmbeddingService | None = None,
    ) -> None:
        self._repo = VectorDocumentRepository(session)
        self._tenant_id = tenant_id
        self._workflow_name = workflow_name
        self._embeddings = embeddings or EmbeddingService()

    async def upsert_documents(
        self,
        documents: list[dict[str, Any]],
    ) -> int:
        """Embed and persist ``documents``.

        Each document must have ``doc_id`` and ``content``. ``metadata``
        is optional. Returns the number of documents written.
        """

        if not documents:
            return 0
        contents = [d["content"] for d in documents]
        vectors = await self._embeddings.embed(contents)

        workflow = self._workflow_name or ""
        for doc, vec in zip(documents, vectors, strict=True):
            await self._repo.upsert(
                tenant_id=self._tenant_id,
                workflow_name=workflow,
                doc_id=doc["doc_id"],
                content=doc["content"],
                embedding=vec,
                metadata=doc.get("metadata"),
            )
        return len(documents)

    async def search(self, query: str, k: int = 5) -> list[RetrievalHit]:
        """Embed ``query`` and return the top-``k`` hits as plain dicts."""

        embedding = await self._embeddings.embed_one(query)
        rows = await self._repo.search(
            tenant_id=self._tenant_id,
            workflow_name=self._workflow_name,
            query_embedding=embedding,
            k=k,
        )
        hits: list[RetrievalHit] = []
        for row, distance in rows:
            hits.append(
                {
                    "doc_id": row.doc_id,
                    "content": row.content,
                    # Cosine distance is in [0, 2]; smaller is closer. Convert
                    # to a similarity-style score in (0, 1] for consumer-friendly
                    # ranking. Implementations needing the raw distance should
                    # use the repository directly.
                    "score": max(0.0, 1.0 - (distance / 2.0)),
                    "metadata": dict(row.doc_metadata or {}),
                }
            )
        return hits
