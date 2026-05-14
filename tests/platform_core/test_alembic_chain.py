"""Test that Alembic migration chain is valid."""
from __future__ import annotations
import pytest
from pathlib import Path


def test_migration_files_exist():
    """All expected migration files should be present."""
    migrations_dir = Path(__file__).parent.parent.parent / "platform_core/storage/postgres/migrations/versions"
    assert migrations_dir.exists(), "Migrations directory not found"
    files = list(migrations_dir.glob("*.py"))
    non_init = [f for f in files if f.name != "__init__.py"]
    assert len(non_init) >= 5, f"Expected at least 5 migration files, found {len(non_init)}"


def test_migration_chain_has_revisions():
    """Each migration file should have a revision and down_revision."""
    migrations_dir = Path(__file__).parent.parent.parent / "platform_core/storage/postgres/migrations/versions"
    if not migrations_dir.exists():
        pytest.skip("Migrations directory not found")
    for f in sorted(migrations_dir.glob("*.py")):
        if f.name == "__init__.py":
            continue
        content = f.read_text()
        assert "revision" in content, f"{f.name} missing revision"
        assert "down_revision" in content, f"{f.name} missing down_revision"
