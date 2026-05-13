# Agentic Console — UI Prototype

A clickable, mock-data prototype of the multi-tenant agentic workflow console.
Vanilla HTML / CSS / ES modules — no build step, no dependencies.

## Preview

ES modules require `http://`, not `file://`. From this folder:

```bash
python -m http.server 5173
```

Then open <http://localhost:5173/> in your browser.

Any static file server works (e.g. `npx serve .` or `caddy file-server`).

## What's inside

- **Tenants → Workflows → Executions → Execution detail** drill-down with a hash router.
- **Renderer registry** — each workflow plugs in via one module. Unknown workflows fall back to the generic JSON renderer.
- Three use-case-specific renderers shipped:
  - `generic` — JSON input form + JSON output viewer + raw event log. Used by `workflow_one` and `dsa_question_generation`.
  - `grit_mcq` — L1/L2 toggle, topic row-builder + JSON tab, progress metrics, human-review queue, output cards grouped by `exclusive_tag`.
  - `research_agent` — chat thread, clarification gate (radio options + "type your own"), live event feed, HITL artifact-review gate with markdown modal (Close / Approve / Reject), confidence header.
- Premium dark glassmorphic visual language — Inter + JetBrains Mono, violet/indigo accents, status pills with soft glow, aurora background blobs, animated live dot.

## Suggested click-through

1. Open the app → land on **Tenants**.
2. Click any tenant (e.g. *Acme Corp*) → see its workflows.
3. Click **Exploration → PPT (Research Agent)** → executions table.
4. Click the *Awaiting human* row → see the chat with the clarification gate. Pick an option (or type your own) and submit → watch the layered research events stream in → the artifact-review gate appears with `executive-summary.md`, `holistic-review.md`, `research-report.md`, etc. Click any artifact card to open the modal viewer.
5. Back in the workflows list, try **GRIT MCQ Workflow** → use **New execution** to build topics with the row builder or paste JSON.
6. Try **Content Drafting Pipeline (workflow_one)** → see the generic JSON input + output fallback.

## File layout

```
ui_prototype/
  index.html                       App shell
  styles/
    tokens.css                     Design tokens (colors, radii, fonts)
    base.css                       Reset + layout + aurora background
    components.css                 Cards, buttons, pills, table, modal, event log
    pages.css                      Page-specific (chat, gates, executions, MCQ)
  scripts/
    app.js                         Bootstrap: routes + paint dispatch
    router.js                      Hash router
    state.js                       Tiny subscribable store
    mock_api.js                    Mock API + mock SSE timeline emitter
    components/
      dom.js                       h() / mount() / icon() helpers
      sidebar.js, header.js
      tenants_view.js
      workflows_view.js
      executions_view.js
      execution_detail.js          Dispatches via registry
      new_execution.js             Dispatches via registry
      json_viewer.js, modal.js, sse_log.js, status_pill.js
    workflows/
      registry.js                  workflow_name -> renderer
      generic.js                   JSON fallback
      grit_mcq.js                  GRIT-specific UI
      research_agent.js            Research Agent UI
    mock_data/
      tenants.js, workflows.js, executions.js, gates.js
```

## Wiring to the real API

The mock is intentionally one module: `scripts/mock_api.js`. Replace its
exported functions with `fetch`-based calls against the existing FastAPI
endpoints — the rest of the UI is untouched. Mapping:

| Mock function                  | Real endpoint                                         |
| ------------------------------ | ----------------------------------------------------- |
| `listTenants()`                | (add a `GET /tenants` route)                          |
| `listWorkflows(tenantId)`      | (add a `GET /workflows` route)                        |
| `listExecutions(t, w)`         | (add a list endpoint or filter on `/workflows/...`)   |
| `getExecution(id)`             | `GET /workflows/executions/{execution_id}`            |
| `triggerExecution(body)`       | `POST /workflows/trigger`                             |
| `streamExecution(id, …)`       | `GET /workflows/executions/{execution_id}/stream` SSE |
| `submitGate(id, payload)`      | `POST /v1/runs/{run_id}/resume`                       |

Renderers (`generic`, `grit_mcq`, `research_agent`) consume the same
`{ id, tenant_id, workflow_name, status, input, output, gate_payload, … }`
shape as `workflow_executions` rows, so no shape translation is needed.

## Notes

- The mock SSE emitter pushes ~1 event/second and pauses at HITL gates. Use the **New session** button or trigger a new execution to see it streaming live again.
- Final framework choice (React / Next.js / vanilla) is deferred. Module boundaries map 1:1 to future components.
- No emojis or external icon library — all icons are inlined SVG in `components/dom.js`.
