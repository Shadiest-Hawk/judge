import tempfile
from pathlib import Path

import pytest

from app.judge import judge_submission, normalize_output
from app.model import Verdict
from app.problems import Problem, TestCase, get_problem, list_problems


def test_problems_catalogue() -> None:
    problems = list_problems()
    assert len(problems) >= 3
    a_plus_b = get_problem("1")
    assert a_plus_b is not None
    assert a_plus_b.title == "A+B Problem"
    assert len(a_plus_b.test_cases) >= 2
    assert get_problem("does-not-exist") is None


def test_normalize_output_rules() -> None:
    assert normalize_output("3\n") == ["3"]
    assert normalize_output("3   \t\n\n  \n") == ["3"]
    assert normalize_output("1\n\n2\n\n") == ["1", "", "2"]
    assert normalize_output("  leading") == ["  leading"]
    assert normalize_output("") == []
    assert normalize_output("\n\n") == []


def test_accepted_a_plus_b() -> None:
    problem = get_problem("1")
    assert problem is not None

    code = """
    #include <iostream>
    int main() {
        long long a, b;
        std::cin >> a >> b;
        std::cout << (a + b) << "\\n";
        return 0;
    }
    """
    result = judge_submission(code, problem)

    assert result.verdict == Verdict.ACCEPTED
    assert result.failed_test_case is None
    assert len(result.test_case_results) == len(problem.test_cases)
    assert all(r.verdict == Verdict.ACCEPTED for r in result.test_case_results)


def test_accepted_hello_world_and_sum_of_array() -> None:
    hello = get_problem("2")
    assert hello is not None
    hello_code = """
    #include <iostream>
    int main() {
        std::cout << "Hello, World!\\n";
        return 0;
    }
    """
    assert judge_submission(hello_code, hello).verdict == Verdict.ACCEPTED

    sum_problem = get_problem("3")
    assert sum_problem is not None
    sum_code = """
    #include <iostream>
    int main() {
        int n;
        std::cin >> n;
        long long total = 0;
        for (int i = 0; i < n; ++i) {
            long long x;
            std::cin >> x;
            total += x;
        }
        std::cout << total << "\\n";
        return 0;
    }
    """
    assert judge_submission(sum_code, sum_problem).verdict == Verdict.ACCEPTED


def test_wrong_answer_off_by_one() -> None:
    problem = get_problem("1")
    assert problem is not None

    code = """
    #include <iostream>
    int main() {
        long long a, b;
        std::cin >> a >> b;
        std::cout << (a + b + 1) << "\\n";
        return 0;
    }
    """
    result = judge_submission(code, problem)

    assert result.verdict == Verdict.WRONG_ANSWER
    assert result.failed_test_case == 1
    assert len(result.test_case_results) == 1
    assert result.test_case_results[0].verdict == Verdict.WRONG_ANSWER


def test_compile_error() -> None:
    problem = get_problem("1")
    assert problem is not None

    code = """
    #include <iostream>
    int main() {
        std::cout << "missing semicolon"
        return 0;
    }
    """
    result = judge_submission(code, problem)

    assert result.verdict == Verdict.COMPILE_ERROR
    assert result.failed_test_case is None
    assert result.test_case_results == []
    assert result.error_message != ""


def test_time_limit_exceeded() -> None:
    problem = get_problem("1")
    assert problem is not None

    code = """
    int main() {
        while (true) {}
        return 0;
    }
    """
    result = judge_submission(code, problem, time_limit=0.3)

    assert result.verdict == Verdict.TIME_LIMIT_EXCEEDED
    assert result.failed_test_case == 1
    assert len(result.test_case_results) == 1
    assert result.test_case_results[0].verdict == Verdict.TIME_LIMIT_EXCEEDED


def test_runtime_error_null_pointer() -> None:
    problem = get_problem("1")
    assert problem is not None

    code = """
    int main() {
        volatile int* ptr = nullptr;
        return *ptr;
    }
    """
    result = judge_submission(code, problem)

    assert result.verdict == Verdict.RUNTIME_ERROR
    assert result.failed_test_case == 1
    assert len(result.test_case_results) == 1
    assert result.test_case_results[0].verdict == Verdict.RUNTIME_ERROR
    assert result.error_message != ""


def test_accepted_with_trailing_whitespace() -> None:
    problem = get_problem("1")
    assert problem is not None

    code = """
    #include <iostream>
    int main() {
        long long a, b;
        std::cin >> a >> b;
        std::cout << (a + b) << "   \\t\\n\\n";
        return 0;
    }
    """
    result = judge_submission(code, problem)

    assert result.verdict == Verdict.ACCEPTED
    assert result.failed_test_case is None


def test_stops_at_second_failing_test_case() -> None:
    problem = Problem(
        problem_id="custom-two-cases",
        title="Custom Two Cases",
        test_cases=[
            TestCase(input_data="1 2\n", expected_output="3\n"),
            TestCase(input_data="10 20\n", expected_output="30\n"),
            TestCase(input_data="5 5\n", expected_output="10\n"),
        ],
    )

    # Hardcodes the first test case output, so test case 1 passes and test case 2 fails.
    code = """
    #include <iostream>
    int main() {
        std::cout << 3 << "\\n";
        return 0;
    }
    """
    result = judge_submission(code, problem)

    assert result.verdict == Verdict.WRONG_ANSWER
    assert result.failed_test_case == 2
    assert len(result.test_case_results) == 2
    assert result.test_case_results[0].verdict == Verdict.ACCEPTED
    assert result.test_case_results[1].verdict == Verdict.WRONG_ANSWER


def test_temp_directory_cleaned_up_on_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    created_dirs: list[Path] = []
    original_tempdir = tempfile.TemporaryDirectory

    class TrackedTempDir(original_tempdir):  # type: ignore[misc]
        def __init__(self, *args: object, **kwargs: object) -> None:
            super().__init__(*args, **kwargs)  # type: ignore[arg-type]
            created_dirs.append(Path(self.name))

    monkeypatch.setattr(tempfile, "TemporaryDirectory", TrackedTempDir)

    problem = get_problem("1")
    assert problem is not None

    judge_submission("invalid c++ syntax", problem)
    judge_submission("int main() { while (true) {} }", problem, time_limit=0.2)
    judge_submission("int main() { return 1; }", problem)

    assert len(created_dirs) == 3
    assert all(not d.exists() for d in created_dirs)


def test_invalid_time_limit_raises() -> None:
    problem = get_problem("2")
    assert problem is not None

    with pytest.raises(ValueError, match="positive"):
        judge_submission("int main() { return 0; }", problem, time_limit=0)
