"""Repository for competitor_concept_map table."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.storage.postgres.models.competitor_concept_map_model import (
    CompetitorConceptMapModel,
)


class CompetitorConceptMapRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def upsert(
        self,
        *,
        tenant_id: str,
        competitor_question_ulid: str,
        concept_slug: str,
    ) -> CompetitorConceptMapModel:
        stmt = select(CompetitorConceptMapModel).where(
            CompetitorConceptMapModel.tenant_id == tenant_id,
            CompetitorConceptMapModel.competitor_question_ulid == competitor_question_ulid,
            CompetitorConceptMapModel.concept_slug == concept_slug,
        )
        existing = (await self._session.execute(stmt)).scalar_one_or_none()
        if existing:
            return existing
        row = CompetitorConceptMapModel(
            tenant_id=tenant_id,
            competitor_question_ulid=competitor_question_ulid,
            concept_slug=concept_slug,
        )
        self._session.add(row)
        await self._session.flush()
        return row

    async def list_ulids_for_concept(
        self, *, tenant_id: str, concept_slug: str, limit: int = 10
    ) -> list[str]:
        stmt = (
            select(CompetitorConceptMapModel.competitor_question_ulid)
            .where(
                CompetitorConceptMapModel.tenant_id == tenant_id,
                CompetitorConceptMapModel.concept_slug == concept_slug,
            )
            .limit(limit)
        )
        return list((await self._session.execute(stmt)).scalars().all())
