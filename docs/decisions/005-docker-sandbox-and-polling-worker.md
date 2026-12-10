# ADR-005: Use Single-Container Docker Sandbox and Separate Polling Worker

## Status
Accepted (Architecture locked in the private learning roadmap; scheduled for implementation in Levels 6–7)

## Date
2026-11-23

## Context
To execute untrusted user-submitted C++ code safely and keep the API responsive:
1. Submitted programs must be isolated from host files, the host network, and unbounded CPU/memory/PID/output consumption.
2. Compilation and execution can take seconds (or hit a timeout) and must not block FastAPI request handlers.
3. Because `--rm` destroys ephemeral containers on exit, compiling in one `docker run` and executing in a second `docker run` would discard the compiled binary.

## Decision
1. **Single-container compile + execute (`Level 6`):** Run compilation (`g++`) and execution inside **one ephemeral `docker run` invocation** via an in-image wrapper script (`sandbox/judge-run.sh`), mounting the temp directory read-only (`:ro`), using `--network none`, `--read-only`, a size-capped `--tmpfs /tmp:size=64M`, `--user judge`, `--cap-drop ALL`, `--security-opt no-new-privileges=true`, memory/CPU/PID limits, bounded host-side stdout/stderr reading, and explicit container kill/cleanup on timeout or output overflow.
2. **Separate OS worker process polling SQLite (`Level 7`):** Run `app/worker.py` as an independent OS process that claims `PENDING` rows atomically from SQLite and updates verdicts asynchronously, while `POST /submissions` returns `202 Accepted` immediately.

## Alternatives Considered

### Asyncio background task inside FastAPI (`BackgroundTasks` / `asyncio.create_task`)
- Pros: Single process to start and manage.
- Cons: Ties judging lifecycle to the API server process, risks blocking or crashing the API server, and provides no crash isolation between HTTP serving and subprocess/container management.
- Rejected: A separate OS process clearly separates producer (API) and consumer (worker) responsibilities.

### Redis / Celery / RabbitMQ queue
- Pros: Push-based job delivery and high throughput without polling delay.
- Cons: Introduces an extra broker service and operational complexity before the core judge works.
- Rejected for V1: Polling SQLite teaches the producer-consumer pattern without extra infrastructure; Redis is a documented scaling optimization.

### MicroVMs / gVisor / nsjail
- Pros: Stronger kernel-level isolation than standard Docker containers.
- Cons: Higher setup complexity on standard Ubuntu development machines within the project timeline.
- Rejected for V1: Standard Docker with hardened flags is practical and sufficient for a portfolio demonstration, provided its limitations are explicitly documented.

## Consequences
- **Security boundary:** Docker shares the host kernel and relies on the Docker daemon; this setup is explicitly documented as a portfolio demonstration, not a hardened multi-tenant public judge.
- **Latency trade-off:** Spawning a new Docker container per submission adds startup overhead (to be measured in Level 8's benchmark).
- **Failure recovery requirement:** Because the worker is a separate process, a crash mid-judge can leave a row stuck in `JUDGING`, which Level 8 addresses via stuck-submission timeout recovery.
