import { h, mount, icon, formatDate, fmtCost, shortId } from "./dom.js";
import {
  listExecutions,
  getWorkflow,
  getTenant,
} from "../mock_api.js";
import { navigate } from "../router.js";
import { statusPill } from "./status_pill.js";

export async function renderExecutions(el, params) {
  const [tenant, wf, executions] = await Promise.all([
    getTenant(params.tenantId),
    getWorkflow(params.tenantId, params.workflowName),
    listExecutions(params.tenantId, params.workflowName),
  ]);

  const head = h("div", { class: "section-head" }, [
    h("div", {}, [
      h("h1", {}, [wf?.title || params.workflowName]),
      h("p", { class: "sub" }, [wf?.description || ""]),
    ]),
    h("div", { class: "row" }, [
      h("span", { class: "chip chip-mono" }, [`${executions.length} executions`]),
      h(
        "button",
        {
          class: "btn btn-primary",
          html: `${icon("plus", 14)}<span style="margin-left:6px">New execution</span>`,
          onClick: () =>
            navigate(
              `/tenants/${params.tenantId}/workflows/${params.workflowName}/executions/new`,
            ),
        },
      ),
    ]),
  ]);

  const body =
    executions.length === 0
      ? h("div", { class: "card empty" }, [
          h("div", { class: "empty-icon", html: icon("executions", 28) }),
          h("div", { class: "empty-title" }, ["No executions yet"]),
          h("p", {}, ["Click ", h("strong", {}, ["New execution"]), " to trigger the first run."]),
        ])
      : h("div", { class: "card", style: { padding: 0 } }, [
          h("table", { class: "table" }, [
            h("thead", {}, [
              h("tr", {}, [
                h("th", {}, ["Execution"]),
                h("th", {}, ["Status"]),
                h("th", {}, ["Input"]),
                h("th", {}, ["Cost"]),
                h("th", {}, ["Created"]),
                h("th", {}, ["Finished"]),
              ]),
            ]),
            h(
              "tbody",
              {},
              executions.map((ex) =>
                h(
                  "tr",
                  {
                    onClick: () =>
                      navigate(
                        `/tenants/${params.tenantId}/workflows/${params.workflowName}/executions/${ex.id}`,
                      ),
                  },
                  [
                    h("td", {}, [
                      h("span", { class: "exec-id" }, [
                        h("span", { class: "short mono" }, [shortId(ex.id, 12)]),
                        h("span", { class: "ellip" }, [".."]),
                      ]),
                    ]),
                    h("td", {}, [statusPill(ex.status)]),
                    h("td", {}, [
                      h(
                        "span",
                        { class: "muted mono", style: { fontSize: "12px" } },
                        [summarizeInput(ex.input)],
                      ),
                    ]),
                    h("td", { class: "mono" }, [fmtCost(ex.cost_usd)]),
                    h("td", { class: "muted" }, [formatDate(ex.created_at)]),
                    h("td", { class: "muted" }, [formatDate(ex.finished_at)]),
                  ],
                ),
              ),
            ),
          ]),
        ]);

  mount(el, head, body);
}

function summarizeInput(input) {
  if (!input || typeof input !== "object") return "—";
  if (input.topic) return `topic: ${truncate(input.topic, 40)}`;
  if (input.request) return `request: ${truncate(input.request, 40)}`;
  if (input.use_case) return `use_case: ${input.use_case}${input.question_id_anchor ? " · " + input.question_id_anchor : ""}`;
  if (input.level && input.topics) return `level: ${input.level} · ${input.topics.length} topics`;
  return truncate(JSON.stringify(input), 60);
}

function truncate(s, n) {
  s = String(s);
  return s.length > n ? s.slice(0, n) + "…" : s;
}
