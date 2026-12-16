# CloudFlow Guard handover

**2026-12-16 · Phase 6 local checks passed · 0.1.0 candidate**

On 2026-12-16 local main, origin/main and live GitHub main matched at
`59f70f2`. [Run 49901399025](https://github.com/thanmai-commits/cloudflow-guard/actions/runs/49901399025)
passed all four unit jobs and packaging. Docker Hub rejected the Floci pull
before integration tests started. The isolated pull fix passed locally and
awaits a new hosted run.

## Delivered scope

- Phases 0–1.5 defined the [product](PRODUCT_SPEC.md), package, CLI,
  interpreter policy and hashed development lock.
- Phases 2–4 added dedicated loopback Floci, owned SQS queues, strict
  offline YAML validation, repeated messages, trusted foreground Python
  workers, exact ID receipts and independent read-only SQLite observation.
- Phase 5 delivered CLI execution, bounded group cleanup before reaping,
  operational error precedence and sanitized [JSON and JUnit](REPORTS.md).
- Phase 6 added [CI](../.github/workflows/ci.yml), distribution checks,
  community guidance and [demo](DEMO.md). Disabled SDK UDP telemetry,
  suppressed unexpected key names in validation logs and required exact
  queue absence after delete. No new application features or dependencies.

## Candidate verification

| Check | Local evidence |
| --- | --- |
| macOS ARM64 | CPython 3.15.3, 170 unit passed, 711/736 statements (96.60%), 9 live and 2 paused-service tests passed |
| Existing Mac wheel environments | 3.13.18, 3.14.11 and 3.15.3 each passed 170. 3.12.16 passed 169 with one waitid-only skip. Its kqueue path passed. |
| Linux AMD64 under Docker emulation | CPython 3.15.3, 170 unit passed, 708/736 statements (96.20%), 9 live passed against the AMD64 Floci image |
| Controls | Both sent and consumed 3 distinct IDs. Buggy returned 1 with 3 payments / 30000 cents. Safe returned 0 with 1 / 10000. Outage returned 2. |
| Reports and cleanup | Both JSON and JUnit pairs checked. Unrelated queues preserved. Final listing empty. Mac Floci resumed and healthy. |
| Tooling | Ruff lint and format, pip check, actionlint, build, strict Twine, runtime-only wheel install, offline validation and whitespace checks passed. |
| [Audit](AUDIT.md) | 54 pins, 830 verified hashes, zero active PyPI advisories listed. No real credential identified in local history or pending files. |

See [compatibility](TECHNOLOGY_STACK.md) and [verification history](BUILD_LOG.md).
The [version decision](../CHANGELOG.md) reserves the prerelease flag for
GitHub. Python treats the built 0.1.0 distribution as final. No publication.

## Boundaries and review gate

Keep the emulator dedicated. Uncertain creates can leave resources. Never
sweep queues. Workers run with the user's permissions. Receipts require
honest instrumentation. Use a POSIX main thread with default child reaping
and no competing timer. Detached descendants and forced termination can
escape cleanup. Use trusted local storage with hard links and SQLite 3.37+.
Discard incomplete report pairs. This experiment models logical duplicates
and simulated payments only.

1. Review the CI fix and authorize Git operations separately.
2. Require native hosted Ubuntu AMD64 CI for the exact reviewed commit.
   Inspect all four unit rows, live controls, outage, teardown and package
   artifacts. Rerunning the old commit will use the old workflow.
3. Private vulnerability reporting is disabled. Consider enabling it before
   inviting testers. [SECURITY.md](../SECURITY.md) describes the fallback.
4. Decide separately whether to authorize Phase 7 and a GitHub prerelease.
   [Three independent team evaluations](EVALUATION.md) are pending and
   required before expanding scope. No tag, release, PyPI upload or outreach.
