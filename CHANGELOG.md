# Changelog

All notable changes to MiniJudge are documented in this file.

## [Unreleased]

### Added
- SQLite persistence module in `app/database.py` (`init_db`, `save_submission`, `get_submission`, `update_verdict`, `list_submissions`, `claim_pending_submission`, `get_db_path`) using raw parameterized SQL, WAL mode (`PRAGMA journal_mode=WAL`), and `BEGIN IMMEDIATE` atomic row claiming.
- `Verdict.JUDGING` lifecycle state in `app/model.py`.
- SQLite unit and concurrency tests in `tests/test_database.py` (in-memory `:memory:` tests, WAL mode check, SQL injection resistance, and concurrent atomic claim verification).
- Standalone C++17 judging module in `app/judge.py` (`judge_submission`, `normalize_output`, `JudgeResult`, `TestCaseResult`) supporting `Accepted`, `Wrong Answer`, `Compile Error`, `Runtime Error`, and `Time Limit Exceeded` verdicts for trusted local programs.
- Hardcoded problem catalogue in `app/problems.py` (`"1"` A+B Problem, `"2"` Hello World, `"3"` Sum of Array) with `Problem` and `TestCase` dataclasses.
- Standalone judge test suite in `tests/test_judge.py` covering all implemented verdicts, line-based output normalization, stop-on-first-failure behavior, and temporary directory cleanup.
- Project documentation: `README.md`, `CHANGELOG.md`, `AGENTS.md`, `docs/architecture.md`, and Architecture Decision Records in `docs/decisions/`.
- Inline docstrings across `app/main.py`, `app/model.py`, and `app/store.py`.

### Changed
- Updated `app/main.py` and `tests/test_main.py` to persist submissions in SQLite (`app/database.py`) with FastAPI lifespan initialization and `MINIJUDGE_DB_PATH` configuration.
- Marked ADR-002 as superseded by ADR-004 (`docs/decisions/`).
- Updated `app/store.py` to use `datetime.now(UTC)` instead of `datetime.now(timezone.utc)`.
- Updated `.gitignore` to ignore SQLite database files (`*.db`, `*.db-wal`, `*.db-shm`) and scratch learning scripts (`experiment/`).

### Removed
- Retired temporary JSON-backed store `app/store.py`.

## [0.1.0] - 2026-12-06

### Added
- FastAPI application (`app/main.py`) with `GET /`, `GET /health`, `POST /submissions` (201 Created), `GET /submissions`, and `GET /submissions/{submission_id}` (404 when missing).
- `SubmissionRequest` Pydantic validation requiring `language`, non-empty `source_code`, and `problem_id`.
- `Verdict` string enum (`app/model.py`) and temporary JSON-backed submission store (`app/store.py` persisting to `app/submissions.json`).
- API integration tests in `tests/test_main.py`.
- Project roadmap (`plan.md`), initial mentor specification (`prompt.md`), and locally installed agent skills (`.agents/skills/`).
