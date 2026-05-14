#!/usr/bin/env python3
"""Ingest questions from a JSONL file into vector_documents."""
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
    from platform_core.memory.embeddings.embedding_service import EmbeddingService
    import ulid as _ulid
    lines = infile.read_text().strip().splitlines()
    svc = EmbeddingService()
    count = 0
    for line in lines:
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        title = str(rec.get("title",""))
        desc = str(rec.get("description_md","") or rec.get("content",""))
        if not title and not desc:
            continue
        if dry_run:
            click.echo(f"[dry-run] Would ingest: {title[:60]}")
            continue
        try:
            emb = await svc.embed_one(f"{title}\n\n{desc[:500]}")
        except Exception:
            emb = None
        async with session_scope() as session:
            store = VectorEntityStore(session, tenant_id=tenant_id, workflow_name=WORKFLOW_NAME, doc_id="question")
            await store.upsert(
                ulid=str(rec.get("ulid") or _ulid.new()),
                content=desc or title,
                embedding=emb,
                metadata={"title": title, "source": "ingest", "concept_slugs": rec.get("concept_slugs",[]), **rec},
            )
            await session.commit()
        count += 1
    click.echo(f"Ingested {count} questions.")

if __name__ == "__main__":
    main()
