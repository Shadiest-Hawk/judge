from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.store import create_submission as store_create_submission
from app.store import get_submission as store_get_submission
from app.store import submissions as store_submissions

app = FastAPI(title="MiniJudge")


class SubmissionRequest(BaseModel):
    language: str
    source_code: str = Field(min_length=1)
    problem_id: str


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "MiniJudge is running!"}


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/submissions", status_code=201)
def create_submission(submission: SubmissionRequest) -> dict[str, str]:
    return store_create_submission(
        language=submission.language,
        source_code=submission.source_code,
        problem_id=submission.problem_id,
    )


@app.get("/submissions")
def list_submissions() -> list[dict[str, str]]:
    return list(store_submissions.values())


@app.get("/submissions/{submission_id}")
def get_submission(submission_id: str) -> dict[str, str]:
    submission = store_get_submission(submission_id)
    if submission is None:
        raise HTTPException(status_code=404, detail="Submission not found")
    return submission
