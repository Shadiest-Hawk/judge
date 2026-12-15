"""SQLite persistence layer for MiniJudge submissions (Level 4).

Uses Python's standard library sqlite3 with raw parameterized SQL, WAL mode,
and explicit BEGIN IMMEDIATE transactions for atomic worker claiming
(see docs/decisions/004-sqlite-with-raw-sql-for-persistence.md).
"""

import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.model import Verdict

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "minijudge.db"

_SUBMISSION_COLUMNS = (
    "id, problem_id, language, source_code, verdict, "
    "failed_test_case, error_message, created_at, "
    "started_judging_at, judged_at"
)


def get_db_path() -> Path:
    """Return the configured SQLite database path from MINIJUDGE_DB_PATH or the default path."""
    env_path = os.environ.get("MINIJUDGE_DB_PATH")
    if env_path:
        return Path(env_path)
    return DEFAULT_DB_PATH


@contextmanager
def _connection_scope(
    db_path: str | Path = DEFAULT_DB_PATH,
    conn: sqlite3.Connection | None = None,
) -> Iterator[sqlite3.Connection]:
    """Yield a sqlite3 Connection with Row factory, closing it only when created here."""
    if conn is not None:
        if conn.row_factory is None:
            conn.row_factory = sqlite3.Row
        yield conn
        return

    path_str = str(db_path)
    is_uri = path_str.startswith("file:")
    if not is_uri and path_str != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # isolation_level=None keeps transaction boundaries explicit (BEGIN / COMMIT / ROLLBACK);
    # timeout=30.0 lets concurrent callers wait for SQLite's single-writer lock.
    managed_conn = sqlite3.connect(
        db_path,
        timeout=30.0,
        isolation_level=None,
        uri=is_uri,
    )
    managed_conn.row_factory = sqlite3.Row
    try:
        yield managed_conn
    finally:
        managed_conn.close()


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a sqlite3.Row from the submissions table into a plain dictionary."""
    return {
        "id": row["id"],
        "problem_id": row["problem_id"],
        "language": row["language"],
        "source_code": row["source_code"],
        "verdict": row["verdict"],
        "failed_test_case": row["failed_test_case"],
        "error_message": row["error_message"],
        "created_at": row["created_at"],
        "started_judging_at": row["started_judging_at"],
        "judged_at": row["judged_at"],
    }


def _normalize_verdict(verdict: Verdict | str) -> str:
    """Validate and return the string value for a Verdict enum or string."""
    if isinstance(verdict, Verdict):
        return verdict.value
    return Verdict(verdict).value


def init_db(
    db_path: str | Path = DEFAULT_DB_PATH,
    *,
    conn: sqlite3.Connection | None = None,
) -> None:
    """Initialize the SQLite schema, indexes, and WAL journal mode if not already present."""
    with _connection_scope(db_path, conn) as connection:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS submissions (
                id TEXT PRIMARY KEY,
                problem_id TEXT NOT NULL,
                language TEXT NOT NULL DEFAULT 'cpp',
                source_code TEXT NOT NULL,
                verdict TEXT NOT NULL DEFAULT 'Pending',
                failed_test_case INTEGER,
                error_message TEXT,
                created_at TEXT NOT NULL,
                started_judging_at TEXT,
                judged_at TEXT
            )
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_submissions_verdict_created_at "
            "ON submissions (verdict, created_at)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_submissions_created_at "
            "ON submissions (created_at DESC)"
        )


def save_submission(
    problem_id: str,
    language: str,
    source_code: str,
    *,
    submission_id: str | None = None,
    verdict: Verdict | str = Verdict.PENDING,
    created_at: str | None = None,
    db_path: str | Path = DEFAULT_DB_PATH,
    conn: sqlite3.Connection | None = None,
) -> dict[str, Any]:
    """Insert a new submission row using parameterized SQL and return the stored record."""
    record_id = submission_id or str(uuid4())
    timestamp = created_at or datetime.now(UTC).isoformat()
    verdict_value = _normalize_verdict(verdict)

    with _connection_scope(db_path, conn) as connection:
        connection.execute("BEGIN")
        try:
            connection.execute(
                """
                INSERT INTO submissions (
                    id, problem_id, language, source_code, verdict, created_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (record_id, problem_id, language, source_code, verdict_value, timestamp),
            )
            connection.execute("COMMIT")
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise

        saved = get_submission(record_id, conn=connection)
        assert saved is not None
        return saved


def get_submission(
    submission_id: str,
    *,
    db_path: str | Path = DEFAULT_DB_PATH,
    conn: sqlite3.Connection | None = None,
) -> dict[str, Any] | None:
    """Return a submission record by ID, or None if no matching row exists."""
    with _connection_scope(db_path, conn) as connection:
        row = connection.execute(
            f"SELECT {_SUBMISSION_COLUMNS} FROM submissions WHERE id = ?",
            (submission_id,),
        ).fetchone()
        if row is None:
            return None
        return _row_to_dict(row)


def update_verdict(
    submission_id: str,
    verdict: Verdict | str,
    failed_test_case: int | None = None,
    error_message: str | None = None,
    *,
    db_path: str | Path = DEFAULT_DB_PATH,
    conn: sqlite3.Connection | None = None,
) -> dict[str, Any] | None:
    """Update a submission's verdict, failure details, and judged_at timestamp."""
    verdict_value = _normalize_verdict(verdict)
    judged_at = datetime.now(UTC).isoformat()

    with _connection_scope(db_path, conn) as connection:
        connection.execute("BEGIN")
        try:
            cursor = connection.execute(
                """
                UPDATE submissions
                SET verdict = ?,
                    failed_test_case = ?,
                    error_message = ?,
                    judged_at = ?
                WHERE id = ?
                """,
                (verdict_value, failed_test_case, error_message, judged_at, submission_id),
            )
            connection.execute("COMMIT")
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise

        if cursor.rowcount == 0:
            return None
        return get_submission(submission_id, conn=connection)


def list_submissions(
    limit: int = 50,
    offset: int = 0,
    *,
    db_path: str | Path = DEFAULT_DB_PATH,
    conn: sqlite3.Connection | None = None,
) -> list[dict[str, Any]]:
    """Return submissions ordered newest-first (created_at DESC) with limit/offset pagination."""
    if limit < 0:
        raise ValueError("limit must be non-negative")
    if offset < 0:
        raise ValueError("offset must be non-negative")

    with _connection_scope(db_path, conn) as connection:
        rows = connection.execute(
            f"""
            SELECT {_SUBMISSION_COLUMNS}
            FROM submissions
            ORDER BY created_at DESC, rowid DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset),
        ).fetchall()
        return [_row_to_dict(row) for row in rows]


def claim_pending_submission(
    db_path: str | Path = DEFAULT_DB_PATH,
    *,
    conn: sqlite3.Connection | None = None,
) -> dict[str, Any] | None:
    """Atomically claim the oldest Pending submission for judging.

    Uses BEGIN IMMEDIATE to acquire SQLite's write lock before reading so two
    concurrent workers cannot select and claim the same submission.
    """
    with _connection_scope(db_path, conn) as connection:
        connection.execute("BEGIN IMMEDIATE")
        try:
            row = connection.execute(
                """
                SELECT id
                FROM submissions
                WHERE verdict = ?
                ORDER BY created_at ASC, rowid ASC
                LIMIT 1
                """,
                (Verdict.PENDING.value,),
            ).fetchone()
            if row is None:
                connection.execute("ROLLBACK")
                return None

            submission_id = row["id"]
            now = datetime.now(UTC).isoformat()
            connection.execute(
                """
                UPDATE submissions
                SET verdict = ?, started_judging_at = ?
                WHERE id = ?
                """,
                (Verdict.JUDGING.value, now, submission_id),
            )
            connection.execute("COMMIT")
            return get_submission(submission_id, conn=connection)
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
