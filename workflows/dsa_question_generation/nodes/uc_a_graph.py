"""UC-A subgraph: link-to-question full artefact authoring pipeline."""
from __future__ import annotations
import functools
from typing import TYPE_CHECKING, Any
from langgraph.graph import END, START, StateGraph
from workflows.dsa_question_generation.state import DSAQuestionGenerationState
from workflows.dsa_question_generation.pipeline_config import is_artefact_enabled
if TYPE_CHECKING:
    from langgraph.graph.state import CompiledStateGraph
    from apps.worker.execution.execution_context import ExecutionContext

_ARTIFACT_KINDS = [
    "description", "solution", "codes", "topics", "difficulty",
    "titles", "hints", "reallife", "followups", "testcase_script", "executed_pass_rate",
]
_EXTENSION_KINDS = ["editorial", "mcq", "mmcq", "textual_q"]

def _next_artefact(kind: str) -> str:
    idx = _ARTIFACT_KINDS.index(kind) if kind in _ARTIFACT_KINDS else -1
    if idx + 1 < len(_ARTIFACT_KINDS):
        return _ARTIFACT_KINDS[idx + 1]
    return _EXTENSION_KINDS[0] if _EXTENSION_KINDS else "persist"

def _skip_if_disabled(kind: str, fn):
    async def wrapped(state: dict[str, Any]) -> dict[str, Any]:
        cfg = state.get("pipeline_config") or {}
        arts = cfg.get("artefacts") if isinstance(cfg, dict) else None
        if isinstance(arts, dict) and arts.get(kind) is False:
            return {}
        return await fn(state)
    wrapped.__name__ = f"skip_wrap_{kind}"
    return wrapped

def build_uc_a_subgraph(ctx: "ExecutionContext") -> "CompiledStateGraph":
    from workflows.dsa_question_generation.nodes import (
        node_planner, node_dedup_check, node_description, node_solution,
        node_codes, node_topics, node_difficulty, node_titles, node_hints,
        node_reallife, node_followups, node_testcase_script, node_execution,
        node_editorial_extension, node_mcq_extension, node_persist_uc_a,
        node_manual_gate, node_review_factory,
    )
    from workflows.dsa_question_generation.nodes.node_review_factory import make_agentic_review_node, route_review_branch

    g = StateGraph(DSAQuestionGenerationState)
    g.add_node("planner", functools.partial(node_planner.run, ctx=ctx))
    g.add_node("dedup_check", functools.partial(node_dedup_check.run, ctx=ctx))

    # Add artefact nodes + review nodes
    for kind in _ARTIFACT_KINDS:
        node_module = {
            "description": node_description, "solution": node_solution, "codes": node_codes,
            "topics": node_topics, "difficulty": node_difficulty, "titles": node_titles,
            "hints": node_hints, "reallife": node_reallife, "followups": node_followups,
            "testcase_script": node_testcase_script, "executed_pass_rate": node_execution,
        }[kind]
        next_kind = _next_artefact(kind)
        g.add_node(kind, _skip_if_disabled(kind, functools.partial(node_module.run, ctx=ctx)))
        review_name = f"review_{kind}"
        g.add_node(review_name, make_agentic_review_node(artefact_kind=kind, next_node=next_kind, ctx=ctx))

    # Extension nodes
    g.add_node("editorial", _skip_if_disabled("editorial", functools.partial(node_editorial_extension.run_editorial, ctx=ctx)))
    g.add_node("mcq", _skip_if_disabled("mcq", functools.partial(node_mcq_extension.run_mcq, ctx=ctx)))
    g.add_node("mmcq", _skip_if_disabled("mmcq", functools.partial(node_mcq_extension.run_mmcq, ctx=ctx)))
    g.add_node("textual_q", _skip_if_disabled("textual_q", functools.partial(node_mcq_extension.run_textual, ctx=ctx)))
    g.add_node("extension_answer_key_check", functools.partial(node_mcq_extension.maybe_answer_key_check, ctx=ctx))
    g.add_node("manual_gate", functools.partial(node_manual_gate.run, ctx=ctx))
    g.add_node("persist", functools.partial(node_persist_uc_a.run, ctx=ctx))

    # Edges
    g.add_edge(START, "planner")
    g.add_edge("planner", "dedup_check")
    g.add_edge("dedup_check", "description")

    for kind in _ARTIFACT_KINDS:
        review_name = f"review_{kind}"
        next_kind = _next_artefact(kind)
        g.add_edge(kind, review_name)
        g.add_conditional_edges(review_name, route_review_branch, {
            "advance": next_kind,
            "retry": kind,
            "human_gate": "manual_gate",
        })

    g.add_edge("editorial", "mcq")
    g.add_edge("mcq", "mmcq")
    g.add_edge("mmcq", "textual_q")
    g.add_edge("textual_q", "extension_answer_key_check")
    g.add_edge("extension_answer_key_check", "persist")

    # Manual gate routing
    all_resume_targets = set(_ARTIFACT_KINDS) | set(_EXTENSION_KINDS) | {"persist"}
    g.add_conditional_edges("manual_gate", lambda s: str(s.get("resume_continue_key") or "persist"),
                            {t: t for t in all_resume_targets})
    g.add_edge("persist", END)
    return g.compile()
