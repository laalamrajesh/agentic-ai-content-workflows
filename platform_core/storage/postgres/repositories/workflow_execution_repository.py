"""Workflow execution row CRUD."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.shared.enums import ExecutionStatus
from platform_core.shared.exceptions import ExecutionNotFoundError
from platform_core.shared.utils import utcnow
from platform_core.storage.postgres.models.workflow_execution_model import (
    WorkflowExecutionModel,
)


class WorkflowExecutionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        *,
        execution_id: UUID,
        tenant_id: str,
        workflow_name: str,
        input_payload: dict[str, Any],
    ) -> WorkflowExecutionModel:
        row = WorkflowExecutionModel(
            id=execution_id,
            tenant_id=tenant_id,
            workflow_name=workflow_name,
            status=ExecutionStatus.QUEUED.value,
            input=input_payload,
        )
        self._session.add(row)
        await self._session.flush()
        return row

    async def get(self, execution_id: UUID) -> WorkflowExecutionModel:
        row = await self._session.get(WorkflowExecutionModel, execution_id)
        if row is None:
            raise ExecutionNotFoundError(f"execution not found: {execution_id}")
        return row

    async def get_for_tenant(
        self, *, tenant_id: str, execution_id: UUID
    ) -> WorkflowExecutionModel | None:
        stmt = select(WorkflowExecutionModel).where(
            WorkflowExecutionModel.id == execution_id,
            WorkflowExecutionModel.tenant_id == tenant_id,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def mark_running(
        self, execution_id: UUID, *, langfuse_trace_id: str | None = None
    ) -> None:
        await self._session.execute(
            update(WorkflowExecutionModel)
            .where(WorkflowExecutionModel.id == execution_id)
            .values(
                status=ExecutionStatus.RUNNING.value,
                started_at=utcnow(),
                langfuse_trace_id=langfuse_trace_id,
            )
        )

    async def mark_succeeded(
        self,
        execution_id: UUID,
        *,
        output: dict[str, Any],
        finished_at: datetime | None = None,
    ) -> None:
        await self._session.execute(
            update(WorkflowExecutionModel)
            .where(WorkflowExecutionModel.id == execution_id)
            .values(
                status=ExecutionStatus.SUCCEEDED.value,
                output=output,
                finished_at=finished_at or utcnow(),
            )
        )

    async def mark_failed(
        self,
        execution_id: UUID,
        *,
        error: str,
        finished_at: datetime | None = None,
    ) -> None:
        await self._session.execute(
            update(WorkflowExecutionModel)
            .where(WorkflowExecutionModel.id == execution_id)
            .values(
                status=ExecutionStatus.FAILED.value,
                error=error,
                finished_at=finished_at or utcnow(),
            )
        )
