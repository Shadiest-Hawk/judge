"""Standalone C++17 judging module (Level 3).

IMPORTANT: Compiles and executes binaries directly on the host machine.
Only use for trusted test programs until Docker sandbox isolation (Level 6)
is implemented; do not invoke from the HTTP API (see docs/decisions/003-*.md).
"""

import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar

from app.model import Verdict
from app.problems import Problem, TestCase

DEFAULT_COMPILE_TIMEOUT = 30.0


@dataclass(frozen=True)
class TestCaseResult:
    """Outcome of running a compiled submission against a single test case."""

    __test__: ClassVar[bool] = False
    test_case_number: int
    verdict: Verdict
    actual_output: str = ""
    error_message: str = ""


@dataclass(frozen=True)
class JudgeResult:
    """Aggregate verdict and per-case results returned by judge_submission()."""

    verdict: Verdict
    test_case_results: list[TestCaseResult] = field(default_factory=list)
    failed_test_case: int | None = None
    error_message: str = ""


def normalize_output(output: str) -> list[str]:
    """Split output into lines, strip trailing whitespace per line, and drop trailing empty lines."""
    lines = [line.rstrip() for line in output.splitlines()]
    while lines and lines[-1] == "":
        del lines[-1]
    return lines


def _compile_cpp(source_path: Path, binary_path: Path) -> str | None:
    """Compile a C++17 source file. Returns an error message on failure, or None on success."""
    try:
        result = subprocess.run(
            ["g++", "-o", str(binary_path), str(source_path), "-std=c++17"],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=DEFAULT_COMPILE_TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return f"Compilation timed out after {DEFAULT_COMPILE_TIMEOUT}s"

    if result.returncode != 0:
        return result.stderr or f"Compilation failed with exit code {result.returncode}"
    return None


def _run_test_case(
    binary_path: Path,
    test_case: TestCase,
    test_case_number: int,
    time_limit: float,
) -> TestCaseResult:
    """Execute the compiled binary on a single test case and evaluate its verdict."""
    try:
        result = subprocess.run(
            [str(binary_path)],
            input=test_case.input_data,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=time_limit,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return TestCaseResult(
            test_case_number=test_case_number,
            verdict=Verdict.TIME_LIMIT_EXCEEDED,
            error_message=f"Time limit of {time_limit}s exceeded",
        )

    if result.returncode != 0:
        error_detail = result.stderr.strip() or f"Process exited with code {result.returncode}"
        return TestCaseResult(
            test_case_number=test_case_number,
            verdict=Verdict.RUNTIME_ERROR,
            actual_output=result.stdout,
            error_message=error_detail,
        )

    if normalize_output(result.stdout) != normalize_output(test_case.expected_output):
        return TestCaseResult(
            test_case_number=test_case_number,
            verdict=Verdict.WRONG_ANSWER,
            actual_output=result.stdout,
        )

    return TestCaseResult(
        test_case_number=test_case_number,
        verdict=Verdict.ACCEPTED,
        actual_output=result.stdout,
    )


def judge_submission(
    source_code: str,
    problem: Problem,
    time_limit: float = 5.0,
) -> JudgeResult:
    """
    Compile source_code and run it against each test case in problem.

    Returns the overall verdict and per-test-case results, stopping at the first failure.
    """
    if time_limit <= 0:
        raise ValueError("time_limit must be positive")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        source_path = tmp_path / "solution.cpp"
        binary_path = tmp_path / "solution"
        _ = source_path.write_text(source_code, encoding="utf-8")

        compile_error = _compile_cpp(source_path, binary_path)
        if compile_error is not None:
            return JudgeResult(
                verdict=Verdict.COMPILE_ERROR,
                error_message=compile_error,
            )

        results: list[TestCaseResult] = []
        for idx, test_case in enumerate(problem.test_cases, start=1):
            case_result = _run_test_case(binary_path, test_case, idx, time_limit)
            results.append(case_result)
            if case_result.verdict != Verdict.ACCEPTED:
                return JudgeResult(
                    verdict=case_result.verdict,
                    test_case_results=results,
                    failed_test_case=idx,
                    error_message=case_result.error_message,
                )

    return JudgeResult(
        verdict=Verdict.ACCEPTED,
        test_case_results=results,
    )
