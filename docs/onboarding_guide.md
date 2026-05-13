# Tenant onboarding

This page walks through onboarding a new tenant onto the platform.

## 1. Create the tenant row

```sql
INSERT INTO tenants (id, name) VALUES ('acme', 'Acme Corp');
```

`id` is a slug used in API requests and SQS messages.

## 2. Seed runtime configuration

All runtime config tables include `tenant_id` as part of their natural key.
Below are minimal examples for `workflow_one`.

### Prompts

```sql
INSERT INTO prompts (tenant_id, workflow_name, agent_name, key, version, content)
VALUES
  ('acme', 'workflow_one', 'agent_one', 'draft',    1, 'You are a writer. Draft a concise answer about {topic}.'),
  ('acme', 'workflow_one', 'agent_two', 'review',   1, 'You are a strict editor. Score and revise the draft.'),
  ('acme', 'workflow_one', 'agent_three', 'evaluate', 1, 'Compare expected vs actual outputs and produce a similarity score.');
```

### Skills (optional)

```sql
INSERT INTO skills (tenant_id, workflow_name, agent_name, key, content_md)
VALUES
  ('acme', 'workflow_one', 'agent_one', 'house_style', '## Voice\n- concise\n- factual'),
  ('acme', 'workflow_one', 'agent_two', 'review_rubric', '- Penalize hallucinations\n- Reward concision');
```

### Agent configs

```sql
INSERT INTO agent_configs (tenant_id, workflow_name, agent_name, model_config, dspy_config)
VALUES
  ('acme', 'workflow_one', 'agent_one', '{"model":"openai/gpt-4o-mini","temperature":0.3}'::jsonb, '{}'::jsonb),
  ('acme', 'workflow_one', 'agent_two', '{"model":"openai/gpt-4o-mini","temperature":0.0}'::jsonb, '{}'::jsonb),
  ('acme', 'workflow_one', 'agent_three', '{"model":"openai/gpt-4o-mini","temperature":0.0}'::jsonb, '{}'::jsonb);
```

### MCP configs (optional)

```sql
INSERT INTO mcp_configs (tenant_id, workflow_name, agent_name, server_name, transport, config)
VALUES
  ('acme', 'workflow_one', '', 'search', 'stdio',
   '{"command":"my-search-mcp","args":[]}'::jsonb);
```

### Evaluation sets (optional)

```sql
INSERT INTO evaluation_sets (tenant_id, entity_type, entity_name, name, dataset)
VALUES
  ('acme', 'workflow', 'workflow_one', 'smoke_v1',
   '[{"input":{"topic":"foo"},"expected_output":"...","actual_output":""}]'::jsonb);
```

`entity_type` must be either `'workflow'` or `'agent'` (PRD section 10).

### Vector documents (optional)

Use the `PgVectorStore` or `VectorRetriever` from a script:

```python
import asyncio
from platform_core.memory.vectorstore.pgvector_store import PgVectorStore
from platform_core.storage.postgres.session import session_scope

async def main():
    async with session_scope() as session:
        store = PgVectorStore(
            session=session, tenant_id="acme", workflow_name="workflow_one",
        )
        await store.upsert_documents([
            {"doc_id": "intro", "content": "Agentic workflows are...", "metadata": {"source": "blog"}},
        ])

asyncio.run(main())
```

## 3. Trigger a workflow

```bash
curl -X POST http://localhost:8000/workflows/trigger \
  -H 'Content-Type: application/json' \
  -d '{
    "tenant_id": "acme",
    "workflow_name": "workflow_one",
    "input": {"topic": "agentic workflows"}
  }'
```

## 4. Watch traces

Open Langfuse and filter by tag `tenant:acme` (see [`langfuse_setup.md`](langfuse_setup.md)).

## 5. Offboarding

```sql
DELETE FROM tenants WHERE id = 'acme';
```

Foreign keys cascade, so all tenant data (prompts, skills, agent configs,
executions, vector documents, etc.) is removed atomically.
