# ADR-001: Use FastAPI and Pydantic for the HTTP API

## Status
Accepted

## Date
2026-11-23

## Context
MiniJudge needs a Python HTTP API that:
- Accepts C++ source code submissions, validates required fields, and returns structured JSON responses.
- Minimizes boilerplate so the project focuses on backend fundamentals (HTTP, persistence, processes, sandboxing, workers) rather than framework configuration.
- Generates interactive API documentation (`/docs`) for manual testing and demos.
- Works cleanly with `pytest` via an in-process test client (`httpx` / `TestClient`).

## Decision
Use **FastAPI** served by **Uvicorn**, with **Pydantic** models for request validation (and response schemas as the API expands in Level 5).

## Alternatives Considered

### Flask
- Pros: Minimal and widely understood micro-framework.
- Cons: Requires manual integration or extra libraries for request/response schema validation and OpenAPI documentation generation.
- Rejected: FastAPI provides Pydantic validation and OpenAPI `/docs` out of the box.

### Django + Django REST Framework
- Pros: Batteries-included (ORM, admin, auth, migrations).
- Cons: Heavy project structure and built-in ORM abstractions hide SQL and database fundamentals that the project's learning roadmap intentionally teaches directly.
- Rejected: Too much framework magic for a learning-focused project where raw SQL and explicit process separation are core goals.

## Consequences
- Request payloads (such as `SubmissionRequest` in `app/main.py`) are validated automatically before endpoint code runs, returning HTTP `422` on schema errors.
- FastAPI serves OpenAPI docs at `/docs` with no extra setup.
- All endpoints can be tested synchronously with `fastapi.testclient.TestClient` and `httpx` in `tests/test_main.py`.
- Note: `starlette.testclient` currently logs a deprecation warning about `httpx` vs `httpx2`, which is tracked as a dependency detail rather than an architectural issue.
