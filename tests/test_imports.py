"""Compile-style smoke test: every top-level entrypoint imports cleanly."""

from __future__ import annotations

import importlib

import pytest

ENTRYPOINTS = [
    # Apps
    "apps.api.main",
    "apps.api.routes.trigger_workflow_route",
    "apps.api.services.workflow_trigger_service",
    "apps.api.schemas.trigger_workflow_schema",
    "apps.worker.worker",
    "apps.worker.consumers.sqs_consumer",
    "apps.worker.execution.workflow_executor",
    "apps.worker.execution.execution_state_manager",
    "apps.worker.execution.execution_context",
    # Platform core
    "platform_core.shared.settings",
    "platform_core.shared.exceptions",
    "platform_core.shared.enums",
    "platform_core.shared.types",
    "platform_core.shared.utils",
    "platform_core.shared.decorators",
    "platform_core.shared.constants",
    "platform_core.storage.postgres.session",
    "platform_core.storage.postgres.base",
    "platform_core.storage.postgres.models",
    "platform_core.storage.postgres.repositories",
    "platform_core.storage.redis.redis_client",
    "platform_core.storage.s3.s3_client",
    "platform_core.model_router.litellm_router",
    "platform_core.model_router.model_config_loader",
    "platform_core.model_router.provider_registry",
    "platform_core.memory.embeddings.embedding_service",
    "platform_core.memory.vectorstore.pgvector_store",
    "platform_core.memory.retrieval.vector_retriever",
    "platform_core.memory.retrieval.context_builder",
    "platform_core.tools.registry.tool_registry",
    "platform_core.tools.execution.tool_executor",
    "platform_core.tools.mcp.mcp_client",
    "platform_core.tools.mcp.search_mcp",
    "platform_core.tools.mcp.browser_mcp",
    "platform_core.tools.search.web_search_tool",
    "platform_core.tools.parsing.pdf_parser",
    "platform_core.tools.parsing.ocr_tool",
    "platform_core.observability.tracing.langfuse_tracer",
    "platform_core.observability.tracing.trace_decorator",
    "platform_core.observability.logging.logger",
    "platform_core.observability.middleware.tracing_middleware",
    "platform_core.orchestration.workflow_runner",
    "platform_core.orchestration.workflow_state",
    "platform_core.orchestration.node_executor",
    # Workflows
    "workflows.workflow_registry",
    "workflows.workflow_one.workflow",
    "workflows.workflow_one.nodes.node_retrieve",
    "workflows.workflow_one.nodes.node_generate",
    "workflows.workflow_one.nodes.node_review",
    "workflows.workflow_one.nodes.node_finalize",
    "workflows.workflow_one.dspy.signatures.draft_signature",
    "workflows.workflow_one.dspy.generators.draft_generator",
    "workflows.workflow_one.dspy.reviewers.quality_reviewer",
    "workflows.workflow_one.dspy.evaluators.similarity_evaluator",
    "workflows.workflow_one.tools.custom_tools",
    "workflows.workflow_one.evaluators.workflow_evaluator",
    "workflows.workflow_two.workflow",
    "workflows.workflow_three.workflow",
]


@pytest.mark.parametrize("module", ENTRYPOINTS)
def test_module_imports(module: str) -> None:
    importlib.import_module(module)
