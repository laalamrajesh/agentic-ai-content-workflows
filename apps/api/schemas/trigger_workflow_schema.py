"""Pydantic request/response schemas for the trigger API."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class TriggerWorkflowRequest(BaseModel):
    """Body of ``POST /workflows/trigger``.

    The PRD calls for ``tenant_id`` in the body since the boilerplate ships
    without auth. When auth is added, derive ``tenant_id`` from the
    credential and reject mismatches.
    """

    tenant_id: str = Field(..., min_length=1, max_length=64, description="Tenant slug.")
    workflow_name: str = Field(
        ...,
        min_length=1,
        max_length=128,
        description="Must be a key in ``workflows.workflow_registry.WORKFLOW_REGISTRY``.",
    )
    input: dict[str, Any] = Field(default_factory=dict, description="Arbitrary JSON workflow input.")


class TriggerWorkflowResponse(BaseModel):
    execution_id: UUID
    status: str
    workflow_name: str
    tenant_id: str


class ExecutionStatusResponse(BaseModel):
    execution_id: UUID
    tenant_id: str
    workflow_name: str
    status: str
    input: dict[str, Any]
    output: dict[str, Any] | None
    error: str | None
    langfuse_trace_id: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
