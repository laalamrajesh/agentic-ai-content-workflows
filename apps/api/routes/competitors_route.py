"""Competitors API."""
from __future__ import annotations
from fastapi import APIRouter, Depends, Query
from apps.api.dependencies import require_tenant_id
from platform_core.storage.postgres.session import session_scope

router = APIRouter(prefix="/v1", tags=["competitors"])

@router.get("/competitors/platforms")
async def list_platforms(tenant_id: str = Depends(require_tenant_id)) -> dict:
    from workflows.dsa_question_generation.scrapers.registry import AdapterRegistry
    return {"platforms": AdapterRegistry.known_platforms()}

@router.get("/competitors/coverage")
async def concept_coverage(tenant_id: str = Depends(require_tenant_id)) -> list[dict]:
    from platform_core.storage.postgres.repositories.competitor_concept_map_repository import CompetitorConceptMapRepository
    from platform_core.storage.postgres.repositories.concept_taxonomy_repository import ConceptTaxonomyRepository
    async with session_scope() as session:
        taxa = await ConceptTaxonomyRepository(session).list_all(tenant_id=tenant_id)
    return [{"slug": t.slug, "display_name": t.display_name} for t in taxa]

@router.get("/competitors/{platform}")
async def list_competitor_questions(
    platform: str,
    tenant_id: str = Depends(require_tenant_id),
    limit: int = Query(default=50, ge=1, le=500),
) -> list[dict]:
    from platform_core.storage.postgres.repositories.vector_entity_store import VectorEntityStore
    async with session_scope() as session:
        store = VectorEntityStore(session, tenant_id=tenant_id, workflow_name="dsa_question_generation", doc_id="competitor_question")
        rows = await store.list(where={"platform": platform}, limit=limit)
    return [{"ulid": r.ulid, **r.metadata} for r in rows]
