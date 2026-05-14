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

Handles two message types:
  execute_run  — initial workflow invocation (default)
  resume_run   — HITL resume (re-enters interrupted graph via Command(resume=...))

The whole execution is wrapped in a single Langfuse v4 root span +
``propagate_attributes`` block so every nested observation (node spans
from the LangChain callback handler, LiteLLM generations, platform
helpers like retrieval/tools/mcp) inherits ``user_id`` / ``session_id``
/ ``tags`` / ``metadata`` automatically.
"""

from __future__ import annotations

import json
from contextlib import nullcontext
from typing import Any
from uuid import UUID

from apps.worker.execution.execution_context import ExecutionContext
from apps.worker.execution.execution_state_manager import ExecutionStateManager
from platform_core.observability.logging.logger import get_logger
from platform_core.observability.tracing.langfuse_tracer import get_langfuse_tracer
from platform_core.orchestration.events.event_publisher import get_event_publisher
from platform_core.orchestration.events.graph_context import (
    get_last_node,
    reset_graph_context,
    set_graph_context,
)
from platform_core.orchestration.node_executor import NodeExecutor
from platform_core.orchestration.workflow_runner import WorkflowRunner
from platform_core.shared.constants import (
    LF_META_EXECUTION_ID,
    LF_META_TENANT_ID,
    LF_META_WORKFLOW_NAME,
    MSG_ATTR_MSG_TYPE,
)
from platform_core.shared.exceptions import WorkflowNotFoundError
from platform_core.shared.settings import settings
from platform_core.storage.postgres.repositories.workflow_execution_repository import (
    WorkflowExecutionRepository,
)
from platform_core.storage.postgres.session import session_scope
from workflows.workflow_registry import WORKFLOW_REGISTRY

log = get_logger(__name__)

try:
    from langgraph.errors import GraphInterrupt
except ImportError:
    try:
        from langgraph.types import GraphInterrupt  # type: ignore[no-redef]
    except ImportError:
        GraphInterrupt = Exception  # type: ignore[misc,assignment]


def _unwrap_interrupt(exc: Exception) -> dict[str, Any]:
    """Extract the gate payload from a GraphInterrupt."""
    try:
        # langgraph stores interrupt values as .args[0] or .value
        val = getattr(exc, "value", None) or (exc.args[0] if exc.args else {})
        return val if isinstance(val, dict) else {}
    except Exception:
        return {}


class WorkflowExecutor:
    """Runs a single workflow execution end-to-end."""

    def __init__(self) -> None:
        self._runner = WorkflowRunner()
        self._tracer = get_langfuse_tracer()

    async def execute(self, message_body: str, message_attrs: dict[str, str] | None = None) -> None:
        attrs = message_attrs or {}
        msg_type = attrs.get(MSG_ATTR_MSG_TYPE, "execute_run")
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
            msg_type=msg_type,
        )

        try:
            await self._execute_traced(
                execution_id=execution_id,
                tenant_id=tenant_id,
                workflow_name=workflow_name,
                msg_type=msg_type,
                payload=payload,
            )
        finally:
            self._tracer.flush()

    async def _execute_traced(
        self,
        *,
        execution_id: UUID,
        tenant_id: str,
        workflow_name: str,
        msg_type: str,
        payload: dict[str, Any],
    ) -> None:
        """Open the Langfuse root span (when enabled) and run the workflow.

        Falls back to ``nullcontext()`` so the execution still works when
        Langfuse is disabled or fails to initialise.
        """

        root_cm: Any = nullcontext()
        propagate_cm: Any = nullcontext()
        trace_id: str | None = None

        if self._tracer.enabled:
            try:
                from langfuse import get_client, propagate_attributes

                langfuse = get_client()
                root_cm = langfuse.start_as_current_observation(
                    name=f"workflow:{workflow_name}",
                    as_type="span",
                    input={
                        "tenant_id": tenant_id,
                        "workflow_name": workflow_name,
                        "execution_id": str(execution_id),
                        "msg_type": msg_type,
                        "input": payload.get("input") or {},
                    },
                )
                propagate_cm = propagate_attributes(
                    trace_name=f"workflow:{workflow_name}",
                    user_id=tenant_id,
                    session_id=str(execution_id),
                    tags=[
                        f"tenant:{tenant_id}",
                        f"workflow:{workflow_name}",
                        f"env:{settings.APP_ENV}",
                        f"msg_type:{msg_type}",
                    ],
                    metadata={
                        LF_META_TENANT_ID: tenant_id,
                        LF_META_WORKFLOW_NAME: workflow_name,
                        LF_META_EXECUTION_ID: str(execution_id),
                    },
                )
            except Exception:
                # Tracer wiring must never break execution.
                root_cm = nullcontext()
                propagate_cm = nullcontext()

        with root_cm as root_span, propagate_cm:
            if self._tracer.enabled:
                try:
                    from langfuse import get_client

                    trace_id = get_client().get_current_trace_id()
                except Exception:
                    trace_id = None

            try:
                async with session_scope() as session:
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
                    graph_ctx_tokens = set_graph_context(
                        publisher=get_event_publisher(),
                        run_id=str(execution_id),
                        checkpoint_fn=lambda patch: WorkflowExecutionRepository(session)
                        .patch_state_blob(execution_id, patch),
                    )
                    try:
                        builder = WORKFLOW_REGISTRY[workflow_name]
                        graph = builder(ctx)

                        if msg_type == "execute_run":
                            await self._run_initial(ctx, graph, payload, session)
                        elif msg_type == "resume_run":
                            await self._run_resume(ctx, graph, payload, session)
                        else:
                            raise ValueError(f"unknown msg_type={msg_type!r}")
                    finally:
                        reset_graph_context(graph_ctx_tokens)
            finally:
                if root_span is not None:
                    try:
                        root_span.update(output={"status": "complete"})
                    except Exception:
                        pass

    async def _run_initial(self, ctx: ExecutionContext, graph: Any, payload: dict[str, Any], session: Any) -> None:
        state_mgr = ExecutionStateManager(session)
        await state_mgr.mark_running(ctx.execution_id, langfuse_trace_id=ctx.langfuse_trace_id)
        await session.commit()

        initial_state: dict[str, Any] = {
            "input": dict(payload.get("input") or {}),
            "output": {},
            "errors": [],
            "trace": [],
        }
        try:
            final_state = await self._runner.run(graph, initial_state, ctx)
            output = dict(final_state.get("output") or {})
            await state_mgr.mark_succeeded(ctx.execution_id, output=output)
            await ctx.node_executor.emit_event(
                "run.completed", get_last_node() or "__end__", {"status": "succeeded"}
            )
            log.info(
                "execution.success",
                execution_id=str(ctx.execution_id),
                tenant_id=ctx.tenant_id,
            )
        except GraphInterrupt as gi:
            await self._handle_interrupt(ctx, gi, session)
        except Exception as exc:
            await state_mgr.mark_failed(ctx.execution_id, error=str(exc))
            await ctx.node_executor.emit_event(
                "run.failed", get_last_node() or "?", {"error": str(exc)[:500]}
            )
            log.error(
                "execution.failure",
                execution_id=str(ctx.execution_id),
                tenant_id=ctx.tenant_id,
                error=str(exc),
            )
            raise

    async def _run_resume(self, ctx: ExecutionContext, graph: Any, payload: dict[str, Any], session: Any) -> None:
        exec_repo = WorkflowExecutionRepository(session)
        resume_payload = payload.get("resume_payload") or {}
        await exec_repo.mark_resumed(ctx.execution_id, resume_payload)
        await session.commit()

        try:
            final_state = await self._runner.resume(graph, resume_payload, ctx)
            output = dict(final_state.get("output") or {})
            state_mgr = ExecutionStateManager(session)
            await state_mgr.mark_succeeded(ctx.execution_id, output=output)
            await ctx.node_executor.emit_event(
                "run.completed", get_last_node() or "__end__", {"status": "succeeded"}
            )
            log.info(
                "execution.resume_success",
                execution_id=str(ctx.execution_id),
                tenant_id=ctx.tenant_id,
            )
        except GraphInterrupt as gi:
            await self._handle_interrupt(ctx, gi, session)
        except Exception as exc:
            state_mgr = ExecutionStateManager(session)
            await state_mgr.mark_failed(ctx.execution_id, error=str(exc))
            await ctx.node_executor.emit_event(
                "run.failed", get_last_node() or "?", {"error": str(exc)[:500]}
            )
            log.error(
                "execution.resume_failure",
                execution_id=str(ctx.execution_id),
                error=str(exc),
            )
            raise

    async def _handle_interrupt(self, ctx: ExecutionContext, exc: Exception, session: Any) -> None:
        gate_payload = _unwrap_interrupt(exc)
        exec_repo = WorkflowExecutionRepository(session)
        await exec_repo.mark_awaiting_human(ctx.execution_id, gate_payload)
        await ctx.node_executor.emit_event(
            "run.awaiting_human",
            get_last_node() or "?",
            gate_payload,
        )
        log.info(
            "execution.awaiting_human",
            execution_id=str(ctx.execution_id),
            tenant_id=ctx.tenant_id,
        )
