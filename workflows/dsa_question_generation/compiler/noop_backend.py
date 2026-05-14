"""Noop backend: marks every testcase as skipped."""

from __future__ import annotations

from workflows.dsa_question_generation.compiler.base import (
    CompilerBackend,
    ExecutionResult,
    LanguageId,
    TestcaseIO,
)


class NoopBackend:
    name = "noop"

    async def execute(
        self,
        *,
        language: LanguageId,
        source: str,
        testcases: list[TestcaseIO],
    ) -> ExecutionResult:
        return ExecutionResult(
            backend=self.name,
            language=language,
            total=len(testcases),
            skipped=len(testcases),
            notes=["compiler disabled (COMPILER_BACKEND=noop)"],
        )


_protocol_check: CompilerBackend = NoopBackend()
