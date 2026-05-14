"""Tests for extended settings fields."""
from __future__ import annotations


def test_max_retries_setting(monkeypatch):
    monkeypatch.setenv("MAX_RETRIES", "5")
    from platform_core.shared.settings import Settings

    s = Settings()
    assert s.MAX_RETRIES == 5
