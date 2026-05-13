import dspy
from workflows.dsa_question_generation.dspy.signatures.solution_signature import SolutionSignature


class SolutionGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(SolutionSignature)

    def forward(self, *, context: str, plan_summary: str, description_md: str, retry_hint: str = "", reviewer_feedback: str = "", rubric_history: str = "", market_examples: str = "") -> dspy.Prediction:
        return self.predict(context=context, plan_summary=plan_summary, description_md=description_md, retry_hint=retry_hint, reviewer_feedback=reviewer_feedback, rubric_history=rubric_history, market_examples=market_examples)
