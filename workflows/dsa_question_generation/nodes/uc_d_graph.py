"""UC-D subgraph: document ingestion (pull, segment, classify, digest, fan-out)."""
from __future__ import annotations
import functools
from typing import TYPE_CHECKING
from langgraph.graph import END, START, StateGraph
from workflows.dsa_question_generation.state import DSAQuestionGenerationState
if TYPE_CHECKING:
    from langgraph.graph.state import CompiledStateGraph
    from apps.worker.execution.execution_context import ExecutionContext

def build_uc_d_subgraph(ctx: "ExecutionContext") -> "CompiledStateGraph":
    from workflows.dsa_question_generation.nodes import (
        node_uc_d_pull_doc, node_uc_d_segmenter, node_uc_d_classifier, node_uc_d_digest, node_uc_d_fanout,
    )
    g = StateGraph(DSAQuestionGenerationState)
    g.add_node("pull_doc", functools.partial(node_uc_d_pull_doc.run, ctx=ctx))
    g.add_node("segment", functools.partial(node_uc_d_segmenter.run, ctx=ctx))
    g.add_node("classify", functools.partial(node_uc_d_classifier.run, ctx=ctx))
    g.add_node("digest", functools.partial(node_uc_d_digest.run, ctx=ctx))
    g.add_node("fanout", functools.partial(node_uc_d_fanout.run, ctx=ctx))
    g.add_edge(START, "pull_doc")
    g.add_edge("pull_doc", "segment")
    g.add_edge("segment", "classify")
    g.add_edge("classify", "digest")
    g.add_edge("digest", "fanout")
    g.add_edge("fanout", END)
    return g.compile()
