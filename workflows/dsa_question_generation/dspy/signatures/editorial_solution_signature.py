from __future__ import annotations
import dspy


class EditorialSolutionSignature(dspy.Signature):
    """Author one editorial-grade solution variant with 5 sections: Intuition, Approach, Pseudocode, Python, Complexity."""

    context: str = dspy.InputField(desc="Composed context.")
    label: str = dspy.InputField(desc="Solution variant label (e.g. 'Optimal', 'Brute force').")
    intuition_seed: str = dspy.InputField(default="")
    description_md: str = dspy.InputField(desc="Problem description.")
    retry_hint: str = dspy.InputField(default="")
    reviewer_feedback: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="Five ## sections: Intuition, Approach, Pseudocode, Python, Complexity.")
    structured: dict = dspy.OutputField(desc="JSON: {intuition_md, approach_md, pseudo_code_md, code_python, complexity_md}.", default={})
