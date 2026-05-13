import { h } from "./dom.js";

const CLASS_MAP = {
  QUEUED: "pill-queued",
  RUNNING: "pill-running",
  AWAITING_HUMAN: "pill-awaiting",
  COMPLETED: "pill-completed",
  FAILED: "pill-failed",
};

const LABEL_MAP = {
  QUEUED: "Queued",
  RUNNING: "Running",
  AWAITING_HUMAN: "Awaiting human",
  COMPLETED: "Completed",
  FAILED: "Failed",
};

export function statusPill(status) {
  const cls = CLASS_MAP[status] || "pill-queued";
  const label = LABEL_MAP[status] || status;
  return h("span", { class: `pill ${cls}` }, [label]);
}
