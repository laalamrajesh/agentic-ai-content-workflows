# workflow_one (sample)

A four-node sample workflow showing every platform capability:

```
retrieve  ->  generate  ->  review  ->  finalize
```

## Folder layout

```
workflow_one/
  workflow.py             # build_graph(ctx) -> CompiledStateGraph
  nodes/                  # 4 LangGraph nodes (retrieve, generate, review, finalize)
  agents/                 # agent_one, agent_two, agent_three (named bundles)
  dspy/
    signatures/           # Draft, Review, Evaluation
    generators/           # DraftGenerator (dspy.Module)
    reviewers/            # QualityReviewer (dspy.Module)
    evaluators/           # SimilarityEvaluator (dspy.Module, used offline)
  tools/                  # custom_tools.py registers `workflow_one.text_stats`
  evaluators/             # offline workflow_evaluator
```

## Required runtime configuration

For a tenant to run this workflow, seed the following rows (PRD section 5):

| Table | Row(s) |
|---|---|
| `tenants` | `(id=<tenant>, name=...)` |
| `prompts` | `agent_one`/`draft`, `agent_two`/`review`, `agent_three`/`evaluate` (one per tenant) |
| `skills` | `agent_one`/`house_style`, `agent_two`/`review_rubric` (optional) |
| `agent_configs` | one row per agent with `model_config` (e.g. `{"model": "openai/gpt-4o-mini"}`) |
| `vector_documents` | optional retrieval corpus |
| `evaluation_sets` | optional, `entity_type='workflow'`, `entity_name='workflow_one'` |

See [`docs/onboarding_guide.md`](../../docs/onboarding_guide.md) for SQL examples.

## Triggering

```bash
curl -X POST http://localhost:8000/workflows/trigger \
  -H 'Content-Type: application/json' \
  -d '{
    "tenant_id": "acme",
    "workflow_name": "workflow_one",
    "input": {"topic": "agentic workflows"}
  }'
```

## Output shape

```json
{
  "final_text": "...",
  "review_score": 0.83,
  "stats": {"chars": 612, "words": 98, "lines": 4}
}
```

## Cloning into a new workflow

1. Copy this folder to `workflows/<your_workflow>/`.
2. Replace nodes / DSPy modules / tools with your own.
3. Register the workflow in `workflows/workflow_registry.py`.
4. Seed runtime config for each tenant (see above).
