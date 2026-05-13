"""Small, dependency-free utilities used across the platform."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Any


def utcnow() -> datetime:
    """Return a timezone-aware UTC ``datetime``."""

    return datetime.now(UTC)


def new_execution_id() -> uuid.UUID:
    """Generate a UUIDv4 for a new workflow execution."""

    return uuid.uuid4()


def safe_json_dumps(value: Any) -> str:
    """``json.dumps`` that never raises on non-serializable values.

    Falls back to ``str(value)`` for unknown types so we can always log /
    persist *something*. Used in tracing where data fidelity matters less
    than not crashing a span.
    """

    def _default(obj: Any) -> Any:
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, uuid.UUID):
            return str(obj)
        return str(obj)

    return json.dumps(value, default=_default, ensure_ascii=False)


def truncate(text: str, max_len: int = 2000) -> str:
    """Truncate long text with a marker so traces stay readable."""

    if len(text) <= max_len:
        return text
    return text[:max_len] + f"... <truncated {len(text) - max_len} chars>"
