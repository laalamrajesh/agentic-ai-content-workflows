from __future__ import annotations
import dspy


class TestcaseScriptSignature(dspy.Signature):
    """Generate a Python test script with input/expected-output pairs."""

    context: str = dspy.InputField(desc="Composed context.")
    description_md: str = dspy.InputField(desc="Problem description.")
    solution_md: str = dspy.InputField(desc="Reference solution.", default="")
    test_case_count: int = dspy.InputField(desc="Target number of test cases.", default=30)
    retry_hint: str = dspy.InputField(default="")
    content_md: str = dspy.OutputField(desc="Python test script that runs solve() against all test cases.")
    structured: dict = dspy.OutputField(desc="JSON: {test_cases: [{name, stdin, expected_stdout}]}.", default={})
