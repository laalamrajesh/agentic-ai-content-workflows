import { h, mount } from "./dom.js";
import {
  getExecution,
  getWorkflow,
  streamExecution,
  submitGate,
} from "../mock_api.js";
import { getRenderer } from "../workflows/registry.js";
import { navigate } from "../router.js";

/**
 * Tiny event bus so renderers can subscribe to streamed events without
 * caring whether they come from `streamExecution` or a real EventSource.
 */
function eventBus() {
  const subs = new Set();
  return {
    emit(evt) { subs.forEach((fn) => fn(evt)); },
    subscribe(fn) { subs.add(fn); return () => subs.delete(fn); },
  };
}

let activeStream = null;

export async function renderExecutionDetail(el, params) {
  if (activeStream) {
    activeStream.stop?.();
    activeStream = null;
  }

  const execution = await getExecution(params.executionId);
  if (!execution) {
    mount(
      el,
      h("div", { class: "empty card" }, [
        h("div", { class: "empty-title" }, ["Execution not found"]),
        h("p", { class: "muted" }, [`Unknown execution: ${params.executionId}`]),
      ]),
    );
    return;
  }

  const wf = await getWorkflow(execution.tenant_id, execution.workflow_name);
  const renderer = getRenderer(execution.workflow_name);

  const bus = eventBus();

  const onSubmitGate = async (payload) => {
    await submitGate(execution.id, payload);
  };

  renderer.renderExecutionDetail(el, execution, {
    eventStream: bus,
    onSubmitGate,
    workflow: wf,
  });

  if (execution.status === "QUEUED" || execution.status === "RUNNING") {
    activeStream = streamExecution(execution.id, {
      onEvent: (evt) => bus.emit(evt),
      onGate: () => {
        navigate(
          `/tenants/${execution.tenant_id}/workflows/${execution.workflow_name}/executions/${execution.id}`,
          { replace: true },
        );
      },
      onComplete: () => {
        navigate(
          `/tenants/${execution.tenant_id}/workflows/${execution.workflow_name}/executions/${execution.id}`,
          { replace: true },
        );
      },
    });
  }
}
