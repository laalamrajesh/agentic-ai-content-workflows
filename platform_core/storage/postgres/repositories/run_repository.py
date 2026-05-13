"""Repository for runs table."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.storage.postgres.models.run_model import RunModel


class RunRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        *,
        id: str,
        tenant_id: str,
        use_case: str,
        status: str = "RUNNING",
        state_blob: dict[str, Any] | None = None,
        workflow_execution_id: Any | None = None,
    ) -> RunModel:
        row = RunModel(
            id=id,
            tenant_id=tenant_id,
            use_case=use_case,
            status=status,
            state_blob=state_blob or {},
            workflow_execution_id=workflow_execution_id,
        )
        self._session.add(row)
        await self._session.flush()
        return row

    async def get(self, *, tenant_id: str, run_id: str) -> RunModel | None:
        stmt = select(RunModel).where(
            RunModel.id == run_id,
            RunModel.tenant_id == tenant_id,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def list(
        self, *, tenant_id: str, limit: int = 50, offset: int = 0, status: str | None = None
    ) -> list[RunModel]:
        stmt = (
            select(RunModel)
            .where(RunModel.tenant_id == tenant_id)
            .order_by(RunModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        if status:
            stmt = stmt.where(RunModel.status == status)
        return list((await self._session.execute(stmt)).scalars().all())

    async def update_status(
        self,
        *,
        tenant_id: str,
        run_id: str,
        status: str,
        final_error: str | None = None,
    ) -> None:
        values: dict[str, Any] = {"status": status}
        if final_error is not None:
            values["final_error"] = final_error
        await self._session.execute(
            update(RunModel)
            .where(RunModel.id == run_id, RunModel.tenant_id == tenant_id)
            .values(**values)
        )

    async def patch_state_blob(
        self, *, tenant_id: str, run_id: str, patch: dict[str, Any]
    ) -> None:
        row = await self.get(tenant_id=tenant_id, run_id=run_id)
        if row is None:
            return
        merged = {**(row.state_blob or {}), **patch}
        await self._session.execute(
            update(RunModel)
            .where(RunModel.id == run_id, RunModel.tenant_id == tenant_id)
            .values(state_blob=merged)
        )
