import dspy
from workflows.dsa_question_generation.dspy.signatures.doc_segments_signature import DocSegmentsSignature


class DocSegmentsGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(DocSegmentsSignature)

    def forward(self, *, context: str, doc_text: str) -> dspy.Prediction:
        return self.predict(context=context, doc_text=doc_text)
