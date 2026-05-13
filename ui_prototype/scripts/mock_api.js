/**
 * Mock API layer. Mirrors the shape of the real backend so it can be swapped
 * for `fetch`-based implementations later without touching the UI components.
 *
 * Real endpoints (when wiring later):
 *   GET    /workflows/                                   -> listWorkflows
 *   POST   /workflows/trigger                            -> triggerExecution
 *   GET    /workflows/executions/:id                     -> getExecution
 *   GET    /workflows/executions/:id/stream  (SSE)       -> streamExecution
 *   POST   /v1/runs/:id/resume                           -> submitGate
 */

import { TENANTS } from "./mock_data/tenants.js";
import { WORKFLOWS_BY_TENANT } from "./mock_data/workflows.js";
import { SEED_EXECUTIONS } from "./mock_data/executions.js";
import {
  GENERIC_EVENTS,
  GRIT_EVENTS,
  RESEARCH_EVENTS,
  CLARIFICATION_GATE,
  ARTIFACT_GATE,
} from "./mock_data/gates.js";

const EXECUTIONS = [...SEED_EXECUTIONS];

function delay(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

function uid(prefix) {
  return (
    prefix +
    "-" +
    Math.random().toString(16).slice(2, 6) +
    Math.random().toString(16).slice(2, 6)
  );
}

export async function listTenants() {
  await delay(80);
  return TENANTS;
}

export async function getTenant(tenantId) {
  await delay(40);
  return TENANTS.find((t) => t.id === tenantId) || null;
}

export async function listWorkflows(tenantId) {
  await delay(80);
  return WORKFLOWS_BY_TENANT[tenantId] || [];
}

export async function getWorkflow(tenantId, name) {
  const wfs = await listWorkflows(tenantId);
  return wfs.find((w) => w.name === name) || null;
}

export async function listExecutions(tenantId, workflowName) {
  await delay(100);
  return EXECUTIONS
    .filter((e) => e.tenant_id === tenantId && e.workflow_name === workflowName)
    .sort((a, b) => (a.created_at < b.created_at ? 1 : -1));
}

export async function getExecution(executionId) {
  await delay(60);
  return EXECUTIONS.find((e) => e.id === executionId) || null;
}

export async function triggerExecution({ tenant_id, workflow_name, input }) {
  await delay(120);
  const execution = {
    id: uid("exec"),
    tenant_id,
    workflow_name,
    status: "QUEUED",
    input,
    output: null,
    error: null,
    created_at: new Date().toISOString(),
    started_at: null,
    finished_at: null,
    cost_usd: 0.0,
  };
  EXECUTIONS.unshift(execution);
  return execution;
}

export async function submitGate(executionId, payload) {
  await delay(120);
  const exec = EXECUTIONS.find((e) => e.id === executionId);
  if (!exec) return null;
  exec.status = "RUNNING";
  exec.last_resume_payload = payload;
  return exec;
}

/* ─────────────────────────── Mock streaming ─────────────────────────── */

/**
 * Stream timeline events for an execution.
 *
 * Returns a controller `{ stop }`. Pass `onEvent({ kind, msg, t })` callback.
 * Use `onGate(payload)` for HITL gate opens. Use `onComplete()` for terminal.
 *
 * Timelines are per workflow type. The Research Agent timeline pauses on a
 * clarification gate, the GRIT timeline pauses on an artifact-review gate, the
 * generic timeline simply streams and completes. To resume, call
 * `submitGate(...)` and call `streamExecution(...)` again — the mock advances
 * its internal cursor for the execution id.
 */

const STREAM_CURSORS = new Map();

function timelineFor(workflow_name) {
  if (workflow_name === "research_agent") return RESEARCH_EVENTS;
  if (workflow_name === "grit_mcq") return GRIT_EVENTS;
  return GENERIC_EVENTS;
}

export function streamExecution(executionId, { onEvent, onGate, onComplete }) {
  const exec = EXECUTIONS.find((e) => e.id === executionId);
  if (!exec) {
    onComplete?.({ reason: "not_found" });
    return { stop() {} };
  }
  const timeline = timelineFor(exec.workflow_name);
  let i = STREAM_CURSORS.get(executionId) ?? 0;
  let cancelled = false;

  const tick = async () => {
    if (cancelled) return;
    if (i >= timeline.length) {
      if (exec.status === "RUNNING") {
        exec.status = "COMPLETED";
        exec.finished_at = new Date().toISOString();
        if (!exec.output) exec.output = mockOutputFor(exec);
      }
      onEvent?.({ kind: "execution.completed", msg: "execution completed", t: nowHMS() });
      onComplete?.({ reason: "done" });
      return;
    }

    if (exec.status === "QUEUED") {
      exec.status = "RUNNING";
      exec.started_at = new Date().toISOString();
    }

    const ev = timeline[i];
    i += 1;
    STREAM_CURSORS.set(executionId, i);
    onEvent?.({ ...ev, t: nowHMS() });

    if (ev.kind === "gate.opened") {
      const payload = exec.workflow_name === "research_agent"
        ? (i === RESEARCH_EVENTS.length ? CLARIFICATION_GATE : ARTIFACT_GATE)
        : CLARIFICATION_GATE;
      exec.status = "AWAITING_HUMAN";
      exec.gate_payload = payload;
      onGate?.(payload);
      return;
    }

    setTimeout(tick, 850 + Math.random() * 600);
  };

  setTimeout(tick, 250);

  return {
    stop() {
      cancelled = true;
    },
  };
}

function nowHMS() {
  const d = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  return `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}

function mockOutputFor(exec) {
  if (exec.workflow_name === "research_agent") {
    return {
      artifacts: 3,
      confidence: 0.94,
      gate: "GATE C — approved",
    };
  }
  if (exec.workflow_name === "grit_mcq") {
    return {
      generated: 6,
      approved: 5,
      flagged: 1,
    };
  }
  return {
    draft: "Generated draft content (mock).",
    review_score: 8.4,
    verdict: "PASS",
  };
}

/**
 * For the Research Agent renderer: once the user clears the clarification
 * gate, the next streamExecution call will produce the artifact-review gate.
 * The renderer uses this helper to set up that second-stage flow.
 */
export function advanceResearchToArtifactGate(executionId) {
  const exec = EXECUTIONS.find((e) => e.id === executionId);
  if (!exec || exec.workflow_name !== "research_agent") return;
  exec.status = "AWAITING_HUMAN";
  exec.gate_payload = ARTIFACT_GATE;
}
