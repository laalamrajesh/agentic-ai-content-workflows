"""Repository for concept_taxonomy table."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.storage.postgres.models.concept_taxonomy_model import ConceptTaxonomyModel


class ConceptTaxonomyRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, *, tenant_id: str, slug: str) -> ConceptTaxonomyModel | None:
        stmt = select(ConceptTaxonomyModel).where(
            ConceptTaxonomyModel.slug == slug,
            ConceptTaxonomyModel.tenant_id == tenant_id,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def list_all(self, *, tenant_id: str) -> list[ConceptTaxonomyModel]:
        stmt = (
            select(ConceptTaxonomyModel)
            .where(ConceptTaxonomyModel.tenant_id == tenant_id)
            .order_by(ConceptTaxonomyModel.slug)
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def upsert(
        self,
        *,
        tenant_id: str,
        slug: str,
        display_name: str,
        parent_slug: str | None = None,
        description: str | None = None,
    ) -> ConceptTaxonomyModel:
        existing = await self.get(tenant_id=tenant_id, slug=slug)
        if existing:
            existing.display_name = display_name
            existing.parent_slug = parent_slug
            existing.description = description
            await self._session.flush()
            return existing
        row = ConceptTaxonomyModel(
            slug=slug,
            tenant_id=tenant_id,
            display_name=display_name,
            parent_slug=parent_slug,
            description=description,
        )
        self._session.add(row)
        await self._session.flush()
        return row
