import dspy
from workflows.dsa_question_generation.dspy.signatures.oahelper_format_signature import OahelperFormatSignature


class OahelperFormatGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(OahelperFormatSignature)

    def forward(self, *, context: str, vision_extracted_json: str, retry_hint: str = "") -> dspy.Prediction:
        return self.predict(context=context, vision_extracted_json=vision_extracted_json, retry_hint=retry_hint)
