"""UC-C subgraph: scrape competitor question and persist."""
from __future__ import annotations
import functools
from typing import TYPE_CHECKING
from langgraph.graph import END, START, StateGraph
from workflows.dsa_question_generation.state import DSAQuestionGenerationState
if TYPE_CHECKING:
    from langgraph.graph.state import CompiledStateGraph
    from apps.worker.execution.execution_context import ExecutionContext

def build_uc_c_subgraph(ctx: "ExecutionContext") -> "CompiledStateGraph":
    from workflows.dsa_question_generation.nodes import node_uc_c_scrape, node_uc_c_concept_map, node_uc_c_persist
    g = StateGraph(DSAQuestionGenerationState)
    g.add_node("scrape", functools.partial(node_uc_c_scrape.run, ctx=ctx))
    g.add_node("concept_map", functools.partial(node_uc_c_concept_map.run, ctx=ctx))
    g.add_node("persist", functools.partial(node_uc_c_persist.run, ctx=ctx))
    g.add_edge(START, "scrape")
    g.add_edge("scrape", "concept_map")
    g.add_edge("concept_map", "persist")
    g.add_edge("persist", END)
    return g.compile()
