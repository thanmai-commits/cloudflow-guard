# Milestones and review gates

Phases 0–5 are complete. Phase 6 local verification passed. Hosted integration
awaits verification of the Floci pull fix.
See [current status](PROJECT_STATUS.md) and [verification history](BUILD_LOG.md).
The first sections retain the acceptance checks for reproducibility. Reuse
working environments. Phase 7 is gated separately.

## 0 — Decide feasibility

Inspect tools, compare alternatives and specify the smallest test. Accept
when the five planning files agree on input, safety, outcomes and open risks.
Verify with git status --short and the checks in [the log](BUILD_LOG.md).

## 1 — Package and CLI

Preserve working environments during compatibility checks. Add src layout,
pyproject.toml, Apache-2.0 license, ignore rules, contribution guidance,
version and CLI help. Resolve Typer, Rich, Boto3, Pydantic v2, PyYAML,
pytest, pytest-cov, Ruff, build and Twine across the supported matrix. Review direct and transitive
licenses, record exact tested versions and hashes in requirements-dev.lock
including build tools. Require a clean install and working entry point.

```sh
python -V
python -m pip install --require-hashes -r requirements-dev.lock
python -m pip install --no-deps --no-build-isolation -e .
python -m pip check
cloudflow version
cloudflow --help
python -m pytest tests/unit
```

## 1.5 — Compatibility audit

Verify stable upstream versions, test isolated candidates, retain rollback
files and validate both distributions with python -m twine check --strict dist/*.
See [tested versions](TECHNOLOGY_STACK.md) before changing CI or packaging.

## 2 — Local infrastructure (verified locally)

Compose pins [Floci 2.7.0](TECHNOLOGY_STACK.md#phase-2-infrastructure-decision).
The client isolates credentials and validates endpoints. Doctor checks health
and read-only SQS access. Live tests verify creation, tag ownership, URL
identity and cleanup after success and failure. Reuse a healthy project
instance. Follow the [startup guide](../README.md#run-local-infrastructure)
if needed. Doctor should exit 2 when unavailable and 0 when ready.

```sh
docker compose config -q
cloudflow doctor
python -m pytest -q tests/unit
python -m pytest -qs tests/integration
```

## 3 — Scenario and queue lifecycle (verified locally)

Reuse `local_client` and `owned_queue` from Phase 2. Add offline validation,
the strict schema, fixture and injection. Reject malformed or executable YAML
before network access. Require three distinct message IDs with equal bodies,
no cross-run deletion and cleanup after partial sends. Run live tests against
the dedicated Compose instance.

```sh
cloudflow validate scenarios/duplicate-order.yaml
python -m pytest tests/unit/test_config.py tests/unit/test_cleanup.py tests/integration/test_injection.py
```

For the separate paused-service test follow the [outage procedure](../README.md#test-and-shut-down).

## 4 — Worker and ledger (verified locally)

The Python API runs trusted subprocesses, checks receipts and reads each
ledger. See the [worker comparison](../README.md#compare-the-example-workers). Verify real consumption,
transactions, early exits, hang termination, missing state, malformed receipts
and independent SQLite observations. Require 3/30000 and 1/10000 respectively.

```sh
python -m pytest tests/unit/test_worker.py tests/unit/test_sqlite.py tests/integration/test_workers.py
```

## 5 — End-to-end verdicts (verified locally)

The public CLI runs both controls. Tests parse [JSON and JUnit](REPORTS.md),
check output isolation and cover interruption, worker descendants, cleanup
failures and error precedence. Run each command independently. Expect exit 1 then 0.
Require exit 2 on infrastructure failure and preserved diagnostic evidence.

```sh
cloudflow run scenarios/duplicate-order.yaml --worker examples/buggy.py --report-dir reports/buggy
cloudflow run scenarios/duplicate-order.yaml --worker examples/safe.py --report-dir reports/safe
python -m pytest tests/unit tests/integration
```

## 6 — Release candidate

Implemented the [read-only workflow](../.github/workflows/ci.yml), verified
action pins, hash-locked installs, four stable Python minors, an 80% minimum
statement coverage gate, real Floci with an isolated outage and unconditional
Compose teardown, and a fresh wheel installation check. The candidate also
includes the [security and license review](AUDIT.md), community files,
[demo](DEMO.md) and [evaluation guide](EVALUATION.md).

[Local results](BUILD_LOG.md) include macOS ARM64 and emulated Linux AMD64.
Repeat the [verification commands](../CONTRIBUTING.md#verification) and
[packaging procedure](../CONTRIBUTING.md#packaging). After owner review
and authorized push, require all four hosted unit jobs, integration and
packaging on the same commit. Inspect the evidence before any release
decision. No release, tag or publication is automated.

## 7 — Beta decision

Requires reviewed candidate and separate explicit authorization for external
publication and outreach. Repeat Phase 6 checks on a clean checkout. Conduct
the [user study](PRODUCT_SPEC.md), document friction and prioritize fixes
in ROADMAP.md. Record evidence for a continue, revise or stop decision.
No automatic publishing.
