#!/usr/bin/env python3
"""Record an individual rubric verdict to the eval_runs table."""
from __future__ import annotations
import asyncio
import click


@click.command()
@click.option("--tenant-id", required=True, envvar="TENANT_ID")
@click.option("--artefact-kind", required=True)
@click.option("--verdict", required=True, type=click.Choice(["PASS", "FAIL", "NEEDS_REVIEW"]))
@click.option("--score", type=float, default=None)
@click.option("--eval-set-name", default="default")
@click.option("--run-id", type=str, default=None)
def main(
    tenant_id: str,
    artefact_kind: str,
    verdict: str,
    score: float | None,
    eval_set_name: str,
    run_id: str | None,
) -> None:
    """Record a single rubric verdict into eval_runs."""
    asyncio.run(_run(
        tenant_id=tenant_id,
        artefact_kind=artefact_kind,
        verdict=verdict,
        score=score,
        eval_set_name=eval_set_name,
        run_id=run_id,
    ))


async def _run(
    *,
    tenant_id: str,
    artefact_kind: str,
    verdict: str,
    score: float | None,
    eval_set_name: str,
    run_id: str | None,
) -> None:
    from platform_core.storage.postgres.session import session_scope
    from platform_core.storage.postgres.repositories.eval_run_repository import EvalRunRepository

    pass_rate = 1.0 if verdict == "PASS" else 0.0
    async with session_scope() as session:
        await EvalRunRepository(session).create(
            tenant_id=tenant_id,
            artefact_kind=artefact_kind,
            eval_set_name=eval_set_name,
            n_examples=1,
            pass_rate=pass_rate,
            mean_score=score,
            details={"verdict": verdict, "run_id": run_id},
        )
    click.echo(f"Recorded: {artefact_kind} => {verdict} (pass_rate={pass_rate})")


if __name__ == "__main__":
    main()
