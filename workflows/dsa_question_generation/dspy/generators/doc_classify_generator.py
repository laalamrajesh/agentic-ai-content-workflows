import dspy
from workflows.dsa_question_generation.dspy.signatures.doc_classify_signature import DocClassifySignature


class DocClassifyGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(DocClassifySignature)

    def forward(self, *, context: str, segment_text: str) -> dspy.Prediction:
        return self.predict(context=context, segment_text=segment_text)
