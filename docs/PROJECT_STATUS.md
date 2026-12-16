# CloudFlow Guard handover

**2026-12-16 · Phase 5 verified · 0.1.0.dev1**

Local main and cached origin/main started at 08e8825. Changes since then
are local and uncommitted. No live remote check this session.

## Delivered scope

- Phase 0 defined the [scenario and product scope](PRODUCT_SPEC.md).
- Phases 1 and 1.5 delivered packaging, version and doctor commands, locked
  dependencies and Python 3.12–3.15 compatibility checks.
- Phase 2 established isolated loopback SQS, ownership tags and verified cleanup.
- Phase 3 added offline validate, strict schema and deadline-bound injection
  of separate messages with identical business data. 109 unit tests, four
  live tests and one separate paused-service test passed on CPython 3.15.3.
  Doctor recovered after unpause. See [build evidence](BUILD_LOG.md).

- Phase 4 delivered the [Python execution API](../README.md#compare-the-example-workers),
  trusted subprocess handling, receipt verification and independent SQLite
  observations. Both adapters consumed three distinct messages. The buggy
  ledger had three rows totaling 30000 cents and failed both expectations.
  The safe ledger had one row totaling 10000 cents and passed.

- Phase 5 delivered [public CLI execution](../README.md#compare-the-example-workers),
  sanitized [JSON and JUnit reports](REPORTS.md), operational error precedence
  and worker process-group cleanup before reaping the leader.

## Current verification

On macOS ARM64 and CPython 3.15.3, 167 unit tests passed with 97% statement
coverage, nine live Floci tests passed and two separate paused-service tests
passed. CLI controls each sent and consumed three messages. Buggy exited 1
with 3 rows and 30000 cents. Safe exited 0 with 1 row and 10000 cents.
Both report pairs parsed, cleanup succeeded and zero queues remained.
The dedicated container was left running. Ruff, pip check, package build,
strict Twine and whitespace checks passed.

Targeted macOS 3.12 tests passed on the kqueue path (39 passed, one
waitid-only test skipped). Phase 4's full wheel matrix is historical.
See [commands and evidence](BUILD_LOG.md) for scope and limitations.

## Limits and next steps

Use the dedicated pinned emulator. The engine requires a POSIX main thread
without another interval timer. SDK routing cannot sandbox other code. Tag
verification and deletion are separate operations. Inspect uncertain creates
individually and never sweep queues. Linux AMD64 runtime remains untested.

Workers are trusted code. A matching receipt establishes reported input
coverage, not proof against dishonest adapters. This tests simulated payments
and repeated logical events only. No external payment system is involved.

Use default SIGCHLD handling and a trusted report root supporting hard links.
The runner handles same-group descendants under its foreground worker contract.
Forced termination, detached processes and concurrent child reapers are outside
that contract. Each file is published separately. Discard incomplete artifacts.

Await explicit approval for [Phase 6](IMPLEMENTATION_PLAN.md#6--release-candidate).
Hosted CI, Linux verification and release preparation remain open. No commit,
push, tag or publication is authorized by this handover.
