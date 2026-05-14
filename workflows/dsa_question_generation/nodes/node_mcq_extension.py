"""MCQ extension stub: run_mcq, run_mmcq, run_textual, maybe_answer_key_check."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


@traced(name="dsa_question_generation.mcq_extension.mcq", kind=TraceKind.NODE)
async def run_mcq(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    from workflows.dsa_question_generation.nodes.node_mcq import run as _run_mcq
    return await _run_mcq(state, ctx=ctx)


@traced(name="dsa_question_generation.mcq_extension.mmcq", kind=TraceKind.NODE)
async def run_mmcq(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    from workflows.dsa_question_generation.nodes.node_mmcq import run as _run_mmcq
    return await _run_mmcq(state, ctx=ctx)


@traced(name="dsa_question_generation.mcq_extension.textual", kind=TraceKind.NODE)
async def run_textual(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    from workflows.dsa_question_generation.nodes.node_textual_q import run as _run_textual
    return await _run_textual(state, ctx=ctx)


@traced(name="dsa_question_generation.mcq_extension.answer_key_check", kind=TraceKind.NODE)
async def maybe_answer_key_check(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    pipeline_config = state.get("pipeline_config") or {}
    if not pipeline_config.get("run_answer_key_check", True):
        await ctx.exec.emit_event("node.skipped", "mcq_answer_key_check", {})
        return {}
    from workflows.dsa_question_generation.nodes.node_mcq_answer_key_check import run as _run_check
    return await _run_check(state, ctx=ctx)
