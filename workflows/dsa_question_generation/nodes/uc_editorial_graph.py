"""UC-EDITORIAL subgraph: generate editorial for an existing question."""
from __future__ import annotations
import functools
from typing import TYPE_CHECKING
from langgraph.graph import END, START, StateGraph
from workflows.dsa_question_generation.state import DSAQuestionGenerationState
if TYPE_CHECKING:
    from langgraph.graph.state import CompiledStateGraph
    from apps.worker.execution.execution_context import ExecutionContext

def build_uc_editorial_subgraph(ctx: "ExecutionContext") -> "CompiledStateGraph":
    from workflows.dsa_question_generation.nodes import (
        node_editorial_load, node_editorial_planner, node_editorial_author, node_editorial_persist,
    )
    g = StateGraph(DSAQuestionGenerationState)
    g.add_node("load", functools.partial(node_editorial_load.run, ctx=ctx))
    g.add_node("planner", functools.partial(node_editorial_planner.run, ctx=ctx))
    g.add_node("author", functools.partial(node_editorial_author.run, ctx=ctx))
    g.add_node("persist", functools.partial(node_editorial_persist.run, ctx=ctx))
    g.add_edge(START, "load")
    g.add_edge("load", "planner")
    g.add_edge("planner", "author")
    g.add_edge("author", "persist")
    g.add_edge("persist", END)
    return g.compile()
