"""HTTP routes for triggering workflows and polling execution status."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.schemas.trigger_workflow_schema import (
    ExecutionStatusResponse,
    TriggerWorkflowRequest,
    TriggerWorkflowResponse,
)
from apps.api.services.workflow_trigger_service import WorkflowTriggerService
from platform_core.shared.exceptions import (
    ConfigurationError,
    TenantNotFoundError,
    WorkflowNotFoundError,
)
from platform_core.storage.postgres.repositories.workflow_execution_repository import (
    WorkflowExecutionRepository,
)
from platform_core.storage.postgres.session import get_session

router = APIRouter(prefix="/workflows", tags=["workflows"])


@router.post(
    "/trigger",
    response_model=TriggerWorkflowResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def trigger_workflow(
    request: TriggerWorkflowRequest,
    session: AsyncSession = Depends(get_session),
) -> TriggerWorkflowResponse:
    service = WorkflowTriggerService(session)
    try:
        execution_id = await service.trigger(
            tenant_id=request.tenant_id,
            workflow_name=request.workflow_name,
            input_payload=request.input,
        )
    except TenantNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except WorkflowNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ConfigurationError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return TriggerWorkflowResponse(
        execution_id=execution_id,
        status="queued",
        workflow_name=request.workflow_name,
        tenant_id=request.tenant_id,
    )


@router.get(
    "/executions/{execution_id}",
    response_model=ExecutionStatusResponse,
)
async def get_execution(
    execution_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> ExecutionStatusResponse:
    repo = WorkflowExecutionRepository(session)
    try:
        row = await repo.get(execution_id)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return ExecutionStatusResponse(
        execution_id=row.id,
        tenant_id=row.tenant_id,
        workflow_name=row.workflow_name,
        status=row.status,
        input=row.input or {},
        output=row.output,
        error=row.error,
        langfuse_trace_id=row.langfuse_trace_id,
        created_at=row.created_at,
        started_at=row.started_at,
        finished_at=row.finished_at,
    )
