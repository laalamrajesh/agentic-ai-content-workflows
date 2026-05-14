"""Runs API: create, list, get, resume, stream."""
from __future__ import annotations
import json
from typing import Any
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sse_starlette.sse import EventSourceResponse
from platform_core.observability.logging.logger import get_logger
from platform_core.shared.settings import get_settings
from apps.api.dependencies import require_tenant_id
from apps.api.schemas.runs_schema import (
    CreateRunRequest, CreateRunResponse, ResumeRunBody, RunSummary, RunSnapshot,
)
from platform_core.storage.postgres.session import session_scope

log = get_logger(__name__)
router = APIRouter(prefix="/v1", tags=["runs"])

_ANCHOR_REQUIRED = frozenset({"UC_EDITORIAL", "UC_MCQ"})

@router.get("/runs", response_model=list[RunSummary])
async def list_runs(
    tenant_id: str = Depends(require_tenant_id),
    limit: int = Query(default=20, ge=1, le=200),
) -> list[RunSummary]:
    from platform_core.storage.postgres.repositories.run_repository import RunRepository
    async with session_scope() as session:
        runs = await RunRepository(session).list(tenant_id=tenant_id, limit=limit)
    return [RunSummary(run_id=r.id, status=r.status, use_case=r.use_case,
                       cost_usd=float(r.cost_usd or 0),
                       created_at=r.created_at.isoformat() if r.created_at else None)
            for r in runs]

@router.get("/runs/{run_id}", response_model=RunSnapshot)
async def get_run(run_id: str, tenant_id: str = Depends(require_tenant_id)) -> RunSnapshot:
    from platform_core.storage.postgres.repositories.run_repository import RunRepository
    async with session_scope() as session:
        run = await RunRepository(session).get(tenant_id=tenant_id, run_id=run_id)
    if not run:
        raise HTTPException(status_code=404, detail="run not found")
    state = run.state_blob or {}
    arts = []
    for kind, blob in (state.get("artefacts") or {}).items():
        if isinstance(blob, dict) and blob.get("content_md"):
            arts.append({"kind": kind, "content_preview": blob["content_md"][:500], "structured": blob.get("structured")})
    reviews = []
    for r in (state.get("reviews") or []):
        if isinstance(r, dict):
            reviews.append({"artefact_kind": r.get("artefact_kind", ""), "verdict": r.get("verdict", ""), "scores": r.get("scores", {})})
    return RunSnapshot(run_id=run.id, status=run.status, use_case=run.use_case,
                       cost_usd=float(run.cost_usd or 0), final_error=run.final_error,
                       state_blob=state, artefacts=arts, reviews=reviews)

@router.post("/runs", response_model=CreateRunResponse)
async def create_run(
    body: CreateRunRequest,
    tenant_id: str = Depends(require_tenant_id),
) -> CreateRunResponse:
    use_case = (body.use_case or "AUTO").strip().upper()
    if use_case in _ANCHOR_REQUIRED and not body.input.question_id_anchor:
        raise HTTPException(400, f"question_id_anchor required for use_case={use_case}")
    from platform_core.storage.postgres.repositories.run_repository import RunRepository
    from apps.api.services.workflow_trigger_service import WorkflowTriggerService
    from workflows.dsa_question_generation.pipeline_config import normalize_pipeline_config
    import ulid
    run_id = str(ulid.new())
    cfg = body.input.config.model_dump() if body.input.config else None
    pipeline_config = normalize_pipeline_config(cfg)
    input_payload = {**body.input.model_dump(), "use_case": use_case, "run_id": run_id,
                     "config": pipeline_config, "model_overrides": body.model_overrides or {}}
    async with session_scope() as session:
        await RunRepository(session).create(
            id=run_id, tenant_id=tenant_id, use_case=use_case,
            state_blob={"pipeline_config": pipeline_config, "input": input_payload},
        )
        svc = WorkflowTriggerService(session)
        await svc.trigger(tenant_id=tenant_id, workflow_name="dsa_question_generation",
                          input_payload=input_payload)
    return CreateRunResponse(run_id=run_id, stream_url=f"/v1/runs/{run_id}/stream")

@router.post("/runs/{run_id}/resume")
async def resume_run(
    run_id: str,
    body: ResumeRunBody,
    tenant_id: str = Depends(require_tenant_id),
) -> dict[str, str]:
    from apps.api.services.workflow_trigger_service import WorkflowTriggerService
    async with session_scope() as session:
        svc = WorkflowTriggerService(session)
        try:
            from platform_core.storage.postgres.repositories.run_repository import RunRepository
            run = await RunRepository(session).get(tenant_id=tenant_id, run_id=run_id)
            if not run or run.status != "AWAITING_HUMAN":
                raise HTTPException(400, "run not awaiting human review")
            exec_id = run.workflow_execution_id
            if not exec_id:
                raise HTTPException(400, "no linked execution found")
            await svc.enqueue_resume(execution_id=exec_id, resume_payload=body.model_dump())
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, str(e))
    return {"run_id": run_id, "status": "enqueued"}

TERMINAL_KINDS = frozenset({"run.completed", "run.failed", "run.awaiting_human"})

@router.get("/runs/{run_id}/stream")
async def stream_run(
    run_id: str,
    tenant_id: str = Depends(require_tenant_id),
) -> EventSourceResponse:
    from platform_core.orchestration.events.event_publisher import get_event_publisher
    publisher = get_event_publisher()

    async def gen():
        if not publisher.enabled:
            yield {"event": "agent", "data": json.dumps({"kind": "stream.degraded", "run_id": run_id, "payload": {"reason": "redis_unavailable"}})}
            return
        try:
            async for evt in publisher.subscribe(run_id):
                yield {"event": "agent", "data": json.dumps(evt)}
                if evt.get("kind") in TERMINAL_KINDS:
                    break
        except Exception as e:
            yield {"event": "agent", "data": json.dumps({"kind": "stream.degraded", "run_id": run_id, "payload": {"reason": str(e)}})}

    return EventSourceResponse(gen())
