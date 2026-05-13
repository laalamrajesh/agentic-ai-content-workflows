"""UC-B subgraph: image/text to OAHelper or Platform X format."""
from __future__ import annotations
import functools
from typing import TYPE_CHECKING
from langgraph.graph import END, START, StateGraph
from workflows.dsa_question_generation.state import DSAQuestionGenerationState
if TYPE_CHECKING:
    from langgraph.graph.state import CompiledStateGraph
    from apps.worker.execution.execution_context import ExecutionContext

def build_uc_b_subgraph(ctx: "ExecutionContext") -> "CompiledStateGraph":
    from workflows.dsa_question_generation.nodes import (
        node_vision_extractor, node_oahelper_format, node_platform_x_format,
        node_review_factory, node_manual_gate,
    )
    from workflows.dsa_question_generation.nodes.node_review_factory import make_agentic_review_node, route_review_branch
    g = StateGraph(DSAQuestionGenerationState)
    g.add_node("vision_extracted", functools.partial(node_vision_extractor.run, ctx=ctx))
    g.add_node("review_vision_extracted", make_agentic_review_node(artefact_kind="vision_extracted", next_node="oahelper_problem_json", ctx=ctx))
    g.add_node("oahelper_problem_json", functools.partial(node_oahelper_format.run, ctx=ctx))
    g.add_node("review_oahelper_problem_json", make_agentic_review_node(artefact_kind="oahelper_problem_json", next_node="platform_x_problem_md", ctx=ctx))
    g.add_node("platform_x_problem_md", functools.partial(node_platform_x_format.run, ctx=ctx))
    g.add_node("review_platform_x_problem_md", make_agentic_review_node(artefact_kind="platform_x_problem_md", next_node="finish", ctx=ctx))
    g.add_node("manual_gate", functools.partial(node_manual_gate.run, ctx=ctx))
    g.add_node("finish", lambda s: {"final_status": "COMPLETED"})
    g.add_edge(START, "vision_extracted")
    g.add_edge("vision_extracted", "review_vision_extracted")
    g.add_conditional_edges("review_vision_extracted", route_review_branch, {"advance": "oahelper_problem_json", "retry": "vision_extracted", "human_gate": "manual_gate"})
    g.add_edge("oahelper_problem_json", "review_oahelper_problem_json")
    g.add_conditional_edges("review_oahelper_problem_json", route_review_branch, {"advance": "platform_x_problem_md", "retry": "oahelper_problem_json", "human_gate": "manual_gate"})
    g.add_edge("platform_x_problem_md", "review_platform_x_problem_md")
    g.add_conditional_edges("review_platform_x_problem_md", route_review_branch, {"advance": "finish", "retry": "platform_x_problem_md", "human_gate": "manual_gate"})
    g.add_conditional_edges("manual_gate", lambda s: str(s.get("resume_continue_key") or "finish"), {"oahelper_problem_json": "oahelper_problem_json", "platform_x_problem_md": "platform_x_problem_md", "finish": "finish"})
    g.add_edge("finish", END)
    return g.compile()
