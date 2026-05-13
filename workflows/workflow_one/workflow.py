"""``workflow_one``: a four-node sample workflow.

Topology:

    retrieve  ->  generate  ->  review  ->  finalize

* ``retrieve``  - pulls relevant chunks from pgvector for the input topic.
* ``generate``  - drafts content using a DSPy generator and the retrieval block.
* ``review``    - critiques the draft using a DSPy reviewer.
* ``finalize``  - ensures the final output is well-formed and writes it to state.

The workflow is intentionally compact but exercises every platform
capability: prompts, skills, agent_configs, retrieval, DSPy, custom tool
registration, and Langfuse tracing (every node is decorated by
``@traced`` via the platform's wrappers).
"""

from __future__ import annotations

import functools
from typing import TYPE_CHECKING

from langgraph.graph import END, START, StateGraph

from platform_core.orchestration.workflow_state import WorkflowState
from workflows.workflow_one.nodes.node_finalize import node_finalize
from workflows.workflow_one.nodes.node_generate import node_generate
from workflows.workflow_one.nodes.node_retrieve import node_retrieve
from workflows.workflow_one.nodes.node_review import node_review

# Importing this module is enough to register the workflow's custom tools
# with the platform tool registry.
from workflows.workflow_one.tools import custom_tools  # noqa: F401

if TYPE_CHECKING:  # pragma: no cover
    from langgraph.graph.state import CompiledStateGraph

    from apps.worker.execution.execution_context import ExecutionContext


def build_graph(ctx: ExecutionContext) -> CompiledStateGraph:
    """Build and compile the LangGraph for ``workflow_one``.

    The execution context is partial-bound into every node. This is the
    same pattern any workflow should use to expose ``ctx`` to its nodes
    without leaking it into shared state.
    """

    graph: StateGraph = StateGraph(WorkflowState)
    graph.add_node("retrieve", functools.partial(node_retrieve, ctx=ctx))
    graph.add_node("generate", functools.partial(node_generate, ctx=ctx))
    graph.add_node("review", functools.partial(node_review, ctx=ctx))
    graph.add_node("finalize", functools.partial(node_finalize, ctx=ctx))

    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", "generate")
    graph.add_edge("generate", "review")
    graph.add_edge("review", "finalize")
    graph.add_edge("finalize", END)

    return graph.compile()
