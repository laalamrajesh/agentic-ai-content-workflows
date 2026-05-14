from __future__ import annotations
import dspy


class CodesSignature(dspy.Signature):
    """Translate a Python reference solution to another language."""

    context: str = dspy.InputField(desc="Composed context.")
    target_language: str = dspy.InputField(desc="Target language: C++, Java, Node.js")
    python_source: str = dspy.InputField(desc="Python reference solution to translate.")
    description_md: str = dspy.InputField(desc="Problem description for context.", default="")
    retry_hint: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="Translated source code in target language (bare, no fences).")
    structured: dict = dspy.OutputField(default={})
