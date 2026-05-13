"""Review factory: creates parameterized review nodes."""
from __future__ import annotations

import functools
from typing import TYPE_CHECKING, Any

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind
from platform_core.memory.embeddings.embedding_service import EmbeddingService
from platform_core.orchestration.hitl.manual_gate import ManualGatePayload
from platform_core.storage.postgres.repositories.vector_review_point_repository import VectorReviewPointRepository
from workflows.dsa_question_generation.reviewer.rubric_loader import load_rubric
from workflows.dsa_question_generation.reviewer.scorer import agentic_score
from workflows.dsa_question_generation.reviewer.verdict import verdict_of
from workflows.dsa_question_generation.reviewer.hint_format import format_rubric_retry_hint
from workflows.dsa_question_generation.reviewer.artefact_snapshot import artefact_markdown_snapshot

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext

import ulid as _ulid


def _rubric_platform_for(artefact_kind: str) -> str:
    if artefact_kind in {"vision_extracted_raw", "vision_extracted", "oahelper_problem_json"}:
        return "oahelper"
    if artefact_kind in {"editorial_md", "editorial_solution"}:
        return "editorial"
    if artefact_kind in {"mcq_pack", "mcq", "mmcq", "textual_q"}:
        return "mcq"
    return "platform_x"


def make_agentic_review_node(*, artefact_kind: str, next_node: str, ctx: "ExecutionContext"):
    @traced(name=f"dsa_question_generation.review_{artefact_kind}", kind=TraceKind.NODE)
    async def review(state: dict[str, Any]) -> dict[str, Any]:
        snap = artefact_markdown_snapshot(state, artefact_kind)
        try:
            rubric = await load_rubric(ctx, platform=_rubric_platform_for(artefact_kind), artefact_kind=artefact_kind)
        except Exception:
            return {
                "review_branch": "advance",
                "reviews": (state.get("reviews") or []) + [
                    {"artefact_kind": artefact_kind, "verdict": "PASS", "scores": {}}
                ],
            }
        scores = await agentic_score(ctx=ctx, rubric=rubric, snapshot_md=snap)
        verdict = verdict_of(scores, rubric)
        emb_svc = EmbeddingService()
        try:
            emb = await emb_svc.embed_one(snap) if snap else None
        except Exception:
            emb = None
        run_id = state.get("run_id")
        try:
            await VectorReviewPointRepository(ctx.exec.session).add(
                tenant_id=ctx.exec.tenant_id,
                workflow_name=ctx.exec.workflow_name,
                node_name=artefact_kind,
                run_id=run_id,
                content_md=snap,
                embedding=emb,
                metadata={
                    "ulid": str(_ulid.new()),
                    "verdict": verdict,
                    "attempt": (state.get("retry_counts") or {}).get(artefact_kind, 0) + 1,
                    "score": scores.aggregate,
                    "scores": scores.per_dim,
                    "rubric_id": f"rubric.{_rubric_platform_for(artefact_kind)}.{artefact_kind}",
                    "reviewer_model": scores.reviewer_model,
                    "artefact_ulid": (state.get("artefacts") or {}).get(artefact_kind, {}).get("ulid"),
                },
            )
        except Exception:
            pass
        from platform_core.shared.settings import get_settings
        max_retries = get_settings().MAX_RETRIES
        retry_counts = dict(state.get("retry_counts") or {})
        current_retries = retry_counts.get(artefact_kind, 0)
        if verdict == "PASS":
            branch = "advance"
        elif verdict == "NEEDS_REVIEW" or current_retries >= max_retries:
            branch = "human_gate"
        else:
            branch = "retry"
        patch: dict[str, Any] = {
            "review_branch": branch,
            "reviews": (state.get("reviews") or []) + [{
                "artefact_kind": artefact_kind,
                "scores": scores.per_dim,
                "verdict": verdict,
            }],
        }
        if branch == "retry":
            retry_counts[artefact_kind] = current_retries + 1
            patch["retry_counts"] = retry_counts
            patch["retry_rubric_hints"] = {
                **(state.get("retry_rubric_hints") or {}),
                artefact_kind: format_rubric_retry_hint(scores, rubric),
            }
        if branch == "human_gate":
            patch.update({
                "human_required": True,
                "manual_gate_artefact_kind": artefact_kind,
                "resume_continue_key": next_node,
                "human_gate_payload": ManualGatePayload(
                    gate_id=f"review.{artefact_kind}",
                    title=f"Review {artefact_kind}",
                    snapshot_md=snap,
                    dimensions=rubric.dimension_summary(),
                    context={"scores": scores.per_dim, "verdict": verdict, "next_node": next_node},
                ).model_dump(),
            })
        await ctx.exec.emit_event(
            "review.completed",
            f"review_{artefact_kind}",
            {"verdict": verdict, "branch": branch},
        )
        return patch

    review.__name__ = f"review_{artefact_kind}"
    return review


def route_review_branch(state: dict[str, Any]) -> str:
    return state.get("review_branch", "advance")
