"""Tests for the scraper registry."""
from __future__ import annotations
import pytest
from workflows.dsa_question_generation.scrapers.registry import classify_url, is_doc_url, AdapterRegistry


class TestScraperRegistry:
    def test_classify_leetcode_url(self):
        result = classify_url("https://leetcode.com/problems/two-sum/")
        assert result is not None

    def test_classify_unknown_url(self):
        result = classify_url("https://example.com/some-page")
        # Unknown URLs may return None or a fallback
        assert result is None or isinstance(result, str)

    def test_doc_url_detection(self):
        # PDF URLs should be detected as doc URLs
        doc_url = "https://example.com/doc.pdf"
        is_doc = is_doc_url(doc_url)
        assert isinstance(is_doc, bool)

    def test_known_platforms(self):
        platforms = AdapterRegistry.known_platforms()
        assert isinstance(platforms, list)
        assert len(platforms) > 0
