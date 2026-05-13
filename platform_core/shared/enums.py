"""Cross-cutting enum types."""

from __future__ import annotations

from enum import StrEnum


class ExecutionStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    AWAITING_HUMAN = "awaiting_human"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class EvaluationEntityType(StrEnum):
    """Entity type referenced by an evaluation set (PRD section 10)."""

    WORKFLOW = "workflow"
    AGENT = "agent"


class MCPTransport(StrEnum):
    STDIO = "stdio"
    SSE = "sse"
    HTTP = "http"


class TraceKind(StrEnum):
    """Span kinds used by the tracing decorator."""

    WORKFLOW = "workflow"
    NODE = "node"
    DSPY = "dspy"
    TOOL = "tool"
    MCP = "mcp"
    RETRIEVAL = "retrieval"
    LLM = "llm"
    EMBEDDING = "embedding"
