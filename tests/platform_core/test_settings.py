"""Tests for extended settings fields."""
from __future__ import annotations
import pytest
from unittest.mock import patch


def test_default_tenant_settings():
    with patch.dict("os.environ", {
        "DEFAULT_TENANT_ID": "tenant-default",
        "ALLOW_DEFAULT_TENANT": "true",
        "MAX_RETRIES": "5",
    }):
        from importlib import reload
        import platform_core.shared.settings as settings_mod
        reload(settings_mod)
        s = settings_mod.get_settings()
        assert s.DEFAULT_TENANT_ID == "tenant-default"
        assert s.ALLOW_DEFAULT_TENANT is True
        assert s.MAX_RETRIES == 5
