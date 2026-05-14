import dspy
from workflows.dsa_question_generation.dspy.signatures.competitor_analyst_signature import CompetitorAnalystSignature


class CompetitorAnalystGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(CompetitorAnalystSignature)

    def forward(self, *, context: str, raw_html: str, platform: str = "") -> dspy.Prediction:
        return self.predict(context=context, raw_html=raw_html, platform=platform)
