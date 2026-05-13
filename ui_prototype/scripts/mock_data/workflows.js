/**
 * Workflows registered per tenant. `name` MUST match a key the renderer
 * registry knows about; unknown names automatically fall back to `generic`.
 */

const COMMON = [
  {
    name: "workflow_one",
    title: "Content Drafting Pipeline",
    description:
      "Draft → review → evaluate pipeline. Generic JSON input/output, no custom UI yet.",
    icon: "WO",
    tags: ["content", "generic"],
    executions: 28,
  },
  {
    name: "dsa_question_generation",
    title: "DSA Question Generation",
    description:
      "Generates DSA questions with HITL gates. Uses generic fallback until a custom UI ships.",
    icon: "DSA",
    tags: ["assessment", "HITL", "generic"],
    executions: 47,
  },
  {
    name: "grit_mcq",
    title: "GRIT MCQ Workflow",
    description:
      "Multi-topic MCQ generation with review queue and per-tag output sheets.",
    icon: "MCQ",
    tags: ["assessment", "L1/L2", "review queue"],
    executions: 64,
  },
  {
    name: "research_agent",
    title: "Exploration → PPT (Research Agent)",
    description:
      "Conversational research with clarification gates, layered agents, and artifact review.",
    icon: "RA",
    tags: ["chat", "HITL", "artifacts"],
    executions: 21,
  },
];

export const WORKFLOWS_BY_TENANT = {
  acme: COMMON,
  globex: COMMON.slice(1),
  dev: COMMON,
};
