"""``agent_three`` - example evaluator agent.

Used by ``evaluators/workflow_evaluator.py`` for offline evaluation runs.
Not part of the live execution graph.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from workflows.workflow_one.agents._agent_loader import ResolvedAgent, resolve_agent

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext

AGENT_NAME = "agent_three"
PROMPT_KEY = "evaluate"
SKILL_KEY = None


async def resolve_agent_three(ctx: ExecutionContext) -> ResolvedAgent:
    return await resolve_agent(
        ctx,
        agent_name=AGENT_NAME,
        prompt_key=PROMPT_KEY,
        skill_key=SKILL_KEY,
    )
