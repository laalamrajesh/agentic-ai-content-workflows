"""Top-level executor for a single SQS message.

Lifecycle:
1. Parse the message body.
2. Open a transactional DB session.
3. Mark the execution row ``running``.
4. Build :class:`ExecutionContext` (tenant-scoped repos via
   :class:`NodeExecutor`).
5. Resolve the workflow's compiled LangGraph from the registry.
6. Run it through :class:`WorkflowRunner`.
7. Mark the execution row ``succeeded`` or ``failed`` accordingly.
"""

from __future__ import annotations

import json
from typing import Any
from uuid import UUID

from apps.worker.execution.execution_context import ExecutionContext
from apps.worker.execution.execution_state_manager import ExecutionStateManager
from platform_core.observability.logging.logger import get_logger
from platform_core.observability.tracing.langfuse_tracer import get_langfuse_tracer
from platform_core.observability.tracing.trace_decorator import (
    reset_active_trace,
    set_active_trace,
    traced,
)
from platform_core.orchestration.node_executor import NodeExecutor
from platform_core.orchestration.workflow_runner import WorkflowRunner
from platform_core.shared.constants import (
    LF_META_EXECUTION_ID,
    LF_META_TENANT_ID,
    LF_META_WORKFLOW_NAME,
)
from platform_core.shared.enums import TraceKind
from platform_core.shared.exceptions import WorkflowNotFoundError
from platform_core.storage.postgres.session import session_scope
from workflows.workflow_registry import WORKFLOW_REGISTRY

log = get_logger(__name__)


class WorkflowExecutor:
    """Runs a single workflow execution end-to-end."""

    def __init__(self) -> None:
        self._runner = WorkflowRunner()
        self._tracer = get_langfuse_tracer()

    async def execute(self, message_body: str) -> None:
        payload = json.loads(message_body)
        execution_id = UUID(payload["execution_id"])
        tenant_id: str = payload["tenant_id"]
        workflow_name: str = payload["workflow_name"]

        if workflow_name not in WORKFLOW_REGISTRY:
            raise WorkflowNotFoundError(f"workflow '{workflow_name}' not registered")

        log.info(
            "execution.start",
            execution_id=str(execution_id),
            tenant_id=tenant_id,
            workflow_name=workflow_name,
        )

        # Open the root Langfuse trace and bind it as the active span so
        # nested @traced calls automatically nest under it.
        trace = self._tracer.trace(
            name=f"workflow:{workflow_name}",
            user_id=tenant_id,
            metadata={
                LF_META_TENANT_ID: tenant_id,
                LF_META_WORKFLOW_NAME: workflow_name,
                LF_META_EXECUTION_ID: str(execution_id),
            },
            tags=[f"tenant:{tenant_id}", f"workflow:{workflow_name}"],
        )
        trace_id: str | None = (
            getattr(trace, "trace_id", None) or getattr(trace, "id", None)
            if trace is not None
            else None
        )
        tokens = set_active_trace(trace, trace_id)

        try:
            await self._run(
                execution_id=execution_id,
                tenant_id=tenant_id,
                workflow_name=workflow_name,
                trace_id=trace_id,
            )
        finally:
            reset_active_trace(tokens)
            if trace is not None:
                try:
                    trace.update(output={"status": "complete"})
                except Exception:
                    pass
                try:
                    trace.end()
                except Exception:
                    pass
            self._tracer.flush()

    @traced(name="platform.workflow_executor.run", kind=TraceKind.WORKFLOW)
    async def _run(
        self,
        *,
        execution_id: UUID,
        tenant_id: str,
        workflow_name: str,
        trace_id: str | None,
    ) -> None:
        async with session_scope() as session:
            state_mgr = ExecutionStateManager(session)
            row = await state_mgr.get(execution_id)
            await state_mgr.mark_running(execution_id, langfuse_trace_id=trace_id)
            await session.commit()  # publish "running" before long work begins

            node_exec = NodeExecutor(
                session=session,
                tenant_id=tenant_id,
                workflow_name=workflow_name,
                execution_id=str(execution_id),
            )
            ctx = ExecutionContext(
                tenant_id=tenant_id,
                workflow_name=workflow_name,
                execution_id=execution_id,
                session=session,
                node_executor=node_exec,
                langfuse_trace_id=trace_id,
            )

            initial_state: dict[str, Any] = {
                "input": dict(row.input or {}),
                "output": {},
                "errors": [],
                "trace": [],
            }

            builder = WORKFLOW_REGISTRY[workflow_name]
            graph = builder(ctx)

            try:
                final_state = await self._runner.run(graph, initial_state, ctx)
                output = dict(final_state.get("output") or {})
                await state_mgr.mark_succeeded(execution_id, output=output)
                log.info(
                    "execution.success",
                    execution_id=str(execution_id),
                    tenant_id=tenant_id,
                    workflow_name=workflow_name,
                )
            except Exception as exc:
                await state_mgr.mark_failed(execution_id, exc=exc)
                log.error(
                    "execution.failure",
                    execution_id=str(execution_id),
                    tenant_id=tenant_id,
                    workflow_name=workflow_name,
                    error=str(exc),
                )
                raise
