/**
 * Bootstrap: wires the router, sidebar, header, and view container together.
 *
 * Each top-level view is a "paint" function that takes the mount element and
 * the route params and renders its content. Components own their own listeners
 * and clean up on next paint via the `clearMount` helper.
 */

import { defineRoute, startRouter, onRouteChange } from "./router.js";
import { renderSidebar } from "./components/sidebar.js";
import { renderHeader } from "./components/header.js";
import { renderTenants } from "./components/tenants_view.js";
import { renderWorkflows } from "./components/workflows_view.js";
import { renderExecutions } from "./components/executions_view.js";
import { renderExecutionDetail } from "./components/execution_detail.js";
import { renderNewExecution } from "./components/new_execution.js";

const viewEl = document.getElementById("view");
const sidebarEl = document.getElementById("sidebar");
const headerEl = document.getElementById("header");

function clearMount(el) {
  while (el.firstChild) el.removeChild(el.firstChild);
}

function paint(routeName, params) {
  clearMount(viewEl);
  renderSidebar(sidebarEl, params);
  renderHeader(headerEl, routeName, params);

  switch (routeName) {
    case "tenants":
      renderTenants(viewEl);
      break;
    case "workflows":
      renderWorkflows(viewEl, params);
      break;
    case "executions":
      renderExecutions(viewEl, params);
      break;
    case "new-execution":
      renderNewExecution(viewEl, params);
      break;
    case "execution-detail":
      renderExecutionDetail(viewEl, params);
      break;
    default:
      renderTenants(viewEl);
  }
}

defineRoute("/tenants", (p) => paint("tenants", p));
defineRoute("/tenants/:tenantId/workflows", (p) => paint("workflows", p));
defineRoute("/tenants/:tenantId/workflows/:workflowName/executions", (p) =>
  paint("executions", p),
);
defineRoute("/tenants/:tenantId/workflows/:workflowName/executions/new", (p) =>
  paint("new-execution", p),
);
defineRoute(
  "/tenants/:tenantId/workflows/:workflowName/executions/:executionId",
  (p) => paint("execution-detail", p),
);

onRouteChange((_path, _params) => {
  document.querySelectorAll(".nav-item[data-route]").forEach((n) => {
    n.classList.toggle("active", n.dataset.route === location.hash.replace(/^#/, ""));
  });
});

startRouter();
