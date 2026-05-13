from __future__ import annotations
import dspy


class PlannerSignature(dspy.Signature):
    """Plan a problem-authoring run from a URL or seed text.

    Return JSON: {problem_name, question_type, scenario_level, concept_slugs, notes_md}.
    """

    context: str = dspy.InputField(desc="Composed context.")
    source_excerpt: str = dspy.InputField(desc="Scraped HTML excerpt or seed text (may be empty).", default="")
    source_url: str = dspy.InputField(desc="Source URL (may be empty).", default="")
    content_md: str = dspy.OutputField(desc="JSON plan.")
    structured: dict = dspy.OutputField(desc="JSON: {problem_name, question_type, scenario_level, concept_slugs:[str], notes_md}.", default={})
