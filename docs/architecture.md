# MiniJudge Architecture

This document describes what is **currently implemented** in MiniJudge (Levels 0–5) and how it evolves into the **target architecture** (Levels 6–9). The detailed learning roadmap is maintained privately.

## 1. Current Architecture (Levels 0–5)

Right now, the HTTP API and the C++17 judge are intentionally **disconnected**:

```mermaid
flowchart LR
    subgraph HTTP["HTTP API & Persistence (Levels 0–1, 4–5)"]
        Main["app/main.py<br/>FastAPI routes"] --> Schemas["app/schemas.py<br/>Pydantic API schemas"]
        Main --> DB["app/database.py<br/>sqlite3 + WAL mode"]
        DB --> Model["app/model.py<br/>Verdict enum"]
        Main --> ProblemsAPI["GET /problems<br/>public metadata and inputs"]
    end

    subgraph Judge["Standalone Judge (Level 3 — Trusted Programs Only)"]
        Tests["tests/test_judge.py"] --> JudgeMod["app/judge.py<br/>judge_submission()"]
        JudgeMod --> Problems["app/problems.py<br/>PROBLEMS catalogue"]
        JudgeMod --> HostGPP["g++ -std=c++17 &<br/>temp binary on host"]
    end
```

### Implemented Modules

| Module | Responsibility | Notes / Constraints |
|---|---|---|
| [app/main.py](../app/main.py) | FastAPI app (`GET /`, `GET /health`, problem catalogue and submission routes), lifespan DB init, response mapping | Problem responses omit expected outputs; submission listing supports limit/offset; `POST /submissions` returns `201 Created` and never executes submitted code |
| [app/schemas.py](../app/schemas.py) | Pydantic request and response schemas for problem and submission endpoints | Defines the public HTTP contract separately from route handlers and judge domain types |
| [app/model.py](../app/model.py) | `Verdict` string enum (`Pending`, `Judging`, `Accepted`, `Wrong Answer`, `Compile Error`, `Runtime Error`, `Time Limit Exceeded`, `Output Limit Exceeded`) | Shared verdict vocabulary across persistence and judge |
| [app/database.py](../app/database.py) | SQLite persistence (`init_db`, `save_submission`, `get_submission`, `update_verdict`, `list_submissions`, `claim_pending_submission`) | Raw parameterized SQL, WAL mode (`PRAGMA journal_mode=WAL`), and `BEGIN IMMEDIATE` atomic claiming ([ADR-004](decisions/004-sqlite-with-raw-sql-for-persistence.md)); supersedes `app/store.py` |
| [app/problems.py](../app/problems.py) | Immutable `TestCase` and `Problem` dataclasses (`"1"` A+B Problem, `"2"` Hello World, `"3"` Sum of Array) | Hardcoded in-memory dictionary (`PROBLEMS`); HTTP responses expose metadata and inputs only |
| [app/judge.py](../app/judge.py) | `judge_submission()`, `normalize_output()`, `JudgeResult`, `TestCaseResult` | Compiles once (`30s` compile timeout), stops on first non-`Accepted` case, uses `TemporaryDirectory`. **Trusted programs only** ([ADR-003](decisions/003-standalone-cpp-judge-and-host-execution-boundary.md)) |

### Current Judge Verdict Flow (`app/judge.py`)

```mermaid
flowchart TD
    Start["judge_submission(source_code, problem, time_limit=5.0)"] --> Validate{"time_limit > 0?"}
    Validate -- No --> Err["raise ValueError"]
    Validate -- Yes --> Tmp["Create TemporaryDirectory"]
    Tmp --> Compile["_compile_cpp(): g++ -std=c++17 (timeout 30s)"]
    Compile -- "Timeout or returncode != 0" --> CE["Return Verdict.COMPILE_ERROR"]
    Compile -- "returncode == 0" --> Loop["For each TestCase (1..N)"]
    Loop --> Run["_run_test_case() with stdin & time_limit"]
    Run -- "TimeoutExpired" --> TLE["Return TIME_LIMIT_EXCEEDED (failed_test_case=idx)"]
    Run -- "returncode != 0" --> RE["Return RUNTIME_ERROR (failed_test_case=idx)"]
    Run -- "normalize_output mismatch" --> WA["Return WRONG_ANSWER (failed_test_case=idx)"]
    Run -- "Match" --> Next{"More test cases?"}
    Next -- Yes --> Loop
    Next -- No --> AC["Return Verdict.ACCEPTED"]
```

Note: `Verdict.OUTPUT_LIMIT_EXCEEDED` is defined in `app/model.py`, while bounded stdout/stderr enforcement is deferred until Level 6 (`run_in_sandbox()`).

---

## 2. Target Architecture (Levels 6–9)

As Levels 6–8 are implemented, the API and judge will connect through SQLite and Docker:

```mermaid
flowchart LR
    Client -->|POST /submissions| API["app/main.py (FastAPI)"]
    API -->|INSERT PENDING| DB[("SQLite DB (WAL mode)")]
    Client -->|GET /submissions/id| API
    API -->|SELECT| DB
    Worker["app/worker.py (Separate OS Process)"] -->|BEGIN IMMEDIATE claim| DB
    Worker -->|UPDATE verdict| DB
    Worker --> Judge["app/judge.py (MINIJUDGE_USE_SANDBOX=true)"]
    Judge -->|"docker run --network none --read-only ..."| Sandbox["minijudge-sandbox container"]
```

Completed and planned milestones:
- **Level 4 (SQLite — Completed):** Added `app/database.py`, retired `app/store.py`, marked [ADR-002](decisions/002-temporary-json-store-before-sqlite.md) as superseded by [ADR-004](decisions/004-sqlite-with-raw-sql-for-persistence.md).
- **Level 5 (Submission Management API — Completed):** Added `GET /problems`, `GET /problems/{id}` (hiding `expected_output`), pagination on `GET /submissions`, and Pydantic response models. See [ADR-006](decisions/006-storage-only-submission-management-api.md).
- **Level 6 (Docker Sandbox):** Add `sandbox/Dockerfile`, `sandbox/judge-run.sh`, `run_in_sandbox()` with `MINIJUDGE_USE_SANDBOX`, and `tests/test_sandbox.py` (including `OUTPUT_LIMIT_EXCEEDED`). Update security section and [ADR-005](decisions/005-docker-sandbox-and-polling-worker.md) implementation status.
- **Level 7 (Worker Process):** Add `app/worker.py` and `Makefile`; change `POST /submissions` to `202 Accepted`. Update README quick start, API status codes, and architecture diagram.
- **Level 8 (Recovery, Logging, Benchmark):** Add `INTERNAL_ERROR` recovery for stuck `JUDGING` rows, structured logging, and `scripts/benchmark.py`. Record measured benchmark numbers in `README.md`.
