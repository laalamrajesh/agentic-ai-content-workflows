"""Feedback API."""
from __future__ import annotations
from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from apps.api.dependencies import require_tenant_id
from platform_core.storage.postgres.session import session_scope

router = APIRouter(prefix="/v1", tags=["feedback"])

class FeedbackBody(BaseModel):
    artefact_kind: str
    content: str
    related_question_ulid: str | None = None

@router.post("/feedback")
async def submit_feedback(
    body: FeedbackBody,
    tenant_id: str = Depends(require_tenant_id),
) -> dict[str, str]:
    import ulid
    from platform_core.storage.postgres.repositories.vector_entity_store import VectorEntityStore
    async with session_scope() as session:
        store = VectorEntityStore(session, tenant_id=tenant_id, workflow_name="dsa_question_generation", doc_id="feedback")
        await store.upsert(
            ulid=str(ulid.new()),
            content=body.content,
            embedding=None,
            metadata={"artefact_kind": body.artefact_kind, "source": "api", "related_question_id": body.related_question_ulid},
        )
        await session.commit()
    return {"status": "recorded"}

@router.get("/admin/rubric-proposals")
async def list_rubric_proposals(tenant_id: str = Depends(require_tenant_id)) -> list[dict[str, Any]]:
    from platform_core.storage.postgres.repositories.approval_queue_repository import ApprovalQueueRepository
    async with session_scope() as session:
        items = await ApprovalQueueRepository(session).list_pending(tenant_id=tenant_id)
    return [{"id": i.id, "run_id": i.run_id, "artefact_kind": i.artefact_kind, "status": i.status} for i in items]
