"""Library API: list questions, get details, trigger editorial/MCQ jobs."""
from __future__ import annotations
from typing import Any
from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field
from apps.api.dependencies import require_tenant_id
from platform_core.storage.postgres.session import session_scope
from platform_core.observability.logging.logger import get_logger

log = get_logger(__name__)
router = APIRouter(prefix="/v1", tags=["library"])

class QuestionListItem(BaseModel):
    ulid: str
    title: str
    source: str | None = None
    concept_slugs: list[str] = []
    created_at: str | None = None

class QuestionFullResponse(BaseModel):
    ulid: str
    title: str
    description_md: str
    artefacts: list[dict[str, Any]] = []
    concept_slugs: list[str] = []

class GenerateJobResponse(BaseModel):
    run_id: str
    message: str

@router.get("/library/questions", response_model=list[QuestionListItem])
async def list_questions(
    tenant_id: str = Depends(require_tenant_id),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[QuestionListItem]:
    from platform_core.storage.postgres.repositories.vector_entity_store import VectorEntityStore
    async with session_scope() as session:
        store = VectorEntityStore(session, tenant_id=tenant_id, workflow_name="dsa_question_generation", doc_id="question")
        rows = await store.list(limit=limit, offset=offset)
    return [
        QuestionListItem(
            ulid=r.ulid,
            title=r.metadata.get("title", ""),
            source=r.metadata.get("source"),
            concept_slugs=r.metadata.get("concept_slugs", []),
            created_at=None,
        )
        for r in rows
    ]

@router.get("/library/questions/{question_ulid}", response_model=QuestionFullResponse)
async def get_question(
    question_ulid: str,
    tenant_id: str = Depends(require_tenant_id),
) -> QuestionFullResponse:
    from platform_core.storage.postgres.repositories.vector_entity_store import VectorEntityStore
    async with session_scope() as session:
        q_store = VectorEntityStore(session, tenant_id=tenant_id, workflow_name="dsa_question_generation", doc_id="question")
        question = await q_store.get(ulid=question_ulid)
        if not question:
            raise HTTPException(404, "question not found")
        a_store = VectorEntityStore(session, tenant_id=tenant_id, workflow_name="dsa_question_generation", doc_id="artefact")
        artefacts = await a_store.list(where={"question_id": question_ulid})
    return QuestionFullResponse(
        ulid=question.ulid,
        title=question.metadata.get("title", ""),
        description_md=question.content,
        artefacts=[{"kind": a.metadata.get("kind"), "content_md": a.content[:2000], "ulid": a.ulid} for a in artefacts],
        concept_slugs=question.metadata.get("concept_slugs", []),
    )

@router.post("/library/questions/{question_ulid}/generate-editorial", response_model=GenerateJobResponse)
async def generate_editorial(
    question_ulid: str,
    tenant_id: str = Depends(require_tenant_id),
) -> GenerateJobResponse:
    import ulid
    from platform_core.storage.postgres.repositories.run_repository import RunRepository
    from apps.api.services.workflow_trigger_service import WorkflowTriggerService
    run_id = str(ulid.new())
    async with session_scope() as session:
        await RunRepository(session).create(id=run_id, tenant_id=tenant_id, use_case="UC_EDITORIAL")
        svc = WorkflowTriggerService(session)
        await svc.trigger(tenant_id=tenant_id, workflow_name="dsa_question_generation",
                          input_payload={"use_case": "UC_EDITORIAL", "kind": "editorial", "question_id_anchor": question_ulid, "run_id": run_id})
    return GenerateJobResponse(run_id=run_id, message="editorial generation started")

@router.post("/library/questions/{question_ulid}/generate-mcq", response_model=GenerateJobResponse)
async def generate_mcq(
    question_ulid: str,
    tenant_id: str = Depends(require_tenant_id),
) -> GenerateJobResponse:
    import ulid
    from platform_core.storage.postgres.repositories.run_repository import RunRepository
    from apps.api.services.workflow_trigger_service import WorkflowTriggerService
    run_id = str(ulid.new())
    async with session_scope() as session:
        await RunRepository(session).create(id=run_id, tenant_id=tenant_id, use_case="UC_MCQ")
        svc = WorkflowTriggerService(session)
        await svc.trigger(tenant_id=tenant_id, workflow_name="dsa_question_generation",
                          input_payload={"use_case": "UC_MCQ", "kind": "mcq", "question_id_anchor": question_ulid, "run_id": run_id})
    return GenerateJobResponse(run_id=run_id, message="MCQ generation started")
