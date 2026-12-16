"""Pydantic schemas for MiniJudge's public HTTP API."""

from pydantic import BaseModel, Field

from app.model import Verdict


class SubmissionRequest(BaseModel):
    """Request payload for submitting source code to be judged."""

    language: str
    source_code: str = Field(min_length=1)
    problem_id: str


class SubmissionResponse(BaseModel):
    """Public representation of a stored submission."""

    submission_id: str
    language: str
    source_code: str
    problem_id: str
    verdict: Verdict
    failed_test_case: int | None
    error_message: str | None
    created_at: str
    started_judging_at: str | None
    judged_at: str | None


class ProblemSummary(BaseModel):
    """Problem metadata shown in the catalogue."""

    problem_id: str
    title: str


class PublicTestCase(BaseModel):
    """Visible test input; expected output remains private to the judge."""

    input_data: str


class ProblemDetail(ProblemSummary):
    """Problem metadata and sample inputs safe to return over HTTP."""

    test_cases: list[PublicTestCase]
