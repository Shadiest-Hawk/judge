from fastapi.testclient import TestClient

from app.main import app
from app.store import submissions

client = TestClient(app)

import pytest

# A fixture is a function that pytest can execute as part of preparing a test.
# autouse = True tells pytest to run the fixture automatically for each applicable test in its scope,
# even when the test doesn't explicitly request it.
@pytest.fixture(autouse=True)
def clear_submissions():
    submissions.clear()

def test_root():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "MiniJudge is running!"}


def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_valid_submission():
    response = client.post(
        "/submissions",
        json={
            "language": "cpp",
            "source_code": "int main() { return 0; }",
            "problem_id": "001"
        },
    )

    assert response.status_code == 201
    assert response.json()["language"] == "cpp"


def test_empty_source_code():
    response = client.post(
        "/submissions",
        json={
            "language": "cpp",
            "source_code": "",
        },
    )

    assert response.status_code == 422


def test_missing_problem_id():
    response = client.post(
        "/submissions",
        json={
            "language": "cpp",
            "source_code": "int main() { return 0; }",
        },
    )

    assert response.status_code == 422


def test_missing_language():
    response = client.post(
        "/submissions",
        json={
            "source_code": "int main() { return 0; }",
            "problem_id": "001"
        },
    )

    assert response.status_code == 422


def test_list_submissions():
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
    assert len(response.json()) >= 1
    assert response.json()[-1]["problem_id"] == "001"


def test_get_existing_submission():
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


def test_get_nonexistent_submission():
    response = client.get("/submissions/nonexistent-id")

    assert response.status_code == 404
    assert response.json()["detail"] == "Submission not found"


def test_create_submission_returns_201():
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