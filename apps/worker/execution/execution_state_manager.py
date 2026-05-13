"""Thin wrapper around :class:`WorkflowExecutionRepository`.

Centralizes status transitions in one place so the worker only needs to
say ``mark_running()`` / ``mark_succeeded()`` / ``mark_failed()`` without
re-typing the SQL update boilerplate.
"""

from __future__ import annotations

import traceback
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.shared.utils import truncate
from platform_core.storage.postgres.repositories.workflow_execution_repository import (
    WorkflowExecutionRepository,
)


class ExecutionStateManager:
    def __init__(self, session: AsyncSession) -> None:
        self._repo = WorkflowExecutionRepository(session)

    async def get(self, execution_id: UUID):
        return await self._repo.get(execution_id)

    async def mark_running(self, execution_id: UUID, *, langfuse_trace_id: str | None = None) -> None:
        await self._repo.mark_running(execution_id, langfuse_trace_id=langfuse_trace_id)

    async def mark_succeeded(self, execution_id: UUID, *, output: dict[str, Any]) -> None:
        await self._repo.mark_succeeded(execution_id, output=output)

    async def mark_failed(
        self,
        execution_id: UUID,
        *,
        exc: BaseException | None = None,
        error: str | None = None,
    ) -> None:
        if error is None and exc is not None:
            error = truncate(
                "".join(traceback.format_exception_only(type(exc), exc)).strip(),
                500,
            )
        await self._repo.mark_failed(execution_id, error=error or "")
