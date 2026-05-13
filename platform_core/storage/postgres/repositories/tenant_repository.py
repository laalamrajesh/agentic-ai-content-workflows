"""Tenant CRUD."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.storage.postgres.models.tenant_model import TenantModel


class TenantRepository:
    """Read/write access to the ``tenants`` table.

    Multi-tenancy enforcement starts here: every other repository requires a
    ``tenant_id`` parameter, which the trigger API validates against this
    repository before enqueueing work.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, tenant_id: str) -> TenantModel | None:
        result = await self._session.execute(
            select(TenantModel).where(TenantModel.id == tenant_id)
        )
        return result.scalar_one_or_none()

    async def exists(self, tenant_id: str) -> bool:
        return (await self.get(tenant_id)) is not None

    async def create(self, tenant_id: str, name: str) -> TenantModel:
        tenant = TenantModel(id=tenant_id, name=name)
        self._session.add(tenant)
        await self._session.flush()
        return tenant
