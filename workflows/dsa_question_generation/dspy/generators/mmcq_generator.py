import dspy
from workflows.dsa_question_generation.dspy.signatures.mmcq_signature import MmcqSignature


class MmcqGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(MmcqSignature)

    def forward(self, *, context: str, description_md: str, count: int = 3, retry_hint: str = "") -> dspy.Prediction:
        return self.predict(context=context, description_md=description_md, count=count, retry_hint=retry_hint)
