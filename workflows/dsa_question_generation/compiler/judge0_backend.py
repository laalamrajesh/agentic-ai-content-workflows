"""Judge0 code execution backend."""

from __future__ import annotations

import asyncio
import os

import httpx

from workflows.dsa_question_generation.compiler.base import (
    ExecutionResult,
    LanguageId,
    TestcaseIO,
)

_JUDGE0_LANG_IDS: dict[str, int] = {
    "python": 71,
    "cpp": 54,
    "java": 62,
    "javascript": 63,
    "go": 60,
}


class Judge0Backend:
    name = "judge0"

    def __init__(self) -> None:
        self._host = os.environ.get("JUDGE0_HOST", "https://judge0-ce.p.rapidapi.com")
        self._key = os.environ.get("JUDGE0_RAPIDAPI_KEY", "")

    async def execute(
        self,
        *,
        language: LanguageId,
        source: str,
        testcases: list[TestcaseIO],
    ) -> ExecutionResult:
        if not self._key:
            from workflows.dsa_question_generation.compiler.noop_backend import NoopBackend
            return await NoopBackend().execute(language=language, source=source, testcases=testcases)

        lang_id = _JUDGE0_LANG_IDS.get(language, 71)
        passed = failed = timeout_count = error_count = 0
        per_case = []

        async with httpx.AsyncClient(timeout=30) as client:
            headers = {
                "x-rapidapi-host": self._host.replace("https://", ""),
                "x-rapidapi-key": self._key,
                "content-type": "application/json",
            }
            for tc in testcases:
                try:
                    submit = await client.post(
                        f"{self._host}/submissions?base64_encoded=false&wait=true",
                        json={
                            "language_id": lang_id,
                            "source_code": source,
                            "stdin": tc.stdin,
                            "expected_output": tc.expected_stdout,
                        },
                        headers=headers,
                    )
                    data = submit.json()
                    status = data.get("status", {}).get("id", 0)
                    ok = status == 3  # Accepted
                    if ok:
                        passed += 1
                    elif status in (5,):
                        timeout_count += 1
                    elif status in (6, 7, 8, 9, 10, 11, 12):
                        error_count += 1
                    else:
                        failed += 1
                    per_case.append({"name": tc.name, "passed": ok, "status_id": status})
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
