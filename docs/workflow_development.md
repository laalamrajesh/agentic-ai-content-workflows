# Workflow development guide

This page tells a workflow team how to build a new workflow on top of the platform.

## TL;DR

1. Copy `workflows/workflow_one/` to `workflows/<your_workflow>/`.
2. Replace the nodes, DSPy modules, and tools with your own.
3. Register the workflow in `workflows/workflow_registry.py`.
4. Seed runtime config for each tenant.
5. Trigger via the API.

## Folder contract

```
workflows/<your_workflow>/
  workflow.py        # exposes build_graph(ctx) -> CompiledStateGraph
  nodes/             # one module per LangGraph node
  agents/            # named bundles of (prompt + skill + agent_config + dspy module)
  dspy/
    signatures/
    generators/
    reviewers/
    evaluators/
  tools/             # @register_tool definitions
  evaluators/        # offline evaluation entry points
  README.md
```

The platform only requires `workflow.py:build_graph(ctx)`. Everything else is convention.

## Node contract

```python
async def my_node(state: dict, *, ctx) -> dict:
    # ctx.exec is the NodeExecutor, pre-bound to (tenant_id, workflow_name)
    prompt = await ctx.exec.get_prompt(agent_name="agent_one", key="draft")
    skill = await ctx.exec.get_skill(agent_name="agent_one", key="house_style")
    hits = await ctx.exec.retrieve(state["input"]["topic"], k=5)

    composed = ctx.exec.build_llm_context(
        prompt=prompt, skill_md=skill, retrieval_hits=hits,
    )

    cfg = await ctx.exec.get_agent_config(agent_name="agent_one")
    import dspy
    with dspy.context(lm=ctx.exec.make_dspy_lm(cfg.model)):
        prediction = MyDspyModule()(input=composed)

    return {"draft": prediction.answer}
```

Return a `dict` with the **state keys you want to update**. LangGraph merges
the dict into state. Do not mutate `state` in place.

> No tracing decorators required — the platform attaches a Langfuse
> `CallbackHandler` to every LangGraph invocation, so each node call,
> LLM/DSPy call, retrieval hit, tool invocation, and MCP call shows up
> in Langfuse automatically. See [`docs/langfuse_setup.md`](langfuse_setup.md)
> for the full trace tree.

### Reserved state keys

The platform reserves these keys in `WorkflowState`:

- `input`  — original API payload, do not modify
- `output` — workflow's terminal result, set by the final node
- `errors` — optional list of error breadcrumbs
- `trace`  — optional list of debug breadcrumbs

## Agent helper

Agents are not a platform abstraction; they're a workflow convenience.
See `workflows/workflow_one/agents/_agent_loader.py` for a 30-line helper
that bundles `(prompt, skill, model_config)` for a given `agent_name`.

## Custom tools

```python
# workflows/<your_workflow>/tools/custom_tools.py
from platform_core.tools.registry.tool_registry import register_tool

@register_tool("<your_workflow>.my_tool", description="...")
async def my_tool(arg: str) -> str:
    return arg.upper()
```

Importing the workflow package registers the tool. Invoke with:

```python
result = await ctx.exec.invoke_tool("<your_workflow>.my_tool", arg="hello")
```

## Registering the workflow

```python
# workflows/workflow_registry.py

def _build_my_workflow(ctx):
    from workflows.my_workflow.workflow import build_graph
    return build_graph(ctx)

WORKFLOW_REGISTRY["my_workflow"] = _build_my_workflow
```

Inline-import the builder so removing one workflow folder cannot break others.

## Runtime configuration

For each tenant that should run the workflow, seed:

| Table | What to seed |
|---|---|
| `tenants` | one row per tenant |
| `prompts` | `(tenant_id, workflow_name, agent_name, key, version, content)` per agent prompt |
| `skills` | optional markdown skills per agent |
| `agent_configs` | one row per `(tenant_id, workflow_name, agent_name)` with `model_config` JSON |
| `mcp_configs` | optional, one row per MCP server the workflow needs |
| `evaluation_sets` | optional, `entity_type` is `'workflow'` or `'agent'` |
| `vector_documents` | optional retrieval corpus |

See [`docs/onboarding_guide.md`](onboarding_guide.md) for SQL examples.

## Tracing

Tracing is provided by the platform — workflow code does not need to
import any Langfuse helpers. The wiring is:

* `WorkflowExecutor` opens a root span per execution and propagates
  `user_id` / `session_id` / `tags` / `metadata` to every observation
  inside the run.
* `WorkflowRunner` attaches `langfuse.langchain.CallbackHandler` to
  `graph.ainvoke(...)`, which auto-creates a span for every LangGraph
  node.
* LiteLLM's `langfuse_otel` callback (registered once at boot) emits a
  `generation` observation per LLM call with model, prompt, response,
  tokens, latency, and cost. DSPy goes through LiteLLM, so DSPy calls
  are traced the same way.
* Platform helpers (`ctx.exec.retrieve`, `ctx.exec.invoke_tool`,
  `ctx.exec.mcp_call`, `EmbeddingService.embed`, `get_prompt`,
  `get_skill`, `get_agent_config`) are decorated with `@observed` and
  produce typed observations under the active node span.

If you want to wrap a custom helper of your own:

```python
from platform_core.observability.tracing import observed, update_current_observation

@observed(name="<your_workflow>.<helper>", as_type="span")
async def my_helper(...):
    update_current_observation(input={"k": ...})
    ...
```

`@traced(name=..., kind=TraceKind.NODE)` still exists for backward
compatibility with the existing reference workflows; new workflows can
ignore it entirely.

---

## DSA Question Generation — Reference Implementation

`dsa_question_generation` is the reference workflow. Use it as the canonical example
when building new workflows.

### Full Folder Structure

```
workflows/dsa_question_generation/
  __init__.py           ← side-effect imports (tools, scrapers)
  workflow.py           ← top-level LangGraph supervisor
  state.py              ← TypedDict extending WorkflowState
  pipeline_config.py    ← normalize_pipeline_config()
  vector_doc_ids.py     ← doc_id constants for vector_documents
  README.md             ← workflow overview
  agents/
    _agent_loader.py    ← shared ResolvedAgent + resolve_agent()
    agent_<name>.py     ← one per LLM agent (AGENT_NAME, PROMPT_KEY, SKILL_KEY)
  nodes/
    node_<name>.py      ← one per graph node
    uc_<x>_graph.py     ← compiled subgraph per use case
  dspy/
    signatures/         ← dspy.Signature subclasses (InputField + OutputField)
    generators/         ← dspy.Module wrapping dspy.Predict
    reviewers/          ← dspy.Module wrapping dspy.ChainOfThought
    evaluators/         ← offline scoring helpers
  reviewer/             ← rubric_loader, scorer, verdict, hint_format
  compiler/             ← code execution backends
  scrapers/             ← competitor platform adapters
  mistake_intel/        ← mistake pattern storage and distillation
  tools/                ← utility helpers (scraping, doc extraction)
  evaluators/           ← CLI tools for ingestion and offline eval
  seed/
    prompts/<agent>/system.txt  ← prompt templates per agent
    rubrics/<platform>.<kind>.json  ← rubric dimensions
    skills/*.md         ← skill markdown documents
    taxonomy/concepts.json      ← concept taxonomy
    evals/*.yaml        ← golden eval examples
```

### Adding a New Use Case

1. Create `nodes/uc_<x>_graph.py` with a `build_uc_<x>_subgraph(ctx)` function
2. Register it in `workflow.py` supervisor's `_build_graph()` conditional edges
3. Add node files under `nodes/`
4. Add DSPy signatures and generators under `dspy/`

### Agent + Node Pattern

```python
# agents/agent_foo.py
AGENT_NAME = "foo"
PROMPT_KEY = "system"
SKILL_KEY = "house_style"  # or None

async def resolve_agent_foo(ctx) -> ResolvedAgent:
    return await resolve_agent(ctx, agent_name=AGENT_NAME, prompt_key=PROMPT_KEY, skill_key=SKILL_KEY)
```

```python
# nodes/node_foo.py
async def run(state, *, ctx):
    agent = await resolve_agent_foo(ctx)
    composed = ctx.exec.build_llm_context(prompt=agent.prompt, skill_md=agent.skill)
    with dspy.context(lm=ctx.exec.make_dspy_lm(agent.model_config)):
        pred = FooGenerator()(context=composed, ...)
    return {"artefacts": {...}}
```

### Prompts

Prompts live in `seed/prompts/<agent_name>/<key>.txt`. Seed them with:
```bash
seed-tenant --tenant-id <tenant> --workflow dsa_question_generation
```

### Rubrics

Rubrics live in `seed/rubrics/<platform>.<kind>.json`. They are seeded into the
`skills` table with key prefix `rubric.<platform>.<kind>` and loaded at review time.

### Registering the Workflow

Add to `workflows/workflow_registry.py`:
```python
from workflows.my_workflow.workflow import build_graph
WORKFLOW_REGISTRY["my_workflow"] = build_graph
```
