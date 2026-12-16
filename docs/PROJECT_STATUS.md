# CloudFlow Guard handover

**2026-12-16 · Phase 7 preparation verified · publication awaiting authorization**

**GO for a limited experimental beta based on the reviewed revision.**
The working tree was clean at entry. Local main, cached origin/main, live
GitHub main and the successful [CI run](https://github.com/thanmai-commits/cloudflow-guard/actions/runs/49903463886)
all matched `f050b7ca7a16c7d2c53c65564d4356774997c818`. No local or remote
tags or GitHub releases were found. The proposed tag is `v0.1.0`.

**Publication is on hold.** These documentation edits change the packaged
README and source distribution. Only a reviewed commit with its own green
CI and freshly verified artifacts can become the final release candidate.
Do not attach files from the baseline to another revision.

## Delivered scope

- Phases 0–1.5 defined the [product](PRODUCT_SPEC.md), Python package,
  CLI, compatibility policy and hashed development lock.
- Phases 2–4 added dedicated loopback Floci, owned SQS queues, strict
  offline YAML validation, repeated messages, trusted foreground workers,
  exact ID receipts and independent read-only SQLite observation.
- Phase 5 added CLI execution, bounded process-group cleanup, operational
  error precedence and sanitized [JSON and JUnit](REPORTS.md).
- Phase 6 added CI, security corrections, distribution checks and community
  guides. [The first run](https://github.com/thanmai-commits/cloudflow-guard/actions/runs/49901399025)
  failed at Docker Hub authentication. Pulling with isolated client settings
  and starting Compose with pulling disabled resolved it on the next run.
- Phase 7 verified the exact checkout, hosted artifacts and demo. The
  [release notes](RELEASE_NOTES.md) and [publication checklist](RELEASE.md)
  are prepared. No tag, publication or external outreach occurred.

## Verification at f050b7c

All six hosted jobs and all 68 reported steps succeeded on Ubuntu 24.04.5
AMD64. No skipped steps. The four unit jobs ran the same suite.

| CPython | Unit tests passed | Covered statements | Coverage |
| --- | ---: | ---: | ---: |
| 3.12.16 | 170 | 737/766 | 96.21% |
| 3.13.18 | 170 | 738/766 | 96.34% |
| 3.14.10 | 170 | 707/736 | 96.06% |
| 3.15.2 | 170 | 707/736 | 96.06% |

- Hosted integration on 3.15.2 passed nine live tests and two outage tests.
  Both real CLI report pairs were checked. After resume, doctor and the
  empty-queue assertion passed. The immediate Docker snapshot still read
  unhealthy. CI removed the container and network before a later Docker
  health transition could be confirmed.
- Hosted packaging passed strict Twine, metadata and archive checks,
  runtime-only install, import origin, entry point and offline validation.
- Clean macOS ARM64 checkout on 3.15.3 passed 170 unit tests (711/736,
  96.60%), nine live tests and two outage tests. Docker returned to healthy,
  no queues remained and the dedicated local emulator stayed running.
- Both controls sent and consumed three distinct messages. Buggy recorded
  three payments totaling 30000 cents (FAIL, 1). Safe recorded one totaling
  10000 cents (PASS, 0). Outage returned ERROR, 2.
- [Audit](AUDIT.md) rechecked 54 pins and 830 hashes. No active PyPI
  advisories were listed. No credentials identified in reviewed archives.
  GitHub private reporting was verified enabled. See [SECURITY.md](../SECURITY.md).

See [build evidence and artifact hashes](BUILD_LOG.md) and the
[compatibility matrix](TECHNOLOGY_STACK.md). The Python distribution
version is 0.1.0. GitHub should label the release a prerelease.

## Limits and next decisions

Use synthetic inputs, trusted foreground workers, a dedicated emulator,
POSIX main-thread execution, default child reaping, SQLite 3.37+ and local
storage with hard links. Workers run with user permissions. Forced
termination, detached processes or uncertain creates can leave resources.
Inspect individual resources and discard partial reports. This test cannot
establish AWS timing parity or production safety.

1. Review and authorize the documentation commit and push separately.
   Verify the final SHA, six CI jobs and exact distributions before deciding
   on publication. No PyPI release is planned.
2. After explicit approval, publish the GitHub prerelease and verify the
   tag, attached files and checksums. Record the actual release URL then.
3. Continue experimentally. [Evaluation](EVALUATION.md) is pending. Require
   three independent teams before scope expansion. Prioritize security,
   cleanup and incorrect verdicts. Obtain separate approval before outreach.
