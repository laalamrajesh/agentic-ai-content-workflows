"""Seed prompts, skills, rubrics, agent_configs, mcp_configs, and evaluation_sets
for a tenant running the dsa_question_generation workflow.

Usage:
    uv run python scripts/seed_tenant_dsa_question_generation.py --tenant-id nxt
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

# Add project root to path so platform_core is importable.
sys.path.insert(0, str(Path(__file__).parent.parent))

from platform_core.storage.postgres.session import session_scope
from platform_core.storage.postgres.repositories.tenant_repository import TenantRepository
from platform_core.storage.postgres.repositories.prompt_repository import PromptRepository
from platform_core.storage.postgres.repositories.skill_repository import SkillRepository
from platform_core.storage.postgres.repositories.agent_config_repository import AgentConfigRepository
from platform_core.storage.postgres.repositories.evaluation_repository import EvaluationRepository
from platform_core.observability.logging.logger import configure_logging, get_logger

log = get_logger(__name__)

WORKFLOW_NAME = "dsa_question_generation"
SEED_DIR = Path(__file__).parent.parent / "workflows" / "dsa_question_generation" / "seed"


async def _ensure_tenant(session, tenant_id: str) -> None:
    repo = TenantRepository(session)
    if not await repo.exists(tenant_id):
        from platform_core.storage.postgres.models.tenant_model import TenantModel
        session.add(TenantModel(id=tenant_id, name=tenant_id))
        await session.flush()
        log.info("tenant.created", tenant_id=tenant_id)
    else:
        log.info("tenant.exists", tenant_id=tenant_id)


async def _seed_prompts(session, tenant_id: str) -> None:
    prompts_dir = SEED_DIR / "prompts"
    if not prompts_dir.exists():
        log.warning("seed.prompts_dir_missing", path=str(prompts_dir))
        return
    repo = PromptRepository(session)
    count = 0
    for agent_dir in prompts_dir.iterdir():
        if not agent_dir.is_dir():
            continue
        agent_name = agent_dir.name
        for key_file in agent_dir.glob("*.txt"):
            key = key_file.stem
            content = key_file.read_text(encoding="utf-8")
            await repo.upsert(
                tenant_id=tenant_id,
                workflow_name=WORKFLOW_NAME,
                agent_name=agent_name,
                key=key,
                version=1,
                content=content,
            )
            count += 1
    log.info("seed.prompts", count=count)


async def _seed_skills(session, tenant_id: str) -> None:
    skills_dir = SEED_DIR / "skills_md"
    if not skills_dir.exists():
        log.warning("seed.skills_dir_missing", path=str(skills_dir))
        return
    repo = SkillRepository(session)
    count = 0
    for category_dir in skills_dir.iterdir():
        if not category_dir.is_dir():
            continue
        category = category_dir.name
        for skill_file in category_dir.glob("*.md"):
            name = skill_file.stem
            key = f"skill.{category}.{name}"
            content_md = skill_file.read_text(encoding="utf-8")
            await repo.upsert(
                tenant_id=tenant_id,
                workflow_name=WORKFLOW_NAME,
                agent_name="",
                key=key,
                content_md=content_md,
            )
            count += 1
    log.info("seed.skills", count=count)


async def _seed_rubrics(session, tenant_id: str) -> None:
    rubrics_dir = SEED_DIR / "rubrics"
    if not rubrics_dir.exists():
        log.warning("seed.rubrics_dir_missing", path=str(rubrics_dir))
        return
    repo = SkillRepository(session)
    count = 0
    for platform_dir in rubrics_dir.iterdir():
        if not platform_dir.is_dir():
            continue
        platform = platform_dir.name
        for rubric_file in platform_dir.glob("*.json"):
            artefact_kind = rubric_file.stem
            key = f"rubric.{platform}.{artefact_kind}"
            content_md = rubric_file.read_text(encoding="utf-8")
            await repo.upsert(
                tenant_id=tenant_id,
                workflow_name=WORKFLOW_NAME,
                agent_name="",
                key=key,
                content_md=content_md,
            )
            count += 1
    log.info("seed.rubrics", count=count)


async def _seed_agent_configs(session, tenant_id: str) -> None:
    config_file = SEED_DIR / "agent_configs.json"
    if not config_file.exists():
        log.warning("seed.agent_configs_missing", path=str(config_file))
        return
    repo = AgentConfigRepository(session)
    configs = json.loads(config_file.read_text(encoding="utf-8"))
    count = 0
    for entry in configs:
        await repo.upsert(
            tenant_id=tenant_id,
            workflow_name=WORKFLOW_NAME,
            agent_name=entry["agent_name"],
            model_config=entry.get("model_config", {}),
            dspy_config=entry.get("dspy_config", {}),
        )
        count += 1
    log.info("seed.agent_configs", count=count)


async def _seed_mcp_configs(session, tenant_id: str) -> None:
    config_file = SEED_DIR / "mcp_configs.json"
    if not config_file.exists():
        log.info("seed.mcp_configs_skip", reason="no file")
        return
    configs = json.loads(config_file.read_text(encoding="utf-8"))
    if not configs:
        return
    from platform_core.storage.postgres.repositories.mcp_config_repository import MCPConfigRepository
    repo = MCPConfigRepository(session)
    count = 0
    for entry in configs:
        await repo.upsert(
            tenant_id=tenant_id,
            workflow_name=WORKFLOW_NAME,
            agent_name=entry.get("agent_name", ""),
            server_name=entry["server_name"],
            transport=entry.get("transport", "stdio"),
            config=entry.get("config", {}),
        )
        count += 1
    log.info("seed.mcp_configs", count=count)


async def _seed_evaluation_sets(session, tenant_id: str) -> None:
    eval_dir = SEED_DIR / "eval"
    if not eval_dir.exists():
        log.info("seed.eval_skip", reason="no dir")
        return
    import yaml
    from platform_core.storage.postgres.repositories.evaluation_set_repository import EvaluationSetRepository
    repo = EvaluationSetRepository(session)
    count = 0
    for kind_dir in eval_dir.iterdir():
        if not kind_dir.is_dir():
            continue
        for yaml_file in kind_dir.glob("*.yaml"):
            data = yaml.safe_load(yaml_file.read_text(encoding="utf-8"))
            await repo.upsert(
                tenant_id=tenant_id,
                entity_type="workflow",
                entity_name=WORKFLOW_NAME,
                name=yaml_file.stem,
                dataset=data,
            )
            count += 1
    log.info("seed.evaluation_sets", count=count)


async def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description="Seed dsa_question_generation tenant config.")
    parser.add_argument("--tenant-id", required=True, help="Tenant ID to seed.")
    args = parser.parse_args()
    tenant_id: str = args.tenant_id

    log.info("seed.start", tenant_id=tenant_id, workflow=WORKFLOW_NAME)
    async with session_scope() as session:
        await _ensure_tenant(session, tenant_id)
        await _seed_prompts(session, tenant_id)
        await _seed_skills(session, tenant_id)
        await _seed_rubrics(session, tenant_id)
        await _seed_agent_configs(session, tenant_id)
        await _seed_mcp_configs(session, tenant_id)
        await _seed_evaluation_sets(session, tenant_id)
        await session.commit()
    log.info("seed.done", tenant_id=tenant_id)


if __name__ == "__main__":
    asyncio.run(main())
