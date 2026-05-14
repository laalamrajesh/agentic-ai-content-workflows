import dspy
from workflows.dsa_question_generation.dspy.signatures.mcq_answer_key_check_signature import McqAnswerKeyCheckSignature


class McqAnswerKeyCheckGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(McqAnswerKeyCheckSignature)

    def forward(self, *, context: str, mcq_json: str, description_md: str = "") -> dspy.Prediction:
        return self.predict(context=context, mcq_json=mcq_json, description_md=description_md)
