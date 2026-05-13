import dspy
from workflows.dsa_question_generation.dspy.signatures.editorial_dry_run_signature import EditorialDryRunSignature


class EditorialDryRunGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(EditorialDryRunSignature)

    def forward(self, *, context: str, editorial_md: str, description_md: str, retry_hint: str = "") -> dspy.Prediction:
        return self.predict(context=context, editorial_md=editorial_md, description_md=description_md, retry_hint=retry_hint)
