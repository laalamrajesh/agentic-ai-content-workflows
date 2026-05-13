"""Tenant-bound retrieval facade.

This is the API exposed to nodes via ``ctx.retriever``. It hides the
embedding service and store; the node only sees ``search(query, k=...)``.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.memory.embeddings.embedding_service import EmbeddingService
from platform_core.memory.vectorstore.pgvector_store import PgVectorStore
from platform_core.shared.constants import DEFAULT_RETRIEVAL_K
from platform_core.shared.types import RetrievalHit


class VectorRetriever:
    """Per-execution retrieval helper bound to ``(tenant_id, workflow_name)``."""

    def __init__(
        self,
        *,
        session: AsyncSession,
        tenant_id: str,
        workflow_name: str | None,
        embeddings: EmbeddingService | None = None,
    ) -> None:
        self._store = PgVectorStore(
            session=session,
            tenant_id=tenant_id,
            workflow_name=workflow_name,
            embeddings=embeddings,
        )

    async def search(
        self,
        query: str,
        *,
        k: int = DEFAULT_RETRIEVAL_K,
    ) -> list[RetrievalHit]:
        return await self._store.search(query=query, k=k)
