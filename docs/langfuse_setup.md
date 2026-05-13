# Langfuse setup

The platform uses Langfuse for distributed tracing across the API, the
worker, LangGraph nodes, DSPy modules, tool calls, MCP calls, retrieval,
and LLM invocations.

## 1. Provision a project

Create a project in [Langfuse Cloud](https://cloud.langfuse.com) (or your
self-hosted instance). Copy the public and secret keys.

## 2. Configure env vars

In `.env`:

```ini
LANGFUSE_ENABLED=true
LANGFUSE_PUBLIC_KEY=pk-lf-xxxx
LANGFUSE_SECRET_KEY=sk-lf-xxxx
LANGFUSE_HOST=https://cloud.langfuse.com
```

If `LANGFUSE_ENABLED=false` or either key is missing, every `@traced`
decorator becomes a no-op and no network calls are made.

## 3. Trace structure

```
trace                       <- one per workflow execution
  metadata: { tenant_id, workflow_name, execution_id }
  tags: ["tenant:<id>", "workflow:<name>"]

  span: platform.workflow_executor.run
    span: platform.workflow_runner.run
      span: <workflow>.<node>           <- one per node
        span: <workflow>.<node>:dspy    <- if a DSPy module runs
        span: <retrieval>               <- via @traced on retriever
        span: <tool>                    <- via @traced on tool_executor
        span: <mcp>                     <- via @traced on mcp_client
        span: litellm.acompletion       <- LiteLLM auto-traces
```

User filtering: every trace's `user_id` is set to the tenant id, so
filtering by `user:<tenant>` shows that tenant's runs only.

## 4. Token usage and latency

LiteLLM emits OpenInference-style metadata that Langfuse reads
automatically. No extra setup is required for token / cost / latency
columns to populate.

## 5. Failures

`@traced` sets the span level to ERROR on raised exceptions. The trigger
trace also reflects the final execution status (`succeeded` / `failed`)
in metadata, so failures are filterable.

## 6. Disabling Langfuse for a single run

There's no per-run flag. Either:

- Toggle `LANGFUSE_ENABLED=false` and restart workers, or
- Run a one-off trace with `Langfuse(disabled=True)` by setting empty keys.

The platform fails open: a misconfigured Langfuse client never breaks a
workflow.
