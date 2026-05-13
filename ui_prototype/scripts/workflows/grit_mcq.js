/**
 * GRIT MCQ workflow renderer.
 *
 * Input form:  L1/L2 level toggle + tabbed (JSON paste / row builder) topic list.
 * Detail view: status metrics + progress bar + (if AWAITING_HUMAN) review queue
 *              + (if COMPLETED) output cards grouped by exclusive_tag.
 */

import { h, mount, icon, fmtCost, formatDate, shortId } from "../components/dom.js";
import { statusPill } from "../components/status_pill.js";
import { createEventLog } from "../components/sse_log.js";

const EXAMPLE_TOPICS = (level) => [
  { topic_name: "Time & Work", exclusive_tag: `GRIT${level}_TIMEANDWORK_Q1`, n_pick: 1, difficulty: "Easy" },
  { topic_name: "Time & Work", exclusive_tag: `GRIT${level}_TIMEANDWORK_Q2`, n_pick: 1, difficulty: "Hard" },
  { topic_name: "Pipes & Cisterns", exclusive_tag: `GRIT${level}_PIPESANDCISTERNS_Q3`, n_pick: 1, difficulty: "Medium" },
];

function validateTopics(topics, level) {
  if (!Array.isArray(topics) || topics.length === 0) {
    return { ok: false, error: "Topics must be a non-empty array." };
  }
  const required = ["topic_name", "exclusive_tag", "n_pick", "difficulty"];
  for (let i = 0; i < topics.length; i++) {
    for (const k of required) {
      if (topics[i][k] == null || topics[i][k] === "") {
        return { ok: false, error: `Topic ${i + 1} is missing "${k}".` };
      }
    }
  }
  const wrong = `GRIT${level === "L1" ? "L2" : "L1"}_`;
  const mismatched = topics.filter((t) =>
    t.exclusive_tag?.toUpperCase().startsWith(wrong),
  );
  if (mismatched.length) {
    return {
      ok: false,
      error: `Tag/level mismatch: ${mismatched.map((t) => t.exclusive_tag).join(", ")} don't match level ${level}.`,
    };
  }
  return { ok: true };
}

export const gritMcq = {
  validateInput(formState) {
    const v = validateTopics(formState.topics, formState.level);
    if (!v.ok) return v;
    return { ok: true, value: { level: formState.level, topics: formState.topics } };
  },

  renderInputForm(container, { workflow, onSubmit }) {
    let state = { level: "L1", topics: EXAMPLE_TOPICS("L1") };

    const errEl = h("div", {
      class: "muted",
      style: { fontSize: "12px", color: "var(--danger)", minHeight: "16px" },
    });

    const levelToggle = (current) =>
      h("div", { class: "tabs" }, [
        ...["L1", "L2"].map((lv) =>
          h(
            "button",
            {
              class: `tab ${current === lv ? "active" : ""}`,
              onClick: () => {
                state.level = lv;
                state.topics = EXAMPLE_TOPICS(lv);
                re_render();
              },
            },
            [lv],
          ),
        ),
      ]);

    const tabs = h("div", { class: "tabs" }, [
      h("button", { class: "tab active", dataset: { tab: "json" } }, ["Paste JSON"]),
      h("button", { class: "tab", dataset: { tab: "rows" } }, ["Row builder"]),
    ]);

    let activeTab = "json";

    const jsonArea = h("textarea", { class: "textarea", rows: 14, spellcheck: false });
    jsonArea.value = JSON.stringify(state.topics, null, 2);
    jsonArea.addEventListener("input", () => {
      try {
        state.topics = JSON.parse(jsonArea.value);
        errEl.textContent = "";
      } catch (e) {
        errEl.textContent = `Invalid JSON: ${e.message}`;
      }
    });

    function rowBuilder() {
      const rowEl = (t, idx) => {
        const row = h("div", { class: "topic-row" }, [
          h("input", {
            class: "input",
            placeholder: "Topic name (e.g. Time & Work)",
            value: t.topic_name,
            onInput: (e) => (state.topics[idx].topic_name = e.target.value),
          }),
          h("input", {
            class: "input mono",
            placeholder: `GRIT${state.level}_TAG_Q1`,
            value: t.exclusive_tag,
            onInput: (e) => (state.topics[idx].exclusive_tag = e.target.value),
          }),
          h("input", {
            class: "input",
            type: "number",
            min: 1,
            max: 50,
            value: t.n_pick,
            onInput: (e) => (state.topics[idx].n_pick = Number(e.target.value) || 1),
          }),
          h(
            "select",
            {
              class: "select",
              onInput: (e) => (state.topics[idx].difficulty = e.target.value),
            },
            ["Easy", "Medium", "Hard"].map((d) =>
              h("option", { value: d, selected: d === t.difficulty }, [d]),
            ),
          ),
          h("button", {
            class: "icon-btn",
            title: "Remove",
            html: icon("close", 14),
            onClick: () => {
              state.topics.splice(idx, 1);
              re_render();
            },
          }),
        ]);
        return row;
      };

      return h("div", {}, [
        h("div", { class: "stack" }, state.topics.map(rowEl)),
        h("div", { class: "row", style: { marginTop: "10px" } }, [
          h(
            "button",
            {
              class: "btn btn-sm",
              html: `${icon("plus", 14)}<span style="margin-left:6px">Add row</span>`,
              onClick: () => {
                state.topics.push({
                  topic_name: "",
                  exclusive_tag: `GRIT${state.level}_`,
                  n_pick: 1,
                  difficulty: "Easy",
                });
                re_render();
              },
            },
          ),
        ]),
      ]);
    }

    const body = h("div", { class: "stack" }, []);
    const root = h("div", { class: "card stack" }, [
      h("div", { class: "row-between" }, [
        h("div", {}, [
          h("div", { class: "card-title" }, ["Configure GRIT MCQ run"]),
          h("div", { class: "card-subtitle" }, [
            "Define your workflow level and topic list. Tags must include the level prefix.",
          ]),
        ]),
        h("span", { class: "chip chip-mono chip-accent" }, [workflow.name]),
      ]),
      h("div", { class: "field" }, [
        h("label", { class: "label" }, ["Workflow level"]),
        levelToggle(state.level),
      ]),
      h("div", { class: "field" }, [
        h("label", { class: "label" }, ["Topics"]),
        tabs,
      ]),
      body,
      errEl,
      h("div", { class: "row", style: { justifyContent: "flex-end" } }, [
        h("button", {
          class: "btn btn-primary",
          html: `${icon("play", 14)}<span style="margin-left:6px">Start workflow</span>`,
          onClick: () => {
            const res = gritMcq.validateInput(state);
            if (!res.ok) {
              errEl.textContent = res.error;
              return;
            }
            errEl.textContent = "";
            onSubmit(res.value);
          },
        }),
      ]),
    ]);

    tabs.querySelectorAll(".tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeTab = btn.dataset.tab;
        tabs.querySelectorAll(".tab").forEach((b) =>
          b.classList.toggle("active", b === btn),
        );
        re_render();
      });
    });

    function re_render() {
      body.innerHTML = "";
      if (activeTab === "json") {
        jsonArea.value = JSON.stringify(state.topics, null, 2);
        body.appendChild(jsonArea);
      } else {
        body.appendChild(rowBuilder());
      }
    }

    re_render();
    mount(container, root);
  },

  renderExecutionDetail(container, execution, { eventStream, onSubmitGate }) {
    const topics = execution.input?.topics || [];
    const level = execution.input?.level || "L1";

    const completed = execution.status === "COMPLETED" ? topics.length :
      execution.status === "RUNNING" ? Math.floor(topics.length * 0.4) :
      execution.status === "AWAITING_HUMAN" ? Math.floor(topics.length * 0.6) : 0;
    const total = Math.max(topics.length, 1);
    const pct = Math.round((completed / total) * 100);

    const head = h("div", { class: "exec-detail-head" }, [
      h("div", { class: "exec-detail-head-meta" }, [
        h("div", { class: "row" }, [
          h("h1", {}, ["GRIT MCQ Run"]),
          statusPill(execution.status),
          h("span", { class: "chip chip-mono" }, [`Level ${level}`]),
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

    const metrics = h("div", { class: "metrics-grid" }, [
      h("div", { class: "metric" }, [
        h("div", { class: "metric-label" }, ["Status"]),
        h("div", { class: "metric-value" }, [prettyStatus(execution.status)]),
      ]),
      h("div", { class: "metric" }, [
        h("div", { class: "metric-label" }, ["Level"]),
        h("div", { class: "metric-value" }, [level]),
      ]),
      h("div", { class: "metric" }, [
        h("div", { class: "metric-label" }, ["Current topic"]),
        h("div", { class: "metric-value mono", style: { fontSize: "18px" } }, [
          topics[completed]?.topic_name || (execution.status === "COMPLETED" ? "—" : "Pending"),
        ]),
      ]),
      h("div", { class: "metric" }, [
        h("div", { class: "metric-label" }, ["Topics done"]),
        h("div", { class: "metric-value" }, [`${completed}/${total}`]),
        h("div", { class: "metric-sub" }, [`${pct}%`]),
      ]),
    ]);

    const progress = h("div", { class: "card stack" }, [
      h("div", { class: "row-between" }, [
        h("div", { class: "card-title" }, ["Overall progress"]),
        h("span", { class: "muted mono" }, [`${pct}%`]),
      ]),
      h("div", { class: "progress" }, [
        h("div", { class: "progress-fill", style: { width: `${pct}%` } }),
      ]),
    ]);

    const log = createEventLog({ title: "Pipeline events" });

    const leftCol = h("div", { class: "stack" }, [metrics, progress]);

    if (execution.status === "AWAITING_HUMAN") {
      leftCol.appendChild(reviewQueueCard(execution, onSubmitGate));
    }

    if (execution.status === "COMPLETED") {
      leftCol.appendChild(outputSheets(execution));
    }

    const rightCol = h("div", { class: "stack" }, [log.el]);

    const grid = h("div", { class: "detail-grid" }, [leftCol, rightCol]);
    mount(container, head, grid);

    if (eventStream && (execution.status === "RUNNING" || execution.status === "QUEUED")) {
      eventStream.subscribe((evt) => log.push(evt));
    } else if (execution.status === "AWAITING_HUMAN") {
      ["execution.started", "topic.started", "evaluator.flagged", "gate.opened"].forEach(
        (k) => log.push({ kind: k, msg: `historic event · ${k}`, t: "" }),
      );
    }
  },
};

function prettyStatus(s) {
  return ({
    QUEUED: "Queued",
    RUNNING: "Running",
    AWAITING_HUMAN: "Review",
    COMPLETED: "Complete",
    FAILED: "Failed",
  })[s] || s;
}

function reviewQueueCard(execution, onSubmitGate) {
  const flaggedItems = [
    {
      id: "flag-1",
      workflow_id: execution.id,
      reason: "Evaluator score below threshold (5.4 / 10).",
      question_qids: ["qid-a18f", "qid-b724"],
    },
  ];

  const wrap = h("div", { class: "card stack" }, [
    h("div", { class: "row-between" }, [
      h("div", { class: "card-title" }, ["Human review queue"]),
      h("span", { class: "chip", style: { background: "var(--warn-soft)", color: "var(--warn)", borderColor: "rgba(255,181,71,0.3)" } }, [
        `${flaggedItems.length} item${flaggedItems.length > 1 ? "s" : ""} pending`,
      ]),
    ]),
    ...flaggedItems.map((item) => {
      const reasonInput = h("input", {
        class: "input",
        placeholder: "Optional rejection reason",
      });
      return h("div", { class: "review-item" }, [
        h("div", { class: "review-item-head" }, [
          h("div", {}, [
            h("div", { class: "mono", style: { fontWeight: 500 } }, [
              `Queue item · ${item.question_qids.length} question${item.question_qids.length > 1 ? "s" : ""}`,
            ]),
            h("div", { class: "muted", style: { fontSize: "12px", marginTop: "4px" } }, [
              item.reason,
            ]),
          ]),
        ]),
        h(
          "div",
          { class: "stack" },
          item.question_qids.map((q) => h("span", { class: "chip chip-mono" }, [q])),
        ),
        h("div", { class: "review-item-actions" }, [
          h("button", {
            class: "btn btn-success btn-sm",
            html: `${icon("check", 14)}<span style="margin-left:6px">Approve all</span>`,
            onClick: () =>
              onSubmitGate?.({
                action: "approve",
                question_ids: item.question_qids,
                workflow_id: item.workflow_id,
              }),
          }),
          reasonInput,
          h("button", {
            class: "btn btn-danger btn-sm",
            html: `${icon("x", 14)}<span style="margin-left:6px">Reject</span>`,
            onClick: () =>
              onSubmitGate?.({
                action: "reject",
                question_ids: item.question_qids,
                workflow_id: item.workflow_id,
                reason: reasonInput.value || "Rejected by reviewer",
              }),
          }),
        ]),
      ]);
    }),
  ]);
  return wrap;
}

function outputSheets(execution) {
  const topics = execution.input?.topics || [];
  const sample = topics.map((t) => ({
    tag: t.exclusive_tag,
    approved: 2,
    failed: 1,
    other: 0,
    sample_question: {
      question_content: `Sample question for ${t.topic_name}: A and B can do a piece of work in 12 days...`,
      options: { A: "8 days", B: "10 days", C: "12 days", D: "15 days" },
      correct: "B",
    },
  }));

  return h("div", { class: "card stack" }, [
    h("div", { class: "row-between" }, [
      h("div", {}, [
        h("div", { class: "card-title" }, ["Output sheets"]),
        h("div", { class: "card-subtitle" }, ["Grouped by exclusive_tag"]),
      ]),
      h("button", {
        class: "btn btn-sm",
        html: `${icon("download", 14)}<span style="margin-left:6px">Download all (JSON)</span>`,
      }),
    ]),
    ...sample.map((s) =>
      h("div", { class: "tag-section" }, [
        h("div", { class: "tag-section-head" }, [
          h("div", { class: "row", style: { gap: "8px" } }, [
            h("span", { class: "tag-name" }, [s.tag]),
            h("span", { class: "chip", style: { background: "var(--success-soft)", color: "var(--success)", borderColor: "rgba(46,207,145,0.3)" } }, [
              `${s.approved} approved`,
            ]),
            s.failed > 0 &&
              h("span", { class: "chip", style: { background: "var(--danger-soft)", color: "var(--danger)", borderColor: "rgba(255,93,108,0.3)" } }, [
                `${s.failed} failed`,
              ]),
          ]),
          h("button", {
            class: "btn btn-ghost btn-sm",
            html: `${icon("download", 14)}<span style="margin-left:6px">Download tag</span>`,
          }),
        ]),
        h("div", { class: "qcard" }, [
          h("div", { style: { fontWeight: 500, marginBottom: "10px" } }, [
            s.sample_question.question_content,
          ]),
          h(
            "div",
            { class: "qcard-options" },
            Object.entries(s.sample_question.options).map(([letter, text]) =>
              h(
                "div",
                {
                  class: `qcard-option ${s.sample_question.correct === letter ? "correct" : ""}`,
                },
                [`${letter}) ${text}`],
              ),
            ),
          ),
          h("div", { class: "qcard-meta" }, [
            h("span", {}, [
              "Correct: ",
              h("span", { class: "mono" }, [s.sample_question.correct]),
            ]),
            h("span", {}, ["·"]),
            h("span", {}, ["Score 8.2 / 10"]),
            h("span", {}, ["·"]),
            h("span", { class: "mono" }, ["qid-a18f.."]),
          ]),
        ]),
      ]),
    ),
  ]);
}
