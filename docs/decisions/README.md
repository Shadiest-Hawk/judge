# Architecture Decision Records

This directory records the significant technical decisions made for MiniJudge, why they were chosen, what alternatives were rejected, and what consequences follow.

## Convention

- **Location & naming:** `docs/decisions/NNN-short-title.md` with sequential 3-digit numbering (`001`, `002`, ...).
- **Lifecycle:** `Proposed` → `Accepted` → (`Superseded by ADR-NNN` or `Deprecated`).
- **Immutability:** Never delete or rewrite historical ADRs. When a decision changes (for example, replacing the Level 1 JSON store with Level 4 SQLite), create a new ADR or update the status header of the old one to `Superseded by ADR-NNN` with a dated note.

## Index

| ADR | Title | Status | Implemented? |
|---|---|---|---|
| [ADR-001](001-fastapi-and-pydantic-for-api.md) | Use FastAPI and Pydantic for the HTTP API | Accepted | Yes (`app/main.py`) |
| [ADR-002](002-temporary-json-store-before-sqlite.md) | Use a Temporary JSON-Backed Dict Store Before SQLite | Superseded by [ADR-004](004-sqlite-with-raw-sql-for-persistence.md) | No (`app/store.py` retired in Level 4) |
| [ADR-003](003-standalone-cpp-judge-and-host-execution-boundary.md) | Build Standalone C++17 Judging Module and Enforce Host-Execution Boundary | Accepted | Yes (`app/judge.py`, `app/problems.py`) |
| [ADR-004](004-sqlite-with-raw-sql-for-persistence.md) | Use SQLite with Raw SQL Instead of PostgreSQL or an ORM | Accepted | Yes (`app/database.py`) |
| [ADR-005](005-docker-sandbox-and-polling-worker.md) | Use Single-Container Docker Sandbox and Separate Polling Worker | Accepted | Planned (Levels 6–7) |
| [ADR-006](006-storage-only-submission-management-api.md) | Storage-Only Submission Management API | Accepted | Yes (`app/main.py`) |
