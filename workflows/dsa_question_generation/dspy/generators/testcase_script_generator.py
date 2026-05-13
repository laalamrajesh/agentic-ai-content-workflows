import dspy
from workflows.dsa_question_generation.dspy.signatures.testcase_script_signature import TestcaseScriptSignature


class TestcaseScriptGenerator(dspy.Module):
    def __init__(self) -> None:
        super().__init__()
        self.predict = dspy.Predict(TestcaseScriptSignature)

    def forward(self, *, context: str, description_md: str, solution_md: str = "", test_case_count: int = 30, retry_hint: str = "") -> dspy.Prediction:
        return self.predict(context=context, description_md=description_md, solution_md=solution_md, test_case_count=test_case_count, retry_hint=retry_hint)
