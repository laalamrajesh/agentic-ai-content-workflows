import { h, mount, icon, shortId } from "./dom.js";
import { navigate } from "../router.js";
import { getTenant, getWorkflow } from "../mock_api.js";

export async function renderHeader(el, route, params) {
  const crumbs = [
    h(
      "span",
      { class: `crumb ${route === "tenants" ? "active" : ""}`, onClick: () => navigate("/tenants") },
      ["Tenants"],
    ),
  ];

  if (params?.tenantId) {
    const tenant = await getTenant(params.tenantId);
    crumbs.push(h("span", { class: "crumb-sep", html: icon("chevron", 12) }));
    crumbs.push(
      h(
        "span",
        {
          class: `crumb ${route === "workflows" ? "active" : ""}`,
          onClick: () => navigate(`/tenants/${params.tenantId}/workflows`),
        },
        [tenant?.name || params.tenantId],
      ),
    );
  }

  if (params?.workflowName) {
    const wf = await getWorkflow(params.tenantId, params.workflowName);
    crumbs.push(h("span", { class: "crumb-sep", html: icon("chevron", 12) }));
    crumbs.push(
      h(
        "span",
        {
          class: `crumb ${route === "executions" ? "active" : ""}`,
          onClick: () =>
            navigate(
              `/tenants/${params.tenantId}/workflows/${params.workflowName}/executions`,
            ),
        },
        [wf?.title || params.workflowName],
      ),
    );
  }

  if (params?.executionId) {
    crumbs.push(h("span", { class: "crumb-sep", html: icon("chevron", 12) }));
    crumbs.push(
      h("span", { class: "crumb active mono" }, [
        "Run: ",
        h("span", {}, [shortId(params.executionId, 8)]),
        h("span", { class: "muted" }, [".."]),
      ]),
    );
  }

  if (route === "new-execution") {
    crumbs.push(h("span", { class: "crumb-sep", html: icon("chevron", 12) }));
    crumbs.push(h("span", { class: "crumb active" }, ["New execution"]));
  }

  const right = h("div", { class: "row" }, []);

  if (params?.executionId) {
    right.appendChild(
      h("span", { class: "session-chip" }, [
        "Run: ",
        h("span", {}, [shortId(params.executionId, 8)]),
        h("span", { class: "muted" }, [".."]),
      ]),
    );
  }

  if (params?.workflowName && route !== "new-execution") {
    right.appendChild(
      h(
        "button",
        {
          class: "btn btn-primary btn-sm",
          html: `${icon("plus", 14)}<span style="margin-left:6px">New execution</span>`,
          onClick: () =>
            navigate(
              `/tenants/${params.tenantId}/workflows/${params.workflowName}/executions/new`,
            ),
        },
      ),
    );
  }

  if (route === "execution-detail") {
    right.appendChild(
      h(
        "button",
        {
          class: "btn btn-sm",
          html: `${icon("refresh", 14)}<span style="margin-left:6px">New session</span>`,
          onClick: () =>
            navigate(
              `/tenants/${params.tenantId}/workflows/${params.workflowName}/executions/new`,
            ),
        },
      ),
    );
  }

  mount(el, h("div", { class: "crumbs" }, crumbs), right);
}
