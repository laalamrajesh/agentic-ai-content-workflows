/**
 * Sample HITL gate payloads for the Research Agent use case.
 * In production these come from `workflow_executions.gate_payload`.
 */

export const CLARIFICATION_GATE = {
  kind: "clarification",
  summary:
    "Deep Learning is too broad for a 15-minute session without knowing the specific focus area and learner background.",
  options: [
    {
      letter: "A",
      text: "What specific aspect of Deep Learning interests you most (e.g., neural network fundamentals, CNNs, RNNs, transformers, or a particular application)?",
    },
    {
      letter: "B",
      text: "What is your current experience level with machine learning and Python — are you new to these topics or do you have prior background?",
    },
    {
      letter: "C",
      text: "Do you prefer a theoretical overview, hands-on code examples, or a mix of both?",
    },
    {
      letter: "D",
      text: "Is there a specific problem or use case you want to apply Deep Learning to?",
    },
  ],
};

export const ARTIFACT_GATE = {
  kind: "artifact_review",
  gate_label: "GATE C",
  overall_confidence: 0.94,
  description:
    "Open each Markdown report below. Optional notes apply if you reject (layer-scoped notes are forwarded to the next research pass).",
  artifacts: [
    {
      key: "executive_summary",
      filename: "executive-summary.md",
      confidence: 1.0,
      content_md:
        "# Executive summary\n\n**Topic:** Want to teach Deep Learning for 15 minutes\n\n**Bundle overall confidence:** 0.94\n\n## Summary\n\nThis research bundle provides strong coverage of Deep Learning fundamentals suitable for intermediate learners in a 15-minute format, anchored by Layer 2's comprehensive teaching sequence (15 evidence items, 1.0 confidence) and Layer 4's fit validation (0.948 confidence). However, Layer 3's resource curation layer is significantly underbacked with zero evidence items, creating a credibility gap that the content team should address through independent validation of recommended materials. The bundle's main cross-layer risk is the disconnect between L2's detailed concept sequence and L3's resource recommendations — the content team should explicitly map each teaching concept to validated resources rather than treating them as separate tracks. With L4's minimal evidence base (2 items) relative to L2's depth, the team should apply time-fit guidance iteratively across the teaching sequence rather than as a single constraint, ensuring each concept respects the 15-minute budget while maintaining pedagogical coherence.",
    },
    {
      key: "holistic_review",
      filename: "holistic-review.md",
      confidence: 0.937,
      content_md:
        "# Holistic review\n\nStructured quality signals across layers.\n\n## Data\n\n```\n{\n  \"overall\": \"fail\",\n  \"overall_confidence\": 0.937,\n  \"cross_layer_issues\": [\n    \"L3 has zero evidence items despite being a critical resource curation layer, suggesting insufficient validation or citation backing for ranked resources\",\n    \"L3 confidence (0.862) lags significantly behind L2 (1.0) and L4 (0.948), creating a weak link in the bundle's credibility chain\",\n    \"Potential mismatch between L2's detailed teaching sequence and L3's resource recommendations — no explicit cross-reference validation evident in payload keys\",\n    \"L4's fit assessment (2 evidence items) is minimal compared to L2 (15 items), risking shallow time-fit analysis for a constrained 15-minute session\"\n  ],\n  \"severity\": \"high\",\n  \"suggestions\": [\n    \"Strengthen L3 by adding evidence items: conduct targeted literature review or expert validation for each ranked resource to boost confidence above 0.9\",\n    \"Add explicit cross-layer validation: ensure L3 resources directly map to L2's teaching sequence and time allocations to verify coherence\",\n    \"Expand L4 evidence base: include detailed time-fit breakdowns (e.g., per-concept timing, buffer allocations) to support the tight 15-minute constraint\",\n    \"Clarify L3's 'context' payload key: document how resource selection accounts for learner prerequisites and the session's time constraints\",\n    \"Consider adding a reconciliation layer or checklist confirming that all L2 concepts have corresponding L3 resources and L4 time allocations\"\n  ]\n}\n```",
    },
    {
      key: "research_report",
      filename: "research-report.md",
      confidence: 1.0,
      content_md:
        "# Research report\n\nFull layered research log.\n\n## L1 Topic coverage & concept sequence\n- 15 atomic concepts identified, ordered prerequisite-first.\n- Confidence: 1.00.\n\n## L2 Teaching sequence design\n- 15 evidence items.\n- Confidence: 1.00.\n\n## L3 Resource curation\n- 4 ranked resources.\n- Confidence: 0.862 (zero evidence items — see Holistic review).\n\n## L4 Learner-fit analysis\n- 2 evidence items.\n- Confidence: 0.948.",
    },
    {
      key: "topic_coverage",
      filename: "Topic Coverage & Concept Sequence",
      confidence: 1.0,
      content_md:
        "# Topic Coverage & Concept Sequence (L2)\n\n15 atomic concepts ordered prerequisite-first.\n\n1. Neuron model — perceptron, weights, bias, activation.\n2. Activation functions — ReLU, sigmoid, tanh.\n3. Forward pass mechanics.\n4. Loss functions — MSE, cross-entropy.\n5. Backpropagation intuition.\n6. Gradient descent and learning rate.\n7. Mini-batch SGD.\n8. Overfitting and regularization.\n9. Dropout.\n10. Batch normalization.\n11. CNN building blocks.\n12. RNN/LSTM building blocks.\n13. Attention and transformers (sketch).\n14. Training loop in PyTorch.\n15. Evaluation and inference.",
    },
    {
      key: "resource_discovery",
      filename: "Resource Discovery",
      confidence: 0.862,
      content_md:
        "# Resource Discovery (L3)\n\n- 3Blue1Brown — Neural Networks chapter 1 (6 min).\n- fast.ai practical DL — lesson 1 intro (4 min clip).\n- PyTorch official 60-min blitz — first 5 min.\n- DeepLearning.ai short videos.\n\n> Confidence is reduced due to missing per-resource evidence cards.",
    },
    {
      key: "learner_fit",
      filename: "Learner Fit Analysis",
      confidence: 0.948,
      content_md:
        "# Learner Fit Analysis (L4)\n\n- 15-minute budget split: 4 min intro, 7 min core, 3 min demo, 1 min wrap-up.\n- Assumed prior knowledge: high-school calculus, basic Python.\n- Risk: time-overrun if math derivations are explored.",
    },
  ],
};

export const CHAT_PRELUDE = [
  {
    role: "assistant",
    text: 'Tell me what you want to learn. Example: "I want to learn MLOps for a 45-minute session".',
  },
  { role: "user", text: "Want to teach Deep Learning for 15 minutes" },
];

export const RESEARCH_EVENTS = [
  { kind: "agent.started", msg: "research_running · session_started" },
  { kind: "tool.completed", msg: "research_running · compression_agent_done" },
  { kind: "tool.completed", msg: "research_running · tool_completed" },
  { kind: "tool.completed", msg: "research_running · tool_completed" },
  { kind: "tool.completed", msg: "research_running · tool_completed" },
  { kind: "tool.completed", msg: "research_running · tool_completed" },
  { kind: "agent.completed", msg: "layer_review_done · layer_completed" },
  { kind: "gate.opened", msg: "gate.opened · clarification" },
];

export const GENERIC_EVENTS = [
  { kind: "execution.queued", msg: "execution queued" },
  { kind: "execution.started", msg: "worker picked up execution" },
  { kind: "agent.started", msg: "agent_one · draft started" },
  { kind: "tool.called", msg: "tool.called · prompt_loader" },
  { kind: "agent.completed", msg: "agent_one · draft completed" },
  { kind: "agent.started", msg: "agent_two · review started" },
  { kind: "agent.completed", msg: "agent_two · review completed (score 8.2)" },
  { kind: "agent.started", msg: "agent_three · evaluate started" },
  { kind: "agent.completed", msg: "agent_three · evaluate completed (PASS)" },
  { kind: "execution.completed", msg: "execution completed" },
];

export const GRIT_EVENTS = [
  { kind: "execution.started", msg: "GRIT MCQ pipeline started" },
  { kind: "topic.started", msg: "topic · Time & Work (Easy)" },
  { kind: "agent.completed", msg: "generated 3 candidates · Time & Work Q1" },
  { kind: "evaluator.completed", msg: "evaluator · scored 3 candidates" },
  { kind: "topic.completed", msg: "topic · Time & Work Q1 complete (2 approved)" },
  { kind: "topic.started", msg: "topic · Time & Work Q2 (Hard)" },
  { kind: "agent.completed", msg: "generated 3 candidates · Time & Work Q2" },
  { kind: "evaluator.flagged", msg: "evaluator flagged 1 question for review" },
  { kind: "gate.opened", msg: "human_review_pending · 1 question" },
];
