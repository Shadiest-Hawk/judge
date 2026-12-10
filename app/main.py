from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.store import create_submission as store_create_submission
from app.store import get_submission as store_get_submission
from app.store import submissions as store_submissions

app = FastAPI(title="MiniJudge")


class SubmissionRequest(BaseModel):
    """Request payload for submitting source code to be judged."""

    language: str
    source_code: str = Field(min_length=1)
    problem_id: str


@app.get("/")
def root() -> dict[str, str]:
    """Return a basic welcome message confirming the API is reachable."""
    return {"message": "MiniJudge is running!"}


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return service health status for liveness checks."""
    return {"status": "ok"}


@app.post("/submissions", status_code=201)
def create_submission(submission: SubmissionRequest) -> dict[str, str]:
    """Validate and store a new submission with Pending verdict without executing it."""
    # Code execution is intentionally omitted here until Level 6 Docker isolation
    # and the Level 7 worker process are in place (see docs/decisions/003-*.md).
    return store_create_submission(
        language=submission.language,
        source_code=submission.source_code,
        problem_id=submission.problem_id,
    )


@app.get("/submissions")
def list_submissions() -> list[dict[str, str]]:
    """Return all currently stored submissions."""
    return list(store_submissions.values())


@app.get("/submissions/{submission_id}")
def get_submission(submission_id: str) -> dict[str, str]:
    """Return a stored submission by UUID, or raise 404 if not found."""
    submission = store_get_submission(submission_id)
    if submission is None:
        raise HTTPException(status_code=404, detail="Submission not found")
    return submission
