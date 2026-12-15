# ADR-002: Use a Temporary JSON-Backed Dict Store Before SQLite

## Status
Superseded by [ADR-004](004-sqlite-with-raw-sql-for-persistence.md) (2026-12-10: `app/store.py` retired in Level 4 and replaced by SQLite in `app/database.py`)

## Date
2026-11-23

## Context
During Level 1 of the private learning roadmap, the API needs a simple way to assign UUIDs to submissions, track an initial `Verdict.PENDING` status, and retrieve submissions by ID via `GET /submissions/{submission_id}`. At this stage, relational databases and SQL have not been introduced yet, because the roadmap sequences OS processes and standalone judging (Levels 2–3) before SQL persistence (Level 4).

At the same time, keeping a purely volatile in-memory dict makes manual restarts lose test submissions during local API exploration.

## Decision
Implement a temporary dictionary store in `app/store.py` keyed by UUID string (`submission_id`), backed by a local JSON file (`app/submissions.json`, gitignored) loaded at module import time and rewritten on `create_submission()`.

## Alternatives Considered

### Pure in-memory `dict` with no file backing
- Pros: Simpler; matches the minimal Level 1 exercise in the learning roadmap.
- Cons: Every server reload (`uvicorn --reload`) wipes all submissions.
- Rejected: JSON persistence preserves submissions across manual dev restarts while keeping the API surface identical to an in-memory dict.

### Jumping straight to SQLite or PostgreSQL in Level 1
- Pros: Avoids temporary storage code.
- Cons: Violates the deliberate sequencing in the learning roadmap and original prompt, which defer SQL, transactions, and atomic locking until Level 4.
- Rejected: Introducing a database before understanding HTTP validation and process execution creates unnecessary cognitive load.

## Consequences
- **No concurrency safety:** `save_submissions()` rewrites the entire JSON file and `submissions` is loaded once at import time (`app/store.py`). Two concurrent processes (such as an API server and a separate worker) cannot safely share `app/submissions.json`.
- **Single-process limit:** This store is strictly a temporary bridge for Levels 1–3 and must be replaced by SQLite (`app/database.py`) in Level 4 before a separate worker process is introduced.
- **Test isolation:** `tests/test_main.py` clears `submissions` in memory before each test, though calling `create_submission()` during tests still writes to `app/submissions.json`.
