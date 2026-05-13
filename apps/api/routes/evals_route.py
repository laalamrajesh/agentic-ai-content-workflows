"""Evals API."""
from __future__ import annotations
from fastapi import APIRouter, Depends
from apps.api.dependencies import require_tenant_id
from platform_core.storage.postgres.session import session_scope

router = APIRouter(prefix="/v1", tags=["evals"])

@router.get("/evals/summary")
async def eval_summary(tenant_id: str = Depends(require_tenant_id)) -> list[dict]:
    from platform_core.storage.postgres.repositories.eval_run_repository import EvalRunRepository
    async with session_scope() as session:
        rows = await EvalRunRepository(session).list_for_kind(tenant_id=tenant_id, artefact_kind="description", limit=10)
    return [{"id": r.id, "artefact_kind": r.artefact_kind, "pass_rate": r.pass_rate, "run_at": r.run_at.isoformat() if r.run_at else None} for r in rows]
