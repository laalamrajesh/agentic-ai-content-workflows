"""Tests for X-Tenant-Id header validation."""
from __future__ import annotations
import asyncio
import pytest
from fastapi import HTTPException


@pytest.mark.parametrize("header", [None, "", "   "])
def test_require_tenant_id_raises_when_missing_or_blank(header):
    """require_tenant_id should raise 400 when header is missing, empty, or whitespace."""
    from apps.api.dependencies import require_tenant_id

    async def run():
        try:
            await require_tenant_id(x_tenant_id=header)
            return False
        except HTTPException as e:
            return e.status_code == 400 and e.detail == "X-Tenant-Id header required"

    assert asyncio.run(run()) is True


def test_require_tenant_id_returns_stripped_value():
    """require_tenant_id should return the trimmed header value."""
    from apps.api.dependencies import require_tenant_id

    async def run():
        return await require_tenant_id(x_tenant_id="  nxt  ")

    assert asyncio.run(run()) == "nxt"
