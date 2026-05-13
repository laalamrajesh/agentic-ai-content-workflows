"""Tests for X-Tenant-Id header validation."""
from __future__ import annotations
import pytest
from unittest.mock import patch


def test_require_tenant_id_raises_without_header():
    """require_tenant_id should raise 400 when header missing and default not allowed."""
    from fastapi import HTTPException
    import asyncio

    async def run():
        with patch.dict("os.environ", {"ALLOW_DEFAULT_TENANT": "false", "DEFAULT_TENANT_ID": ""}):
            from apps.api.dependencies import require_tenant_id
            try:
                result = await require_tenant_id(x_tenant_id=None)
                return False
            except HTTPException as e:
                return e.status_code == 400

    result = asyncio.run(run())
    assert result is True


def test_require_tenant_id_allows_default_when_configured():
    """require_tenant_id should return default tenant when ALLOW_DEFAULT_TENANT=true."""
    import asyncio

    async def run():
        with patch.dict("os.environ", {"ALLOW_DEFAULT_TENANT": "true", "DEFAULT_TENANT_ID": "default-tenant"}):
            from importlib import reload
            import platform_core.shared.settings as s_mod
            reload(s_mod)
            from apps.api.dependencies import require_tenant_id
            return await require_tenant_id(x_tenant_id=None)

    result = asyncio.run(run())
    assert result == "default-tenant"
