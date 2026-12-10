# ADR-004: Use SQLite with Raw SQL Instead of PostgreSQL or an ORM

## Status
Accepted (Architecture locked in the private learning roadmap; scheduled for implementation in Level 4, replacing [ADR-002](002-temporary-json-store-before-sqlite.md))

## Date
2026-11-23

## Context
MiniJudge requires durable persistence so submissions survive server restarts and can be shared safely between an HTTP API process (producer) and a background judging worker process (consumer). Specifically, two processes must never claim and judge the same `PENDING` submission concurrently.

## Decision
Use **SQLite** via Python's standard library `sqlite3` module with **raw parameterized SQL** (`?` placeholders), **WAL journal mode** (`PRAGMA journal_mode=WAL`), and explicit `BEGIN IMMEDIATE` transactions for atomic submission claiming (`claim_pending_submission()`).

## Alternatives Considered

### PostgreSQL
- Pros: Concurrent multi-writer support, `SELECT ... FOR UPDATE SKIP LOCKED`, production scalability.
- Cons: Requires installing and managing a separate database server, roles, and connection pooling before core judging logic exists.
- Rejected for V1: SQLite teaches the same SQL fundamentals with zero external server setup. PostgreSQL remains a documented future upgrade path.

### SQLAlchemy / ORM
- Pros: Pythonic model classes and migration tooling.
- Cons: Hides the exact SQL statements, parameter binding, and transaction boundaries (`BEGIN IMMEDIATE`) that the learning roadmap requires understanding firsthand.
- Rejected: Raw SQL makes query structure, SQL injection prevention, and locking behavior explicit.

## Consequences
- Zero external database dependencies (`sqlite3` is in Python's stdlib) and in-memory `:memory:` databases make database unit tests fast.
- `PRAGMA journal_mode=WAL` lets the API read submissions concurrently while the worker writes verdicts.
- SQLite allows only one writer at a time; under heavy multi-worker write contention, callers may encounter lock waits or `database is locked` errors unless retry/backoff is added or the database is migrated to PostgreSQL.
- `app/store.py` (`submissions.json`) will be retired and [ADR-002](002-temporary-json-store-before-sqlite.md) marked superseded once `app/database.py` is implemented in Level 4.
