from enum import Enum


# here str and Enum are inherited in class Verdict
# this is python syntax
# verdict = Verdict.PENDING
class Verdict(str, Enum):
    """Lifecycle and evaluation states for a code submission."""

    PENDING = "Pending"
    JUDGING = "Judging"
    ACCEPTED = "Accepted"
    WRONG_ANSWER = "Wrong Answer"
    COMPILE_ERROR = "Compile Error"
    RUNTIME_ERROR = "Runtime Error"
    TIME_LIMIT_EXCEEDED = "Time Limit Exceeded"
    OUTPUT_LIMIT_EXCEEDED = "Output Limit Exceeded"
