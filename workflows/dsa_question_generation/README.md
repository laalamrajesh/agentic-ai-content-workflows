# dsa_question_generation workflow

Multi-use-case workflow for generating DSA (Data Structures & Algorithms) question content.

## Use cases

| ID | Trigger kind | Description |
|----|-------------|-------------|
| UC_A | `link` to competitive-programming problem | Full artefact authoring (description, solution, codes, editorial, MCQs, ...) |
| UC_B | `image` or `text` | Vision-extracted problem → OAHelper or Platform X format |
| UC_C | `competitor` | Scrape competitor platform → normalize → store in vector_documents |
| UC_D | `doc` or `batch` | Ingest a PDF/DOCX document → segment → classify → persist |
| UC_EDITORIAL | `editorial` | Generate editorial content for an existing question from the library |
| UC_MCQ | `mcq` | Generate MCQ question bank for an existing question from the library |

## Architecture

See `docs/migration_from_l4.md` for full migration context.

## Running locally

```bash
# Seed tenant config
uv run python scripts/seed_tenant_dsa_question_generation.py --tenant-id dev

# Trigger a run (requires API server + worker running)
curl -X POST http://localhost:8000/v1/runs \
  -H "X-Tenant-Id: dev" \
  -H "Content-Type: application/json" \
  -d '{"use_case":"UC_A","input":{"kind":"link","url":"https://leetcode.com/problems/two-sum/"}}'
```

## Folder structure

```
workflows/dsa_question_generation/
  workflow.py          # Top-level supervisor graph
  state.py             # DSAQuestionGenerationState TypedDict
  pipeline_config.py   # Artefact enable/disable normalization
  vector_doc_ids.py    # Kind constants for vector_documents.doc_id
  nodes/               # One node_*.py per worker + per-UC subgraph builders
  agents/              # Agent identity helpers (prompt_key, skill_key, model)
  dspy/                # Signatures + generators + reviewers
  tools/               # Non-LLM utilities + custom tool registration
  evaluators/          # Offline evaluation + ingestion CLIs
  reviewer/            # Rubric loading, scoring, verdict, hints
  compiler/            # Code execution backends
  scrapers/            # Competitor platform adapters
  mistake_intel/       # Pattern store, classifier, injector
  seed/                # Static seed assets (prompts, rubrics, skills, taxonomy)
```
