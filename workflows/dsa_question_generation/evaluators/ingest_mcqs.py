#!/usr/bin/env python3
"""Ingest MCQ packs from a JSONL file."""
from __future__ import annotations
import asyncio
import json
import click
from pathlib import Path

WORKFLOW_NAME = "dsa_question_generation"

@click.command()
@click.option("--tenant-id", required=True, envvar="TENANT_ID")
@click.option("--file", "infile", required=True, type=click.Path(exists=True))
@click.option("--dry-run", is_flag=True, default=False)
def main(tenant_id: str, infile: str, dry_run: bool) -> None:
    asyncio.run(_run(tenant_id=tenant_id, infile=Path(infile), dry_run=dry_run))

async def _run(*, tenant_id: str, infile: Path, dry_run: bool) -> None:
    from platform_core.storage.postgres.session import session_scope
    from platform_core.storage.postgres.repositories.vector_entity_store import VectorEntityStore
    import ulid as _ulid
    count = 0
    for line in infile.read_text().strip().splitlines():
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        content = json.dumps(rec.get("mcq_pack", rec), ensure_ascii=False)
        if dry_run:
            click.echo(f"[dry-run] Would ingest MCQ for question_id={rec.get('question_id')}")
            continue
        async with session_scope() as session:
            store = VectorEntityStore(session, tenant_id=tenant_id, workflow_name=WORKFLOW_NAME, doc_id="artefact")
            await store.upsert(
                ulid=str(_ulid.new()),
                content=content,
                embedding=None,
                metadata={"kind": "mcq_pack", "question_id": rec.get("question_id","")},
            )
            await session.commit()
        count += 1
    click.echo(f"Ingested {count} MCQ packs.")

if __name__ == "__main__":
    main()
