"""agentic_reviewer__platform_x agent."""
from __future__ import annotations

from typing import TYPE_CHECKING

from workflows.dsa_question_generation.agents._agent_loader import ResolvedAgent, resolve_agent

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext

AGENT_NAME = "agentic_reviewer__platform_x"
PROMPT_KEY = "system"
SKILL_KEY = None


async def resolve_agent_review_platform_x(ctx: "ExecutionContext") -> ResolvedAgent:
    return await resolve_agent(ctx, agent_name=AGENT_NAME, prompt_key=PROMPT_KEY, skill_key=SKILL_KEY)
