"""Project-wide constants. Plain values only; no logic."""

from __future__ import annotations

# SQS message attribute names.
MSG_ATTR_TENANT_ID = "tenant_id"
MSG_ATTR_WORKFLOW_NAME = "workflow_name"
MSG_ATTR_EXECUTION_ID = "execution_id"
MSG_ATTR_MSG_TYPE = "msg_type"

# Langfuse trace metadata keys.
LF_META_TENANT_ID = "tenant_id"
LF_META_WORKFLOW_NAME = "workflow_name"
LF_META_EXECUTION_ID = "execution_id"
LF_META_NODE_NAME = "node_name"
LF_META_AGENT_NAME = "agent_name"

# Default DSPy LM "provider" used when configuring DSPy through LiteLLM.
DSPY_LITELLM_PROVIDER = "litellm"

# pgvector index parameters.
PGVECTOR_HNSW_M = 16
PGVECTOR_HNSW_EF_CONSTRUCTION = 64

# Tool execution defaults.
DEFAULT_TOOL_TIMEOUT_SECONDS = 30

# Retrieval defaults.
DEFAULT_RETRIEVAL_K = 5
