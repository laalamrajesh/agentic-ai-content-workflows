"""Tenant-scoped pgvector document repository.

Embedding operations and high-level retrieval orchestration live in
``platform_core.memory``. This repository is the thin SQL layer that the
``pgvector_store`` builds upon.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.storage.postgres.models.vector_document_model import VectorDocumentModel


class VectorDocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def upsert(
        self,
        *,
        tenant_id: str,
        workflow_name: str,
        doc_id: str,
        content: str,
        embedding: list[float],
        metadata: dict[str, Any] | None = None,
    ) -> VectorDocumentModel:
        # Naive insert; real systems would use ON CONFLICT to update in place.
        # Kept simple for boilerplate so dialect-specific upsert isn't required.
        existing = await self._get(
            tenant_id=tenant_id, workflow_name=workflow_name, doc_id=doc_id
        )
        if existing is not None:
            await self._session.execute(
                delete(VectorDocumentModel).where(VectorDocumentModel.id == existing.id)
            )
        row = VectorDocumentModel(
            tenant_id=tenant_id,
            workflow_name=workflow_name,
            doc_id=doc_id,
            content=content,
            embedding=embedding,
            doc_metadata=metadata or {},
        )
        self._session.add(row)
        await self._session.flush()
        return row

    async def search(
        self,
        *,
        tenant_id: str,
        workflow_name: str | None,
        query_embedding: list[float],
        k: int = 5,
    ) -> list[tuple[VectorDocumentModel, float]]:
        """Cosine-similarity search bounded by tenant.

        Returns ``(row, distance)`` tuples sorted ascending by distance.
        """

        distance = VectorDocumentModel.embedding.cosine_distance(query_embedding)
        stmt = select(VectorDocumentModel, distance.label("distance")).where(
            VectorDocumentModel.tenant_id == tenant_id
        )
        if workflow_name is not None:
            stmt = stmt.where(VectorDocumentModel.workflow_name == workflow_name)
        stmt = stmt.order_by(distance).limit(k)
        rows = (await self._session.execute(stmt)).all()
        return [(row[0], float(row[1])) for row in rows]

    async def _get(
        self, *, tenant_id: str, workflow_name: str, doc_id: str
    ) -> VectorDocumentModel | None:
        stmt = select(VectorDocumentModel).where(
            VectorDocumentModel.tenant_id == tenant_id,
            VectorDocumentModel.workflow_name == workflow_name,
            VectorDocumentModel.doc_id == doc_id,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()
