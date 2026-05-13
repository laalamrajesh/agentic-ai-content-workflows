import dspy
from workflows.dsa_question_generation.dspy.signatures.vision_extracted_signature import VisionExtractedSignature


class VisionExtractedGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(VisionExtractedSignature)

    def forward(self, *, context: str, transcription_md: str, locale: str = "en", retry_hint: str = "") -> dspy.Prediction:
        return self.predict(context=context, transcription_md=transcription_md, locale=locale, retry_hint=retry_hint)
