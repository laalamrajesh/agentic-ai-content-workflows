"""Admin API: agent_configs CRUD."""
from __future__ import annotations
from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from apps.api.dependencies import require_tenant_id
from platform_core.storage.postgres.session import session_scope

router = APIRouter(prefix="/v1/admin", tags=["admin"])

class AgentConfigUpdate(BaseModel):
    model_config_json: dict[str, Any] = {}
    dspy_config: dict[str, Any] = {}

@router.get("/agent-configs")
async def list_agent_configs(tenant_id: str = Depends(require_tenant_id)) -> list[dict]:
    from platform_core.storage.postgres.repositories.agent_config_repository import AgentConfigRepository
    async with session_scope() as session:
        rows = await AgentConfigRepository(session).list(tenant_id=tenant_id, workflow_name="dsa_question_generation")
    return [{"id": r.id, "agent_name": r.agent_name, "model_config": r.model_config_json, "dspy_config": r.dspy_config} for r in rows]

@router.put("/agent-configs/{agent_name}")
async def update_agent_config(
    agent_name: str,
    body: AgentConfigUpdate,
    tenant_id: str = Depends(require_tenant_id),
) -> dict:
    from platform_core.storage.postgres.repositories.agent_config_repository import AgentConfigRepository
    async with session_scope() as session:
        repo = AgentConfigRepository(session)
        await repo.upsert(
            tenant_id=tenant_id,
            workflow_name="dsa_question_generation",
            agent_name=agent_name,
            model_config=body.model_config_json,
            dspy_config=body.dspy_config,
        )
        await session.commit()
    return {"status": "updated", "agent_name": agent_name}
