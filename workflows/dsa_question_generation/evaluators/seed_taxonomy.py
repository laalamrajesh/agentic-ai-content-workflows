#!/usr/bin/env python3
"""Seed DSA concept taxonomy from a JSON file."""
from __future__ import annotations
import asyncio
import json
import click
from pathlib import Path

WORKFLOW_NAME = "dsa_question_generation"
SEED_FILE = Path(__file__).parent.parent / "seed/taxonomy/concepts.json"


@click.command()
@click.option("--tenant-id", required=True, envvar="TENANT_ID")
@click.option("--file", type=click.Path(), default=str(SEED_FILE))
@click.option("--dry-run", is_flag=True, default=False)
def main(tenant_id: str, file: str, dry_run: bool) -> None:
    """Seed DSA concept taxonomy from a JSON file into the database."""
    asyncio.run(_run(tenant_id=tenant_id, filepath=Path(file), dry_run=dry_run))


async def _run(*, tenant_id: str, filepath: Path, dry_run: bool) -> None:
    from platform_core.storage.postgres.session import session_scope
    from platform_core.storage.postgres.repositories.concept_taxonomy_repository import ConceptTaxonomyRepository
    data = json.loads(filepath.read_text())
    concepts = data.get("concepts", []) if isinstance(data, dict) else data
    count = 0
    for item in concepts:
        if not isinstance(item, dict):
            continue
        slug = str(item.get("slug", "")).strip()
        display_name = str(item.get("display_name", "") or item.get("name", "")).strip()
        if not slug or not display_name:
            continue
        if dry_run:
            click.echo(f"[dry-run] Would seed concept: {slug} ({display_name})")
            continue
        async with session_scope() as session:
            await ConceptTaxonomyRepository(session).upsert(
                tenant_id=tenant_id,
                slug=slug,
                display_name=display_name,
                parent_slug=item.get("parent"),
                description=item.get("description"),
            )
        count += 1
    click.echo(f"Seeded {count} concepts.")


if __name__ == "__main__":
    main()
