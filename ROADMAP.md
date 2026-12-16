# Roadmap

## Decision · experimental continuation

The reviewed duplicate-order example passed on hosted Linux. Private
vulnerability reporting is enabled. Recommend a limited public beta to
learn whether real teams want this workflow. Publication and outreach
require separate owner approval.

After release, prioritize security reports, cleanup failures, incorrect
verdicts and installation problems. Monitor registry access and distinguish
Docker health snapshots from SQS recovery in outage diagnostics. Recheck
pinned dependencies and action releases during maintenance.

## Before expanding the scope

[Evaluation](docs/EVALUATION.md) is pending. Ask three independent teams
to adapt a real local consumer and compare the result with their pytest
fixtures. Look for repeat CI use, diagnose unclear verdicts and count how
often the SQLite contract forces artificial instrumentation.

Prioritize recurring blockers by impact and evidence. If teams need a
second ledger solely to satisfy the test, reconsider the observation
contract. If an existing fixture is simpler, document that outcome and
reassess whether a separate tool is warranted. No additional services or
features are scheduled.
