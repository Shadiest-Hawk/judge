# MiniJudge — Project Roadmap (v3)

> **Planning period:** 22 Oct 2026 → 31 Dec 2026 (71 days, ~10 weeks)
> **Daily budget:** ~90 min MiniJudge · 30 min hiring prep (DSA + applications)
> **Guiding principle:** understand first, implement second, never execute untrusted code without isolation

---

## 1 · Assessment of Current Starting Point

| Dimension | Status |
|---|---|
| **Code** | Single FastAPI file ([app/main.py](file:///home/hp/projects/mini-judge/app/main.py)) with 3 endpoints: root, health, `POST /submissions` (echo-only). 4 passing pytest tests in [tests/test_main.py](file:///home/hp/projects/mini-judge/tests/test_main.py). No persistence, no compilation, no execution. |
| **Tooling** | Python 3.11 venv via `uv`, pytest + httpx, g++ 15.2, Ubuntu 26.04. No Docker, no PostgreSQL installed. |
| **Knowledge** | Intermediate C++ (competitive programming), basic Python, no systematic OS / networking / DB / backend study. |
| **Hiring context** | Final-year B.Tech (EEE, NIT Warangal), graduating 2027. One semester to build a credible project, prepare for interviews, and land an SDE role. |

---

## 2 · Technology Stack

| Layer | Tool | When introduced |
|---|---|---|
| API framework | **FastAPI** (already installed) | Level 0 |
| Validation | **Pydantic** (comes with FastAPI) | Level 0 |
| Testing | **pytest + httpx** (already installed) | Level 0 |
| C++ compiler | **g++ 15.2** (system) | Level 2 |
| Process control | **Python `subprocess`** (stdlib) | Level 2 |
| Database | **SQLite via `sqlite3`** (stdlib, raw SQL) | Level 4 |
| Isolation | **Docker** (`docker run` with resource limits, no network, read-only root) | Level 6 |
| Worker | **Separate OS process** polling the DB | Level 7 |

### What is postponed and why

| Technology | Reason |
|---|---|
| **PostgreSQL** | SQLite teaches the same SQL. Postgres adds connection management, auth, migrations — revisit after the core works. |
| **SQLAlchemy / ORM** | Write raw SQL first so you understand what an ORM hides. |
| **Redis** | A DB-polling worker teaches the producer-consumer pattern without extra infrastructure. Redis is a scaling optimisation. |
| **Authentication** | Portfolio project, not a public SaaS. Can be added in a day. |
| **Frontend** | The API is the deliverable. A frontend is a January stretch goal. |
| **Rust** | Interesting for systems components, but introduces a new language. Revisit after the Python version works. |

---

## 3 · Non-Negotiable Constraints

1. **Never execute user-submitted code on the host.** The judging module is built and tested locally with trusted C++ programs you write yourself (Levels 2–3). The API stores submissions but does not execute them (Level 5). User-submitted code is first executed only after Docker isolation is in place (Levels 6–7).
2. **Teach before implementing.** Every concept is explained before you write code for it.
3. **The worker is a separate OS process.** Not an asyncio task inside the API. It communicates through the database.
4. **Official documentation is the primary reference.** Third-party tutorials are cited only when no official equivalent exists.
5. **Hiring preparation runs every week**, tracked as a separate time block, and takes priority over the project when recruiting deadlines or exams demand it.

---

## 4 · Concept Progression

```mermaid
flowchart TD
    A["Level 0: HTTP, JSON, Request/Response"] --> B["Level 1: Python essentials"]
    B --> C["Level 2: Processes, compilation, I/O"]
    C --> D["Level 3: Judging module (trusted programs, standalone)"]
    D --> E["Level 4: SQL & persistent storage"]
    E --> F["Level 5: Submission management API (storage only, no execution)"]
    F --> G["Level 6: Docker isolation"]
    G --> H["Level 7: Worker process (first execution of user code, with isolation)"]
    H --> I["Level 8: Error handling, testing, benchmarking"]
    I --> J["Level 9: Polish, documentation, interview prep"]
```

> [!IMPORTANT]
> User-submitted code is first executed at Level 7, after Docker isolation (Level 6) is in place. Level 5 stores submissions and returns them but does not compile or run anything. Levels 2–3 execute only trusted programs that you wrote yourself, outside the API, as standalone experiments.

---

## 5 · Detailed Level-by-Level Curriculum

---

### Level 0 — Understand What You Already Have

**Duration:** 3 days · **Prerequisites:** None

#### Concepts

| Term | Definition |
|---|---|
| **HTTP** | A protocol for client-server communication. The client sends a *request*; the server sends a *response*. |
| **Request** | Has a *method* (GET, POST), a *URL path* (`/submissions`), *headers*, and optionally a *body*. |
| **Response** | Has a *status code* (200 OK, 422 Unprocessable Entity, 404 Not Found, 500 Internal Server Error), *headers*, and a *body*. |
| **JSON** | A text format for structured data: `{"key": "value"}`. The standard format for web API payloads. |
| **API** | A defined set of endpoints (URL + method) that a program can call. Your FastAPI app is an API. |
| **Backend framework** | A library that routes HTTP requests to your functions and sends responses. FastAPI is a backend framework. |
| **HTTP server** | The process that listens on a port for TCP connections. Uvicorn is the HTTP server; FastAPI is the framework it runs. |
| **Pydantic model** | A Python class that describes data shape and validates it automatically. `SubmissionRequest` is a Pydantic model. |

#### Resources
- FastAPI — First Steps: https://fastapi.tiangolo.com/tutorial/first-steps/
- FastAPI — Request Body: https://fastapi.tiangolo.com/tutorial/body/
- FastAPI — Response Model: https://fastapi.tiangolo.com/tutorial/response-model/
- MDN — HTTP overview: https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview
- MDN — HTTP status codes: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status

#### Tasks
1. Run your server (`uv run uvicorn app.main:app --reload`). Open `http://localhost:8000/docs`.
2. Test every endpoint with `curl`. Intentionally send broken requests (no body, empty `source_code`, missing `language`). Read every error response.
3. Add a `problem_id: str` field to `SubmissionRequest`. Write a test that verifies it is required.
4. Add a `GET /submissions` endpoint that returns a hardcoded list. Write a test.

#### Definition of done
- [ ] You can explain what happens from `curl -X POST …` until the JSON response appears.
- [ ] You can explain what Uvicorn does vs. what FastAPI does.
- [ ] You can explain what Pydantic validation does and when it runs (before your function body).
- [ ] New field and endpoint have passing tests.

#### Self-assessment
1. If you rename `create_submission` to `handle_sub`, does the API path change? Why?
2. What status code does FastAPI return when Pydantic validation fails?
3. What is the difference between a query parameter and a request body?

#### Do NOT implement yet
No database. No file storage. No compilation.

---

### Level 1 — Python Essentials for the Project

**Duration:** 3 days · **Prerequisites:** Level 0

#### Concepts
- **Dictionaries and lists** as in-memory data stores.
- **Type hints** — `str`, `int`, `list[dict]`, `Optional[str]`, `dict[str, Any]`.
- **Enums** — for verdict types (`ACCEPTED`, `WRONG_ANSWER`, etc.).
- **Exceptions** — `try/except`, `raise`, custom exception classes.
- **UUIDs** — universally unique identifiers for submissions.
- **`pathlib.Path`** — file and directory manipulation.
- **`datetime`** — timestamps.
- **`logging`** — structured debug output instead of `print()`.

#### Resources
- Python — Data Structures: https://docs.python.org/3/tutorial/datastructures.html
- Python — Errors and Exceptions: https://docs.python.org/3/tutorial/errors.html
- Python — `uuid`: https://docs.python.org/3/library/uuid.html
- Python — `pathlib`: https://docs.python.org/3/library/pathlib.html
- Python — `enum`: https://docs.python.org/3/library/enum.html

#### Tasks
1. Create a `Verdict` enum: `PENDING`, `ACCEPTED`, `WRONG_ANSWER`, `COMPILATION_ERROR`, `RUNTIME_ERROR`, `TIME_LIMIT_EXCEEDED`, `OUTPUT_LIMIT_EXCEEDED`.
2. Create an in-memory `dict[str, dict]` store. When `POST /submissions` is called, generate a UUID, store the submission with status `PENDING`, return the UUID.
3. Create `GET /submissions/{submission_id}` — returns stored data or 404.
4. Write tests for the store, the 404 case, and the UUID in responses.

#### Definition of done
- [ ] `POST /submissions` returns a `submission_id` (UUID).
- [ ] `GET /submissions/{id}` returns stored data or 404.
- [ ] All tests pass.
- [ ] You can explain what happens to the in-memory dictionary when the server restarts.

#### Self-assessment
1. Why is a Python `dict` not suitable for a production data store? (Motivates Level 4.)
2. Why are sequential integer IDs problematic for unique identifiers in a distributed system?
3. What does `Optional[str]` mean?

#### Do NOT implement yet
No database. No compilation. The in-memory store is intentionally temporary.

---

### Level 2 — Processes, I/O, Compilation, Exit Codes

**Duration:** 4 days · **Prerequisites:** Level 1

#### Concepts

| Term | Definition |
|---|---|
| **Process** | A running instance of a program. When you run `g++ hello.cpp`, the OS creates a process for g++. |
| **stdin** | A text stream a process reads from. By default, your keyboard. Can be redirected from a file or a pipe. |
| **stdout** | A text stream a process writes to. By default, your terminal. |
| **stderr** | A separate output stream for error messages. Compilation errors appear here. |
| **Exit code** | A number returned when a process finishes. 0 = success. Non-zero = failure. |
| **Timeout** | A maximum duration before a process is killed. Prevents infinite loops. |
| **`subprocess`** | Python stdlib module for creating and managing child processes. |

#### Resources
- Python — `subprocess`: https://docs.python.org/3/library/subprocess.html
- Python — `subprocess.run`: https://docs.python.org/3/library/subprocess.html#subprocess.run
- GCC — Invoking GCC: https://gcc.gnu.org/onlinedocs/gcc/Invoking-GCC.html

#### Tasks — standalone scripts, NOT in the API
1. Write a Python script that compiles a C++ file with `subprocess.run`. Check `returncode` for success/failure.
2. Run the compiled binary and capture stdout.
3. Write a C++ program that reads from stdin and writes to stdout. Pass input via `subprocess.run(… input=b"5\n")`.
4. Write a C++ program with an infinite `while(true)` loop. Use `timeout=3` to kill it. Catch `subprocess.TimeoutExpired`.
5. Write a C++ program that dereferences a null pointer. Observe the non-zero exit code and the signal.

#### Definition of done
- [ ] You can compile a `.cpp` file from Python and check success/failure.
- [ ] You can run a binary, feed it stdin, capture stdout, and enforce a timeout.
- [ ] You can distinguish: compilation failure (g++ non-zero exit) vs. runtime crash (binary non-zero exit) vs. timeout (killed) vs. success (exit 0).

#### Self-assessment
1. What is the difference between `subprocess.run()` and `subprocess.Popen()`? When would you need `Popen`?
2. If a C++ program writes to stderr, does it appear in stdout? How do you capture each separately?
3. What signal does `subprocess` send when the timeout expires?

#### Do NOT implement yet
Do not integrate this into the API. Build and test standalone.

---

### Level 3 — Judging Module (Trusted Programs, Standalone)

**Duration:** 6 days · **Prerequisites:** Level 2

#### Concepts

| Term | Definition |
|---|---|
| **Module** | A Python file containing reusable functions/classes. You `import` it from other files. |
| **Separation of concerns** | Different responsibilities in different files. The API handles HTTP. The judge handles compilation and execution. |
| **Test case** | A pair of (input, expected_output). A problem has multiple test cases. |
| **Problem** | Defined by a unique ID, a title, and a list of test cases. |
| **Verdict aggregation** | The overall verdict is the worst result. If any test case fails, the submission is not ACCEPTED. |

#### Output comparison rule

MiniJudge compares actual output to expected output as follows:
1. Split both into lines.
2. Remove trailing whitespace from each line.
3. Remove trailing empty lines.
4. Compare line by line. If any line differs, the verdict is WRONG_ANSWER.

This rule tolerates trailing whitespace that editors and terminals commonly add, while preserving meaningful content within and between lines. It is one common approach; other judges may use token-based comparison (splitting on any whitespace) or exact byte comparison. MiniJudge uses line-based comparison because it is straightforward to implement and debug.

#### Tasks
1. Define data structures:
   ```python
   @dataclass
   class TestCase:
       input_data: str
       expected_output: str

   @dataclass
   class Problem:
       problem_id: str
       title: str
       test_cases: list[TestCase]
   ```
2. Create `app/problems.py` with 2–3 hardcoded problems: "A+B Problem" (read two ints, print sum), "Hello World" (print `Hello, World!`), "Sum of Array" (read n, then n ints, print sum).
3. Create `app/judge.py` with:
   ```python
   def judge_submission(
       source_code: str,
       problem: Problem,
       time_limit: float = 5.0,
   ) -> JudgeResult:
       """
       Compiles source_code, runs against every test case in problem.
       Returns overall verdict + per-test-case results.
       Stops at the first failing test case.
       """
   ```
4. Inside this function:
   - Write `source_code` to a temp file using `tempfile.TemporaryDirectory`.
   - Compile with `g++ -o <binary> <source> -std=c++17`. If compilation fails → `COMPILATION_ERROR` with stderr.
   - For each test case: run the binary with input as stdin and `time_limit` as timeout.
     - Timeout → `TIME_LIMIT_EXCEEDED`.
     - Non-zero exit code → `RUNTIME_ERROR`.
     - Output mismatch (per comparison rule above) → `WRONG_ANSWER`.
     - Match → `ACCEPTED` for this test case; continue to next.
   - Overall verdict: ACCEPTED only if all test cases pass. Otherwise, the verdict of the first failure.
   - Clean up is automatic via `TemporaryDirectory` context manager.
5. Write pytest tests in `tests/test_judge.py` for each verdict:
   - Correct A+B solution → ACCEPTED
   - Off-by-one A+B solution → WRONG_ANSWER (fails on specific test case)
   - Syntax error → COMPILATION_ERROR
   - Infinite loop → TIME_LIMIT_EXCEEDED
   - Null pointer dereference → RUNTIME_ERROR
   - Correct program with trailing whitespace in output → ACCEPTED
   - Program that passes first test case but fails second → WRONG_ANSWER on test case 2

#### Expected files
- `app/judge.py`
- `app/problems.py`
- `tests/test_judge.py`

#### Definition of done
- [ ] `judge_submission()` returns correct verdicts for all 5 types.
- [ ] Stops at the first failing test case and reports which one.
- [ ] All tests pass.
- [ ] Temp files are cleaned up even when errors occur.
- [ ] You can trace the full flow: write file → compile → run per test case → compare → clean up.

#### Self-assessment
1. Why use `tempfile.TemporaryDirectory` instead of a fixed path like `/tmp/submission.cpp`?
2. What happens if two judge calls run simultaneously and both use the same file path?
3. Why do we compile once but run multiple times (once per test case)?

> [!WARNING]
> The programs judged in this level's tests are ones **you wrote yourself** — they are trusted. The judge runs them directly on your host machine. This is acceptable for development. It is NOT acceptable for user-submitted code. Level 6 adds Docker isolation, and Level 7 is where user-submitted code first executes.

---

### Level 4 — SQL and Persistent Storage

**Duration:** 5 days · **Prerequisites:** Level 3

#### Concepts

| Term | Definition |
|---|---|
| **Database** | Software that stores data on disk in an organised way and lets you query it efficiently. |
| **SQL** | Structured Query Language — CREATE, INSERT, SELECT, UPDATE, DELETE. |
| **Relational database** | Stores data in tables with rows and columns. Tables can reference each other via foreign keys. |
| **SQLite** | A relational database stored in a single file. No server process. Built into Python's stdlib. |
| **Primary key** | A column that uniquely identifies each row. Your submission UUID. |
| **Foreign key** | A column referencing another table's primary key. Links submissions to problems. |
| **Schema** | The structure of your tables: column names, types, constraints. |
| **Transaction** | A group of SQL operations that either all succeed or all roll back. |
| **SQL injection** | An attack where user input is treated as SQL code. Prevented by parameterised queries (`?` placeholders). |

#### Resources
- SQLite official documentation: https://www.sqlite.org/docs.html
- SQLite SQL syntax: https://www.sqlite.org/lang.html
- Python — `sqlite3`: https://docs.python.org/3/library/sqlite3.html

#### Tasks
1. Design the schema:
   ```sql
   CREATE TABLE IF NOT EXISTS submissions (
       id TEXT PRIMARY KEY,
       problem_id TEXT NOT NULL,
       language TEXT NOT NULL DEFAULT 'cpp',
       source_code TEXT NOT NULL,
       verdict TEXT NOT NULL DEFAULT 'PENDING',
       failed_test_case INTEGER,
       error_message TEXT,
       created_at TEXT NOT NULL,
       started_judging_at TEXT,
       judged_at TEXT
   );
   ```
2. Create `app/database.py` with functions:
   - `init_db(db_path)` — creates the table if it does not exist. Enables WAL mode (`PRAGMA journal_mode=WAL`) for better concurrent read performance.
   - `save_submission(…)` — INSERT with parameterised query.
   - `get_submission(id)` — SELECT by id. Returns `None` if not found.
   - `update_verdict(id, verdict, failed_test_case, error_message)` — UPDATE, sets `judged_at`.
   - `list_submissions(limit, offset)` — SELECT ordered by `created_at DESC`.
   - `claim_pending_submission()` — atomically select and claim a PENDING submission for judging. See implementation note below.
3. Write tests using `:memory:` SQLite.
4. Replace the in-memory dict in the API with database calls.

#### Atomic claim operation

The `claim_pending_submission()` function must ensure that no two worker processes claim the same submission. In SQLite, this is achieved with a single SQL statement inside an `IMMEDIATE` transaction:

```python
def claim_pending_submission(db_path: str) -> dict | None:
    conn = sqlite3.connect(db_path)
    conn.execute("BEGIN IMMEDIATE")  # acquires write lock immediately
    try:
        row = conn.execute(
            "SELECT id FROM submissions WHERE verdict = 'PENDING' "
            "ORDER BY created_at LIMIT 1"
        ).fetchone()
        if row is None:
            conn.execute("ROLLBACK")
            return None
        now = datetime.utcnow().isoformat()
        conn.execute(
            "UPDATE submissions SET verdict = 'JUDGING', started_judging_at = ? "
            "WHERE id = ?",
            (now, row[0]),
        )
        conn.execute("COMMIT")
        return get_submission(row[0])  # re-read full row
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()
```

`BEGIN IMMEDIATE` acquires the write lock before the SELECT, so a second worker calling the same function will block until the first commits. This guarantees no two workers claim the same row. SQLite allows only one writer at a time; `IMMEDIATE` makes the lock acquisition explicit and early, rather than waiting until the UPDATE.

#### Definition of done
- [ ] Submissions persist across server restarts.
- [ ] You can explain SQL injection and how `?` placeholders prevent it.
- [ ] `claim_pending_submission()` is atomic — two callers cannot claim the same row.
- [ ] All tests pass.

#### Self-assessment
1. Why do we use `?` placeholders instead of f-strings?
2. What happens if the server crashes between BEGIN and COMMIT?
3. What is WAL mode and why does it help with concurrent readers?

---

### Level 5 — Submission Management API (Storage Only)

**Duration:** 4 days · **Prerequisites:** Level 4

#### Concepts

| Term | Definition |
|---|---|
| **Submission lifecycle** | States a submission passes through: PENDING → JUDGING → final verdict. |
| **Idempotency** | An operation that produces the same result if called multiple times. GET is idempotent. POST is not. |
| **REST conventions** | URL design patterns: nouns for resources (`/submissions`, `/problems`), HTTP methods for actions. |

> [!IMPORTANT]
> This level builds the complete API for creating and retrieving submissions, but **does not compile or execute any code**. Submissions are stored with status `PENDING`. They remain `PENDING` until a worker with Docker isolation processes them (Level 7). This is deliberate: user-submitted code is arbitrary and must not be executed on the host.

#### Tasks
1. `POST /submissions` — validates input, saves to DB with status `PENDING`, returns 201 Created with the submission ID.
2. `GET /submissions/{id}` — returns the submission (including verdict) or 404.
3. `GET /submissions` — lists submissions with `limit` and `offset` query params, ordered by `created_at DESC`.
4. `GET /problems` — returns the list of available problems.
5. `GET /problems/{id}` — returns a single problem (without exposing expected outputs).
6. Return correct HTTP status codes: 201 Created, 200 OK, 404 Not Found, 422 Unprocessable Entity.
7. Define Pydantic response models — do not return raw dicts.
8. Write integration tests for every endpoint.

#### Definition of done
- [ ] `POST /submissions` stores the submission and returns 201 with the ID.
- [ ] `GET /submissions/{id}` returns the submission or 404.
- [ ] All submissions have verdict `PENDING` (no execution happens yet).
- [ ] Response models are Pydantic classes with type hints.
- [ ] All endpoints have tests.
- [ ] You can demo the API with `curl`: submit code, retrieve it, list submissions.

#### Self-assessment
1. Why does `POST /submissions` return 201 instead of 200?
2. Why does `GET /problems/{id}` hide expected outputs? What could a user do with them?
3. What would happen if you tried to run `judge_submission()` here on user-submitted code? Why is that unsafe?

---

### Level 6 — Docker Isolation for Code Execution

**Duration:** 6 days · **Prerequisites:** Level 5

> [!CAUTION]
> This level must be completed before any user-submitted code is executed. Without isolation, a submitted program can read files on your machine, access the network, fork-bomb the system, or consume all disk space.

#### Concepts

| Term | Definition |
|---|---|
| **Container** | A lightweight, isolated environment with its own filesystem, process tree, and network namespace. Docker creates containers. |
| **Docker image** | A read-only template for creating containers. Built from a Dockerfile. Contains the OS, compiler, and a judge wrapper script. |
| **Docker container** | A running instance of an image. Created, runs, produces output, and is destroyed. |
| **Resource limits** | Docker flags that cap CPU, memory, process count, and network access for a container. |
| **Sandbox** | An environment where untrusted code runs with restricted capabilities. The Docker container is this project's sandbox. |
| **Bind mount** | A Docker mechanism that maps a host directory into the container. The container can access the mounted path (and only that path, unless other mounts are added). |

#### Resources
- Docker — Get Started: https://docs.docker.com/get-started/
- Docker — `docker run` reference: https://docs.docker.com/reference/cli/docker/container/run/
- Docker — Resource constraints: https://docs.docker.com/config/containers/resource_constraints/
- Docker — Bind mounts: https://docs.docker.com/engine/storage/bind-mounts/
- Docker — Engine security: https://docs.docker.com/engine/security/

#### Docker security requirements

The following rules apply to all `docker run` invocations in this project:
- **Never use `--privileged`.** This disables most of Docker's isolation.
- **Never mount the Docker socket** (`/var/run/docker.sock`). Access to the Docker daemon gives full host control.
- **Never run containers as root inside the container.** Use `--user` to run as an unprivileged user.
- **Always use `--network none`.** Submitted code has no reason to access the network.
- **Always use `--read-only`.** The root filesystem is immutable. Writable space is limited to a size-capped `tmpfs`.
- **Always set resource limits.** Memory, CPU, and PID limits are mandatory.
- **Drop all Linux capabilities and set `no-new-privileges`.** Add capabilities only if a documented requirement needs one.
- **Use fixed Docker arguments.** Never build a shell command from submitted code or user-controlled values. Pass arguments as a list to `subprocess`.

#### Compile and execute in a single container

A key design detail: compilation and execution happen in **one `docker run` invocation**. This is necessary because `--rm` destroys the container (and its filesystem, including the compiled binary) when it exits. If you used two separate `docker run` commands, the compiled binary from the first container would be gone before the second container starts.

The solution: include a wrapper script in the Docker image that compiles and then runs the program inside the same container.

#### Tasks
1. Install Docker on your machine.
2. Create the Docker image:

   **`sandbox/Dockerfile`:**
   ```dockerfile
   FROM ubuntu:26.04
   RUN apt-get update && apt-get install -y --no-install-recommends g++ && \
       rm -rf /var/lib/apt/lists/*
   RUN useradd -m -s /bin/false judge
   COPY judge-run.sh /usr/local/bin/judge-run.sh
   RUN chmod +x /usr/local/bin/judge-run.sh
   USER judge
   WORKDIR /sandbox
   ```

   **`sandbox/judge-run.sh`:**
   ```bash
   #!/bin/sh
   set -e

   # Compile
   if ! g++ -std=c++17 -O2 -o /tmp/solution /sandbox/solution.cpp 2>/tmp/compile_err; then
       printf '%s\n' 'MINIJUDGE:COMPILE_ERROR' >&2
       cat /tmp/compile_err >&2
       exit 100  # sentinel: compilation error
   fi

   printf '%s\n' 'MINIJUDGE:COMPILE_OK' >&2

   # Execute with stdin from mounted input file
   /tmp/solution < /sandbox/input.txt
   ```

3. Build the image: `docker build -t minijudge-sandbox sandbox/`
4. Refactor `app/judge.py`: extract execution into `run_in_sandbox()` that:
   - Creates a `tempfile.TemporaryDirectory` containing `solution.cpp` and `input.txt`.
   - Runs a single `docker run` command:
     ```
     docker run --rm --network none --read-only \
       --tmpfs /tmp:size=64M \
       --memory 256m --memory-swap 256m \
       --cpus 1 \
       --pids-limit 32 \
       --cap-drop ALL --security-opt no-new-privileges=true \
       --name <unique_container_name> \
       -v <temp_dir>:/sandbox:ro \
       --user judge \
       minijudge-sandbox \
       /usr/local/bin/judge-run.sh
     ```
   - Use `subprocess.Popen` with a unique, generated container name for each run. Read stdout and stderr concurrently and retain at most the configured byte limit for each stream. If either stream exceeds its limit, stop the container and return `OUTPUT_LIMIT_EXCEEDED`; never buffer unlimited output in host memory.
   - Enforce a wall-clock timeout. On timeout or output overflow, explicitly kill the named container, wait for it to exit, and remove it if it still exists. Handle the case where `--rm` already removed it. Do not assume that killing the local Docker CLI also stops the container.
   - Use argument-list execution with `shell=False`. Never interpolate source code, submission IDs, or other user-controlled values into a shell command or Docker option.
   - Interprets the result:
     - The first stderr line is `MINIJUDGE:COMPILE_ERROR` → `COMPILATION_ERROR` (remaining stderr contains compiler output).
     - The first stderr line is `MINIJUDGE:COMPILE_OK` → compilation succeeded. Any subsequent non-zero exit, including exit code 100, is a runtime failure.
     - Wall-clock timeout after container cleanup → `TIME_LIMIT_EXCEEDED`.
     - Output limit exceeded → `OUTPUT_LIMIT_EXCEEDED`.
     - Other non-zero exit code → `RUNTIME_ERROR`.
     - Exit code 0 → compare stdout against expected output.
   - The host temp directory is mounted **read-only**. The container can read `solution.cpp` and `input.txt` from it, but cannot write to it or access any other host path.
5. Add a configuration flag (`MINIJUDGE_USE_SANDBOX`) so tests can run without Docker during development. When `False`, the judge uses the host (for running trusted test programs only). When `True` (required for any user-submitted code), Docker is used.
6. Write tests in `tests/test_sandbox.py`:
   - Correct program → ACCEPTED.
   - Create a host-only sentinel file outside the mounted temp directory. Pass its host path to a test program, attempt to read it, and verify the sentinel contents are unavailable. Do not use `/etc/passwd`: the container has its own `/etc/passwd`.
   - Use a small socket program that attempts a timed connection to a fixed external IP address. Verify the connection fails with `--network none`; do not use a missing `curl` executable as evidence of network isolation.
   - Fork bomb `while(1) fork();` → killed by `--pids-limit`.
   - Program that allocates 1 GB → killed by `--memory`.
   - Infinite loop → killed by timeout.
   - Program that writes more than the configured stdout or stderr limit → runner stops it and reports `OUTPUT_LIMIT_EXCEEDED` without buffering the full output in host memory.

#### What Docker isolates and what it does not

Docker provides:
- **Filesystem isolation:** The container has its own root filesystem from the image. It can access the bind-mounted temp directory (read-only) but no other host paths. Files such as `/etc/passwd` come from the image, not the host.
- **Network isolation:** `--network none` removes all network interfaces except loopback.
- **Resource limits:** Memory, CPU, and process count are capped by cgroup limits.
- **User isolation:** The process runs as an unprivileged `judge` user inside the container.

Docker does NOT provide:
- **Kernel-level isolation:** The container shares the host kernel. A kernel exploit inside the container could escape. This is a known limitation of container-based isolation.
- **Protection against Docker daemon exploits:** Docker still has a powerful daemon and shares the host kernel. Running as an unprivileged container user, dropping capabilities, refusing the Docker socket, and avoiding `--privileged` reduce exposure; they do not eliminate daemon or container escape risks.
- **Full VM-level isolation:** For stronger isolation, use gVisor, nsjail, or a VM. These are stretch goals.

State this explicitly in the README. The project's security model is: "Docker containers with restrictive flags provide useful isolation for a portfolio demonstration. They are not a guarantee of safety for a public multi-tenant judge or equivalent to a dedicated sandbox." Do not claim equivalence to a named online judge unless you have verified its current isolation design from an authoritative source.

#### Expected files
- `sandbox/Dockerfile`
- `sandbox/judge-run.sh`
- Updated `app/judge.py` with `run_in_sandbox()`
- `tests/test_sandbox.py`

#### Definition of done
- [ ] Submitted code compiles and runs inside a single Docker container.
- [ ] Network access is blocked.
- [ ] Memory, CPU, and process limits are enforced.
- [ ] Output limits bound stdout and stderr capture without buffering unlimited data in host memory.
- [ ] A timeout stops and removes the running container, including its child processes.
- [ ] The container cannot access host paths other than the read-only mounted temp directory.
- [ ] Tests verify each isolation property.
- [ ] You can explain what Docker protects against and what it does not.
- [ ] The README documents the security model and its limitations.

#### Self-assessment
1. Why must compilation and execution happen in a single `docker run` invocation?
2. Why is the temp directory mounted read-only? What could go wrong if it were read-write?
3. Why do we use `--network none`? What could submitted code do with network access?
4. What is the difference between a container and a VM? Which provides stronger isolation?
5. What happens if Docker is not installed? How should the system report this?

---

### Level 7 — Worker Process (First Execution of User Code)

**Duration:** 5 days · **Prerequisites:** Level 6

> [!IMPORTANT]
> This is the level where user-submitted code is first executed through the API, always with Docker isolation. Before this level, the API stores submissions but does not run them.

#### Concepts

| Term | Definition |
|---|---|
| **Synchronous** | The caller waits for the operation to finish. Without a worker, the API would block during judging. |
| **Asynchronous** | The caller gets a response immediately. The work happens elsewhere. |
| **Queue** | A data structure where items enter at one end and leave at the other (FIFO). Here, the database's PENDING submissions act as a queue. |
| **Worker** | A separate OS process that pulls work from the queue and processes it. |
| **Producer-consumer pattern** | The API (producer) creates work items. The worker (consumer) processes them. They communicate through a shared data store (the database). |
| **Process** | An independently running program with its own memory space. Killing the API does not kill the worker, and vice versa. |
| **Polling** | Repeatedly checking for new work at intervals. The worker polls the DB for PENDING submissions. |

#### Tasks
1. Create `app/worker.py` — a standalone Python script that:
   - Calls `init_db()`.
   - Loops forever:
     - Calls `claim_pending_submission()`.
     - If a submission is found: loads the problem, runs `judge_submission()` with Docker isolation (`MINIJUDGE_USE_SANDBOX=true`), updates the verdict in the DB.
     - If no submission: sleeps for 1 second and polls again.
   - Handles `KeyboardInterrupt` for graceful shutdown.
   - Logs every action: claimed submission, started judging, finished with verdict.
2. Modify `POST /submissions`:
   - Save to DB with status PENDING.
   - Return 202 Accepted with the submission ID immediately.
   - Do NOT call the judge. The worker picks it up.
3. The client polls `GET /submissions/{id}` to check the verdict.
4. Write tests:
   - Submit via API, then poll until verdict appears.
   - Submit two submissions rapidly — both get judged.
   - Start the worker, submit, verify verdict, stop the worker.
5. Add a Makefile or startup script:
   ```makefile
   run-api:
	uv run uvicorn app.main:app --reload
   run-worker:
	MINIJUDGE_USE_SANDBOX=true uv run python -m app.worker
   test:
	uv run pytest -v
   build-sandbox:
	docker build -t minijudge-sandbox sandbox/
   ```

#### Running the system
```bash
# Terminal 1: API server
uv run uvicorn app.main:app --reload

# Terminal 2: Worker process (with Docker isolation)
MINIJUDGE_USE_SANDBOX=true uv run python -m app.worker
```

#### Definition of done
- [ ] `POST /submissions` returns 202 immediately without judging.
- [ ] The worker is a separate OS process that polls the DB and judges with Docker isolation.
- [ ] Verdicts appear in the DB after the worker processes them.
- [ ] You can explain the producer-consumer pattern.
- [ ] You can explain what happens if the worker crashes mid-judge (the submission stays JUDGING — Level 8 addresses recovery).

#### Self-assessment
1. What happens to PENDING submissions if the worker is not running? (They wait. They are not lost — they're in the DB.)
2. What happens if you start two workers simultaneously? Can they claim the same submission? (No — `claim_pending_submission()` uses `BEGIN IMMEDIATE`.)
3. What is the difference between polling and event-driven architectures?
4. Why is a separate process better than an asyncio task for this use case?
5. What would you use instead of DB polling at scale? (Redis, RabbitMQ, or another message broker.)

---

### Level 8 — Error Handling, Testing, and Benchmarking

**Duration:** 5 days · **Prerequisites:** Level 7

#### Concepts
- **Graceful error handling** — catching exceptions, returning useful errors, never crashing the worker loop.
- **Stuck submission recovery** — if a submission has been JUDGING for more than N seconds, it is presumed failed and marked `INTERNAL_ERROR`.
- **Test categories** — unit tests (one function), integration tests (API + DB + judge + worker), edge cases.
- **Benchmarking** — measuring latency and throughput to characterise the system.

#### Tasks
1. Add `try/except` around the worker's judge call. If judging fails, set verdict to `INTERNAL_ERROR` with the error message. Never let the worker loop crash.
2. Add stuck submission recovery: if `started_judging_at` is more than 60 seconds ago and verdict is still `JUDGING`, the worker marks it `INTERNAL_ERROR`.
3. Write tests for failure scenarios:
   - What if the Docker image is not built?
   - What if the source code is binary garbage?
   - What if Docker is not running?
   - What if the problem_id does not exist?
4. Add structured logging (Python `logging` module):
   - API: log every submission received.
   - Worker: log claim, judge start, judge end, verdict.
   - Judge: log Docker invocation, compilation result, each test case result.
5. Write a benchmark script (`scripts/benchmark.py`):
   - Submit N correct submissions (e.g., 10) to the A+B problem via the API.
   - Poll until all are judged.
   - Measure and print:
     - **Latency:** average time from submission to verdict.
     - **Throughput:** submissions judged per minute.
     - **Bottleneck analysis:** is Docker startup, compilation, or execution the dominant cost?
6. Document the benchmark results in the README.

#### Definition of done
- [ ] The worker never crashes on any input.
- [ ] Failed judging produces a clear `INTERNAL_ERROR` in the DB.
- [ ] Stuck submissions are recovered.
- [ ] Logging traces the full lifecycle of every submission.
- [ ] The benchmark script runs and reports latency and throughput.
- [ ] Test coverage is comprehensive.

#### What the numbers mean for interviews
- "My single-worker system judges X submissions per minute. The bottleneck is Y. Adding a second worker should roughly double throughput because Z."
- "Docker container startup adds ~N seconds of overhead per submission. At scale, I would keep a pool of warm containers or switch to a lighter sandbox."

---

### Level 9 — Polish, Documentation, and Interview Readiness

**Duration:** remaining time · **Prerequisites:** All previous levels

#### Tasks
1. Write a complete `README.md`:
   - What the project does (one paragraph).
   - Architecture diagram (Mermaid or ASCII): API → DB ← Worker → Docker sandbox.
   - Setup: install dependencies, install Docker, build sandbox image, initialise DB.
   - Run: start API, start worker.
   - Run tests: `make test`.
   - API documentation: link to `/docs`.
   - Security model: what Docker isolation provides and what it does not (kernel exploits, Docker daemon escapes). Explicit statement: not equivalent to a production sandbox.
   - Benchmark results.
   - Future improvements: PostgreSQL, Redis queue, nsjail/gVisor, multiple workers, frontend.
2. Add a `Makefile` with targets: `run-api`, `run-worker`, `test`, `benchmark`, `build-sandbox`.
3. Clean up code: consistent naming, docstrings, type hints on every function.
4. Prepare your interview narrative (see Section 8).

---

## 6 · Weekly Calendar: 22 Oct → 31 Dec 2026

| Week | Dates | Level | Main Goal | Hrs | Fallback if exams |
|---|---|---|---|---|---|
| **1** | Oct 22–28 | 0 + 1 | HTTP, FastAPI, Pydantic, in-memory store | 8–10 | Finish Level 0 only |
| **2** | Oct 29–Nov 4 | 1 + 2 | Python essentials, start subprocess experiments | 8–10 | Finish Level 1 |
| **3** | Nov 5–11 | 2 + 3 start | Processes, compilation, begin judge module | 8–10 | Finish Level 2 |
| **4** | Nov 12–18 | 3 | Judge module: all 5 verdicts, multiple test cases | 8–10 | Get ACCEPTED + CE + WA working |
| **5** | Nov 19–25 | **BUFFER** | Catch up on delayed levels. Read SQL docs if ahead. | 4–6 | Review and solidify |
| **6** | Nov 26–Dec 2 | 4 | SQL, SQLite, persistent submissions | 8–10 | Schema + INSERT/SELECT |
| **7** | Dec 3–9 | 4 + 5 | Complete DB module, submission management API | 8–10 | Finish Level 4 |
| **8** | Dec 10–16 | 6 | Docker isolation: install, Dockerfile, refactor judge | 8–10 | Install Docker, build image, first test |
| **9** | Dec 17–23 | 6 + 7 | Finish isolation tests, build worker process | 8–10 | Finish Level 6 |
| **10** | Dec 24–31 | 7 + 8 + 9 | Complete worker, error handling, benchmark, README | 10–12 | Worker + README (skip benchmark) |

### Weekly hiring preparation (tracked separately)

Hiring preparation runs alongside the project. When recruiting deadlines or exams demand more time, hiring prep takes priority over the project.

| Frequency | Task | Time |
|---|---|---|
| Daily | 1 DSA problem (Codeforces/LeetCode) or 1 SQL exercise | 20 min |
| Weekend block (Sat or Sun) | Review job postings, tailor resume for specific roles, send applications and referral requests | 60 min |
| After each level | Review interview questions for that level, practice answering out loud | 15 min |
| Weekly | Write a one-paragraph summary of what you built (builds interview vocabulary) | 10 min |

> [!NOTE]
> Applications and referral requests take more effort than 10 minutes — especially for tailoring a resume or writing a message to a referrer. The weekend block provides dedicated time for this. If a company has an imminent deadline, shift project hours to applications for that week.

---

## 7 · Fallback Strategy and Scope Cuts

### Priority ordering

```
MUST HAVE (Levels 0–7):
  Working API + persistent submissions + Docker-isolated judge +
  separate worker process + tests + documented security model

SHOULD HAVE (Level 8):
  Error recovery + structured logging + benchmark

POLISH (Level 9):
  Full README + Makefile + demo + interview narrative
```

### Rules for cutting scope

1. **Never cut isolation.** A judge that runs user-submitted code on the host is not a credible project. If time runs short, keep Docker isolation and cut other features.
2. **If you fall 2 weeks behind:** Keep Levels 0–6 (submission API + Docker isolation) but make judging synchronous — skip the separate worker (Level 7). `POST /submissions` calls the judge directly (with Docker) and returns the verdict. Document: "Judging is synchronous. A separate worker process is a planned improvement."
3. **If you fall 3+ weeks behind:** Finish through Level 5 (submission management API, storage only). The API stores submissions but does not execute them. The judge module (Level 3) works standalone with trusted programs. Document: "The API stores submissions. The judging module works standalone. Docker integration and async processing are planned." This is less impressive but honest and defensible.
4. **Never fall back to `setrlimit` as a substitute for isolation.** OS-level resource limits (`setrlimit`, `ulimit`) restrict CPU time and memory, but do not prevent reading host files, accessing the network, or other host interactions. If Docker cannot be installed, the project stores submissions and judges only trusted programs in the test suite. Any `setrlimit`-only experiment is clearly labeled as a development-time convenience, not safe execution of user-submitted code.

---

## 8 · Interview-Readiness Milestones

### Questions by level

**After Levels 0–1:**
- How does an HTTP request reach an API endpoint?
- What is the difference between GET and POST?
- What does Pydantic do and why is it useful?
- Why assign a UUID to each submission?

**After Levels 2–3:**
- How do you compile and run C++ from Python?
- How do you enforce execution time limits?
- How do you classify verdicts (AC, WA, CE, RE, TLE)?
- What is an exit code? What does signal 11 (SIGSEGV) mean?
- What is your output comparison rule? What are the alternatives?

**After Levels 4–5:**
- Why use a database instead of in-memory storage?
- How do you model submissions in a relational schema?
- What is SQL injection? How do parameterised queries prevent it?
- What is a transaction? What does `BEGIN IMMEDIATE` do?

**After Level 6:**
- How do you prevent submitted code from reading host files?
- How do you prevent fork bombs and memory exhaustion?
- Why do compilation and execution happen in a single container?
- What does `--network none` do? Why is it necessary?
- What are the remaining attack vectors even with Docker?
- What is the difference between a container and a VM?

**After Levels 7–8:**
- Why use a separate worker process instead of judging in the API process?
- What happens if the worker crashes mid-judge? How do you detect and recover?
- How does `claim_pending_submission()` prevent two workers from claiming the same row?
- What is your system's throughput? What is the bottleneck?
- How would you scale to 100 concurrent submissions?

**Two-minute interview narrative:**

> "I built MiniJudge, a programming judge that accepts C++ submissions through a REST API. Submissions are stored in SQLite and picked up by a separate worker process that polls the database. The worker compiles and executes submissions inside Docker containers with no network access, a read-only root filesystem, and memory, CPU, and process-count limits. It compares output against test cases and returns verdicts: Accepted, Wrong Answer, Compilation Error, Runtime Error, or Time Limit Exceeded.
>
> I chose Docker over lighter sandboxes like nsjail because it was practical to implement within the project timeline while still providing meaningful isolation. Docker does not protect against kernel exploits or container escapes — I document that clearly. At scale, I would switch to gVisor or nsjail for stronger isolation.
>
> The bottleneck is Docker container startup, which adds about N seconds per submission. To improve throughput, I would use a container pool, add multiple workers, switch from SQLite to PostgreSQL for concurrent writes, and replace database polling with a message queue like Redis.
>
> The main trade-off was scope: I built a correct, well-tested, honestly-documented system rather than adding features like authentication or a frontend. I can explain every component and its design rationale."

---

## 9 · Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Exams consume all available time | Fall behind | Buffer at Week 5; fallback goals every week; scope-cut rules never sacrifice isolation |
| Docker installation problems | Blocks Level 6 | Install Docker early in Week 8. If Docker cannot be installed (e.g., university lab machine), fall back to storage-only API + standalone judge with trusted programs |
| Docker overhead makes judging slow | Poor benchmark numbers | Expected and documented. Explain the trade-off in interviews: safety vs. latency |
| SQLite concurrency issues with worker | Blocks Level 7 | WAL mode + `BEGIN IMMEDIATE`. Single writer at a time. If issues arise, add retry logic with backoff |
| Scope creep | Wastes time | Strict level progression; each level says what NOT to implement |
| AI-dependency | Cannot defend project in interview | Teaching loop: concept → exercise → your implementation → explain in your own words |
| Insufficient interview prep | Project is good but cannot pass technical rounds | 20 min/day DSA + weekly application block + interview question practice after each level. Hiring prep takes priority over the project when needed |

---

## 10 · Your Next Study Session

**Today (Level 0, Day 1):**

1. **Read** FastAPI First Steps: https://fastapi.tiangolo.com/tutorial/first-steps/ (20 min)
2. **Run** your server: `uv run uvicorn app.main:app --reload`
3. **Open** `http://localhost:8000/docs` and explore.
4. **Test with curl:**
   ```bash
   curl http://localhost:8000/
   curl http://localhost:8000/health
   curl -X POST http://localhost:8000/submissions \
     -H "Content-Type: application/json" \
     -d '{"language": "cpp", "source_code": "int main() { return 0; }"}'
   curl -X POST http://localhost:8000/submissions
   curl -X POST http://localhost:8000/submissions \
     -H "Content-Type: application/json" \
     -d '{"language": "cpp", "source_code": ""}'
   ```
5. **Answer in your own words:**
   - What does Uvicorn do? What does FastAPI do?
   - What happens when Pydantic validation fails?
   - Where is submission data stored right now?
6. **Implement:** Add `problem_id: str` to `SubmissionRequest`. Write a test.
7. **Run tests:** `uv run pytest -v`

Time estimate: 60–90 minutes.

When finished, tell me your answers and show me your code. We review before moving on.
