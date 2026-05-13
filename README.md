# Agentic Workflow Boilerplate Platform

A reusable, multi-tenant **platform runtime** for building independent agentic workflows.

The platform provides workflow execution, orchestration (LangGraph), reasoning (DSPy), async execution (SQS), multi-tenancy, observability (Langfuse), vector retrieval (pgvector), MCP/tool integrations, and PostgreSQL persistence.

It is **not** responsible for any business workflows. Each team builds workflows independently in their own folder under `workflows/`.

---

## Quick start

### 1. Install dependencies

```bash
pip install -r requirements-dev.txt
```

### 2. Provide configuration

```bash
cp .env.example .env
# edit .env with DATABASE_URL, SQS_QUEUE_URL, LANGFUSE keys, LLM provider keys
```

Required external services:

- **PostgreSQL** with the `pgvector` extension installed
- **AWS SQS** queue (or any SQS-compatible endpoint)
- **Langfuse** (cloud or self-hosted) for tracing
- An **LLM provider** supported by [LiteLLM](https://docs.litellm.ai)

### 3. Run database migrations

```bash
make migrate
```

### 4. Run the API and worker (in separate terminals)

```bash
make run-api      # FastAPI trigger API on :8000
make run-worker   # SQS-driven execution worker
```

### 5. Trigger a workflow

```bash
curl -X POST http://localhost:8000/workflows/trigger \
  -H 'Content-Type: application/json' \
  -d '{
    "tenant_id": "acme",
    "workflow_name": "workflow_one",
    "input": {"topic": "hello world"}
  }'
```

Poll execution status:

```bash
curl http://localhost:8000/workflows/executions/<execution_id>
```

---

## Architecture (one-pager)

```
Trigger API ---> AWS SQS ---> Execution Worker ---> LangGraph Workflow
                                                      |
                                            +---------+---------+
                                            |                   |
                                       Workflow Nodes      WorkflowState
                                            |
                              +-------------+-------------+
                              |       |        |          |
                          DSPy    Tools/MCP  Vector    Prompts/Skills
                                              Retrieval
                                            (all tenant-scoped)

Entire execution wrapped with Langfuse tracing.
```

See [docs/architecture.md](docs/architecture.md) for details.

---

## Repository layout

```
apps/
  api/        FastAPI trigger API
  worker/     SQS consumer + execution worker
platform_core/
  orchestration/   LangGraph runner, NodeExecutor helper, workflow state
  observability/   Langfuse, structlog, FastAPI middleware
  storage/         Postgres (SQLAlchemy + Alembic), Redis, S3
  model_router/    LiteLLM + DSPy adapter
  memory/          pgvector retrieval, embeddings
  tools/           Tool registry/executor, MCP client, builtin stubs
  shared/          Settings, exceptions, enums, types, utils, decorators
workflows/
  workflow_registry.py
  workflow_one/    Sample workflow (full)
  workflow_two/    Skeleton
  workflow_three/  Skeleton
docs/
```

> **Naming note**: the PRD calls this folder `platform/`, but Python's standard library already exposes a top-level `platform` module that is imported by many third-party libraries (LiteLLM, Langfuse, etc.). To avoid breaking stdlib imports, the package is named `platform_core/` here. All design intent from the PRD is preserved.

---

## Building your own workflow

See [docs/workflow_development.md](docs/workflow_development.md). Short version:

1. Create `workflows/your_workflow/` mirroring `workflows/workflow_one/`.
2. Implement `workflow.py` exposing `build_graph(ctx) -> CompiledStateGraph`.
3. Register it in `workflows/workflow_registry.py`.
4. Seed `prompts`, `skills`, `agent_configs`, (optional) `mcp_configs`, `evaluation_sets`, and `vector_documents` for each tenant that should be able to run it.
5. Trigger via the API.

---

## Testing

```bash
make test
```

Smoke tests fully mock external services (DB, SQS, LLM, Langfuse), so they run with no infrastructure.

---

## License

MIT
