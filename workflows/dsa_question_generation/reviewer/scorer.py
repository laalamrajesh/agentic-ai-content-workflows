"""LLM-assisted rubric scoring using DSPy reviewer modules."""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING, Any

from workflows.dsa_question_generation.reviewer.rubric_loader import Rubric
from workflows.dsa_question_generation.reviewer.verdict import ScoreBreakdown

if TYPE_CHECKING:
    pass


def _reviewer_module_for(artefact_kind: str) -> str:
    """Map artefact_kind to the DSPy reviewer module class name."""
    k = str(artefact_kind or "")
    if k in {"vision_extracted_raw", "vision_extracted", "oahelper_problem_json"}:
        return "agentic_review_oahelper"
    if k in {"editorial_md", "editorial_solution"}:
        return "agentic_review_editorial"
    if k in {"mcq_pack", "mcq", "mmcq", "textual_q"}:
        return "agentic_review_mcq"
    return "agentic_review_platform_x"


def _heuristic_scores(rubric: Rubric, artefact_text: str) -> ScoreBreakdown:
    """Fallback scores when LLM is unavailable."""
    penalty = min(0.35, len(artefact_text) / 12000)
    bt = len(artefact_text)
    bump = min(1.0, max(200, bt) / max(400, bt))
    raw = artefact_text[:120].encode("utf-8", errors="ignore")[:16].ljust(16, b"0")
    seed_raw = int.from_bytes(raw, "big") % 1000
    jitter = float(seed_raw) / 10000
    pd: dict[str, float] = {}
    cm: dict[str, str] = {}
    for d in rubric.dimensions:
        base = max(0.45, bump - penalty + jitter / 13)
        base = min(1.0, base)
        pd[d.id_] = round(base, 3)
        cm[d.id_] = "(heuristic — configure LLM for real scoring)"
    wsum = sum(d.weight * pd.get(d.id_, 0) for d in rubric.dimensions)
    return ScoreBreakdown(weighted_overall=wsum, per_dim=pd, dim_comments=cm)


async def agentic_score(
    *,
    ctx: Any,
    rubric: Rubric,
    snapshot_md: str,
) -> ScoreBreakdown:
    """Score ``snapshot_md`` against ``rubric`` using a DSPy reviewer module.

    Falls back to heuristic scoring when the LLM is unavailable or returns
    invalid JSON.
    """
    if not snapshot_md.strip():
        return _heuristic_scores(rubric, snapshot_md)

    try:
        import dspy

        dims_desc = "\n".join(
            f"- id={d.id_} weight={d.weight}: {d.description}"
            for d in rubric.dimensions
        )
        agent_name = "agentic_reviewer__platform_x"
        agent_cfg = await ctx.exec.get_agent_config(agent_name=agent_name)
        prompt = await ctx.exec.get_prompt(agent_name=agent_name, key="system")

        with dspy.context(lm=ctx.exec.make_dspy_lm(agent_cfg.model)):
            # Import the appropriate reviewer module.
            module_name = _reviewer_module_for(
                ctx.exec.workflow_name  # use artefact_kind from closure
            )
            from workflows.dsa_question_generation.dspy.reviewers import (
                AgenticReviewPlatformX,
                AgenticReviewOahelper,
                AgenticReviewEditorial,
                AgenticReviewMcq,
            )
            reviewer_map = {
                "agentic_review_platform_x": AgenticReviewPlatformX,
                "agentic_review_oahelper": AgenticReviewOahelper,
                "agentic_review_editorial": AgenticReviewEditorial,
                "agentic_review_mcq": AgenticReviewMcq,
            }
            ReviewerClass = reviewer_map.get(module_name, AgenticReviewPlatformX)
            task_brief = f"{prompt}\n\nDimensions:\n{dims_desc}"
            payload = {"snapshot_md": snapshot_md[:12000]}
            pred = ReviewerClass()(
                task_brief=task_brief,
                payload=payload,
                reviewer_feedback="",
                rubric_history="",
                exemplars="",
            )
        text = str(getattr(pred, "output_md", "") or "")
    except Exception:
        return _heuristic_scores(rubric, snapshot_md)

    try:
        m = re.search(r"\{[\s\S]*\}", text)
        parsed = json.loads(m.group() if m else text)
    except (json.JSONDecodeError, AttributeError):
        return _heuristic_scores(rubric, snapshot_md)

    per_dim: dict[str, float] = {}
    dim_comments: dict[str, str] = {}

    if isinstance(parsed, dict):
        pd_raw = parsed.get("per_dim") or {}
        dc_raw = parsed.get("dim_comments") or {}
        for d in rubric.dimensions:
            try:
                per_dim[d.id_] = max(0.0, min(1.0, float(pd_raw.get(d.id_, 0.5))))
            except (TypeError, ValueError):
                per_dim[d.id_] = 0.5
            dim_comments[d.id_] = str(dc_raw.get(d.id_, ""))

    weight_sum = sum(d.weight * per_dim.get(d.id_, 0) for d in rubric.dimensions)
    return ScoreBreakdown(
        weighted_overall=weight_sum,
        per_dim=per_dim,
        dim_comments=dim_comments,
        reviewer_model=None,
    )
