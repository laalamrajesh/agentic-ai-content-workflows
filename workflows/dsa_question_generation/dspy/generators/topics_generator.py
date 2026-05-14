import dspy
from workflows.dsa_question_generation.dspy.signatures.topics_signature import TopicsSignature


class TopicsGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(TopicsSignature)

    def forward(self, *, context: str, description_md: str, plan_summary: str = "", retry_hint: str = "") -> dspy.Prediction:
        return self.predict(context=context, description_md=description_md, plan_summary=plan_summary, retry_hint=retry_hint)
