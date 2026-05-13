"""Tenant-scoped agent config repository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.shared.exceptions import AgentConfigNotFoundError
from platform_core.storage.postgres.models.agent_config_model import AgentConfigModel


class AgentConfigRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(
        self,
        *,
        tenant_id: str,
        workflow_name: str,
        agent_name: str,
    ) -> AgentConfigModel:
        stmt = select(AgentConfigModel).where(
            AgentConfigModel.tenant_id == tenant_id,
            AgentConfigModel.workflow_name == workflow_name,
            AgentConfigModel.agent_name == agent_name,
        )
        cfg = (await self._session.execute(stmt)).scalar_one_or_none()
        if cfg is None:
            raise AgentConfigNotFoundError(
                f"agent_config not found: tenant={tenant_id} workflow={workflow_name} "
                f"agent={agent_name}"
            )
        return cfg

    async def upsert(
        self,
        *,
        tenant_id: str,
        workflow_name: str,
        agent_name: str,
        model_config_json: dict,
        dspy_config: dict | None = None,
    ) -> AgentConfigModel:
        cfg = AgentConfigModel(
            tenant_id=tenant_id,
            workflow_name=workflow_name,
            agent_name=agent_name,
            model_config_json=model_config_json,
            dspy_config=dspy_config or {},
        )
        self._session.add(cfg)
        await self._session.flush()
        return cfg
