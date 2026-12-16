# CloudFlow Guard handover

**2026-12-16 · Phases 3 and 4 verified · 0.1.0.dev1**

Local main and cached origin/main started at 43dcb4c. Changes since then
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

## Current verification

The complete suite on macOS ARM64 passed 144 unit tests (97% statement
coverage) and seven live integration tests. The Phase 3 outage case runs
separately. All test queues were removed. The local wheel passed the same
144 unit tests across 3.12–3.15. Lint, formatting, dependency, build and
strict distribution checks passed. See [test commands](../README.md#test-and-shut-down)
and the [milestone log](BUILD_LOG.md).

## Limits and next steps

Use the dedicated pinned emulator. The engine requires a POSIX main thread
without another interval timer. SDK routing cannot sandbox other code. Tag
verification and deletion are separate operations. Inspect uncertain creates
individually and never sweep queues. Linux AMD64 runtime remains untested.

Workers are trusted code. A matching receipt establishes reported input
coverage, not proof against dishonest adapters. This tests simulated payments
and repeated logical events only. No external payment system is involved.

Await explicit approval for [Phase 5](IMPLEMENTATION_PLAN.md#5--end-to-end-verdicts)
to expose run and reporters. Keep execution errors distinct from assertion
failures. Commits, pushes and release publication remain separate decisions.
