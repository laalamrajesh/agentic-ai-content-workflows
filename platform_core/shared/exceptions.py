"""Platform exception hierarchy.

Workflows are encouraged to raise these (or subclasses) so the worker can
classify failures consistently and propagate accurate metadata to Langfuse.
"""

from __future__ import annotations


class PlatformError(Exception):
    """Base class for all platform-level errors."""


class ConfigurationError(PlatformError):
    """Raised when runtime configuration is missing or invalid."""


class TenantNotFoundError(PlatformError):
    """Raised when a tenant referenced by a request does not exist."""


class WorkflowNotFoundError(PlatformError):
    """Raised when a workflow name is not present in the registry."""


class ExecutionNotFoundError(PlatformError):
    """Raised when a workflow execution row cannot be resolved."""


class PromptNotFoundError(PlatformError):
    """Raised when a tenant-scoped prompt cannot be resolved."""


class SkillNotFoundError(PlatformError):
    """Raised when a tenant-scoped skill cannot be resolved."""


class AgentConfigNotFoundError(PlatformError):
    """Raised when no agent_configs row is found for (tenant, workflow, agent)."""


class ToolNotFoundError(PlatformError):
    """Raised when a tool name is not registered in the tool registry."""


class MCPConnectionError(PlatformError):
    """Raised when an MCP server cannot be reached or returns an error."""


class RetrievalError(PlatformError):
    """Raised when a vector retrieval call fails."""


class ModelInvocationError(PlatformError):
    """Raised when an LLM call fails after retries."""
