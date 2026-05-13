#!/usr/bin/env python3
"""Bootstrap evaluation set: seed golden questions/artefacts into eval DB."""
from __future__ import annotations
import asyncio
import sys
from pathlib import Path
import click

WORKFLOW_NAME = "dsa_question_generation"
ROOT = Path(__file__).parent.parent

@click.command()
@click.option("--tenant-id", required=True, envvar="TENANT_ID")
@click.option("--dry-run", is_flag=True, default=False)
@click.option("--evals-dir", type=click.Path(), default=str(ROOT / "seed/evals"))
def main(tenant_id: str, dry_run: bool, evals_dir: str) -> None:
    """Seed evaluation examples from YAML files into the DB for offline eval."""
    asyncio.run(_run(tenant_id=tenant_id, dry_run=dry_run, evals_dir=Path(evals_dir)))

async def _run(*, tenant_id: str, dry_run: bool, evals_dir: Path) -> None:
    import yaml
    from platform_core.storage.postgres.session import session_scope
    from platform_core.storage.postgres.repositories.vector_entity_store import VectorEntityStore
    import ulid as _ulid
    count = 0
    for f in sorted(evals_dir.glob("*.yaml")):
        data = yaml.safe_load(f.read_text())
        if not isinstance(data, list):
            data = [data]
        for item in data:
            if not isinstance(item, dict):
                continue
            artefact_kind = item.get("artefact_kind","description")
            content = item.get("content_md","")
            if not content.strip():
                continue
            if dry_run:
                click.echo(f"[dry-run] Would seed: {artefact_kind} from {f.name}")
                continue
            async with session_scope() as session:
                store = VectorEntityStore(
                    session, tenant_id=tenant_id, workflow_name=WORKFLOW_NAME, doc_id="eval_example"
                )
                await store.upsert(
                    ulid=str(_ulid.new()),
                    content=content,
                    embedding=None,
                    metadata={"artefact_kind": artefact_kind, "source": f.name, **item},
                )
                await session.commit()
            count += 1
    click.echo(f"Seeded {count} eval examples.")

if __name__ == "__main__":
    main()
