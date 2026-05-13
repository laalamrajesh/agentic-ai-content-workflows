# Migration from l4-agent-content-platform

## Overview
The `l4-agent-content-platform` POC backend has been migrated into the `agentic-ai-content-workflows` platform as a first-class workflow named `dsa_question_generation`. This document describes what moved, what changed, and how to cut over.

## What moved

| l4 component | New location | Notes |
|---|---|---|
| `graphs/uc_a_link_to_x.py` | `workflows/dsa_question_generation/nodes/uc_a_graph.py` | Compiled subgraph builder |
| `graphs/uc_b_image_to_oahelper.py` | `workflows/dsa_question_generation/nodes/uc_b_graph.py` | |
| `graphs/uc_competitive.py` | `workflows/dsa_question_generation/nodes/uc_c_graph.py` | |
| `graphs/uc_interview_doc.py` | `workflows/dsa_question_generation/nodes/uc_d_graph.py` | |
| `graphs/uc_editorial.py` | `workflows/dsa_question_generation/nodes/uc_editorial_graph.py` | |
| `graphs/uc_mcq.py` | `workflows/dsa_question_generation/nodes/uc_mcq_graph.py` | |
| `agents/workers/*.py` (23 workers) | `workflows/dsa_question_generation/nodes/node_*.py` | One file per worker |
| `reviewer/` | `workflows/dsa_question_generation/reviewer/` | Unchanged |
| `compiler/` | `workflows/dsa_question_generation/compiler/` | Unchanged |
| `scrapers/` | `workflows/dsa_question_generation/scrapers/` | Unchanged |
| `mistake_intel/` | `workflows/dsa_question_generation/mistake_intel/` | Unchanged |
| `dspy_modules/programs/*.py` | `workflows/dsa_question_generation/dspy/generators/` | Renamed + simplified |
| `dspy_modules/signatures/*.py` | `workflows/dsa_question_generation/dspy/signatures/` | Port directly |
| `memory/models.py` (domain ORM) | `platform_core/storage/postgres/models/` (6 relational tables) + `vector_documents` (5 kinds) | Consolidated |
| `memory/rag.py` | `platform_core/memory/retrieval/domain_retrieval.py` | Tenant-scoped |
| `apps/api/l4_api_app/*.py` | `apps/api/routes/*.py` + `apps/api/services/*.py` | Multi-tenant |
| `skills/catalog/*.py` text | `platform_core/storage/postgres/models/skill_model.py` rows | Seeded via script |
| `Prompts/*.py` / prompt strings | `platform_core/storage/postgres/models/prompt_model.py` rows | Seeded via script |

## What was dropped

- `dspy_modules/runtime/` (compiled program cache, feature flags) — `agentic` uses plain `dspy.Predict`
- `dspy_modules/registry.py` (NODE_SPECS) — no program registry
- `dspy_modules/optimize/` — DSPy compilation not used; CLI can be re-added per-workflow in future
- `skills/{base,registry,builders}.py` — no in-process skill registry
- `tasks/` (Celery) — out of scope
- LangSmith — replaced by Langfuse via `@traced`

## Architecture differences

### DSPy model
l4 supported both a compiled program path (`dspy_enabled_for(kind) == True`) and a raw prompt path. The new workflow uses a single path: every node runs `Module()(...)` where `Module` wraps `dspy.Predict(Signature)`. The LM is resolved per-agent via `ctx.exec.make_dspy_lm(agent.model_config)`.

### Prompts
l4 kept prompt strings in `packages/scripts/Prompts/*.py`. The new platform seeds them into the `prompts` Postgres table via `scripts/seed_tenant_dsa_question_generation.py`. Nodes fetch via `ctx.exec.get_prompt(agent_name=..., key=...)`.

### Storage
l4 had per-entity ORM tables (`questions`, `artefacts`, `reviews`, etc.). The new platform uses:
- `vector_documents` table for all embedding-bearing entities — `doc_id` is the kind literal (`"question"`, `"artefact"`, ...)
- `vector_review_points` for review history — adds `node_name` and `run_id`
- 6 relational tables for non-vector domain data

### Multi-tenancy
Every API request must include `X-Tenant-Id`. The worker binds `tenant_id` into every node closure. Old l4 was single-tenant.

## Cutover steps

1. Deploy `agentic-ai-content-workflows` stack alongside l4 on staging.
2. Run `uv run python scripts/seed_tenant_dsa_question_generation.py --tenant-id nxt`.
3. Run `uv run python scripts/migrate_l4_data_to_default_tenant.py --src <l4_db_url> --dst <agentic_db_url> --tenant-id nxt`.
4. Add `X-Tenant-Id: nxt` default header in the frontend API client.
5. Repoint `NEXT_PUBLIC_API_BASE` to the new API base URL.
6. Smoke-test all 6 use cases.
7. Set `ALLOW_DEFAULT_TENANT=false` in production.
8. Decommission l4 backend.
