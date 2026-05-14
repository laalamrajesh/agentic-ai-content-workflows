import dspy
from workflows.dsa_question_generation.dspy.signatures.input_disambiguator_signature import InputDisambiguatorSignature


class InputDisambiguatorGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(InputDisambiguatorSignature)

    def forward(self, *, context: str, url: str = "", raw_text: str = "") -> dspy.Prediction:
        return self.predict(context=context, url=url, raw_text=raw_text)
