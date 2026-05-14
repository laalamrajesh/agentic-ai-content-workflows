"""Repository for approval_queue table."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.storage.postgres.models.approval_queue_model import ApprovalQueueModel


class ApprovalQueueRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def enqueue(
        self,
        *,
        tenant_id: str,
        run_id: str,
        artefact_kind: str,
        artefact_ulid: str,
        payload: dict[str, Any] | None = None,
    ) -> ApprovalQueueModel:
        row = ApprovalQueueModel(
            tenant_id=tenant_id,
            run_id=run_id,
            artefact_kind=artefact_kind,
            artefact_ulid=artefact_ulid,
            status="PENDING",
            payload=payload or {},
        )
        self._session.add(row)
        await self._session.flush()
        return row

    async def list_pending(
        self, *, tenant_id: str, limit: int = 50
    ) -> list[ApprovalQueueModel]:
        stmt = (
            select(ApprovalQueueModel)
            .where(
                ApprovalQueueModel.tenant_id == tenant_id,
                ApprovalQueueModel.status == "PENDING",
            )
            .order_by(ApprovalQueueModel.created_at)
            .limit(limit)
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def update_status(
        self,
        *,
        tenant_id: str,
        item_id: int,
        status: str,
        reviewer_id: str | None = None,
        reviewer_notes: str | None = None,
    ) -> None:
        values: dict[str, Any] = {"status": status}
        if reviewer_id:
            values["reviewer_id"] = reviewer_id
        if reviewer_notes is not None:
            values["reviewer_notes"] = reviewer_notes
        await self._session.execute(
            update(ApprovalQueueModel)
            .where(
                ApprovalQueueModel.id == item_id,
                ApprovalQueueModel.tenant_id == tenant_id,
            )
            .values(**values)
        )
