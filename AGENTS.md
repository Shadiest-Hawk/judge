# MiniJudge Agent and Contributor Guidelines

This repository follows a private incremental learning roadmap. The roadmap and original project prompt are intentionally kept outside the public repository.

## Non-Negotiable Constraints

1. **Never execute untrusted user-submitted code on the host.**
   - `app/main.py` must only validate and store submissions until Docker isolation (Level 6) and the separate worker process (Level 7) are in place.
   - `app/judge.py` currently executes `g++` and compiled binaries directly on the host and is strictly for trusted test programs in `tests/test_judge.py`.
2. **Follow the level progression.** Do not jump ahead to SQLite, Docker, Redis, PostgreSQL, or an ORM before the corresponding level in the private roadmap.
3. **Use `uv` for Python execution and tests:**
   - Run tests: `uv run pytest -v`
   - Run dev server: `uv run uvicorn app.main:app --reload`
4. **Keep the private roadmap and original prompt intact** unless the user explicitly asks to revise them.

## Documentation Maintenance Rules

Keep project documentation synchronized with code changes at every project milestone:

- **Status honesty:** Clearly separate what is currently implemented from what is planned. Never document a planned component (SQLite, Docker sandbox, worker, benchmark numbers) as already built.
- **README ([README.md](README.md)):** Update the level status table, setup/run commands, API endpoint table, and security boundary whenever endpoints, storage, or execution modes change.
- **Architecture ([docs/architecture.md](docs/architecture.md)):** Update module descriptions, diagrams, and boundaries when adding or replacing modules (`store.py` -> `database.py`, `sandbox/`, `worker.py`).
- **ADRs ([docs/decisions/](docs/decisions/README.md)):**
  - Use sequential `NNN-short-title.md` naming.
  - Never delete historical ADRs; when a decision changes (such as replacing `app/store.py` in Level 4), mark the old ADR `Superseded by ADR-NNN` and record the new status/context.
- **Changelog ([CHANGELOG.md](CHANGELOG.md)):** Append dated entries under `Keep a Changelog` headings; never rewrite or collapse earlier entries.
- **Inline documentation:** Add concise docstrings to public functions and Pydantic models; write comments explaining *why* (constraints, invariants, gotchas), not *what*.
