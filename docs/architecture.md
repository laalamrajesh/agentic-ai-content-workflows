# Architecture

## Responsibilities (PRD section 2)

| Layer | Responsibility |
|---|---|
| **Trigger API** (`apps/api/`) | Accept HTTP triggers, validate tenant + workflow, persist `workflow_executions` row, enqueue SQS |
| **Worker** (`apps/worker/`) | Long-poll SQS, build per-execution context, run the LangGraph, persist results, manage Langfuse traces |
| **LangGraph** | Workflow execution, node sequencing, state management, transitions. *No prompts, business logic, retrieval, or MCP.* |
| **DSPy** | Reasoning, generation, evaluation, reviewing, structured outputs. Invoked **inside** workflow nodes. |
| **Database (Postgres + pgvector)** | Source of truth for tenants, runtime config, executions, vectors |
| **Langfuse** | Distributed tracing for the whole execution lifecycle |
| **Workflows** (`workflows/`) | Self-contained workflow code: topology, nodes, agents, DSPy modules, tools, evaluators |

## End-to-end flow

```
Client
  | POST /workflows/trigger { tenant_id, workflow_name, input }
  v
Trigger API (FastAPI)
  | validate tenant
  | validate workflow_name in WORKFLOW_REGISTRY
  | INSERT workflow_executions(status=queued)
  | SQS send_message
  v
SQS Queue
  v
Worker (apps/worker/worker.py)
  | SQS long-poll
  | parse message
  | open Langfuse trace (per execution)
  v
WorkflowExecutor (apps/worker/execution/workflow_executor.py)
  | UPDATE workflow_executions(status=running)
  | build NodeExecutor (tenant + workflow scoped)
  | build ExecutionContext
  | resolve graph from WORKFLOW_REGISTRY[workflow_name]
  v
WorkflowRunner (platform_core/orchestration/workflow_runner.py)
  | graph.ainvoke(initial_state, config={configurable: ...})
  v
LangGraph nodes (workflows/<workflow>/nodes/)
  | node receives (state, ctx)
  | ctx.exec.get_prompt / get_skill / get_agent_config
  | ctx.exec.retrieve(...) / mcp_call(...) / invoke_tool(...)
  | DSPy module under dspy.context(lm=ctx.exec.make_dspy_lm(cfg))
  v
WorkflowExecutor
  | UPDATE workflow_executions(status=succeeded, output=...)
  | Langfuse flush
  | SQS delete_message
```

## Multi-tenant isolation (PRD section 5)

- Every runtime-config table includes `tenant_id` as part of its natural key.
- Every repository requires `tenant_id` on every query method.
- `NodeExecutor` is constructed per execution and pre-bound to `(tenant_id, workflow_name)`. Workflow code receives `ctx.exec` but **cannot** override the tenant.
- pgvector retrieval applies the `tenant_id` filter as a `WHERE` clause before similarity ranking.
- Langfuse traces are tagged with `tenant:<tenant_id>` for per-tenant filtering.

## Final LLM context (PRD section 2.5)

`ctx.exec.build_llm_context(prompt=, skill_md=, retrieval_hits=, mcp_payloads=)` concatenates the four sections into a single string. Nodes pass that string into DSPy modules as the `context` input.

## Workflow ownership (PRD section 2.1)

Every workflow lives entirely under `workflows/<workflow>/`. The platform exposes capabilities through `NodeExecutor`; workflows never import from each other and the platform never reaches into a workflow folder.

## Observability (PRD section 11)

- `@traced` decorator wraps async functions as Langfuse spans nested under the active trace.
- A new Langfuse trace is opened per execution by `WorkflowExecutor`.
- Spans cover: workflow execution, node execution, DSPy execution, tool calls, MCP calls, retrieval, embeddings, LLM calls. Token usage and latency are reported automatically by LiteLLM's Langfuse integration.

See [`docs/langfuse_setup.md`](langfuse_setup.md).
