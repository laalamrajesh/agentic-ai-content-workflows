"""DSA Question Generation workflow state."""

from __future__ import annotations

from typing import Any, TypedDict

from platform_core.orchestration.workflow_state import WorkflowState


class DSAQuestionGenerationState(WorkflowState, total=False):
    use_case: str                          # UC_A | UC_B | UC_C | UC_D | UC_EDITORIAL | UC_MCQ
    target_platforms: list[str]
    plan: dict[str, Any] | None
    pipeline_config: dict[str, Any]
    artefacts: dict[str, dict[str, Any]]
    reviews: list[dict[str, Any]]
    retry_counts: dict[str, int]
    retry_rubric_hints: dict[str, str]
    concept_slugs: list[str]
    planner_concept_slug: str | None
    manual_gate_artefact_kind: str | None
    dedup_hit: bool
    duplicate_question_ids: list[str]
    cost_usd: float
    final_status: str
    final_error: str | None
    scraped_html_excerpt: str | None
    _anchor_question_id: str | None
    _editorial_plan: list[dict[str, Any]]
    _editorial_solutions: list[dict[str, Any]]
    _doc_segments: list[dict[str, Any]]
    _doc_classifications: list[dict[str, Any]]
    _mcq_mismatches: list[dict[str, Any]]
    _mcq_check_attempts: int
    review_branch: str                     # advance | retry | human_gate
    feedback_log: list[dict[str, Any]]
    run_id: str | None
    input_payload: dict[str, Any]
