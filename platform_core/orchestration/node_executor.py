"""Per-execution helper passed to every workflow node.

A ``NodeExecutor`` is constructed once per workflow run and pre-bound to
the tenant + workflow. It exposes a small, opinionated API surface so
workflow authors don't have to wire every repository or client themselves
and, critically, can't accidentally cross tenant boundaries.

Wiring:
  * The worker's ``WorkflowExecutor`` builds a NodeExecutor and stores it
    on the :class:`ExecutionContext`.
  * The :class:`WorkflowRunner` partial-binds ``ctx`` into every LangGraph
    node so each node receives ``(state, ctx)``.
  * Inside the node, ``ctx.node_executor`` (alias ``ctx.exec``) is the
    handle to all platform capabilities.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from platform_core.memory.embeddings.embedding_service import EmbeddingService
from platform_core.memory.retrieval.context_builder import build_llm_context
from platform_core.memory.retrieval.vector_retriever import VectorRetriever
from platform_core.model_router.litellm_router import LiteLLMRouter, get_litellm_router, make_dspy_lm
from platform_core.model_router.model_config_loader import (
    ResolvedModelConfig,
    load_model_config,
)
from platform_core.observability.tracing import observed, update_current_observation
from platform_core.shared.types import RetrievalHit
from platform_core.storage.postgres.repositories.agent_config_repository import (
    AgentConfigRepository,
)
from platform_core.storage.postgres.repositories.evaluation_repository import (
    EvaluationRepository,
)
from platform_core.storage.postgres.repositories.prompt_repository import PromptRepository
from platform_core.storage.postgres.repositories.skill_repository import SkillRepository
from platform_core.tools.execution.tool_executor import ToolExecutor
from platform_core.tools.mcp.mcp_client import MCPClient


@dataclass(slots=True)
class ResolvedAgentConfig:
    model: ResolvedModelConfig
    dspy: dict[str, Any]


class NodeExecutor:
    """Tenant- and workflow-scoped facade for nodes.

    All methods take ``agent_name`` (workflow-level usage uses an empty
    string) and never accept ``tenant_id`` or ``workflow_name`` because
    those are bound at construction time.
    """

    def __init__(
        self,
        *,
        session: AsyncSession,
        tenant_id: str,
        workflow_name: str,
        execution_id: str,
        embeddings: EmbeddingService | None = None,
        litellm_router: LiteLLMRouter | None = None,
    ) -> None:
        self._session = session
        self.tenant_id = tenant_id
        self.workflow_name = workflow_name
        self.execution_id = execution_id

        self._prompts = PromptRepository(session)
        self._skills = SkillRepository(session)
        self._agent_configs = AgentConfigRepository(session)
        self._evaluations = EvaluationRepository(session)

        self._embeddings = embeddings or EmbeddingService()
        self._retriever = VectorRetriever(
            session=session,
            tenant_id=tenant_id,
            workflow_name=workflow_name,
            embeddings=self._embeddings,
        )
        self._mcp = MCPClient(
            session=session,
            tenant_id=tenant_id,
            workflow_name=workflow_name,
        )
        self._tools = ToolExecutor()
        self._llm = litellm_router or get_litellm_router()

    # --------------------------------------------------------------- prompts
    @observed(name="config.get_prompt", as_type="span")
    async def get_prompt(
        self, *, agent_name: str, key: str, version: int | None = None
    ) -> str:
        update_current_observation(
            input={"agent_name": agent_name, "key": key, "version": version},
        )
        prompt = await self._prompts.get(
            tenant_id=self.tenant_id,
            workflow_name=self.workflow_name,
            agent_name=agent_name,
            key=key,
            version=version,
        )
        update_current_observation(
            output={"length": len(prompt.content), "version": getattr(prompt, "version", None)},
        )
        return prompt.content

    # ---------------------------------------------------------------- skills
    @observed(name="config.get_skill", as_type="span")
    async def get_skill(self, *, agent_name: str, key: str) -> str:
        update_current_observation(
            input={"agent_name": agent_name, "key": key},
        )
        skill = await self._skills.get(
            tenant_id=self.tenant_id,
            workflow_name=self.workflow_name,
            agent_name=agent_name,
            key=key,
        )
        update_current_observation(output={"length": len(skill.content_md)})
        return skill.content_md

    # --------------------------------------------------------- agent configs
    @observed(name="config.get_agent_config", as_type="span")
    async def get_agent_config(self, *, agent_name: str) -> ResolvedAgentConfig:
        update_current_observation(input={"agent_name": agent_name})
        model = await load_model_config(
            session=self._session,
            tenant_id=self.tenant_id,
            workflow_name=self.workflow_name,
            agent_name=agent_name,
        )
        # Re-fetch the row for the dspy config blob; cheap because the row
        # is hot in the session cache.
        row = await self._agent_configs.get(
            tenant_id=self.tenant_id,
            workflow_name=self.workflow_name,
            agent_name=agent_name,
        )
        update_current_observation(
            output={"model": getattr(model, "model", None) or getattr(model, "name", None)},
        )
        return ResolvedAgentConfig(model=model, dspy=dict(row.dspy_config or {}))

    # ------------------------------------------------------------- retrieval
    async def retrieve(self, query: str, *, k: int = 5) -> list[RetrievalHit]:
        return await self._retriever.search(query, k=k)

    # --------------------------------------------------------------------- mcp
    async def mcp_call(
        self,
        *,
        server: str,
        tool: str,
        arguments: dict[str, Any] | None = None,
        agent_name: str = "",
    ) -> Any:
        client = MCPClient(
            session=self._session,
            tenant_id=self.tenant_id,
            workflow_name=self.workflow_name,
            agent_name=agent_name,
        )
        return await client.call(server=server, tool=tool, arguments=arguments)

    # ------------------------------------------------------------------- tools
    async def invoke_tool(self, name: str, *, timeout: int | None = None, **kwargs: Any) -> Any:
        return await self._tools.invoke(name, timeout=timeout, **kwargs)

    # -------------------------------------------------------------------- llm
    @property
    def llm(self) -> LiteLLMRouter:
        return self._llm

    def make_dspy_lm(self, model_config: ResolvedModelConfig) -> Any:
        """Build a ``dspy.LM`` for the resolved model config.

        Workflow code uses ``with dspy.context(lm=ctx.exec.make_dspy_lm(cfg.model)): ...``
        to ensure DSPy modules use the per-agent provider.
        """

        return make_dspy_lm(model_config)

    # ----------------------------------------------------------- evaluations
    @property
    def evaluations(self) -> EvaluationRepository:
        return self._evaluations

    # ----------------------------------------------------------- llm context
    @staticmethod
    def build_llm_context(
        *,
        prompt: str,
        skill_md: str | None = None,
        retrieval_hits: list[RetrievalHit] | None = None,
        mcp_payloads: list[dict[str, Any]] | None = None,
    ) -> str:
        """PRD section 2.5: prompt + skill + retrieval + MCP."""

        return build_llm_context(
            prompt=prompt,
            skill_md=skill_md,
            retrieval_hits=retrieval_hits,
            mcp_payloads=mcp_payloads,
        )

    # ------------------------------------------------------------ session
    @property
    def session(self) -> AsyncSession:
        """Expose the DB session so nodes can construct domain repositories."""
        return self._session

    # ----------------------------------------------------------- events
    async def emit_event(
        self, kind: str, node: str, payload: dict[str, Any] | None = None
    ) -> None:
        """Publish a structured SSE event. Fail-open."""
        from platform_core.orchestration.events.graph_context import emit_event as _emit
        await _emit(kind, node, payload)

    async def checkpoint_state(self, patch: dict[str, Any]) -> None:
        """Merge patch into workflow_executions.state_blob. Fail-open."""
        from platform_core.orchestration.events.graph_context import checkpoint_state as _ckpt
        await _ckpt(patch)
