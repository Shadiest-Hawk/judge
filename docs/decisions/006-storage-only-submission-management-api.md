# ADR-006: Storage-Only Submission Management API

## Status
Accepted (Implemented in Level 5)

## Date
2026-12-15

## Context
MiniJudge needs a public API for browsing the in-memory problem catalogue and a manageable API for reading persisted submissions. Test case expected outputs are judge data and must not be exposed through problem endpoints. Submission listings also need pagination as stored records accumulate.

## Decision
- Add `GET /problems` for problem IDs and titles, and `GET /problems/{problem_id}` for metadata and test inputs. The HTTP response model omits each test case's `expected_output`.
- Add `limit` and `offset` query parameters to `GET /submissions`, with a default page size of 50 and a maximum of 100.
- Define Pydantic response models for submission and problem responses so the HTTP contract is validated and documented by FastAPI.
- Keep `POST /submissions` storage-only. User code remains unexecuted until Docker isolation (Level 6) and the separate worker (Level 7) are implemented.

## Alternatives Considered

### Return the internal `Problem` and `TestCase` dataclasses directly
- Rejected: this would expose `expected_output` and couple the public API to internal judge data.

### Return an unbounded submission list
- Rejected: response size would grow with persisted history, and the existing database layer already supports limit/offset queries.

## Consequences
- Clients can discover problems and page through submission history without accessing judge answers.
- Problem catalogue data remains hardcoded and in memory; this level does not add storage or code execution behavior.
- Pagination uses offset semantics, which are simple for this small SQLite-backed project but can shift between requests as new submissions arrive.
