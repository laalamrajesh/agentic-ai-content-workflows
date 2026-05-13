import { h, mount, icon } from "./dom.js";
import { listWorkflows, getTenant, listExecutions } from "../mock_api.js";
import { navigate } from "../router.js";

export async function renderWorkflows(el, params) {
  const tenant = await getTenant(params.tenantId);
  const workflows = await listWorkflows(params.tenantId);

  const counts = await Promise.all(
    workflows.map((w) =>
      listExecutions(params.tenantId, w.name).then((rows) => rows.length),
    ),
  );

  const head = h("div", { class: "section-head" }, [
    h("div", {}, [
      h("h1", {}, [tenant?.name || params.tenantId, " · Workflows"]),
      h("p", { class: "sub" }, [
        "All workflows registered for this tenant. Workflows without a custom UI use the generic JSON trigger.",
      ]),
    ]),
    h("div", { class: "row" }, [
      h("span", { class: "chip chip-mono" }, [`${workflows.length} workflows`]),
    ]),
  ]);

  const grid = h(
    "div",
    { class: "workflows-grid" },
    workflows.map((wf, idx) =>
      h(
        "div",
        {
          class: "card interactive workflow-card",
          onClick: () =>
            navigate(
              `/tenants/${params.tenantId}/workflows/${wf.name}/executions`,
            ),
        },
        [
          h("div", { class: "row", style: { gap: "12px" } }, [
            h("div", { class: "workflow-card-icon" }, [
              h("span", { style: { fontSize: "12px", fontWeight: 700 } }, [wf.icon]),
            ]),
            h("div", { style: { minWidth: 0 } }, [
              h(
                "div",
                { style: { fontWeight: 600, fontSize: "15px" } },
                [wf.title],
              ),
              h(
                "div",
                { class: "chip chip-mono", style: { marginTop: "4px" } },
                [wf.name],
              ),
            ]),
          ]),
          h("p", { class: "muted", style: { fontSize: "13px" } }, [
            wf.description,
          ]),
          h("div", { class: "workflow-stats" }, [
            h("div", {}, [
              h("strong", {}, [String(counts[idx])]),
              " executions",
            ]),
          ]),
          h(
            "div",
            { class: "workflow-card-tags" },
            wf.tags.map((tag) =>
              h("span", { class: "chip" }, [tag]),
            ),
          ),
        ],
      ),
    ),
  );

  mount(el, head, grid);
}
