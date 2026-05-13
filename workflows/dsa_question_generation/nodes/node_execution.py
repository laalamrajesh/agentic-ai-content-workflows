"""Code execution node: runs testcase_script through the compiler."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from platform_core.observability.tracing.trace_decorator import traced
from platform_core.shared.enums import TraceKind

if TYPE_CHECKING:  # pragma: no cover
    from apps.worker.execution.execution_context import ExecutionContext


def merge_artefacts(state: dict[str, Any], kind: str, artefact: dict[str, Any]) -> dict[str, Any]:
    arts = dict(state.get("artefacts") or {})
    arts[kind] = artefact
    return {"artefacts": arts}


@traced(name="dsa_question_generation.execution", kind=TraceKind.NODE)
async def run(state: dict[str, Any], *, ctx: "ExecutionContext") -> dict[str, Any]:
    await ctx.exec.emit_event("node.started", "execution", {})
    arts = state.get("artefacts") or {}
    testcase_script = str((arts.get("testcase_script") or {}).get("content_md", ""))
    solution_md = str((arts.get("solution") or {}).get("content_md", ""))
    if not testcase_script.strip():
        await ctx.exec.emit_event("node.completed", "execution", {"note": "no_testcase_script"})
        return {}
    pass_rate: float = 0.0
    execution_result: dict[str, Any] = {}
    try:
        from workflows.dsa_question_generation.compiler.factory import get_compiler
        compiler = get_compiler()
        execution_result = await compiler.run(
            solution_code=solution_md,
            test_script=testcase_script,
        )
        pass_rate = float(execution_result.get("pass_rate", 0.0))
    except Exception as exc:
        execution_result = {"error": str(exc), "pass_rate": 0.0}
    artefact = {
        "content_md": f"pass_rate: {pass_rate}",
        "produced_by": "compiler",
        "structured": {"pass_rate": pass_rate, **execution_result},
    }
    patch = merge_artefacts(state, "executed_pass_rate", artefact)
    await ctx.exec.checkpoint_state(patch)
    await ctx.exec.emit_event("node.completed", "execution", {"pass_rate": pass_rate})
    return patch
