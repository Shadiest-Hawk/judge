from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.database import get_db_path, init_db, save_submission
from app.database import get_submission as db_get_submission
from app.database import list_submissions as db_list_submissions


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Initialize SQLite storage schema on API startup."""
    init_db(get_db_path())
    yield


app = FastAPI(title="MiniJudge", lifespan=lifespan)

DbPathDep = Annotated[Path, Depends(get_db_path)]


class SubmissionRequest(BaseModel):
    """Request payload for submitting source code to be judged."""

    language: str
    source_code: str = Field(min_length=1)
    problem_id: str


def _serialize_submission(record: dict[str, Any]) -> dict[str, Any]:
    """Map database submission columns to the HTTP API response shape."""
    return {
        "submission_id": record["id"],
        "language": record["language"],
        "source_code": record["source_code"],
        "problem_id": record["problem_id"],
        "verdict": record["verdict"],
        "failed_test_case": record["failed_test_case"],
        "error_message": record["error_message"],
        "created_at": record["created_at"],
        "started_judging_at": record["started_judging_at"],
        "judged_at": record["judged_at"],
    }


@app.get("/")
def root() -> dict[str, str]:
    """Return a basic welcome message confirming the API is reachable."""
    return {"message": "MiniJudge is running!"}


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return service health status for liveness checks."""
    return {"status": "ok"}


@app.post("/submissions", status_code=201)
def create_submission(submission: SubmissionRequest, db_path: DbPathDep) -> dict[str, Any]:
    """Validate and store a new submission with Pending verdict without executing it."""
    # Code execution is intentionally omitted here until Level 6 Docker isolation
    # and the Level 7 worker process are in place (see docs/decisions/003-*.md).
    record = save_submission(
        problem_id=submission.problem_id,
        language=submission.language,
        source_code=submission.source_code,
        db_path=db_path,
    )
    return _serialize_submission(record)


@app.get("/submissions")
def list_submissions(db_path: DbPathDep) -> list[dict[str, Any]]:
    """Return stored submissions ordered newest first."""
    return [_serialize_submission(row) for row in db_list_submissions(db_path=db_path)]


@app.get("/submissions/{submission_id}")
def get_submission(submission_id: str, db_path: DbPathDep) -> dict[str, Any]:
    """Return a stored submission by UUID, or raise 404 if not found."""
    record = db_get_submission(submission_id, db_path=db_path)
    if record is None:
        raise HTTPException(status_code=404, detail="Submission not found")
    return _serialize_submission(record)
