from __future__ import annotations
import dspy


class VisionExtractedSignature(dspy.Signature):
    """Normalize a transcribed problem statement into structured JSON.

    Output: {problem_name, statement_md, examples:[{input,output,explanation}], constraints_md}
    """

    context: str = dspy.InputField(desc="Composed context.")
    transcription_md: str = dspy.InputField(desc="Free-form transcription of the source.")
    locale: str = dspy.InputField(default="en")
    retry_hint: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="Strict JSON: {problem_name, statement_md, examples, constraints_md}.")
    structured: dict = dspy.OutputField(default={})
