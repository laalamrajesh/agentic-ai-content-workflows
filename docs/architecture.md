# Architecture

## Responsibilities (PRD section 2)

| Layer                              | Responsibility                                                                                                       |
| ---------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| **Trigger API** (`apps/api/`)      | Accept HTTP triggers, validate tenant + workflow, persist `workflow_executions` row, enqueue SQS                     |
| **Worker** (`apps/worker/`)        | Long-poll SQS, build per-execution context, run the LangGraph, persist results, manage Langfuse traces               |
| **LangGraph**                      | Workflow execution, node sequencing, state management, transitions. _No prompts, business logic, retrieval, or MCP._ |
| **DSPy**                           | Reasoning, generation, evaluation, reviewing, structured outputs. Invoked **inside** workflow nodes.                 |
| **Database (Postgres + pgvector)** | Source of truth for tenants, runtime config, executions, vectors                                                     |
| **Langfuse**                       | Distributed tracing for the whole execution lifecycle                                                                |
| **Workflows** (`workflows/`)       | Self-contained workflow code: topology, nodes, agents, DSPy modules, tools, evaluators                               |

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

## DSA Question Generation Workflow

The `dsa_question_generation` workflow is the first production workflow in this platform,
migrated from `l4-agent-content-platform` POC.

### Use Cases

| Use Case     | Input                   | Output                                   |
| ------------ | ----------------------- | ---------------------------------------- |
| UC-A         | URL to a coding problem | Full question + all artefacts            |
| UC-B         | Image or raw text       | OAHelper + Platform X format             |
| UC-C         | Competitor platform URL | Scraped + normalized competitor question |
| UC-D         | Document / batch        | Segmented + per-question sub-runs        |
| UC-EDITORIAL | question_id_anchor      | Multi-approach editorial                 |
| UC-MCQ       | question_id_anchor      | MCQ + MMCQ + textual question bank       |

### API Endpoints

All endpoints require `X-Tenant-Id` header.

| Method | Path                                            | Description                   |
| ------ | ----------------------------------------------- | ----------------------------- |
| POST   | /v1/runs                                        | Create a new run              |
| GET    | /v1/runs                                        | List runs (paginated)         |
| GET    | /v1/runs/{id}                                   | Get run snapshot              |
| POST   | /v1/runs/{id}/resume                            | Resume HITL-interrupted run   |
| GET    | /v1/runs/{id}/stream                            | SSE event stream              |
| GET    | /v1/library/questions                           | List generated questions      |
| GET    | /v1/library/questions/{ulid}                    | Get question + artefacts      |
| POST   | /v1/library/questions/{ulid}/generate-editorial | Trigger editorial generation  |
| POST   | /v1/library/questions/{ulid}/generate-mcq       | Trigger MCQ generation        |
| GET    | /v1/competitors/platforms                       | List supported platforms      |
| GET    | /v1/evals/summary                               | Eval run summaries            |
| POST   | /v1/feedback                                    | Submit human feedback         |
| GET    | /v1/agent-configs                               | List agent model configs      |
| GET    | /v1/rubric-proposals                            | List pending rubric proposals |
| GET    | /v1/skills                                      | List skill DB rows            |

### Data Model

All question data, artefacts, competitor questions, feedback, and mistake patterns
are stored in `vector_documents` using `doc_id` to distinguish entity kinds:

| doc_id                | Entity                                           |
| --------------------- | ------------------------------------------------ |
| `question`            | Generated questions                              |
| `artefact`            | Question artefacts (description, solution, etc.) |
| `competitor_question` | Scraped competitor problems                      |
| `feedback`            | Human feedback records                           |
| `mistake_pattern`     | Distilled mistake guidelines                     |
| `eval_example`        | Offline evaluation examples                      |

Review points are stored in `vector_review_points` with `node_name` and `run_id` columns.

Transactional state lives in:

- `runs` — per-tenant run records linking to `workflow_executions`
- `approval_queue` — items awaiting manual approval
- `eval_runs` — offline eval run summaries
- `concept_taxonomy` — DSA concept hierarchy
- `question_concept_map` — question → concept soft-pointer mapping
- `competitor_concept_map` — competitor question → concept mapping

### Multi-Tenancy

Every DB query is scoped by `tenant_id`. The `X-Tenant-Id` HTTP header is required
for all `/v1/*` API calls; requests without a valid header are rejected with HTTP 400.

### HITL (Human-In-The-Loop)

When a reviewer grades an artefact as `NEEDS_REVIEW` and retry limit is reached,
the graph interrupts via `GraphInterrupt`. The worker sets the run status to
`AWAITING_HUMAN` and stores `gate_payload` in `workflow_executions`.

The frontend polls `GET /v1/runs/{id}` until status is `AWAITING_HUMAN`,
then presents the review UI. The human approves/edits via `POST /v1/runs/{id}/resume`.

### SSE Events

The `GET /v1/runs/{id}/stream` endpoint subscribes to Redis pub/sub channel
`{prefix}:run:{run_id}`. Events have shape `{kind, run_id, node, ts, payload}`.

Terminal kinds: `run.completed`, `run.failed`, `run.awaiting_human`.

When Redis is unavailable, the stream emits `stream.degraded` and clients fall back
to polling.
