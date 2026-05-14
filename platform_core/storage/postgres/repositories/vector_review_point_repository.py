"""Repository for vector_review_points table."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.shared.settings import settings
from platform_core.storage.postgres.models.vector_review_point_model import (
    VectorReviewPointModel,
)


def _zero_vector() -> list[float]:
    return [0.0] * settings.EMBEDDING_DIMENSIONS


class VectorReviewPointRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(
        self,
        *,
        tenant_id: str,
        workflow_name: str,
        node_name: str,
        run_id: str | None,
        content_md: str,
        embedding: list[float] | None,
        metadata: dict[str, Any],
    ) -> VectorReviewPointModel:
        row = VectorReviewPointModel(
            tenant_id=tenant_id,
            workflow_name=workflow_name,
            node_name=node_name,
            run_id=run_id,
            doc_id="review_point",
            content=content_md,
            embedding=embedding if embedding is not None else _zero_vector(),
            doc_metadata=metadata,
        )
        self._session.add(row)
        await self._session.flush()
        return row

    async def list_for_run(
        self,
        *,
        tenant_id: str,
        workflow_name: str,
        run_id: str,
    ) -> list[VectorReviewPointModel]:
        stmt = (
            select(VectorReviewPointModel)
            .where(
                VectorReviewPointModel.tenant_id == tenant_id,
                VectorReviewPointModel.workflow_name == workflow_name,
                VectorReviewPointModel.run_id == run_id,
            )
            .order_by(VectorReviewPointModel.created_at)
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def list_for_node(
        self,
        *,
        tenant_id: str,
        workflow_name: str,
        node_name: str,
        limit: int = 10,
    ) -> list[VectorReviewPointModel]:
        stmt = (
            select(VectorReviewPointModel)
            .where(
                VectorReviewPointModel.tenant_id == tenant_id,
                VectorReviewPointModel.workflow_name == workflow_name,
                VectorReviewPointModel.node_name == node_name,
            )
            .order_by(VectorReviewPointModel.created_at.desc())
            .limit(limit)
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def search(
        self,
        *,
        tenant_id: str,
        workflow_name: str,
        node_name: str,
        query_embedding: list[float],
        k: int = 5,
    ) -> list[tuple[VectorReviewPointModel, float]]:
        distance = VectorReviewPointModel.embedding.cosine_distance(query_embedding)
        stmt = (
            select(VectorReviewPointModel, distance.label("d"))
            .where(
                VectorReviewPointModel.tenant_id == tenant_id,
                VectorReviewPointModel.workflow_name == workflow_name,
                VectorReviewPointModel.node_name == node_name,
            )
            .order_by("d")
            .limit(k)
        )
        rows = (await self._session.execute(stmt)).all()
        return [(row[0], float(row[1])) for row in rows]
