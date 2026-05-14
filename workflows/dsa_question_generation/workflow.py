"""Top-level supervisor graph for dsa_question_generation.

Dispatches to one of six compiled per-UC subgraphs based on ``state.use_case``.
"""

from __future__ import annotations

import functools
from typing import TYPE_CHECKING

from langgraph.graph import END, START, StateGraph

from platform_core.orchestration.checkpointer import make_postgres_checkpointer
from workflows.dsa_question_generation.state import DSAQuestionGenerationState

if TYPE_CHECKING:  # pragma: no cover
    from langgraph.graph.state import CompiledStateGraph
    from apps.worker.execution.execution_context import ExecutionContext


def build_graph(ctx: "ExecutionContext") -> "CompiledStateGraph":
    """Build and compile the top-level supervisor graph."""
    # Side-effect imports: register custom tools + scraper adapters.
    from workflows.dsa_question_generation.tools import custom_tools  # noqa: F401
    from workflows.dsa_question_generation.scrapers import registry as _adapters  # noqa: F401

    # Import per-UC subgraph builders.
    from workflows.dsa_question_generation.nodes.uc_a_graph import build_uc_a_subgraph
    from workflows.dsa_question_generation.nodes.uc_b_graph import build_uc_b_subgraph
    from workflows.dsa_question_generation.nodes.uc_c_graph import build_uc_c_subgraph
    from workflows.dsa_question_generation.nodes.uc_d_graph import build_uc_d_subgraph
    from workflows.dsa_question_generation.nodes.uc_editorial_graph import build_uc_editorial_subgraph
    from workflows.dsa_question_generation.nodes.uc_mcq_graph import build_uc_mcq_subgraph
    from workflows.dsa_question_generation.nodes.node_input_router import node_input_router

    uc_a = build_uc_a_subgraph(ctx)
    uc_b = build_uc_b_subgraph(ctx)
    uc_c = build_uc_c_subgraph(ctx)
    uc_d = build_uc_d_subgraph(ctx)
    uc_ed = build_uc_editorial_subgraph(ctx)
    uc_mcq = build_uc_mcq_subgraph(ctx)

    g: StateGraph = StateGraph(DSAQuestionGenerationState)
    g.add_node("input_router", functools.partial(node_input_router, ctx=ctx))
    g.add_node("uc_a", uc_a)
    g.add_node("uc_b", uc_b)
    g.add_node("uc_c", uc_c)
    g.add_node("uc_d", uc_d)
    g.add_node("uc_editorial", uc_ed)
    g.add_node("uc_mcq", uc_mcq)

    g.add_edge(START, "input_router")
    g.add_conditional_edges(
        "input_router",
        lambda state: (state.get("use_case") or "uc_a").lower(),
        {
            "uc_a": "uc_a",
            "uc_b": "uc_b",
            "uc_c": "uc_c",
            "uc_d": "uc_d",
            "uc_editorial": "uc_editorial",
            "uc_mcq": "uc_mcq",
        },
    )
    for n in ("uc_a", "uc_b", "uc_c", "uc_d", "uc_editorial", "uc_mcq"):
        g.add_edge(n, END)

    return g.compile(checkpointer=make_postgres_checkpointer())
