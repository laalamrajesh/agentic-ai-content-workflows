"""Tenant-scoped skill (markdown) repository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.shared.exceptions import SkillNotFoundError
from platform_core.storage.postgres.models.skill_model import SkillModel


class SkillRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(
        self,
        *,
        tenant_id: str,
        workflow_name: str,
        agent_name: str,
        key: str,
    ) -> SkillModel:
        stmt = select(SkillModel).where(
            SkillModel.tenant_id == tenant_id,
            SkillModel.workflow_name == workflow_name,
            SkillModel.agent_name == agent_name,
            SkillModel.key == key,
        )
        skill = (await self._session.execute(stmt)).scalar_one_or_none()
        if skill is None:
            raise SkillNotFoundError(
                f"skill not found: tenant={tenant_id} workflow={workflow_name} "
                f"agent={agent_name} key={key}"
            )
        return skill

    async def upsert(
        self,
        *,
        tenant_id: str,
        workflow_name: str,
        agent_name: str,
        key: str,
        content_md: str,
    ) -> SkillModel:
        skill = SkillModel(
            tenant_id=tenant_id,
            workflow_name=workflow_name,
            agent_name=agent_name,
            key=key,
            content_md=content_md,
        )
        self._session.add(skill)
        await self._session.flush()
        return skill
