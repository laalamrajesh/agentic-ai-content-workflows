import { h } from "./dom.js";

const KIND_CLASS = {
  "execution.queued": "",
  "execution.started": "info",
  "execution.completed": "success",
  "agent.started": "info",
  "agent.completed": "success",
  "tool.called": "",
  "tool.completed": "",
  "evaluator.completed": "success",
  "evaluator.flagged": "warn",
  "gate.opened": "warn",
  "gate.resolved": "success",
  "topic.started": "info",
  "topic.completed": "success",
};

export function createEventLog({ title = "Live event feed", emptyHint = "Waiting for events…" } = {}) {
  const list = h("div", { class: "event-log" }, [
    h("div", { class: "muted", style: { fontSize: "12px" } }, [emptyHint]),
  ]);

  const header = h("div", { class: "row-between" }, [
    h("div", { class: "row", style: { gap: "8px" } }, [
      h("span", { class: "dot-live" }),
      h("span", { class: "card-title", style: { fontSize: "14px" } }, [title]),
    ]),
    h("span", { class: "muted", style: { fontSize: "12px" } }, ["live"]),
  ]);

  const root = h("div", { class: "card" }, [
    header,
    h("div", { style: { height: "10px" } }),
    list,
  ]);

  let count = 0;

  return {
    el: root,
    push(evt) {
      if (count === 0) list.innerHTML = "";
      count += 1;
      const cls = KIND_CLASS[evt.kind] || "";
      const row = h("div", { class: `event-row ${cls}` }, [
        h("span", { class: "event-time" }, [evt.t || ""]),
        h("span", { class: "event-dot" }),
        h("span", { class: "event-msg" }, [
          h("span", { class: "event-kind" }, [evt.kind]),
          h("span", { class: "muted" }, [" · "]),
          h("span", {}, [evt.msg || ""]),
        ]),
      ]);
      list.appendChild(row);
      list.scrollTop = list.scrollHeight;
    },
    clear() {
      list.innerHTML = "";
      count = 0;
    },
  };
}
