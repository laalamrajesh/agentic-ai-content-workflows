"""Tenant-scoped MCP server config repository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.storage.postgres.models.mcp_config_model import MCPConfigModel


class MCPConfigRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(
        self,
        *,
        tenant_id: str,
        workflow_name: str,
        agent_name: str,
        server_name: str,
    ) -> MCPConfigModel | None:
        stmt = select(MCPConfigModel).where(
            MCPConfigModel.tenant_id == tenant_id,
            MCPConfigModel.workflow_name == workflow_name,
            MCPConfigModel.agent_name == agent_name,
            MCPConfigModel.server_name == server_name,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def list_for_workflow(
        self,
        *,
        tenant_id: str,
        workflow_name: str,
    ) -> list[MCPConfigModel]:
        stmt = select(MCPConfigModel).where(
            MCPConfigModel.tenant_id == tenant_id,
            MCPConfigModel.workflow_name == workflow_name,
        )
        return list((await self._session.execute(stmt)).scalars().all())
