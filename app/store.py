import json
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from app.model import Verdict

STORAGE_FILE = Path(__file__).resolve().parent / "submissions.json"

def load_submissions() -> dict[str, dict]:
    if not STORAGE_FILE.exists() or STORAGE_FILE.stat().st_size == 0:
        return {}

    with STORAGE_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_submissions() -> None:
    with STORAGE_FILE.open("w", encoding="utf-8") as file:
        json.dump(submissions, file, indent=2)


submissions: dict[str, dict] = load_submissions()


def create_submission(language: str, source_code: str, problem_id: str) -> dict:
    submission_id = str(uuid4())
    submission = {
        "submission_id": submission_id,
        "language": language,
        "source_code": source_code,
        "problem_id": problem_id,
        "verdict": Verdict.PENDING.value,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    submissions[submission_id] = submission
    save_submissions()
    return submission


def get_submission(submission_id: str) -> dict | None:
    return submissions.get(submission_id)
