/**
 * Seed executions per (tenant, workflow). Includes a mix of statuses so the UI
 * table has variety. Newly created executions are appended to this in-memory
 * list by `mock_api.triggerExecution`.
 */

function iso(daysAgo, hoursAgo = 0) {
  const d = new Date();
  d.setUTCDate(d.getUTCDate() - daysAgo);
  d.setUTCHours(d.getUTCHours() - hoursAgo);
  return d.toISOString();
}

function uid(prefix) {
  return (
    prefix +
    "-" +
    Math.random().toString(16).slice(2, 6) +
    Math.random().toString(16).slice(2, 6)
  );
}

const sampleOutput = {
  draft: "The agentic platform delivers...",
  review_score: 8.2,
  verdict: "PASS",
};

export const SEED_EXECUTIONS = [
  // ─── acme / workflow_one ───
  {
    id: uid("exec"),
    tenant_id: "acme",
    workflow_name: "workflow_one",
    status: "COMPLETED",
    input: { topic: "Why MLOps matters" },
    output: sampleOutput,
    error: null,
    created_at: iso(0, 1),
    started_at: iso(0, 1),
    finished_at: iso(0, 0),
    cost_usd: 0.42,
  },
  {
    id: uid("exec"),
    tenant_id: "acme",
    workflow_name: "workflow_one",
    status: "FAILED",
    input: { topic: "" },
    output: null,
    error: "ValidationError: topic must not be empty",
    created_at: iso(1, 3),
    started_at: iso(1, 3),
    finished_at: iso(1, 3),
    cost_usd: 0.0,
  },
  {
    id: uid("exec"),
    tenant_id: "acme",
    workflow_name: "workflow_one",
    status: "RUNNING",
    input: { topic: "Designing async APIs" },
    output: null,
    error: null,
    created_at: iso(0, 0),
    started_at: iso(0, 0),
    finished_at: null,
    cost_usd: 0.18,
  },

  // ─── acme / dsa_question_generation ───
  {
    id: uid("exec"),
    tenant_id: "acme",
    workflow_name: "dsa_question_generation",
    status: "AWAITING_HUMAN",
    input: { use_case: "UC_EDITORIAL", question_id_anchor: "Q-1183" },
    output: null,
    error: null,
    created_at: iso(0, 4),
    started_at: iso(0, 4),
    finished_at: null,
    cost_usd: 0.91,
  },
  {
    id: uid("exec"),
    tenant_id: "acme",
    workflow_name: "dsa_question_generation",
    status: "COMPLETED",
    input: { use_case: "UC_MCQ", question_id_anchor: "Q-0921" },
    output: { generated: 12, approved: 9 },
    error: null,
    created_at: iso(2, 0),
    started_at: iso(2, 0),
    finished_at: iso(1, 22),
    cost_usd: 2.14,
  },

  // ─── acme / grit_mcq ───
  {
    id: uid("exec"),
    tenant_id: "acme",
    workflow_name: "grit_mcq",
    status: "RUNNING",
    input: {
      level: "L1",
      topics: [
        { topic_name: "Time & Work", exclusive_tag: "GRITL1_TIMEANDWORK_Q1", n_pick: 1, difficulty: "Easy" },
        { topic_name: "Time & Work", exclusive_tag: "GRITL1_TIMEANDWORK_Q2", n_pick: 1, difficulty: "Hard" },
        { topic_name: "Pipes & Cisterns", exclusive_tag: "GRITL1_PIPESANDCISTERNS_Q3", n_pick: 1, difficulty: "Medium" },
      ],
    },
    output: null,
    error: null,
    created_at: iso(0, 0),
    started_at: iso(0, 0),
    finished_at: null,
    cost_usd: 0.34,
  },
  {
    id: uid("exec"),
    tenant_id: "acme",
    workflow_name: "grit_mcq",
    status: "AWAITING_HUMAN",
    input: {
      level: "L2",
      topics: [
        { topic_name: "Algebra", exclusive_tag: "GRITL2_ALGEBRA_Q1", n_pick: 2, difficulty: "Medium" },
      ],
    },
    output: null,
    error: null,
    created_at: iso(0, 2),
    started_at: iso(0, 2),
    finished_at: null,
    cost_usd: 0.71,
  },

  // ─── acme / research_agent ───
  {
    id: uid("exec"),
    tenant_id: "acme",
    workflow_name: "research_agent",
    status: "AWAITING_HUMAN",
    input: { request: "Want to teach Deep Learning for 15 minutes" },
    output: null,
    error: null,
    created_at: iso(0, 1),
    started_at: iso(0, 1),
    finished_at: null,
    cost_usd: 0.56,
  },
  {
    id: uid("exec"),
    tenant_id: "acme",
    workflow_name: "research_agent",
    status: "COMPLETED",
    input: { request: "5-minute primer on vector databases" },
    output: { artifacts: 3, confidence: 0.94 },
    error: null,
    created_at: iso(3, 0),
    started_at: iso(3, 0),
    finished_at: iso(2, 22),
    cost_usd: 1.42,
  },

  // ─── globex / grit_mcq ───
  {
    id: uid("exec"),
    tenant_id: "globex",
    workflow_name: "grit_mcq",
    status: "QUEUED",
    input: {
      level: "L1",
      topics: [
        { topic_name: "Probability", exclusive_tag: "GRITL1_PROBABILITY_Q1", n_pick: 3, difficulty: "Easy" },
      ],
    },
    output: null,
    error: null,
    created_at: iso(0, 0),
    started_at: null,
    finished_at: null,
    cost_usd: 0.0,
  },

  // ─── dev / workflow_one ───
  {
    id: uid("exec"),
    tenant_id: "dev",
    workflow_name: "workflow_one",
    status: "COMPLETED",
    input: { topic: "Smoke test" },
    output: { draft: "smoke ok", verdict: "PASS" },
    error: null,
    created_at: iso(5, 0),
    started_at: iso(5, 0),
    finished_at: iso(5, 0),
    cost_usd: 0.04,
  },
];
