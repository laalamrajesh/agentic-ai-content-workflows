import { h, mount, icon } from "./dom.js";
import { getWorkflow, triggerExecution } from "../mock_api.js";
import { getRenderer } from "../workflows/registry.js";
import { navigate } from "../router.js";

export async function renderNewExecution(el, params) {
  const wf = await getWorkflow(params.tenantId, params.workflowName);
  if (!wf) {
    mount(
      el,
      h("div", { class: "empty card" }, [
        h("div", { class: "empty-title" }, ["Workflow not found"]),
        h("p", { class: "muted" }, [`Unknown workflow: ${params.workflowName}`]),
      ]),
    );
    return;
  }

  const renderer = getRenderer(wf.name);

  const head = h("div", { class: "section-head" }, [
    h("div", {}, [
      h("h1", {}, ["New execution"]),
      h("p", { class: "sub" }, [
        "Triggering ",
        h("span", { class: "mono" }, [wf.name]),
        " for tenant ",
        h("span", { class: "mono" }, [params.tenantId]),
        ".",
      ]),
    ]),
    h(
      "button",
      {
        class: "btn btn-ghost",
        onClick: () =>
          navigate(
            `/tenants/${params.tenantId}/workflows/${wf.name}/executions`,
          ),
        html: `<span>Cancel</span>`,
      },
    ),
  ]);

  const formMount = h("div", {});

  const onSubmit = async (input) => {
    const exec = await triggerExecution({
      tenant_id: params.tenantId,
      workflow_name: wf.name,
      input,
    });
    navigate(
      `/tenants/${params.tenantId}/workflows/${wf.name}/executions/${exec.id}`,
    );
  };

  mount(el, head, formMount);
  renderer.renderInputForm(formMount, { workflow: wf, onSubmit });
}
