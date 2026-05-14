from __future__ import annotations
import dspy


class TopicsSignature(dspy.Signature):
    """Identify the algorithmic topics and tags for a problem."""

    context: str = dspy.InputField(desc="Composed context.")
    description_md: str = dspy.InputField(desc="Problem description.")
    plan_summary: str = dspy.InputField(default="")
    retry_hint: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="JSON array of topic strings.")
    structured: dict = dspy.OutputField(desc="JSON: {topics: [str], primary_topic: str, tags: [str]}.", default={})
