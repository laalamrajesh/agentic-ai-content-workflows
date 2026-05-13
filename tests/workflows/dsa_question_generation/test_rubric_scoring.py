"""Tests for rubric loading and verdict logic."""
from __future__ import annotations
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from pathlib import Path
import json


class MockRubric:
    def __init__(self, dimensions, pass_threshold=0.85, needs_review_threshold=0.70):
        self.dimensions = dimensions
        self.pass_threshold = pass_threshold
        self.needs_review_threshold = needs_review_threshold
        self.aggregate = 0.9
        self.per_dim = {d["id"]: 1.0 for d in dimensions}
        self.weighted_overall = 0.9
        self.reviewer_model = "test-model"

    def dimension_summary(self):
        return self.dimensions


class TestVerdictOf:
    def test_pass_verdict(self):
        from workflows.dsa_question_generation.reviewer.verdict import verdict_of
        scores = MagicMock()
        scores.weighted_overall = 0.90
        rubric = MagicMock()
        rubric.pass_threshold = 0.85
        rubric.needs_review_threshold = 0.70
        assert verdict_of(scores, rubric) == "PASS"

    def test_needs_review_verdict(self):
        from workflows.dsa_question_generation.reviewer.verdict import verdict_of
        scores = MagicMock()
        scores.weighted_overall = 0.75
        rubric = MagicMock()
        rubric.pass_threshold = 0.85
        rubric.needs_review_threshold = 0.70
        assert verdict_of(scores, rubric) == "NEEDS_REVIEW"

    def test_fail_verdict(self):
        from workflows.dsa_question_generation.reviewer.verdict import verdict_of
        scores = MagicMock()
        scores.weighted_overall = 0.50
        rubric = MagicMock()
        rubric.pass_threshold = 0.85
        rubric.needs_review_threshold = 0.70
        assert verdict_of(scores, rubric) == "FAIL"


class TestHintFormat:
    def test_format_hint_with_scores(self):
        from workflows.dsa_question_generation.reviewer.hint_format import format_rubric_retry_hint
        scores = MagicMock()
        scores.per_dim = {"clarity": 0.5, "completeness": 0.9}
        scores.weighted_overall = 0.70
        rubric = MagicMock()
        rubric.dimensions = [
            {"id": "clarity", "label": "Clarity", "weight": 0.5},
            {"id": "completeness", "label": "Completeness", "weight": 0.5},
        ]
        rubric.needs_review_threshold = 0.70
        hint = format_rubric_retry_hint(scores, rubric)
        assert isinstance(hint, str)
        assert len(hint) > 0
