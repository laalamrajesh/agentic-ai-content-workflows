"""Pipeline configuration normalization.

Rules:
1. ``description`` and ``solution`` are mandatory.
2. ``languages`` cannot be empty when Code Translation is on.
3. Default-on artefacts: description, solution, codes, topics, difficulty, titles,
   hints, reallife, followups, testcase_script, executed_pass_rate.
4. Default-off (opt-in): editorial, mcq, mmcq, textual_q, dry_run_slides.
"""

from __future__ import annotations

import logging
from typing import Any

_log = logging.getLogger(__name__)

ALL_LANGUAGES: tuple[str, ...] = ("python", "cpp", "java", "node")
DEFAULT_ON_ARTEFACTS: tuple[str, ...] = (
    "description",
    "solution",
    "codes",
    "topics",
    "difficulty",
    "titles",
    "hints",
    "reallife",
    "followups",
    "testcase_script",
    "executed_pass_rate",
)
DEFAULT_OFF_ARTEFACTS: tuple[str, ...] = (
    "editorial",
    "mcq",
    "mmcq",
    "textual_q",
    "dry_run_slides",
)
ALL_ARTEFACTS: tuple[str, ...] = DEFAULT_ON_ARTEFACTS + DEFAULT_OFF_ARTEFACTS
MANDATORY_ARTEFACTS: frozenset[str] = frozenset({"description", "solution"})


def default_pipeline_config() -> dict[str, Any]:
    artefacts: dict[str, bool] = {kind: True for kind in DEFAULT_ON_ARTEFACTS}
    artefacts.update({kind: False for kind in DEFAULT_OFF_ARTEFACTS})
    return {
        "languages": list(ALL_LANGUAGES),
        "test_case_count": 30,
        "artefacts": artefacts,
    }


def normalize_pipeline_config(raw: dict[str, Any] | None) -> dict[str, Any]:
    """Merge ``raw`` with defaults and apply safety rules."""
    cfg = default_pipeline_config()
    if not isinstance(raw, dict):
        return cfg

    incoming_langs = raw.get("languages")
    if isinstance(incoming_langs, list) and incoming_langs:
        clean = [
            str(lang).lower()
            for lang in incoming_langs
            if str(lang).lower() in ALL_LANGUAGES
        ]
        cfg["languages"] = clean or list(ALL_LANGUAGES)
    if not cfg["languages"]:
        cfg["languages"] = ["python"]

    raw_count = raw.get("test_case_count")
    if isinstance(raw_count, int):
        cfg["test_case_count"] = max(1, min(200, raw_count))

    incoming_arts = raw.get("artefacts")
    if isinstance(incoming_arts, dict):
        merged: dict[str, bool] = dict(cfg["artefacts"])
        for key, val in incoming_arts.items():
            if key in ALL_ARTEFACTS:
                merged[key] = bool(val)
        cfg["artefacts"] = merged

    for kind in MANDATORY_ARTEFACTS:
        cfg["artefacts"][kind] = True

    if cfg["artefacts"].get("solution") is False:
        for downstream in ("codes", "followups", "testcase_script", "executed_pass_rate"):
            cfg["artefacts"][downstream] = False

    if cfg["artefacts"].get("testcase_script") is False:
        cfg["artefacts"]["executed_pass_rate"] = False

    if cfg["artefacts"].get("editorial") is False:
        cfg["artefacts"]["dry_run_slides"] = False

    return cfg


def is_artefact_enabled(pipeline_config: dict[str, Any], kind: str) -> bool:
    """Return True if ``kind`` is enabled in the given pipeline config."""
    artefacts = (pipeline_config or {}).get("artefacts") or {}
    return bool(artefacts.get(kind, kind in DEFAULT_ON_ARTEFACTS))
