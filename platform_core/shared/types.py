"""Common type aliases and lightweight typed dicts."""

from __future__ import annotations

from typing import Any, TypeAlias, TypedDict
from uuid import UUID

JSONScalar: TypeAlias = str | int | float | bool | None
JSONValue: TypeAlias = JSONScalar | list["JSONValue"] | dict[str, "JSONValue"]
JSONDict: TypeAlias = dict[str, JSONValue]

TenantId: TypeAlias = str
WorkflowName: TypeAlias = str
AgentName: TypeAlias = str
ExecutionId: TypeAlias = UUID


class SQSMessagePayload(TypedDict):
    """Schema of the message body the API publishes to SQS.

    Kept intentionally small; everything else is loaded from PostgreSQL by
    the worker using ``execution_id``.
    """

    execution_id: str
    tenant_id: str
    workflow_name: str


class RetrievalHit(TypedDict):
    doc_id: str
    content: str
    score: float
    metadata: dict[str, Any]


class ModelConfig(TypedDict, total=False):
    """Subset of LiteLLM kwargs we surface to workflows.

    Stored as JSONB in ``agent_configs.model_config``.
    """

    model: str
    temperature: float
    max_tokens: int
    top_p: float
    timeout: int
    num_retries: int


class DSPyConfig(TypedDict, total=False):
    """Per-agent DSPy tuning knobs stored as JSONB."""

    adapter: str
    cache: bool
