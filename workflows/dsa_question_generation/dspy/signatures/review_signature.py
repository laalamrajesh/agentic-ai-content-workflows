from __future__ import annotations
import dspy


class ReviewSignature(dspy.Signature):
    """Score an artefact against its rubric dimensions.

    Return JSON: {weighted_overall: 0..1, per_dim: {dim_id: 0..1}, dim_comments: {dim_id: str}, verdict: PASS|NEEDS_REVIEW|FAIL, top_failing_dim: str|null}
    """

    task_brief: str = dspy.InputField(desc="Rubric dimensions and scoring instructions.")
    payload: dict = dspy.InputField(desc="Artefact to review: {snapshot_md: str}.")
    reviewer_feedback: str = dspy.InputField(default="")
    rubric_history: str = dspy.InputField(default="")
    exemplars: str = dspy.InputField(default="")
    output_md: str = dspy.OutputField(desc="Review JSON: {weighted_overall, per_dim, dim_comments, verdict, top_failing_dim}.")
    structured: dict = dspy.OutputField(default={})
