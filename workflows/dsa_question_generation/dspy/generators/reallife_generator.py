import dspy
from workflows.dsa_question_generation.dspy.signatures.reallife_signature import ReallifeSignature


class ReallifeGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(ReallifeSignature)

    def forward(self, *, context: str, description_md: str, plan_summary: str = "", retry_hint: str = "") -> dspy.Prediction:
        return self.predict(context=context, description_md=description_md, plan_summary=plan_summary, retry_hint=retry_hint)
