# Roadmap

## Candidate review

Verify the frozen duplicate-order scenario on the hosted Linux matrix,
review the CI artifacts and confirm a private disclosure route. Address
reproducible correctness, cleanup, installation and safety issues first.
A public prerelease requires a separate decision.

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
