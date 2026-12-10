# ADR-003: Build Standalone C++17 Judging Module and Enforce Host-Execution Boundary

## Status
Accepted

## Date
2026-12-08

## Context
MiniJudge must compile C++ source code, execute it against multiple test cases with stdin/stdout/stderr capture and timeouts, and classify verdicts (`Accepted`, `Wrong Answer`, `Compile Error`, `Runtime Error`, `Time Limit Exceeded`). However, executing arbitrary user-submitted code directly on the host machine is unsafe: untrusted programs can read host files, open network sockets, fork-bomb, or exhaust memory/disk.

Additionally, judges must agree on a deterministic rule for comparing program stdout against expected output.

## Decision
1. **Separate standalone judge module:** Implement compilation and execution in `app/judge.py` and the problem catalogue in `app/problems.py`, completely decoupled from `app/main.py`.
2. **Host-execution boundary:** `app/judge.py` runs `g++ -std=c++17` and the resulting binary directly on the host via `subprocess.run` **only for trusted test programs** in `tests/test_judge.py`. `app/main.py` must **never** call `judge_submission()` until Docker sandbox isolation (Level 6) and the worker process (Level 7) are implemented.
3. **Per-invocation temp directories:** Use `tempfile.TemporaryDirectory` so concurrent or repeated runs do not collide on fixed `/tmp` paths and temp files are cleaned up on errors.
4. **Compile once, run per test case, stop on first failure:** Compile `solution.cpp` once with a 30s compile timeout (`DEFAULT_COMPILE_TIMEOUT`), then execute the binary per `TestCase`, returning immediately on the first non-`Accepted` test case with `failed_test_case` (1-indexed).
5. **Line-based output normalization (`normalize_output`):** Split output into lines (`splitlines()`), strip trailing whitespace per line (`rstrip()`), and drop trailing empty lines before comparing line-by-line.

## Alternatives Considered

### Wire `judge_submission()` directly into `POST /submissions`
- Pros: Immediate end-to-end judging from the API.
- Cons: Allows any API caller to execute arbitrary C++ code on the host machine without filesystem, network, or process isolation; also blocks the HTTP request handler during compilation and execution.
- Rejected: Violates the project's primary security constraint ("never execute untrusted code without isolation").

### Host-level `setrlimit` / `ulimit` instead of containers
- Pros: No Docker dependency.
- Cons: Caps CPU/memory/file size only; does not isolate host files, environment variables, or network access.
- Rejected: Insufficient as a security boundary for untrusted submissions.

### Token-based or exact-byte output comparison
- Pros: Token-based ignores all whitespace differences (including between tokens on the same line); exact-byte is trivial (`stdout == expected`).
- Cons: Exact-byte fails on harmless trailing spaces or missing/extra trailing newlines; token-based treats `"1 2"` and `"1\n2"` as identical.
- Rejected: Line-based comparison in `normalize_output()` tolerates trailing whitespace while preserving line structure and is easy to reason about and debug.

## Consequences
- All 5 core verdicts (`Accepted`, `Wrong Answer`, `Compile Error`, `Runtime Error`, `Time Limit Exceeded`) are tested and verified independently of the HTTP API and database (`tests/test_judge.py`).
- `OUTPUT_LIMIT_EXCEEDED` exists in `app/model.py` (`Verdict` enum) but is not enforced yet; bounded stdout/stderr streaming is deferred to Level 6 (`run_in_sandbox()`).
- In Level 6, `app/judge.py` will be refactored to route execution through a Docker sandbox (`MINIJUDGE_USE_SANDBOX`) while preserving `judge_submission()`'s contract and `normalize_output()`.
