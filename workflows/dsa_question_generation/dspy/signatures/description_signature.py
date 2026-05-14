"""DSPy signature for description artefact generation."""
from __future__ import annotations
import dspy


class DescriptionSignature(dspy.Signature):
    """Author a polished competitive-programming problem description.

    Include: hook, problem statement, input format, output format, constraints
    with explicit ranges, 2-3 sample inputs with explanations, and a short
    notes/edge-cases section. Do not include hints, solutions, or code.
    """

    context: str = dspy.InputField(desc="Composed prompt + skill + retrieval context.")
    plan_summary: str = dspy.InputField(desc="Planner output: problem_name, question_type, scenario_level.")
    retry_hint: str = dspy.InputField(desc="Retry rubric hint from prior failed review (may be empty).", default="")
    reviewer_feedback: str = dspy.InputField(desc="Aggregated reviewer comments (may be empty).", default="")
    rubric_history: str = dspy.InputField(desc="Past FAIL/NEEDS_REVIEW patterns to avoid.", default="")
    market_examples: str = dspy.InputField(desc="Competitor examples for the concept (may be empty).", default="")
    content_md: str = dspy.OutputField(desc="Polished problem statement in markdown.")
    structured: dict = dspy.OutputField(desc="JSON with keys: problem_name, constraints (list), samples (list), notes (list).", default={})
