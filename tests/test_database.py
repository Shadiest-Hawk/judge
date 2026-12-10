import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from app.database import (
    claim_pending_submission,
    get_submission,
    init_db,
    list_submissions,
    save_submission,
    update_verdict,
)
from app.model import Verdict


@pytest.fixture
def memory_conn() -> sqlite3.Connection:
    """Provide an initialized in-memory SQLite database connection."""
    conn = sqlite3.connect(":memory:")
    init_db(conn=conn)
    yield conn
    conn.close()


def test_init_db_idempotent_and_creates_table(memory_conn: sqlite3.Connection) -> None:
    init_db(conn=memory_conn)
    columns = {
        row[1]
        for row in memory_conn.execute("PRAGMA table_info(submissions)").fetchall()
    }
    assert columns == {
        "id",
        "problem_id",
        "language",
        "source_code",
        "verdict",
        "failed_test_case",
        "error_message",
        "created_at",
        "started_judging_at",
        "judged_at",
    }


def test_init_db_enables_wal_mode(tmp_path: Path) -> None:
    db_path = tmp_path / "nested" / "minijudge.db"
    init_db(db_path)

    with sqlite3.connect(db_path) as conn:
        mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
    assert mode.lower() == "wal"


def test_save_and_get_submission(memory_conn: sqlite3.Connection) -> None:
    saved = save_submission(
        problem_id="1",
        language="cpp",
        source_code="int main() { return 0; }",
        conn=memory_conn,
    )

    assert saved["id"]
    assert saved["problem_id"] == "1"
    assert saved["language"] == "cpp"
    assert saved["source_code"] == "int main() { return 0; }"
    assert saved["verdict"] == Verdict.PENDING.value
    assert saved["failed_test_case"] is None
    assert saved["error_message"] is None
    assert saved["created_at"]
    assert saved["started_judging_at"] is None
    assert saved["judged_at"] is None

    fetched = get_submission(saved["id"], conn=memory_conn)
    assert fetched == saved
    assert get_submission("nonexistent-id", conn=memory_conn) is None

    with pytest.raises(ValueError):
        save_submission("1", "cpp", "int main() {}", verdict="Invalid", conn=memory_conn)


def test_parameterized_queries_prevent_sql_injection(memory_conn: sqlite3.Connection) -> None:
    malicious_code = "'); DROP TABLE submissions; --"
    malicious_problem = "1' OR '1'='1"

    saved = save_submission(
        problem_id=malicious_problem,
        language="cpp",
        source_code=malicious_code,
        conn=memory_conn,
    )

    fetched = get_submission(saved["id"], conn=memory_conn)
    assert fetched is not None
    assert fetched["source_code"] == malicious_code
    assert fetched["problem_id"] == malicious_problem
    assert get_submission("' OR '1'='1", conn=memory_conn) is None


def test_update_verdict(memory_conn: sqlite3.Connection) -> None:
    saved = save_submission("1", "cpp", "int main() { return 0; }", conn=memory_conn)

    updated = update_verdict(
        saved["id"],
        Verdict.WRONG_ANSWER,
        failed_test_case=2,
        error_message="Expected 30, got 31",
        conn=memory_conn,
    )
    assert updated is not None
    assert updated["verdict"] == Verdict.WRONG_ANSWER.value
    assert updated["failed_test_case"] == 2
    assert updated["error_message"] == "Expected 30, got 31"
    assert updated["judged_at"] is not None

    assert update_verdict("missing-id", Verdict.ACCEPTED, conn=memory_conn) is None


def test_list_submissions_ordered_newest_first_with_pagination(
    memory_conn: sqlite3.Connection,
) -> None:
    first = save_submission(
        "1",
        "cpp",
        "// 1",
        created_at="2026-12-10T10:00:00+00:00",
        conn=memory_conn,
    )
    second = save_submission(
        "2",
        "cpp",
        "// 2",
        created_at="2026-12-10T10:00:01+00:00",
        conn=memory_conn,
    )
    third = save_submission(
        "3",
        "cpp",
        "// 3",
        created_at="2026-12-10T10:00:02+00:00",
        conn=memory_conn,
    )

    all_rows = list_submissions(conn=memory_conn)
    assert [row["id"] for row in all_rows] == [third["id"], second["id"], first["id"]]

    page = list_submissions(limit=1, offset=1, conn=memory_conn)
    assert [row["id"] for row in page] == [second["id"]]

    with pytest.raises(ValueError, match="limit"):
        list_submissions(limit=-1, conn=memory_conn)
    with pytest.raises(ValueError, match="offset"):
        list_submissions(offset=-1, conn=memory_conn)


def test_claim_pending_submission_fifo_and_empty(memory_conn: sqlite3.Connection) -> None:
    assert claim_pending_submission(conn=memory_conn) is None

    oldest = save_submission(
        "1",
        "cpp",
        "// oldest",
        created_at="2026-12-10T10:00:00+00:00",
        conn=memory_conn,
    )
    newer = save_submission(
        "2",
        "cpp",
        "// newer",
        created_at="2026-12-10T10:00:01+00:00",
        conn=memory_conn,
    )

    claimed_first = claim_pending_submission(conn=memory_conn)
    assert claimed_first is not None
    assert claimed_first["id"] == oldest["id"]
    assert claimed_first["verdict"] == Verdict.JUDGING.value
    assert claimed_first["started_judging_at"] is not None

    claimed_second = claim_pending_submission(conn=memory_conn)
    assert claimed_second is not None
    assert claimed_second["id"] == newer["id"]
    assert claimed_second["verdict"] == Verdict.JUDGING.value

    assert claim_pending_submission(conn=memory_conn) is None


def test_persistence_across_connections(tmp_path: Path) -> None:
    db_path = tmp_path / "persistent.db"
    init_db(db_path)

    saved = save_submission("1", "cpp", "int main() {}", db_path=db_path)
    fetched = get_submission(saved["id"], db_path=db_path)

    assert fetched is not None
    assert fetched["id"] == saved["id"]
    assert fetched["source_code"] == "int main() {}"


def test_claim_pending_submission_is_atomic_under_concurrency(tmp_path: Path) -> None:
    db_path = tmp_path / "concurrent.db"
    init_db(db_path)

    created_ids = {
        save_submission(
            "1",
            "cpp",
            f"// sub {idx}",
            created_at=f"2026-12-10T10:00:0{idx}+00:00",
            db_path=db_path,
        )["id"]
        for idx in range(3)
    }

    worker_count = 6
    barrier = threading.Barrier(worker_count)

    def worker_claim() -> str | None:
        barrier.wait()
        claimed = claim_pending_submission(db_path=db_path)
        return claimed["id"] if claimed is not None else None

    with ThreadPoolExecutor(max_workers=worker_count) as pool:
        results = list(pool.map(lambda _: worker_claim(), range(worker_count)))

    claimed_ids = [item for item in results if item is not None]
    assert len(claimed_ids) == 3
    assert set(claimed_ids) == created_ids
    assert results.count(None) == worker_count - 3
