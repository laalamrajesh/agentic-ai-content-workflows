/**
 * Generic workflow renderer — the fallback for any workflow without a
 * dedicated custom UI. Provides:
 *   • JSON input form for triggering a new execution
 *   • JSON pretty viewer for the output
 *   • Live event log via SSE
 *   • Status pill, copy/download buttons
 *
 * Renderer contract (shared across all workflow renderers):
 *   renderInputForm(container, { workflow, onSubmit }): void
 *   renderExecutionDetail(container, execution, { eventStream, onSubmitGate }): void
 *   validateInput(formState): { ok: boolean, error?: string, value?: any }
 */

import { h, mount, icon, fmtCost, formatDate, shortId } from "../components/dom.js";
import { jsonViewer } from "../components/json_viewer.js";
import { createEventLog } from "../components/sse_log.js";
import { statusPill } from "../components/status_pill.js";

const SAMPLES = {
  workflow_one: { topic: "Write a short post about agentic AI" },
  dsa_question_generation: {
    use_case: "UC_EDITORIAL",
    question_id_anchor: "Q-1183",
    config: { difficulty: "Medium" },
  },
};

function defaultSample(workflowName) {
  return SAMPLES[workflowName] ?? { example: "Replace this with the workflow input." };
}

export const generic = {
  validateInput(formState) {
    try {
      const value = JSON.parse(formState.raw);
      if (typeof value !== "object" || value === null) {
        return { ok: false, error: "Top-level JSON must be an object." };
      }
      return { ok: true, value };
    } catch (e) {
      return { ok: false, error: `Invalid JSON: ${e.message}` };
    }
  },

  renderInputForm(container, { workflow, onSubmit }) {
    const sample = defaultSample(workflow.name);
    const initial = JSON.stringify(sample, null, 2);

    const textarea = h("textarea", {
      class: "textarea",
      spellcheck: false,
      rows: 16,
      placeholder: "Paste workflow input JSON…",
    });
    textarea.value = initial;

    const errEl = h(
      "div",
      { class: "muted", style: { fontSize: "12px", color: "var(--danger)", minHeight: "16px" } },
      [],
    );

    const submit = () => {
      const res = generic.validateInput({ raw: textarea.value });
      if (!res.ok) {
        errEl.textContent = res.error;
        return;
      }
      errEl.textContent = "";
      onSubmit(res.value);
    };

    const card = h("div", { class: "card stack" }, [
      h("div", { class: "row-between" }, [
        h("div", {}, [
          h("div", { class: "card-title" }, ["Workflow input (JSON)"]),
          h("div", { class: "card-subtitle" }, [
            "Generic fallback. Paste any JSON payload — it will be sent to ",
            h("span", { class: "mono" }, ["POST /workflows/trigger"]),
            ".",
          ]),
        ]),
        h("span", { class: "chip chip-mono chip-accent" }, [workflow.name]),
      ]),
      textarea,
      errEl,
      h("div", { class: "row", style: { justifyContent: "flex-end" } }, [
        h(
          "button",
          {
            class: "btn btn-ghost btn-sm",
            html: `${icon("refresh", 14)}<span style="margin-left:6px">Reset</span>`,
            onClick: () => {
              textarea.value = initial;
              errEl.textContent = "";
            },
          },
        ),
        h(
          "button",
          {
            class: "btn btn-primary",
            html: `${icon("play", 14)}<span style="margin-left:6px">Trigger execution</span>`,
            onClick: submit,
          },
        ),
      ]),
    ]);

    mount(container, card);
  },

  renderExecutionDetail(container, execution, { eventStream }) {
    const log = createEventLog({ title: "Live event feed" });

    const meta = h("div", { class: "exec-detail-head" }, [
      h("div", { class: "exec-detail-head-meta" }, [
        h("div", { class: "row" }, [
          h("h1", {}, ["Execution"]),
          statusPill(execution.status),
        ]),
        h("div", { class: "row muted", style: { fontSize: "13px", gap: "12px" } }, [
          h("span", { class: "mono" }, [shortId(execution.id, 14), ".."]),
          h("span", {}, ["·"]),
          h("span", {}, ["Created ", formatDate(execution.created_at)]),
          h("span", {}, ["·"]),
          h("span", {}, ["Cost ", h("span", { class: "mono" }, [fmtCost(execution.cost_usd)])]),
        ]),
      ]),
    ]);

    const inputCard = h("div", { class: "card stack" }, [
      h("div", { class: "card-title" }, ["Input"]),
      jsonViewer(execution.input, { downloadName: "input.json" }),
    ]);

    const outputCard = h("div", { class: "card stack" }, [
      h("div", { class: "row-between" }, [
        h("div", { class: "card-title" }, ["Output"]),
        statusPill(execution.status),
      ]),
      execution.output
        ? jsonViewer(execution.output, { downloadName: "output.json" })
        : h("div", { class: "muted", style: { fontSize: "13px" } }, [
            execution.status === "FAILED"
              ? execution.error || "Execution failed."
              : "Awaiting output…",
          ]),
    ]);

    const leftCol = h("div", { class: "stack" }, [inputCard, outputCard]);
    const rightCol = h("div", { class: "stack" }, [log.el]);

    const grid = h("div", { class: "detail-grid" }, [leftCol, rightCol]);

    mount(container, meta, grid);

    if (eventStream && (execution.status === "RUNNING" || execution.status === "QUEUED")) {
      eventStream.subscribe((evt) => log.push(evt));
    } else if (execution.status === "COMPLETED" || execution.status === "FAILED") {
      log.push({ kind: "execution.completed", msg: "execution terminal", t: "" });
    }
  },
};
