import dspy
from workflows.dsa_question_generation.dspy.signatures.planner_signature import PlannerSignature


class PlannerGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(PlannerSignature)

    def forward(self, *, context: str, source_excerpt: str = "", source_url: str = "") -> dspy.Prediction:
        return self.predict(context=context, source_excerpt=source_excerpt, source_url=source_url)
