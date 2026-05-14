"""UC-MCQ subgraph: generate MCQ question bank for an existing question."""
from __future__ import annotations
import functools
from typing import TYPE_CHECKING
from langgraph.graph import END, START, StateGraph
from workflows.dsa_question_generation.state import DSAQuestionGenerationState
if TYPE_CHECKING:
    from langgraph.graph.state import CompiledStateGraph
    from apps.worker.execution.execution_context import ExecutionContext

def build_uc_mcq_subgraph(ctx: "ExecutionContext") -> "CompiledStateGraph":
    from workflows.dsa_question_generation.nodes import (
        node_editorial_load, node_mcq, node_mmcq, node_textual_q, node_mcq_answer_key_check, node_mcq_persist,
        node_review_factory, node_manual_gate,
    )
    from workflows.dsa_question_generation.nodes.node_review_factory import make_agentic_review_node, route_review_branch
    g = StateGraph(DSAQuestionGenerationState)
    g.add_node("load", functools.partial(node_editorial_load.run, ctx=ctx))
    g.add_node("mcq", functools.partial(node_mcq.run, ctx=ctx))
    g.add_node("review_mcq", make_agentic_review_node(artefact_kind="mcq", next_node="mmcq", ctx=ctx))
    g.add_node("mmcq", functools.partial(node_mmcq.run, ctx=ctx))
    g.add_node("review_mmcq", make_agentic_review_node(artefact_kind="mmcq", next_node="textual_q", ctx=ctx))
    g.add_node("textual_q", functools.partial(node_textual_q.run, ctx=ctx))
    g.add_node("review_textual_q", make_agentic_review_node(artefact_kind="textual_q", next_node="answer_key_check", ctx=ctx))
    g.add_node("answer_key_check", functools.partial(node_mcq_answer_key_check.run, ctx=ctx))
    g.add_node("manual_gate", functools.partial(node_manual_gate.run, ctx=ctx))
    g.add_node("persist", functools.partial(node_mcq_persist.run, ctx=ctx))
    g.add_edge(START, "load")
    g.add_edge("load", "mcq")
    g.add_edge("mcq", "review_mcq")
    g.add_conditional_edges("review_mcq", route_review_branch, {"advance": "mmcq", "retry": "mcq", "human_gate": "manual_gate"})
    g.add_edge("mmcq", "review_mmcq")
    g.add_conditional_edges("review_mmcq", route_review_branch, {"advance": "textual_q", "retry": "mmcq", "human_gate": "manual_gate"})
    g.add_edge("textual_q", "review_textual_q")
    g.add_conditional_edges("review_textual_q", route_review_branch, {"advance": "answer_key_check", "retry": "textual_q", "human_gate": "manual_gate"})
    g.add_edge("answer_key_check", "persist")
    g.add_conditional_edges("manual_gate", lambda s: str(s.get("resume_continue_key") or "persist"), {"mcq": "mcq", "mmcq": "mmcq", "textual_q": "textual_q", "persist": "persist"})
    g.add_edge("persist", END)
    return g.compile()
