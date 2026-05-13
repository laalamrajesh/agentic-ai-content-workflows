"""Compiler backend protocol."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Protocol, runtime_checkable

LanguageId = Literal["python", "cpp", "java", "javascript", "go"]


@dataclass(frozen=True)
class TestcaseIO:
    name: str
    stdin: str
    expected_stdout: str
    timeout_s: float = 5.0


@dataclass
class ExecutionResult:
    backend: str
    language: LanguageId
    total: int = 0
    passed: int = 0
    failed: int = 0
    timeout: int = 0
    error: int = 0
    skipped: int = 0
    notes: list[str] = field(default_factory=list)
    per_case: list[dict] = field(default_factory=list)

    @property
    def pass_rate(self) -> float:
        return float(self.passed) / float(self.total) if self.total else 0.0

    def summary(self) -> dict:
        return {
            "backend": self.backend,
            "language": self.language,
            "total": self.total,
            "passed": self.passed,
            "failed": self.failed,
            "timeout": self.timeout,
            "error": self.error,
            "skipped": self.skipped,
            "pass_rate": round(self.pass_rate, 4),
            "notes": list(self.notes),
        }


@runtime_checkable
class CompilerBackend(Protocol):
    name: str

    async def execute(
        self,
        *,
        language: LanguageId,
        source: str,
        testcases: list[TestcaseIO],
    ) -> ExecutionResult: ...
