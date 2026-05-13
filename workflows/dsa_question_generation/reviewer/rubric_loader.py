"""Load rubrics from the skills DB table.

Rubrics are seeded as JSON blobs under key ``rubric.<platform>.<artefact_kind>``
(e.g. ``rubric.platform_x.description``). The ``reviewer/` scorer calls
``load_rubric(ctx, platform=..., artefact_kind=...)`` which fetches the JSON
and parses it into a typed ``Rubric``.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    pass


@dataclass(frozen=True)
class RubricDimension:
    id_: str
    weight: float
    description: str
    auto_fail: bool = False


@dataclass(frozen=True)
class Rubric:
    dimensions: list[RubricDimension]
    pass_threshold: float
    auto_fail_dimensions: frozenset[str]

    def dimension_summary(self) -> list[dict[str, Any]]:
        return [
            {
                "id": d.id_,
                "weight": d.weight,
                "description": d.description,
                "auto_fail": d.auto_fail,
            }
            for d in self.dimensions
        ]


async def load_rubric(ctx: Any, *, platform: str, artefact_kind: str) -> Rubric:
    """Fetch and parse a rubric from the skills DB.

    ``ctx`` is the workflow's ``ExecutionContext`` providing access to
    ``ctx.exec.get_skill(agent_name='', key='rubric.<platform>.<kind>')``.
    """
    key = f"rubric.{platform}.{artefact_kind}"
    raw_json = await ctx.exec.get_skill(agent_name="", key=key)
    return _parse_rubric_json(raw_json)


def _parse_rubric_json(raw_json: str) -> Rubric:
    """Parse a JSON rubric blob into a typed Rubric."""
    data = json.loads(raw_json)
    dims_raw = data.get("dimensions") or []
    auto_fail_set = frozenset(str(x) for x in (data.get("auto_fail_dimensions") or []))
    dims: list[RubricDimension] = []
    for d in dims_raw:
        dims.append(
            RubricDimension(
                id_=str(d.get("id") or d.get("id_", "")),
                weight=float(d.get("weight", 0.0)),
                description=str(d.get("description", "")),
                auto_fail=bool(d.get("auto_fail", False)),
            )
        )
    return Rubric(
        dimensions=dims,
        pass_threshold=float(data.get("pass_threshold", 0.8)),
        auto_fail_dimensions=auto_fail_set,
    )


def parse_rubric_from_json(raw_json: str) -> Rubric:
    """Public helper for loading rubrics from a raw JSON string (e.g. in tests)."""
    return _parse_rubric_json(raw_json)
