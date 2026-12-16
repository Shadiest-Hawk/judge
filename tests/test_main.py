from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.database import claim_pending_submission, init_db, save_submission, update_verdict
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point the API at a fresh per-test SQLite database file."""
    db_path = tmp_path / "test_minijudge.db"
    monkeypatch.setenv("MINIJUDGE_DB_PATH", str(db_path))
    init_db(db_path)
    return db_path


def test_root() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "MiniJudge is running!"}


def test_health_check() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_problems_returns_public_metadata() -> None:
    response = client.get("/problems")

    assert response.status_code == 200
    assert response.json() == [
        {"problem_id": "1", "title": "A+B Problem"},
        {"problem_id": "2", "title": "Hello World"},
        {"problem_id": "3", "title": "Sum of Array"},
    ]


def test_problem_detail_hides_expected_outputs() -> None:
    response = client.get("/problems/1")

    assert response.status_code == 200
    body = response.json()
    assert body["problem_id"] == "1"
    assert body["title"] == "A+B Problem"
    assert body["test_cases"][0] == {"input_data": "1 2\n"}
    assert all("expected_output" not in test_case for test_case in body["test_cases"])


def test_get_nonexistent_problem() -> None:
    response = client.get("/problems/nonexistent")

    assert response.status_code == 404
    assert response.json()["detail"] == "Problem not found"


def test_valid_submission() -> None:
    response = client.post(
        "/submissions",
        json={
            "language": "cpp",
            "source_code": "int main() { return 0; }",
            "problem_id": "001",
        },
    )

    assert response.status_code == 201
    assert response.json()["language"] == "cpp"
    assert response.json()["verdict"] == "Pending"


def test_empty_source_code() -> None:
    response = client.post(
        "/submissions",
        json={
            "language": "cpp",
            "source_code": "",
        },
    )

    assert response.status_code == 422


def test_missing_problem_id() -> None:
    response = client.post(
        "/submissions",
        json={
            "language": "cpp",
            "source_code": "int main() { return 0; }",
        },
    )

    assert response.status_code == 422


def test_missing_language() -> None:
    response = client.post(
        "/submissions",
        json={
            "source_code": "int main() { return 0; }",
            "problem_id": "001",
        },
    )

    assert response.status_code == 422


def test_list_submissions() -> None:
    client.post(
        "/submissions",
        json={
            "language": "cpp",
            "source_code": "int main() { return 0; }",
            "problem_id": "001",
        },
    )

    response = client.get("/submissions")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["problem_id"] == "001"


def test_get_existing_submission() -> None:
    created = client.post(
        "/submissions",
        json={
            "language": "cpp",
            "source_code": "int main() { return 0; }",
            "problem_id": "001",
        },
    )

    submission_id = created.json()["submission_id"]

    response = client.get(f"/submissions/{submission_id}")

    assert response.status_code == 200
    assert response.json()["submission_id"] == submission_id
    assert response.json()["verdict"] == "Pending"


def test_get_nonexistent_submission() -> None:
    response = client.get("/submissions/nonexistent-id")

    assert response.status_code == 404
    assert response.json()["detail"] == "Submission not found"


def test_create_submission_returns_201() -> None:
    response = client.post(
        "/submissions",
        json={
            "language": "cpp",
            "source_code": "int main() { return 0; }",
            "problem_id": "123",
        },
    )

    assert response.status_code == 201
    assert "submission_id" in response.json()


def test_submissions_persist_across_client_restarts() -> None:
    with TestClient(app) as first_client:
        created = first_client.post(
            "/submissions",
            json={
                "language": "cpp",
                "source_code": "int main() { return 0; }",
                "problem_id": "1",
            },
        )
        assert created.status_code == 201
        submission_id = created.json()["submission_id"]

    with TestClient(app) as second_client:
        fetched = second_client.get(f"/submissions/{submission_id}")
        assert fetched.status_code == 200
        assert fetched.json()["submission_id"] == submission_id
        assert fetched.json()["verdict"] == "Pending"


def test_fresh_startup_initializes_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = tmp_path / "fresh_startup.db"
    monkeypatch.setenv("MINIJUDGE_DB_PATH", str(db_path))
    assert not db_path.exists()

    with TestClient(app) as startup_client:
        assert db_path.is_file()
        response = startup_client.post(
            "/submissions",
            json={
                "language": "cpp",
                "source_code": "int main() { return 0; }",
                "problem_id": "1",
            },
        )

    assert response.status_code == 201


def test_api_reflects_judging_state_written_by_separate_connections(isolated_db: Path) -> None:
    payload = {"language": "cpp", "source_code": "// stored only: café\n", "problem_id": "001"}
    created = client.post("/submissions", json=payload)
    assert created.status_code == 201
    pending = created.json()
    submission_id = pending["submission_id"]
    assert pending == {
        **payload,
        "submission_id": submission_id,
        "verdict": "Pending",
        "failed_test_case": None,
        "error_message": None,
        "created_at": pending["created_at"],
        "started_judging_at": None,
        "judged_at": None,
    }
    assert pending["created_at"]

    claimed = claim_pending_submission(db_path=isolated_db)
    assert claimed is not None
    assert claimed["id"] == submission_id
    assert claimed["started_judging_at"]
    judging = {
        **pending,
        "verdict": "Judging",
        "started_judging_at": claimed["started_judging_at"],
    }
    detail = client.get(f"/submissions/{submission_id}")
    assert detail.status_code == 200
    assert detail.json() == judging

    updated = update_verdict(
        submission_id, "Wrong Answer", 2, "Expected 30, got 31", db_path=isolated_db
    )
    assert updated is not None
    assert updated["judged_at"]
    finished = {
        **judging,
        "verdict": "Wrong Answer",
        "failed_test_case": 2,
        "error_message": "Expected 30, got 31",
        "judged_at": updated["judged_at"],
    }
    listing = client.get("/submissions")
    assert listing.status_code == 200
    assert listing.json() == [finished]


def test_api_lists_submissions_by_creation_time(isolated_db: Path) -> None:
    empty = client.get("/submissions")
    assert empty.status_code == 200
    assert empty.json() == []

    # Insert out of chronological order so creation order cannot pass this check.
    for submission_id, created_at in (
        ("newer", "2026-12-10T10:00:01+00:00"),
        ("older", "2026-12-10T10:00:00+00:00"),
    ):
        save_submission(
            "1",
            "cpp",
            "// stored",
            submission_id=submission_id,
            created_at=created_at,
            db_path=isolated_db,
        )

    response = client.get("/submissions")
    assert response.status_code == 200
    assert [row["submission_id"] for row in response.json()] == ["newer", "older"]


def test_list_submissions_supports_limit_and_offset() -> None:
    created_ids = []
    for index in range(3):
        response = client.post(
            "/submissions",
            json={
                "language": "cpp",
                "source_code": f"// submission {index}",
                "problem_id": "1",
            },
        )
        assert response.status_code == 201
        created_ids.append(response.json()["submission_id"])

    page = client.get("/submissions", params={"limit": 1, "offset": 1})

    assert page.status_code == 200
    assert [row["submission_id"] for row in page.json()] == [created_ids[-2]]


def test_list_submissions_accepts_max_sqlite_offset() -> None:
    response = client.get("/submissions", params={"offset": 9_223_372_036_854_775_807})

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize(
    ("params", "invalid_value"),
    [
        ({"limit": 0}, "zero limit"),
        ({"limit": 101}, "limit over maximum"),
        ({"offset": -1}, "negative offset"),
        ({"offset": 9_223_372_036_854_775_808}, "offset over signed 64-bit max"),
    ],
    ids=[
        "zero-limit",
        "limit-over-maximum",
        "negative-offset",
        "offset-over-max-sqlite-int",
    ],
)
def test_list_submissions_rejects_invalid_pagination(
    params: dict[str, int], invalid_value: str
) -> None:
    response = client.get("/submissions", params=params)

    assert response.status_code == 422, invalid_value
