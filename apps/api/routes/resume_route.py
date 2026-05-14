"""Generic resume route for workflow executions."""
from __future__ import annotations
from typing import Any
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from apps.api.dependencies import require_tenant_id
from platform_core.storage.postgres.session import session_scope

router = APIRouter(prefix="/workflows", tags=["executions"])

class ResumeBody(BaseModel):
    resume_payload: dict[str, Any] = {}

@router.post("/executions/{execution_id}/resume")
async def resume_execution(
    execution_id: str,
    body: ResumeBody,
    tenant_id: str = Depends(require_tenant_id),
) -> dict[str, str]:
    from apps.api.services.workflow_trigger_service import WorkflowTriggerService
    async with session_scope() as session:
        svc = WorkflowTriggerService(session)
        try:
            await svc.enqueue_resume(execution_id=UUID(execution_id), resume_payload=body.resume_payload)
        except ValueError as e:
            raise HTTPException(400, str(e))
    return {"execution_id": execution_id, "status": "enqueued"}
