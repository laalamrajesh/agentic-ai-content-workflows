from __future__ import annotations
import dspy


class CompetitorAnalystSignature(dspy.Signature):
    """Analyze a competitor problem and extract normalized structured data."""

    context: str = dspy.InputField(desc="Composed context.")
    raw_html: str = dspy.InputField(desc="Raw HTML or text from competitor platform.")
    platform: str = dspy.InputField(desc="Platform name (leetcode, codeforces, etc.)", default="")
    content_md: str = dspy.OutputField(desc="Normalized problem in markdown.")
    structured: dict = dspy.OutputField(desc="JSON: {title, difficulty, topics:[str], body_md, constraints_md, examples:[{input,output}]}.", default={})
