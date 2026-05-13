"""Tests for prompt template seeding."""
from __future__ import annotations
import pytest
from pathlib import Path


def test_seed_prompts_dir_exists():
    """The seed/prompts directory should exist with agent subdirectories."""
    seed_dir = Path(__file__).parent.parent.parent / "workflows/dsa_question_generation/seed/prompts"
    assert seed_dir.exists(), "seed/prompts directory not found"
    agent_dirs = [d for d in seed_dir.iterdir() if d.is_dir()]
    assert len(agent_dirs) > 0, "No agent directories found in seed/prompts"


def test_seed_prompts_have_system_txt():
    """Each agent prompt directory should have system.txt."""
    seed_dir = Path(__file__).parent.parent.parent / "workflows/dsa_question_generation/seed/prompts"
    if not seed_dir.exists():
        pytest.skip("seed/prompts directory not found")
    for agent_dir in seed_dir.iterdir():
        if agent_dir.is_dir():
            system_txt = agent_dir / "system.txt"
            assert system_txt.exists(), f"Missing system.txt in {agent_dir.name}"
            content = system_txt.read_text().strip()
            assert len(content) > 0, f"Empty system.txt in {agent_dir.name}"


def test_rubrics_dir_exists_with_json():
    """The seed/rubrics directory should contain JSON rubric files."""
    rubrics_dir = Path(__file__).parent.parent.parent / "workflows/dsa_question_generation/seed/rubrics"
    if not rubrics_dir.exists():
        pytest.skip("seed/rubrics directory not found")
    json_files = list(rubrics_dir.glob("*.json"))
    assert len(json_files) >= 3, f"Expected at least 3 rubric JSON files, found {len(json_files)}"


def test_rubric_json_structure():
    """Each rubric JSON should have required fields."""
    import json
    rubrics_dir = Path(__file__).parent.parent.parent / "workflows/dsa_question_generation/seed/rubrics"
    if not rubrics_dir.exists():
        pytest.skip("seed/rubrics directory not found")
    for f in rubrics_dir.glob("*.json"):
        data = json.loads(f.read_text())
        assert "platform" in data, f"{f.name} missing 'platform'"
        assert "artefact_kind" in data, f"{f.name} missing 'artefact_kind'"
        assert "dimensions" in data, f"{f.name} missing 'dimensions'"
        assert isinstance(data["dimensions"], list), f"{f.name}: dimensions should be a list"
