# MiniJudge

MiniJudge is an incremental backend engineering project for building a C++17 programming judge with a FastAPI HTTP API, persistent submission tracking, isolated container execution, and an asynchronous worker process.

## Current Status

MiniJudge is being built in levels. Currently, **Levels 0–5** are implemented (API skeleton, SQLite submission persistence, standalone C++17 judge module for trusted test programs, and the storage-only management API), while **Levels 6–9** (Docker sandbox isolation, polling worker, error recovery, and benchmarking) are planned. The detailed learning roadmap and original project prompt are maintained privately and are not part of this repository.

| Level | Scope | Status | Key Files |
|---|---|---|---|
| **0** | FastAPI app, Pydantic validation, `/submissions` endpoints | Done | [app/main.py](app/main.py) |
| **1** | `Verdict` enum, UUIDs, temporary submission store (superseded by Level 4) | Done | [app/model.py](app/model.py) |
| **2** | `subprocess` compilation, stdin/stdout, timeouts, exit codes | Done | Local scratch experiments (`experiment/`, gitignored) |
| **3** | Standalone C++17 judging module & problem catalogue | Done | [app/judge.py](app/judge.py), [app/problems.py](app/problems.py), [tests/test_judge.py](tests/test_judge.py) |
| **4** | SQLite persistence (`sqlite3`, raw SQL, WAL, atomic claim) | Done | [app/database.py](app/database.py), [tests/test_database.py](tests/test_database.py) |
| **5** | Storage-only Submission Management API (`/problems`, pagination, response models) | Done | [app/main.py](app/main.py), [app/schemas.py](app/schemas.py), [app/problems.py](app/problems.py) |
| **6** | Docker sandbox isolation (`minijudge-sandbox`) | Planned | — |
| **7** | Separate polling worker process (first isolated user-code execution) | Planned | — |
| **8** | Worker recovery, structured logging, benchmarking | Planned | — |
| **9** | Final polish, benchmark results, interview readiness | Planned | — |

## Security Model and Current Boundary

> [!WARNING]
> **The API does not execute submitted code.** `app/main.py` only validates and stores submissions with verdict `Pending`. `app/judge.py` compiles and runs C++ code directly on the host machine and is **strictly for trusted test programs** in `tests/test_judge.py`. User-submitted code must not be routed to the judge until Level 6 Docker isolation and the Level 7 worker are implemented.

Planned isolation model (Levels 6–7):
- Untrusted submissions will compile and run inside a single ephemeral `docker run` container with `--network none`, `--read-only` root filesystem, a bounded `/tmp` `tmpfs`, `--user judge`, `--cap-drop ALL`, `--security-opt no-new-privileges=true`, and CPU, memory, PID, and output byte limits.
- **Limitations:** Docker containers with restrictive flags provide useful isolation for a portfolio demonstration, but containers share the host kernel. They are not a guarantee of safety for a public multi-tenant judge or equivalent to a VM, gVisor, or nsjail.

## Quick Start

### Prerequisites

- Python `>=3.11` (project pins `3.11` in `.python-version`)
- [`uv`](https://docs.astral.sh/uv/) for dependency and virtualenv management
- `g++` supporting `-std=c++17` (tested with `g++ 15.2`) for running the Level 3 judge tests

### Setup and Run

1. Install dependencies:
   ```bash
   uv sync
   ```
2. Start the development API server:
   ```bash
   uv run uvicorn app.main:app --reload
   ```
3. Open the interactive OpenAPI documentation at `http://localhost:8000/docs`.
4. Run the test suite:
   ```bash
   uv run pytest -v
   ```

### Try the API with `curl`

```bash
# Health check
curl http://localhost:8000/health

# Create a submission (stored with verdict "Pending", not executed)
curl -X POST http://localhost:8000/submissions \
  -H "Content-Type: application/json" \
  -d '{"language": "cpp", "source_code": "int main() { return 0; }", "problem_id": "1"}'

# List stored submissions (first page; use limit and offset to paginate)
curl 'http://localhost:8000/submissions?limit=20&offset=0'

# List available problems and fetch public problem details
curl http://localhost:8000/problems
curl http://localhost:8000/problems/1

# Fetch a single submission by UUID
curl http://localhost:8000/submissions/<submission_id>
```

## Commands

| Command | Description |
|---|---|
| `uv sync` | Create/update `.venv` from `uv.lock` |
| `uv run uvicorn app.main:app --reload` | Start FastAPI server with auto-reload |
| `uv run pytest -v` | Run all API and standalone judge tests |

## API Reference (Current)

| Method | Path | Success Status | Description |
|---|---|---|---|
| `GET` | `/` | `200 OK` | Root greeting (`{"message": "MiniJudge is running!"}`) |
| `GET` | `/health` | `200 OK` | Liveness check (`{"status": "ok"}`) |
| `GET` | `/problems` | `200 OK` | List available problem IDs and titles |
| `GET` | `/problems/{problem_id}` | `200 OK` / `404` | Return problem metadata and test inputs; expected outputs are never exposed |
| `POST` | `/submissions` | `201 Created` | Validate `SubmissionRequest` (`language`, non-empty `source_code`, `problem_id`), assign UUID, store with verdict `Pending` |
| `GET` | `/submissions` | `200 OK` | Return stored submissions ordered newest first (`created_at DESC`); accepts `limit` (1–100, default 50) and `offset` (default 0) |
| `GET` | `/submissions/{submission_id}` | `200 OK` / `404` | Return submission by ID or `404 Not Found` |

`Verdict` enum values defined in [app/model.py](app/model.py): `Pending`, `Judging`, `Accepted`, `Wrong Answer`, `Compile Error`, `Runtime Error`, `Time Limit Exceeded`, `Output Limit Exceeded`.

By default, the SQLite database is stored at `app/minijudge.db` (configurable via `MINIJUDGE_DB_PATH`).

## Architecture

### Current Structure (Levels 0–5)

```mermaid
flowchart LR
    Client -->|HTTP JSON| API["app/main.py (FastAPI)"]
    API -->|Raw parameterized SQL| DB[("app/database.py (SQLite WAL)")]
    API -->|problem metadata and inputs| Problems["app/problems.py (catalogue)"]
    Tests["tests/test_judge.py"] --> Judge["app/judge.py (g++ + subprocess, trusted only)"]
    Judge --> Problems["app/problems.py (hardcoded test cases)"]
```

- [app/main.py](app/main.py) — FastAPI routes, lifespan DB initialization, and response mapping. Problem detail responses expose test inputs but filter expected outputs.
- [app/schemas.py](app/schemas.py) — Pydantic request and response models for the public HTTP API.
- [app/model.py](app/model.py) — `Verdict` string enum shared across API persistence and the judge.
- [app/database.py](app/database.py) — SQLite persistence using raw parameterized SQL, WAL mode, `list_submissions()`, `update_verdict()`, and `BEGIN IMMEDIATE` atomic `claim_pending_submission()`.
- [app/problems.py](app/problems.py) — Hardcoded `Problem` and `TestCase` definitions (`"1"` A+B Problem, `"2"` Hello World, `"3"` Sum of Array).
- [app/judge.py](app/judge.py) — Standalone C++17 compiler/runner (`judge_submission`, `normalize_output`) using `tempfile.TemporaryDirectory` and `subprocess.run`.
- [tests/test_main.py](tests/test_main.py) — FastAPI `TestClient` tests for API endpoints, validation, and restart persistence.
- [tests/test_database.py](tests/test_database.py) — Unit and concurrency tests for SQLite schema, WAL mode, SQL injection resistance, and atomic claiming.
- [tests/test_judge.py](tests/test_judge.py) — Unit/integration tests for `judge_submission`, `normalize_output`, and temp directory cleanup.

See [docs/architecture.md](docs/architecture.md) for the target architecture (Levels 6–9) and module contracts.

## Architecture Decision Records

Significant design choices and postponed technologies are documented in [docs/decisions/](docs/decisions/README.md):

- [ADR-001: FastAPI and Pydantic for the HTTP API](docs/decisions/001-fastapi-and-pydantic-for-api.md)
- [ADR-002: Temporary JSON-Backed Dictionary Store Before SQLite](docs/decisions/002-temporary-json-store-before-sqlite.md) *(Superseded by ADR-004)*
- [ADR-003: Standalone C++17 Judging Module and Host-Execution Boundary](docs/decisions/003-standalone-cpp-judge-and-host-execution-boundary.md)
- [ADR-004: SQLite with Raw SQL Instead of PostgreSQL or an ORM](docs/decisions/004-sqlite-with-raw-sql-for-persistence.md)
- [ADR-005: Docker Container Sandbox and Separate Polling Worker](docs/decisions/005-docker-sandbox-and-polling-worker.md)
- [ADR-006: Storage-Only Submission Management API](docs/decisions/006-storage-only-submission-management-api.md)

## Documentation Maintenance

When completing a project level, update:
1. This `README.md` (status table, commands, API endpoints, and security boundary).
2. [docs/architecture.md](docs/architecture.md) (implemented vs. planned data flow and module boundaries).
3. [docs/decisions/](docs/decisions/README.md) (mark superseded ADRs such as ADR-002 when SQLite lands, and add new ADRs for schema, sandbox flags, or worker changes).
4. [CHANGELOG.md](CHANGELOG.md) (append a dated entry describing what shipped and why).
5. [AGENTS.md](AGENTS.md) (keep project conventions and verification steps accurate). Contributor guidance belongs in the repository so contributors and coding agents follow the same safety and documentation rules.

Keep [CHANGELOG.md](CHANGELOG.md) in the repository as the public record of shipped changes. It helps contributors and users understand what changed between project milestones.

## Agent Skills

Workflow skills are tracked in `.agents/skills/` (with `.claude/skills/` symlinks and `skills-lock.json`). Package-provided skills such as `.agents/skills/fastapi` and `.agents/skills/library-skills/` are local tooling managed by the Library Skills tool and are ignored by Git; they are not installed by `uv` itself. Install or refresh package skills with `uvx library-skills` after setting up project dependencies. None of the agent skills are required to run MiniJudge.

`skills-lock.json` is committed on purpose: it records the exact source repository, commit, and content hash for every project skill, so the same skill versions can be restored on any machine instead of drifting to whatever is latest upstream. The skill files under `.agents/skills/` are committed too, so a fresh clone works without running anything; use the lock file to restore or repair a local copy, and commit the updated lock file together with `.agents/skills/` after an update:

```bash
# Restore/repair project skills from skills-lock.json and link them for your agents
npx skills install --agent antigravity antigravity-cli codex opencode claude-code

# List project skills and their tracked status
npx skills list

# Update project skills to newer versions (then commit skills-lock.json + .agents/skills/)
npx skills update -p
```
