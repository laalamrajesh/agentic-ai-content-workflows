from __future__ import annotations
import dspy


class ConceptTaggerSignature(dspy.Signature):
    """Tag a problem with concept taxonomy slugs."""

    context: str = dspy.InputField(desc="Composed context.")
    problem_text: str = dspy.InputField(desc="Problem text to tag.")
    available_slugs: list = dspy.InputField(desc="Available concept taxonomy slugs.", default=[])
    content_md: str = dspy.OutputField(desc="JSON array of matching concept slugs.")
    structured: dict = dspy.OutputField(desc="JSON: {concept_slugs: [str], primary: str}.", default={})
