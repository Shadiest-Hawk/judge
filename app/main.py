from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Query

from app.database import get_db_path, init_db, save_submission
from app.database import get_submission as db_get_submission
from app.database import list_submissions as db_list_submissions
from app.problems import Problem, get_problem, list_problems
from app.schemas import (
    ProblemDetail,
    ProblemSummary,
    PublicTestCase,
    SubmissionRequest,
    SubmissionResponse,
)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Initialize SQLite storage schema on API startup."""
    init_db(get_db_path())
    yield


app = FastAPI(title="MiniJudge", lifespan=lifespan)

DbPathDep = Annotated[Path, Depends(get_db_path)]


def _serialize_submission(record: dict[str, Any]) -> SubmissionResponse:
    """Map database submission columns to the HTTP API response shape."""
    return SubmissionResponse(
        submission_id=record["id"],
        language=record["language"],
        source_code=record["source_code"],
        problem_id=record["problem_id"],
        verdict=record["verdict"],
        failed_test_case=record["failed_test_case"],
        error_message=record["error_message"],
        created_at=record["created_at"],
        started_judging_at=record["started_judging_at"],
        judged_at=record["judged_at"],
    )


def _serialize_problem(problem: Problem) -> ProblemDetail:
    """Create a public problem response without exposing expected outputs."""
    return ProblemDetail(
        problem_id=problem.problem_id,
        title=problem.title,
        test_cases=[
            PublicTestCase(input_data=case.input_data) for case in problem.test_cases
        ],
    )


@app.get("/")
def root() -> dict[str, str]:
    """Return a basic welcome message confirming the API is reachable."""
    return {"message": "MiniJudge is running!"}


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return service health status for liveness checks."""
    return {"status": "ok"}


@app.get("/problems", response_model=list[ProblemSummary])
def get_problems() -> list[ProblemSummary]:
    """Return metadata for every available problem."""
    return [
        ProblemSummary(problem_id=problem.problem_id, title=problem.title)
        for problem in list_problems()
    ]


@app.get("/problems/{problem_id}", response_model=ProblemDetail)
def get_problem_detail(problem_id: str) -> ProblemDetail:
    """Return a problem and its public test inputs, or 404 for an unknown ID."""
    problem = get_problem(problem_id)
    if problem is None:
        raise HTTPException(status_code=404, detail="Problem not found")
    return _serialize_problem(problem)


@app.post("/submissions", status_code=201, response_model=SubmissionResponse)
def create_submission(
    submission: SubmissionRequest, db_path: DbPathDep
) -> SubmissionResponse:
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


# SQLite binds integer parameters as signed 64-bit integers; larger offsets raise OverflowError.
_SQLITE_MAX_INT = 2**63 - 1


@app.get("/submissions", response_model=list[SubmissionResponse])
def list_submissions(
    db_path: DbPathDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=_SQLITE_MAX_INT)] = 0,
) -> list[SubmissionResponse]:
    """Return a page of stored submissions ordered newest first."""
    return [
        _serialize_submission(row)
        for row in db_list_submissions(limit=limit, offset=offset, db_path=db_path)
    ]


@app.get("/submissions/{submission_id}", response_model=SubmissionResponse)
def get_submission(submission_id: str, db_path: DbPathDep) -> SubmissionResponse:
    """Return a stored submission by UUID, or raise 404 if not found."""
    record = db_get_submission(submission_id, db_path=db_path)
    if record is None:
        raise HTTPException(status_code=404, detail="Submission not found")
    return _serialize_submission(record)
