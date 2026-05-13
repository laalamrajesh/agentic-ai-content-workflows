"""DSPy signature for solution generation."""
from __future__ import annotations
import dspy


class SolutionSignature(dspy.Signature):
    """Author a correct, runnable Python 3 reference solution.

    Return ONLY the source code with a solve() function and stdin/stdout runner.
    """

    context: str = dspy.InputField(desc="Composed prompt + skill + retrieval context.")
    plan_summary: str = dspy.InputField(desc="Planner output: problem_name, constraints, sample_input.")
    description_md: str = dspy.InputField(desc="Authoritative problem description.")
    retry_hint: str = dspy.InputField(default="")
    reviewer_feedback: str = dspy.InputField(default="")
    rubric_history: str = dspy.InputField(default="")
    market_examples: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="Bare Python source (no fences). Contains solve() and stdin/stdout runner.")
    structured: dict = dspy.OutputField(desc="JSON: {language, time_complexity, space_complexity, edge_cases}.", default={"language": "python"})
