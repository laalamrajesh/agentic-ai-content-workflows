"""Workflow execution row CRUD."""

from __future__ import annotations

import asyncio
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

# Per-run asyncio locks to prevent concurrent state_blob merge conflicts.
_state_locks: dict[UUID, asyncio.Lock] = {}
_state_locks_lock = asyncio.Lock()


async def _get_state_lock(execution_id: UUID) -> asyncio.Lock:
    async with _state_locks_lock:
        if execution_id not in _state_locks:
            _state_locks[execution_id] = asyncio.Lock()
        return _state_locks[execution_id]


def _deep_merge(base: dict, patch: dict) -> dict:
    result = dict(base)
    for k, v in patch.items():
        if k in result and isinstance(result[k], dict) and isinstance(v, dict):
            result[k] = _deep_merge(result[k], v)
        else:
            result[k] = v
    return result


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

    async def mark_awaiting_human(
        self, execution_id: UUID, gate_payload: dict[str, Any]
    ) -> None:
        await self._session.execute(
            update(WorkflowExecutionModel)
            .where(WorkflowExecutionModel.id == execution_id)
            .values(
                status=ExecutionStatus.AWAITING_HUMAN.value,
                gate_payload=gate_payload,
            )
        )

    async def mark_resumed(
        self, execution_id: UUID, resume_payload: dict[str, Any]
    ) -> None:
        await self._session.execute(
            update(WorkflowExecutionModel)
            .where(WorkflowExecutionModel.id == execution_id)
            .values(
                status=ExecutionStatus.RUNNING.value,
                last_resume_payload=resume_payload,
                gate_payload=None,
            )
        )

    async def patch_state_blob(self, execution_id: UUID, patch: dict[str, Any]) -> None:
        lock = await _get_state_lock(execution_id)
        async with lock:
            row = await self.get(execution_id)
            merged = _deep_merge(dict(row.state_blob or {}), patch)
            await self._session.execute(
                update(WorkflowExecutionModel)
                .where(WorkflowExecutionModel.id == execution_id)
                .values(state_blob=merged)
            )
