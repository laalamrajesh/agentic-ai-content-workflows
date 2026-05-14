"""Repository for question_concept_map table."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.storage.postgres.models.question_concept_map_model import (
    QuestionConceptMapModel,
)


class QuestionConceptMapRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def upsert(
        self,
        *,
        tenant_id: str,
        question_ulid: str,
        concept_slug: str,
        weight: float = 1.0,
    ) -> QuestionConceptMapModel:
        stmt = select(QuestionConceptMapModel).where(
            QuestionConceptMapModel.tenant_id == tenant_id,
            QuestionConceptMapModel.question_ulid == question_ulid,
            QuestionConceptMapModel.concept_slug == concept_slug,
        )
        existing = (await self._session.execute(stmt)).scalar_one_or_none()
        if existing:
            existing.weight = weight
            await self._session.flush()
            return existing
        row = QuestionConceptMapModel(
            tenant_id=tenant_id,
            question_ulid=question_ulid,
            concept_slug=concept_slug,
            weight=weight,
        )
        self._session.add(row)
        await self._session.flush()
        return row

    async def list_concepts_for_question(
        self, *, tenant_id: str, question_ulid: str
    ) -> list[str]:
        stmt = select(QuestionConceptMapModel.concept_slug).where(
            QuestionConceptMapModel.tenant_id == tenant_id,
            QuestionConceptMapModel.question_ulid == question_ulid,
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def list_questions_for_concept(
        self, *, tenant_id: str, concept_slug: str, limit: int = 50
    ) -> list[str]:
        stmt = (
            select(QuestionConceptMapModel.question_ulid)
            .where(
                QuestionConceptMapModel.tenant_id == tenant_id,
                QuestionConceptMapModel.concept_slug == concept_slug,
            )
            .limit(limit)
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def delete_for_question(self, *, tenant_id: str, question_ulid: str) -> None:
        await self._session.execute(
            delete(QuestionConceptMapModel).where(
                QuestionConceptMapModel.tenant_id == tenant_id,
                QuestionConceptMapModel.question_ulid == question_ulid,
            )
        )
