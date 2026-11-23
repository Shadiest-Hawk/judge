
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from app.store import (
    create_submission as store_create_submission,
    get_submission as store_get_submission,
    submissions as store_submissions
)

app = FastAPI(title="MiniJudge")


class SubmissionRequest(BaseModel):
    language: str
    source_code: str = Field(min_length=1)
    problem_id: str


@app.get("/")
def root():
    return {"message": "MiniJudge is running!"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/submissions", status_code = 201)
def create_submission(submission: SubmissionRequest):
    return store_create_submission(
        language = submission.language,
        source_code = submission.source_code,
        problem_id = submission.problem_id,
    )


@app.get("/submissions")
def list_submissions():
    return list(store_submissions.values())


@app.get("/submissions/{submission_id}")
def get_submission(submission_id: str):
    submission = store_get_submission(submission_id)
    if submission is None:
        raise HTTPException(status_code = 404, detail = "Submission not found")
    return submission