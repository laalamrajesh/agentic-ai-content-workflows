import { h, mount, icon } from "./dom.js";
import { listTenants, listWorkflows } from "../mock_api.js";
import { navigate } from "../router.js";
import { getState, setState } from "../state.js";

export async function renderSidebar(el, routeParams) {
  const tenants = await listTenants();
  const activeTenantId =
    routeParams?.tenantId || getState().currentTenantId || tenants[0]?.id;

  if (activeTenantId !== getState().currentTenantId) {
    setState({ currentTenantId: activeTenantId });
  }

  const workflows = activeTenantId ? await listWorkflows(activeTenantId) : [];
  const activeWorkflow = routeParams?.workflowName;

  const brand = h("div", { class: "brand" }, [
    h("div", { class: "brand-logo" }, ["A"]),
    h("div", { class: "brand-name" }, ["Agentic Console"]),
  ]);

  const tenantSwitcher = h(
    "div",
    {
      class: "tenant-switcher",
      title: "Switch tenant",
      onClick: () => navigate("/tenants"),
    },
    [
      h("div", { class: "row", style: { gap: "10px", minWidth: 0 } }, [
        h(
          "div",
          { class: "tenant-avatar" },
          [activeTenantId ? activeTenantId.slice(0, 1).toUpperCase() : "?"],
        ),
        h("div", { style: { minWidth: 0 } }, [
          h(
            "div",
            { style: { fontWeight: 500, fontSize: "13.5px" } },
            [tenants.find((t) => t.id === activeTenantId)?.name || "—"],
          ),
          h("div", { class: "muted", style: { fontSize: "11.5px" } }, [
            activeTenantId || "Select tenant",
          ]),
        ]),
      ]),
      h("span", { class: "muted", html: icon("chevron", 14) }),
    ],
  );

  const navTop = h("div", { class: "nav-group" }, [
    h("div", { class: "nav-group-title" }, ["Overview"]),
    h(
      "div",
      {
        class: `nav-item ${routeParams?.tenantId == null ? "active" : ""}`,
        onClick: () => navigate("/tenants"),
      },
      [h("span", { class: "nav-icon", html: icon("tenants", 16) }), "Tenants"],
    ),
  ]);

  const workflowList = h("div", { class: "nav-group" }, [
    h(
      "div",
      { class: "nav-group-title", style: { display: "flex", justifyContent: "space-between" } },
      [
        h("span", {}, ["Workflows"]),
        h("span", { class: "tag-mono" }, [`${workflows.length}`]),
      ],
    ),
    ...workflows.map((wf) =>
      h(
        "div",
        {
          class: `nav-item ${activeWorkflow === wf.name ? "active" : ""}`,
          onClick: () =>
            navigate(`/tenants/${activeTenantId}/workflows/${wf.name}/executions`),
        },
        [
          h("span", { class: "nav-icon", html: icon("workflows", 16) }),
          h("span", { style: { minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" } }, [wf.title]),
        ],
      ),
    ),
  ]);

  const footer = h(
    "div",
    {
      class: "muted",
      style: { marginTop: "auto", fontSize: "11px", padding: "8px 10px" },
    },
    [
      "Prototype · mock data",
      h("br"),
      "Swap ",
      h("span", { class: "mono" }, ["scripts/mock_api.js"]),
      " for real API.",
    ],
  );

  mount(el, brand, tenantSwitcher, navTop, workflowList, footer);
}
