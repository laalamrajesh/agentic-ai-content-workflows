"""Tenant-scoped prompt repository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.shared.exceptions import PromptNotFoundError
from platform_core.storage.postgres.models.prompt_model import PromptModel


class PromptRepository:
    """All queries here are filtered by ``tenant_id``.

    Resolution order when a version is not specified: the highest version
    for the (tenant, workflow, agent, key) tuple is returned.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(
        self,
        *,
        tenant_id: str,
        workflow_name: str,
        agent_name: str,
        key: str,
        version: int | None = None,
    ) -> PromptModel:
        stmt = select(PromptModel).where(
            PromptModel.tenant_id == tenant_id,
            PromptModel.workflow_name == workflow_name,
            PromptModel.agent_name == agent_name,
            PromptModel.key == key,
        )
        if version is not None:
            stmt = stmt.where(PromptModel.version == version)
        else:
            stmt = stmt.order_by(PromptModel.version.desc())
        stmt = stmt.limit(1)

        prompt = (await self._session.execute(stmt)).scalar_one_or_none()
        if prompt is None:
            raise PromptNotFoundError(
                f"prompt not found: tenant={tenant_id} workflow={workflow_name} "
                f"agent={agent_name} key={key} version={version}"
            )
        return prompt

    async def upsert(
        self,
        *,
        tenant_id: str,
        workflow_name: str,
        agent_name: str,
        key: str,
        content: str,
        version: int = 1,
    ) -> PromptModel:
        prompt = PromptModel(
            tenant_id=tenant_id,
            workflow_name=workflow_name,
            agent_name=agent_name,
            key=key,
            version=version,
            content=content,
        )
        self._session.add(prompt)
        await self._session.flush()
        return prompt
