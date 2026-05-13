"""Per-execution context carried through workflow nodes.

Constructed by :class:`WorkflowExecutor` and bound to the running
LangGraph via the workflow's ``build_graph(ctx)`` function, so each node
sees ``ctx`` as a closure value (no need to pass it through state).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any
from uuid import UUID

if TYPE_CHECKING:  # pragma: no cover
    from sqlalchemy.ext.asyncio import AsyncSession

    from platform_core.orchestration.node_executor import NodeExecutor


@dataclass(slots=True)
class ExecutionContext:
    """Tenant- and workflow-scoped run context."""

    tenant_id: str
    workflow_name: str
    execution_id: UUID
    session: AsyncSession
    node_executor: NodeExecutor
    langfuse_trace_id: str | None = None
    metadata: dict[str, Any] | None = None

    @property
    def exec(self) -> NodeExecutor:
        """Short alias used by sample workflow code."""

        return self.node_executor
