"""Skills API: read-only listing of skills DB rows. NO /invoke endpoint."""
from __future__ import annotations
from typing import Any
from fastapi import APIRouter, Depends, Query
from apps.api.dependencies import require_tenant_id
from platform_core.storage.postgres.session import session_scope

router = APIRouter(prefix="/v1", tags=["skills"])

@router.get("/skills")
async def list_skills(
    tenant_id: str = Depends(require_tenant_id),
    workflow_name: str = Query(default="dsa_question_generation"),
) -> list[dict[str, Any]]:
    from platform_core.storage.postgres.repositories.skill_repository import SkillRepository
    async with session_scope() as session:
        rows = await SkillRepository(session).list(tenant_id=tenant_id, workflow_name=workflow_name)
    return [{"id": r.id, "key": r.key, "agent_name": r.agent_name, "content_preview": r.content_md[:200]} for r in rows]
