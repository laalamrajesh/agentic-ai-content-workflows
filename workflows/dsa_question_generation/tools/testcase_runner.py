"""Execute test cases via the configured compiler backend."""
from __future__ import annotations
from typing import Any

async def run_testcases(
    *,
    solution_code: str,
    test_cases: list[dict[str, str]],
    language: str = "python",
    timeout: float = 10.0,
) -> dict[str, Any]:
    """Run test cases through the compiler and return pass rate."""
    from workflows.dsa_question_generation.compiler.factory import get_compiler
    compiler = await get_compiler()
    passed = 0
    failed = 0
    results = []
    for tc in test_cases:
        stdin = str(tc.get("stdin",""))
        expected = str(tc.get("expected_stdout","")).strip()
        try:
            actual = await compiler.run(code=solution_code, stdin=stdin, language=language, timeout=timeout)
            actual = actual.strip()
            ok = actual == expected
        except Exception as exc:
            actual = f"[error: {exc}]"
            ok = False
        if ok:
            passed += 1
        else:
            failed += 1
        results.append({"stdin": stdin[:100], "expected": expected[:100], "actual": actual[:100], "passed": ok})
    total = len(test_cases)
    return {"passed": passed, "failed": failed, "total": total,
            "pass_rate": passed / total if total else 0.0, "results": results}
