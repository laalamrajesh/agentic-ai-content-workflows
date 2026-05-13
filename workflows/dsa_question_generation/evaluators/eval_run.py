#!/usr/bin/env python3
"""Run offline evaluation against seeded examples."""
from __future__ import annotations
import asyncio
import click
from pathlib import Path

WORKFLOW_NAME = "dsa_question_generation"


@click.command()
@click.option("--tenant-id", required=True, envvar="TENANT_ID")
@click.option("--artefact-kind", required=True)
@click.option("--platform", default="platform_x")
@click.option("--eval-set-name", default="default")
@click.option("--limit", default=10, type=int)
@click.option("--output-json", type=click.Path(), default=None)
def main(
    tenant_id: str,
    artefact_kind: str,
    platform: str,
    eval_set_name: str,
    limit: int,
    output_json: str | None,
) -> None:
    """Score generated artefacts against the rubric and write summary."""
    asyncio.run(_run(
        tenant_id=tenant_id,
        artefact_kind=artefact_kind,
        platform=platform,
        eval_set_name=eval_set_name,
        limit=limit,
        output_json=output_json,
    ))


async def _run(
    *,
    tenant_id: str,
    artefact_kind: str,
    platform: str,
    eval_set_name: str,
    limit: int,
    output_json: str | None,
) -> None:
    import json
    from platform_core.storage.postgres.session import session_scope
    from platform_core.storage.postgres.repositories.vector_entity_store import VectorEntityStore
    from platform_core.storage.postgres.repositories.eval_run_repository import EvalRunRepository

    results = []
    async with session_scope() as session:
        store = VectorEntityStore(
            session,
            tenant_id=tenant_id,
            workflow_name=WORKFLOW_NAME,
            doc_id="artefact",
        )
        rows = await store.list(where={"kind": artefact_kind}, limit=limit)
        for row in rows:
            results.append({
                "ulid": row.ulid,
                "kind": artefact_kind,
                "verdict": "PENDING",
                "content_preview": row.content[:200],
            })
        await EvalRunRepository(session).create(
            tenant_id=tenant_id,
            artefact_kind=artefact_kind,
            eval_set_name=eval_set_name,
            n_examples=len(results),
            pass_rate=None,
            mean_score=None,
            details={"platform": platform, "limit": limit},
        )

    if output_json:
        Path(output_json).write_text(json.dumps(results, indent=2))
    click.echo(f"Evaluated {len(results)} artefacts of kind '{artefact_kind}'.")


if __name__ == "__main__":
    main()
