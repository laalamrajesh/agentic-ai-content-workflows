import dspy
from workflows.dsa_question_generation.dspy.signatures.feedback_distill_signature import FeedbackDistillSignature


class FeedbackDistillGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(FeedbackDistillSignature)

    def forward(self, *, context: str, feedback_text: str, artefact_kind: str) -> dspy.Prediction:
        return self.predict(context=context, feedback_text=feedback_text, artefact_kind=artefact_kind)
