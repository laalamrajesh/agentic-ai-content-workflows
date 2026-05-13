import dspy
from workflows.dsa_question_generation.dspy.signatures.editorial_solution_signature import EditorialSolutionSignature


class EditorialSolutionGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(EditorialSolutionSignature)

    def forward(self, *, context: str, label: str, intuition_seed: str = "", description_md: str, retry_hint: str = "", reviewer_feedback: str = "") -> dspy.Prediction:
        return self.predict(context=context, label=label, intuition_seed=intuition_seed, description_md=description_md, retry_hint=retry_hint, reviewer_feedback=reviewer_feedback)
