"""NXT code execution backend (stub - implement when NXT API credentials available)."""

from __future__ import annotations

import os

import httpx

from workflows.dsa_question_generation.compiler.base import (
    ExecutionResult,
    LanguageId,
    TestcaseIO,
)


class NxtBackend:
    name = "nxt"
    _base_url: str = ""

    def __init__(self) -> None:
        self._base_url = os.environ.get("NXT_COMPILER_URL", "").rstrip("/")

    async def execute(
        self,
        *,
        language: LanguageId,
        source: str,
        testcases: list[TestcaseIO],
    ) -> ExecutionResult:
        if not self._base_url:
            from workflows.dsa_question_generation.compiler.noop_backend import NoopBackend
            return await NoopBackend().execute(language=language, source=source, testcases=testcases)

        passed = failed = timeout_count = error_count = 0
        per_case = []
        async with httpx.AsyncClient(timeout=60) as client:
            for tc in testcases:
                try:
                    resp = await client.post(
                        f"{self._base_url}/execute",
                        json={
                            "language": language,
                            "source": source,
                            "stdin": tc.stdin,
                            "timeout": tc.timeout_s,
                        },
                    )
                    data = resp.json()
                    actual = str(data.get("stdout") or "").strip()
                    expected = tc.expected_stdout.strip()
                    ok = actual == expected
                    if ok:
                        passed += 1
                    else:
                        failed += 1
                    per_case.append({"name": tc.name, "passed": ok,
                                     "actual": actual, "expected": expected})
                except httpx.TimeoutException:
                    timeout_count += 1
                    per_case.append({"name": tc.name, "passed": False, "timeout": True})
                except Exception as e:
                    error_count += 1
                    per_case.append({"name": tc.name, "passed": False, "error": str(e)})

        return ExecutionResult(
            backend=self.name,
            language=language,
            total=len(testcases),
            passed=passed,
            failed=failed,
            timeout=timeout_count,
            error=error_count,
            per_case=per_case,
        )
