import dspy
from workflows.dsa_question_generation.dspy.signatures.codes_signature import CodesSignature


class CodesGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(CodesSignature)

    def forward(self, *, context: str, target_language: str, python_source: str, description_md: str = "", retry_hint: str = "") -> dspy.Prediction:
        return self.predict(context=context, target_language=target_language, python_source=python_source, description_md=description_md, retry_hint=retry_hint)
