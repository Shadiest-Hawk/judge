from dataclasses import dataclass
from typing import ClassVar


# Frozen is equivalent of const in cpp
# the data once initialised should not change
@dataclass(frozen=True)
class TestCase:
    """Single input/expected-output pair for a problem."""

    __test__: ClassVar[bool] = False
    input_data: str
    expected_output: str


@dataclass(frozen=True)
class Problem:
    """Problem definition containing metadata and ordered test cases."""

    problem_id: str
    title: str
    test_cases: list[TestCase]


PROBLEMS: dict[str, Problem] = {
    "1": Problem(
        problem_id="1",
        title="A+B Problem",
        test_cases=[
            TestCase(input_data="1 2\n", expected_output="3\n"),
            TestCase(input_data="10 20\n", expected_output="30\n"),
            TestCase(input_data="-5 5\n", expected_output="0\n"),
            TestCase(input_data="0 0\n", expected_output="0\n"),
        ],
    ),
    "2": Problem(
        problem_id="2",
        title="Hello World",
        test_cases=[
            TestCase(input_data="", expected_output="Hello, World!\n"),
        ],
    ),
    "3": Problem(
        problem_id="3",
        title="Sum of Array",
        test_cases=[
            TestCase(input_data="3\n1 2 3\n", expected_output="6\n"),
            TestCase(input_data="5\n10 20 30 40 50\n", expected_output="150\n"),
            TestCase(input_data="1\n-7\n", expected_output="-7\n"),
        ],
    ),
}


def get_problem(problem_id: str) -> Problem | None:
    """Return the problem with the given ID, or None if not found."""
    return PROBLEMS.get(problem_id)


def list_problems() -> list[Problem]:
    """Return all available problems."""
    return list(PROBLEMS.values())
