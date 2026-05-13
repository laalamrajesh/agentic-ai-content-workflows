"""Shared helper used by all workflow_one agents.

An "agent" in this codebase is a small dataclass bundling:
  * a per-tenant prompt
  * an optional per-tenant skill (markdown)
  * a per-tenant resolved model config

Agents are *not* a platform abstraction; they're a workflow convenience.
The platform only knows about runtime configuration tables and the
:class:`NodeExecutor`. Workflow teams compose those into agent objects
however they want.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from platform_core.model_router.model_config_loader import ResolvedModelConfig
from platform_core.shared.exceptions import SkillNotFoundError

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@dataclass(slots=True, frozen=True)
class ResolvedAgent:
    name: str
    prompt: str
    skill: str | None
    model_config: ResolvedModelConfig


async def resolve_agent(
    ctx: ExecutionContext,
    *,
    agent_name: str,
    prompt_key: str,
    skill_key: str | None,
) -> ResolvedAgent:
    prompt = await ctx.exec.get_prompt(agent_name=agent_name, key=prompt_key)
    skill: str | None = None
    if skill_key is not None:
        try:
            skill = await ctx.exec.get_skill(agent_name=agent_name, key=skill_key)
        except SkillNotFoundError:
            skill = None
    cfg = await ctx.exec.get_agent_config(agent_name=agent_name)
    return ResolvedAgent(name=agent_name, prompt=prompt, skill=skill, model_config=cfg.model)
