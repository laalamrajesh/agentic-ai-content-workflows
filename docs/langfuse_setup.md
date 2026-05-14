# Langfuse setup

The platform uses Langfuse v4 for distributed tracing across the API,
the worker, LangGraph nodes, DSPy modules, tool calls, MCP calls,
retrieval, embedding, and LLM invocations. Tracing is wired at the
platform layer; **workflow authors do not write any tracing code**.

## 1. Provision a project

Create a project in [Langfuse Cloud](https://cloud.langfuse.com) (or
your self-hosted instance). Copy the public and secret keys.

## 2. Configure env vars

In `.env`:

```ini
LANGFUSE_ENABLED=true
LANGFUSE_PUBLIC_KEY=pk-lf-xxxx
LANGFUSE_SECRET_KEY=sk-lf-xxxx
LANGFUSE_HOST=https://cloud.langfuse.com

# Optional
LANGFUSE_TRACING_ENVIRONMENT=        # falls back to APP_ENV
LANGFUSE_RELEASE=                    # surfaced on every trace
LANGFUSE_DEBUG=false                 # SDK debug log; useful while verifying
LANGFUSE_SAMPLE_RATE=1.0             # 1.0 = trace every execution; 0.1 = 10%
```

If `LANGFUSE_ENABLED=false` or either key is missing, the SDK initialises
in disabled mode: every `@traced` / `@observed` decorator and every
`start_as_current_observation` block becomes a no-op, and no network
calls are made.

## 3. Trace structure

```
trace                                                 <- one per workflow execution
  trace_name : workflow:<name>
  user_id    : <tenant_id>
  session_id : <execution_id>
  tags       : ["tenant:<id>", "workflow:<name>", "env:<env>", "msg_type:<type>"]
  metadata   : { tenant_id, workflow_name, execution_id }

  span: workflow:<workflow_name>                      <- root span (WorkflowExecutor)
    span: platform.workflow_runner.run                <- WorkflowRunner.run
      span: <node>                                    <- one per LangGraph node
        |  (auto-created by langfuse.langchain.CallbackHandler)
        span: config.get_prompt
        span: config.get_skill
        span: config.get_agent_config
        retriever: retrieval.search
        tool: tool.invoke
        tool: mcp.call
        embedding: embed
        generation: <litellm gen_ai.* span>           <- LiteLLM langfuse_otel callback
          | model, prompt, response, input/output tokens, cost, latency
```

* The root span and `propagate_attributes` are opened by
  [`WorkflowExecutor`](../apps/worker/execution/workflow_executor.py).
* Per-node spans are produced by the v4 LangChain `CallbackHandler`
  attached in
  [`WorkflowRunner._cfg`](../platform_core/orchestration/workflow_runner.py).
* Generations come from LiteLLM's `langfuse_otel` callback, registered
  once at boot by
  [`LangfuseTracer`](../platform_core/observability/tracing/langfuse_tracer.py).
  DSPy goes through LiteLLM under the hood, so DSPy calls are traced
  the same way.
* Retriever / tool / mcp / embedding / config spans come from
  `@observed`-decorated helpers in `platform_core/`.

## 4. Token usage, latency, and cost

LiteLLM's `langfuse_otel` callback emits OpenInference-compatible OTel
spans with `gen_ai.*` attributes (model, prompt, response, input/output
tokens, latency, cost). Langfuse picks these up automatically; no extra
setup is required for the cost / latency / token columns to populate.

## 5. Failures

Both `@traced` and `@observed` set the span level to `ERROR` and copy
the exception message into `status_message` when the wrapped function
raises. The root execution span carries the final `output={"status":
"complete"}`; failures additionally surface in
`workflow_executions.error` and `workflow_executions.status`.

## 6. PII / sensitive-data scrubbing

The `LangfuseTracer` registers a `mask` function with the v4 client
that:

* Replaces values whose key matches `password|secret|api_key|token|authorization`
  with `[REDACTED]`.
* Truncates strings longer than 4 KB with a `...[truncated]` suffix.

The mask runs on every span input/output before the SDK ships the data,
so even if a node accidentally passes a config dict containing a token
to `update_current_observation`, the secret never leaves the process.

## 7. Disabling Langfuse for a single run

There's no per-run flag. Either:

* Toggle `LANGFUSE_ENABLED=false` and restart workers, or
* Lower `LANGFUSE_SAMPLE_RATE` (e.g. `0.0` to disable, `0.1` for 10% sampling).

The platform fails open: if the Langfuse SDK fails to import or
initialise, every traced helper falls through to plain execution.

## 8. Verifying the integration

Run the smoke test to push a four-observation trace and confirm it
persists end-to-end:

```bash
python scripts/test_langfuse_tracer.py
```

For deeper diagnostics, enable `LANGFUSE_DEBUG=true` for one execution
to see every span the SDK exports (or drops via `should_export_span`).
