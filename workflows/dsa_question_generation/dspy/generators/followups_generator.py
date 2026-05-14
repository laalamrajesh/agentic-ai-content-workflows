import dspy
from workflows.dsa_question_generation.dspy.signatures.followups_signature import FollowupsSignature


class FollowupsGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(FollowupsSignature)

    def forward(self, *, context: str, description_md: str, solution_md: str = "", retry_hint: str = "") -> dspy.Prediction:
        return self.predict(context=context, description_md=description_md, solution_md=solution_md, retry_hint=retry_hint)
