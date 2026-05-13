/**
 * Workflow renderer registry.
 *
 * To add a new workflow's UI, drop a module in `scripts/workflows/<name>.js`
 * exporting an object with `validateInput`, `renderInputForm`, and
 * `renderExecutionDetail`, then register it here. Workflows without a custom
 * UI automatically fall back to `generic`.
 */

import { generic } from "./generic.js";
import { gritMcq } from "./grit_mcq.js";
import { researchAgent } from "./research_agent.js";

export const renderers = {
  workflow_one: generic,
  dsa_question_generation: generic,
  grit_mcq: gritMcq,
  research_agent: researchAgent,
};

export function getRenderer(name) {
  return renderers[name] ?? generic;
}
