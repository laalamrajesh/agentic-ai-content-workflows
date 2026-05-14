import dspy
from workflows.dsa_question_generation.dspy.signatures.mcq_signature import McqSignature


class McqGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(McqSignature)

    def forward(self, *, context: str, description_md: str, count: int = 5, retry_hint: str = "", reviewer_feedback: str = "") -> dspy.Prediction:
        return self.predict(context=context, description_md=description_md, count=count, retry_hint=retry_hint, reviewer_feedback=reviewer_feedback)
