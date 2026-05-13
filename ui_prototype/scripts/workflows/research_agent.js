/**
 * Research Agent renderer.
 *
 * Input form:  free-text prompt ("Tell me what you want to learn…").
 * Detail view: chat-style timeline, clarification radio gate with
 *              "or type your own" input, live event feed, artifact-review HITL
 *              gate with modal viewer (Close / Approve / Reject), confidence
 *              header line.
 */

import { h, mount, icon, fmtCost, shortId, formatDate } from "../components/dom.js";
import { statusPill } from "../components/status_pill.js";
import { createEventLog } from "../components/sse_log.js";
import { openModal } from "../components/modal.js";
import {
  CLARIFICATION_GATE,
  ARTIFACT_GATE,
  CHAT_PRELUDE,
} from "../mock_data/gates.js";
import { advanceResearchToArtifactGate } from "../mock_api.js";

export const researchAgent = {
  validateInput(formState) {
    const text = (formState.request || "").trim();
    if (!text) return { ok: false, error: "Tell the agent what you want to learn." };
    return { ok: true, value: { request: text } };
  },

  renderInputForm(container, { workflow, onSubmit }) {
    const input = h("input", {
      class: "input",
      placeholder: 'e.g. "Want to teach Deep Learning for 15 minutes"',
    });

    const errEl = h("div", {
      class: "muted",
      style: { fontSize: "12px", color: "var(--danger)", minHeight: "16px" },
    });

    const submit = () => {
      const res = researchAgent.validateInput({ request: input.value });
      if (!res.ok) {
        errEl.textContent = res.error;
        return;
      }
      errEl.textContent = "";
      onSubmit(res.value);
    };

    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") submit();
    });

    const card = h("div", { class: "card stack" }, [
      h("div", { class: "row-between" }, [
        h("div", {}, [
          h("div", { class: "card-title" }, ["Start research session"]),
          h("div", { class: "card-subtitle" }, [
            "Tell the agent what you want to learn or teach. The agent will ask clarifications, run layered research, then surface artifacts for review.",
          ]),
        ]),
        h("span", { class: "chip chip-mono chip-accent" }, [workflow.name]),
      ]),
      h("div", { class: "field" }, [
        h("label", { class: "label" }, ["Request"]),
        input,
      ]),
      errEl,
      h("div", { class: "row", style: { justifyContent: "flex-end" } }, [
        h("button", {
          class: "btn btn-primary",
          html: `${icon("sparkles", 14)}<span style="margin-left:6px">Start session</span>`,
          onClick: submit,
        }),
      ]),
    ]);

    mount(container, card);
    queueMicrotask(() => input.focus());
  },

  renderExecutionDetail(container, execution, { eventStream, onSubmitGate }) {
    const chat = h("div", { class: "chat" });
    const log = createEventLog({ title: "Research running" });

    const head = h("div", { class: "exec-detail-head" }, [
      h("div", { class: "exec-detail-head-meta" }, [
        h("div", { class: "row" }, [
          h("h1", {}, ["Research Agent"]),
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

    CHAT_PRELUDE.forEach((m) =>
      chat.appendChild(bubble(m.role, m.role === "user" ? m.text : m.text)),
    );

    if (execution.input?.request) {
      const last = chat.lastChild;
      if (last && last.classList.contains("user")) {
        last.firstChild.textContent = execution.input.request;
      }
    }

    if (execution.status === "AWAITING_HUMAN") {
      const gate = execution.gate_payload || CLARIFICATION_GATE;
      chat.appendChild(renderGate(gate, execution, chat, log, onSubmitGate));
    }

    if (execution.status === "COMPLETED") {
      chat.appendChild(
        h("div", { class: "gate-card" }, [
          h("div", { class: "gate-card-title", html: icon("check", 16) }, [
            h("span", { style: { marginLeft: "6px" } }, ["Research complete"]),
          ]),
          h("div", { class: "conf-line" }, [
            "Overall confidence: ",
            h("strong", {}, [
              execution.output?.confidence
                ? execution.output.confidence.toFixed(2)
                : "—",
            ]),
          ]),
          h("p", { class: "muted", style: { marginTop: "8px", fontSize: "13px" } }, [
            "All artifacts approved. Output available below.",
          ]),
        ]),
      );

      const arts = ARTIFACT_GATE.artifacts.slice(0, 3);
      const summary = h("div", { class: "card stack" }, [
        h("div", { class: "card-title" }, ["Artifacts"]),
        ...arts.map((a) =>
          h(
            "div",
            { class: "artifact-card", onClick: () => openArtifactModal(a) },
            [
              h("span", { class: "artifact-icon", html: icon("file", 16) }),
              h("span", { class: "artifact-name" }, [a.filename]),
              h("span", { class: "muted", style: { marginLeft: "auto", fontSize: "12px" } }, [
                `conf ${a.confidence.toFixed(2)}`,
              ]),
            ],
          ),
        ),
      ]);
      chat.appendChild(summary);
    }

    if (execution.status === "FAILED") {
      chat.appendChild(
        h("div", { class: "gate-card" }, [
          h("div", { class: "gate-card-title", style: { color: "var(--danger)" } }, [
            "Session failed",
          ]),
          h("p", { class: "muted", style: { fontSize: "13px" } }, [
            execution.error || "Unknown error.",
          ]),
        ]),
      );
    }

    const layout = h("div", { class: "research-layout" }, [
      h("div", { class: "card stack" }, [
        h("div", { class: "row-between" }, [
          h("div", { class: "card-title" }, ["Conversation"]),
          h("span", { class: "session-chip" }, [
            "Run: ",
            h("span", {}, [shortId(execution.id, 8)]),
            h("span", { class: "muted" }, [".."]),
          ]),
        ]),
        chat,
      ]),
      h("div", { class: "stack" }, [log.el]),
    ]);

    mount(container, head, layout);

    if (eventStream && (execution.status === "RUNNING" || execution.status === "QUEUED")) {
      eventStream.subscribe((evt) => log.push(evt));
    } else if (execution.status === "AWAITING_HUMAN") {
      ["agent.started", "tool.completed", "agent.completed", "gate.opened"].forEach(
        (k) => log.push({ kind: k, msg: `historic event · ${k}`, t: "" }),
      );
    } else if (execution.status === "COMPLETED") {
      log.push({ kind: "execution.completed", msg: "session complete", t: "" });
    }
  },
};

function bubble(role, text) {
  return h("div", { class: `bubble ${role}` }, [h("div", {}, [text])]);
}

function renderGate(gate, execution, chat, log, onSubmitGate) {
  if (gate.kind === "clarification") {
    return clarificationGate(gate, execution, chat, log, onSubmitGate);
  }
  if (gate.kind === "artifact_review") {
    return artifactGate(gate, execution, chat, log, onSubmitGate);
  }
  return h("div", { class: "gate-card" }, [
    h("div", { class: "muted" }, ["Unknown gate kind: ", gate.kind]),
  ]);
}

function clarificationGate(gate, execution, chat, log, onSubmitGate) {
  let selected = null;
  let customAnswer = "";

  const optionsWrap = h("div", {});
  const rerender = () => {
    optionsWrap.innerHTML = "";
    gate.options.forEach((opt, i) => {
      const row = h(
        "div",
        {
          class: `option-row ${selected === i ? "selected" : ""}`,
          onClick: () => {
            selected = i;
            rerender();
          },
        },
        [
          h("div", { class: "option-letter" }, [opt.letter]),
          h("div", { class: "option-text" }, [opt.text]),
        ],
      );
      optionsWrap.appendChild(row);
    });
  };
  rerender();

  const customInput = h("input", {
    class: "input",
    placeholder: "Type your answer…",
    onInput: (e) => (customAnswer = e.target.value),
  });

  const card = h("div", { class: "gate-card" }, [
    h("div", { class: "gate-card-title", html: icon("sparkles", 16) }, [
      h("span", { style: { marginLeft: "6px" } }, ["Clarification needed"]),
    ]),
    h("p", { class: "gate-card-summary" }, [gate.summary]),
    optionsWrap,
    h("div", { class: "gate-divider" }, ["or type your own"]),
    h("div", { class: "gate-submit-row" }, [
      customInput,
      h("button", {
        class: "btn btn-primary",
        html: `<span>Submit</span>`,
        onClick: () => {
          const answer =
            customAnswer.trim() ||
            (selected != null ? gate.options[selected].text : "");
          if (!answer) return;
          card.style.opacity = "0.6";
          card.style.pointerEvents = "none";
          chat.appendChild(bubble("user", answer));
          log.push({ kind: "gate.resolved", msg: "clarification resolved", t: hms() });
          onSubmitGate?.({ action: "clarify", answer });
          advanceResearchToArtifactGate(execution.id);
          setTimeout(() => simulateLayeredResearch(chat, log, execution), 600);
        },
      }),
    ]),
  ]);
  return card;
}

function simulateLayeredResearch(chat, log, execution) {
  const evts = [
    { kind: "agent.started", msg: "research_running · L1 topic_coverage" },
    { kind: "tool.completed", msg: "research_running · tool_completed" },
    { kind: "agent.completed", msg: "research_running · L1 done" },
    { kind: "agent.started", msg: "research_running · L2 sequence" },
    { kind: "tool.completed", msg: "research_running · tool_completed" },
    { kind: "agent.completed", msg: "research_running · L2 done" },
    { kind: "agent.started", msg: "research_running · L3 resources" },
    { kind: "tool.completed", msg: "research_running · tool_completed" },
    { kind: "agent.completed", msg: "research_running · L3 done" },
    { kind: "agent.started", msg: "research_running · L4 fit" },
    { kind: "agent.completed", msg: "layer_review_done · layer_completed" },
    { kind: "gate.opened", msg: "gate.opened · GATE C artifact_review" },
  ];
  let i = 0;
  const tick = () => {
    if (i >= evts.length) {
      chat.appendChild(
        artifactGate(ARTIFACT_GATE, execution, chat, log, () => {}),
      );
      return;
    }
    log.push({ ...evts[i], t: hms() });
    i += 1;
    setTimeout(tick, 600);
  };
  tick();
}

function artifactGate(gate, execution, chat, log, onSubmitGate) {
  const notes = {};
  const rejectReason = { value: "" };

  const artifactRow = (a) => {
    const note = h("textarea", {
      class: "input artifact-note",
      rows: 1,
      placeholder: `Optional note on ${a.filename.replace(".md", "")}…`,
      onInput: (e) => (notes[a.key] = e.target.value),
    });
    return h("div", { style: { marginBottom: "10px" } }, [
      h(
        "div",
        { class: "artifact-card", onClick: () => openArtifactModal(a, onAct) },
        [
          h("span", { class: "artifact-icon", html: icon("file", 16) }),
          h("span", { class: "artifact-name" }, [a.filename]),
          h("span", { class: "muted", style: { marginLeft: "auto", fontSize: "12px" } }, [
            `conf ${a.confidence.toFixed(3)}`,
          ]),
        ],
      ),
      note,
    ]);
  };

  function onAct(action, a) {
    if (action === "approve") {
      log.push({ kind: "gate.resolved", msg: `${a.filename} approved`, t: hms() });
    } else if (action === "reject") {
      log.push({ kind: "gate.resolved", msg: `${a.filename} rejected`, t: hms() });
    }
  }

  const card = h("div", { class: "gate-card" }, [
    h("div", { class: "row", style: { gap: "8px", marginBottom: "6px" } }, [
      h("span", { html: icon("bolt", 16), style: { color: "var(--warn)" } }),
      h(
        "span",
        { style: { color: "var(--warn)", fontWeight: 600 } },
        [`Human decision required — ${gate.gate_label || "GATE"}`],
      ),
    ]),
    h("div", { class: "conf-line" }, [
      "Overall confidence: ",
      h("strong", {}, [gate.overall_confidence.toFixed(2)]),
    ]),
    h("p", { class: "gate-card-summary", style: { marginTop: "8px" } }, [
      gate.description,
    ]),
    ...gate.artifacts.map(artifactRow),
    h(
      "label",
      {
        class: "label",
        style: { marginTop: "10px" },
      },
      ["Overall reason (required when rejecting)"],
    ),
    h("textarea", {
      class: "textarea",
      rows: 2,
      placeholder: "Optional overall feedback…",
      style: { minHeight: "60px", fontFamily: "var(--font-sans)" },
      onInput: (e) => (rejectReason.value = e.target.value),
    }),
    h("div", { class: "row", style: { justifyContent: "flex-end", marginTop: "10px" } }, [
      h("button", {
        class: "btn btn-success",
        html: `${icon("check", 14)}<span style="margin-left:6px">Approve all</span>`,
        onClick: () => {
          card.style.opacity = "0.6";
          card.style.pointerEvents = "none";
          log.push({ kind: "gate.resolved", msg: "GATE C approved", t: hms() });
          chat.appendChild(
            h("div", { class: "gate-card" }, [
              h("div", { class: "gate-card-title", html: icon("check", 16) }, [
                h("span", { style: { marginLeft: "6px" } }, ["Approved · session complete"]),
              ]),
              h("p", { class: "muted", style: { fontSize: "13px" } }, [
                "Artifacts handed off to downstream pipeline.",
              ]),
            ]),
          );
          onSubmitGate?.({ action: "approve_artifacts", notes });
        },
      }),
      h("button", {
        class: "btn btn-danger",
        html: `${icon("x", 14)}<span style="margin-left:6px">Reject</span>`,
        onClick: () => {
          if (!rejectReason.value.trim()) {
            alert("Please provide an overall reason when rejecting.");
            return;
          }
          card.style.opacity = "0.6";
          card.style.pointerEvents = "none";
          log.push({ kind: "gate.resolved", msg: "GATE C rejected", t: hms() });
          onSubmitGate?.({
            action: "reject_artifacts",
            notes,
            reason: rejectReason.value,
          });
        },
      }),
    ]),
  ]);
  return card;
}

function openArtifactModal(artifact, onAct) {
  openModal({
    title: artifact.filename,
    body: renderMarkdown(artifact.content_md),
    footer: (close) => [
      h("button", { class: "btn", onClick: close, html: '<span>Close</span>' }),
      h("button", {
        class: "btn btn-success",
        html: `${icon("check", 14)}<span style="margin-left:6px">Approve</span>`,
        onClick: () => {
          onAct?.("approve", artifact);
          close();
        },
      }),
      h("button", {
        class: "btn btn-danger",
        html: `${icon("x", 14)}<span style="margin-left:6px">Reject</span>`,
        onClick: () => {
          onAct?.("reject", artifact);
          close();
        },
      }),
    ],
  });
}

/* ─────────────────────────── Minimal markdown renderer ─────────────────────────── */

function escHtml(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function renderMarkdown(md) {
  const lines = md.split("\n");
  let html = "";
  let inCode = false;
  let inList = false;

  const flushList = () => {
    if (inList) {
      html += "</ul>";
      inList = false;
    }
  };

  for (let raw of lines) {
    if (raw.startsWith("```")) {
      flushList();
      if (inCode) {
        html += "</code></pre>";
        inCode = false;
      } else {
        html += '<pre class="json-viewer" style="margin:8px 0"><code>';
        inCode = true;
      }
      continue;
    }
    if (inCode) {
      html += escHtml(raw) + "\n";
      continue;
    }
    if (raw.startsWith("# ")) {
      flushList();
      html += `<h2 style="margin:0 0 8px 0">${escHtml(raw.slice(2))}</h2>`;
      continue;
    }
    if (raw.startsWith("## ")) {
      flushList();
      html += `<h3 style="margin:14px 0 6px 0;color:#c8b8ff">${escHtml(raw.slice(3))}</h3>`;
      continue;
    }
    if (raw.startsWith("- ") || raw.startsWith("* ")) {
      if (!inList) {
        html += '<ul style="margin:6px 0 6px 18px;padding:0">';
        inList = true;
      }
      html += `<li style="margin:3px 0">${inline(raw.slice(2))}</li>`;
      continue;
    }
    if (raw.startsWith("> ")) {
      flushList();
      html += `<blockquote style="margin:8px 0;padding:8px 12px;border-left:2px solid var(--accent-violet);background:var(--surface-1);border-radius:6px;color:var(--text-secondary)">${inline(raw.slice(2))}</blockquote>`;
      continue;
    }
    if (raw.trim() === "") {
      flushList();
      html += "<div style='height:6px'></div>";
      continue;
    }
    flushList();
    html += `<p style="margin:6px 0;color:var(--text-secondary);line-height:1.6">${inline(raw)}</p>`;
  }
  flushList();
  if (inCode) html += "</code></pre>";

  const div = document.createElement("div");
  div.innerHTML = html;
  return div;
}

function inline(s) {
  return escHtml(s)
    .replace(/\*\*(.+?)\*\*/g, '<strong style="color:var(--text-primary)">$1</strong>')
    .replace(/`([^`]+)`/g, '<code class="mono" style="background:var(--surface-2);padding:1px 6px;border-radius:6px;font-size:12px">$1</code>');
}

function hms() {
  const d = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  return `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}
