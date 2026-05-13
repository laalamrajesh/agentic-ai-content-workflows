"""Generic SSE stream route for workflow executions."""
from __future__ import annotations
import json
from fastapi import APIRouter, Depends
from sse_starlette.sse import EventSourceResponse
from apps.api.dependencies import require_tenant_id

router = APIRouter(prefix="/workflows", tags=["executions"])
TERMINAL_KINDS = frozenset({"run.completed", "run.failed", "run.awaiting_human"})

@router.get("/executions/{execution_id}/stream")
async def stream_execution(
    execution_id: str,
    tenant_id: str = Depends(require_tenant_id),
) -> EventSourceResponse:
    from platform_core.orchestration.events.event_publisher import get_event_publisher
    publisher = get_event_publisher()

    async def gen():
        if not publisher.enabled:
            yield {"event": "agent", "data": json.dumps({"kind": "stream.degraded", "execution_id": execution_id, "payload": {"reason": "redis_unavailable"}})}
            return
        async for evt in publisher.subscribe(execution_id):
            yield {"event": "agent", "data": json.dumps(evt)}
            if evt.get("kind") in TERMINAL_KINDS:
                break

    return EventSourceResponse(gen())
