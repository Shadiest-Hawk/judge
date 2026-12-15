from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.database import init_db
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
