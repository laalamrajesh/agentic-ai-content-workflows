"""Tests for DSA pipeline config normalization."""
from __future__ import annotations
import pytest
from workflows.dsa_question_generation.pipeline_config import normalize_pipeline_config


class TestNormalizePipelineConfig:
    def test_defaults_when_none(self):
        cfg = normalize_pipeline_config(None)
        assert isinstance(cfg, dict)
        assert "artefacts" in cfg
        assert "languages" in cfg

    def test_description_enabled_by_default(self):
        cfg = normalize_pipeline_config(None)
        arts = cfg.get("artefacts", {})
        assert arts.get("description", True) is True

    def test_editorial_disabled_by_default(self):
        cfg = normalize_pipeline_config(None)
        arts = cfg.get("artefacts", {})
        assert arts.get("editorial", False) is False

    def test_overrides_respected(self):
        cfg = normalize_pipeline_config({"artefacts": {"editorial": True, "description": False}})
        arts = cfg.get("artefacts", {})
        assert arts.get("editorial") is True
        assert arts.get("description") is False

    def test_languages_default(self):
        cfg = normalize_pipeline_config(None)
        langs = cfg.get("languages", [])
        assert "python" in langs

    def test_test_case_count_default(self):
        cfg = normalize_pipeline_config(None)
        assert cfg.get("test_case_count", 30) == 30
