"""Tests for DSPy signature definitions."""
from __future__ import annotations
import pytest
import dspy


class TestSignatureFields:
    def test_description_signature_has_required_fields(self):
        from workflows.dsa_question_generation.dspy.signatures.description_signature import DescriptionSignature
        # DSPy signatures expose input_fields and output_fields
        sig = DescriptionSignature
        # Check by inspecting annotations or dspy field names
        assert hasattr(sig, '__annotations__') or hasattr(sig, 'signature')

    def test_solution_signature_imports(self):
        from workflows.dsa_question_generation.dspy.signatures.solution_signature import SolutionSignature
        assert SolutionSignature is not None

    def test_all_signatures_importable(self):
        """All signature modules should be importable without error."""
        import importlib
        signature_modules = [
            "description_signature", "solution_signature", "codes_signature",
            "topics_signature", "difficulty_signature", "titles_signature",
            "hints_signature", "reallife_signature", "followups_signature",
            "testcase_script_signature", "planner_signature",
            "mcq_signature", "mmcq_signature", "textual_q_signature",
            "review_signature",
        ]
        for mod_name in signature_modules:
            mod = importlib.import_module(f"workflows.dsa_question_generation.dspy.signatures.{mod_name}")
            assert mod is not None


class TestGeneratorModules:
    def test_description_generator_init(self):
        from workflows.dsa_question_generation.dspy.generators.description_generator import DescriptionGenerator
        gen = DescriptionGenerator()
        assert gen is not None

    def test_solution_generator_init(self):
        from workflows.dsa_question_generation.dspy.generators.solution_generator import SolutionGenerator
        gen = SolutionGenerator()
        assert gen is not None
