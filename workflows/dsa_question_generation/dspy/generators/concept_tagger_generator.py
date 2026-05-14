import dspy
from workflows.dsa_question_generation.dspy.signatures.concept_tagger_signature import ConceptTaggerSignature


class ConceptTaggerGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(ConceptTaggerSignature)

    def forward(self, *, context: str, problem_text: str, available_slugs: list = []) -> dspy.Prediction:
        return self.predict(context=context, problem_text=problem_text, available_slugs=available_slugs)
