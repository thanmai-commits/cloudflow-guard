# Milestones and review gates

Each phase depends on explicit approval of the previous one. Commands below
are planned acceptance checks, not completed work. Run from the repository
root with the [primary development environment](TECHNOLOGY_STACK.md) active from Phase 1 onward.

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

## 2 — Local infrastructure

Requires Docker Desktop or Linux Docker and a free loopback port. Inspect a
specific Floci release manifest, verify linux/arm64 and linux/amd64, pin its
index digest in compose.yaml and record tested platforms. Implement doctor
and the shared network guard. Test hostile environment values, URL variations,
redirects and absence of credential file reads using synthetic fixtures.
Require doctor exit 2 with emulator down and 0 when ready. Verify exact URL,
create-time tags and safe teardown in a disposable instance before Phase 3.

```sh
docker compose config
cloudflow doctor
docker compose up -d --wait
cloudflow doctor
python -m pytest tests/unit/test_safety.py tests/integration/test_floci.py
docker compose down
```

## 3 — Scenario and queue lifecycle

Requires verified emulator behavior. Implement validate, strict schema,
fixture, isolated creation, injection and cleanup together. Reject malformed
or executable YAML before I/O. Require three distinct message IDs with equal
bodies, no cross-run deletion and cleanup after partial sends. Run integration
commands in this and later phases between Compose up and down as above.

```sh
cloudflow validate scenarios/duplicate-order.yaml
python -m pytest tests/unit/test_config.py tests/unit/test_cleanup.py tests/integration/test_sqs.py
```

## 4 — Worker and ledger

Requires queue lifecycle. Implement trusted subprocess contract, receipt,
buggy and safe examples and read-only adapter. Verify real consumption,
transactions, early exits, hang termination, missing state, malformed receipts
and independent SQLite observations. Require 3/30000 and 1/10000 respectively.

```sh
python -m pytest tests/unit/test_worker.py tests/unit/test_sqlite.py tests/integration/test_workers.py
```

## 5 — End-to-end verdicts

Requires both workers. Connect run, terminal and file reporters. Test JSON
and XML parsing, separate report paths, interruption, cleanup failures and
exit precedence. Run each command independently. Expect exit 1 then 0.
Require exit 2 on infrastructure failure and preserved diagnostic evidence.

```sh
cloudflow run scenarios/duplicate-order.yaml --worker examples/buggy.py --report-dir reports/buggy
cloudflow run scenarios/duplicate-order.yaml --worker examples/safe.py --report-dir reports/safe
python -m pytest tests/unit tests/integration
```

## 6 — Release candidate

Requires repeatable local outcomes. Test all supported Python minors. Add Linux CI with read-only contents,
verified upstream action SHAs, separate Docker-free unit and real integration
jobs, readiness checks and unconditional Compose teardown. Integration tests
must assert exact CLI statuses and values for both controls. Verify wheel
installation in a fresh environment. Review resource boundaries, licenses,
security policy, issue and PR templates, changelog, roadmap and README with
Mermaid, sourced comparison, setup, contract, limitations and contribution
steps. Aim for 80% core coverage and review missed failure paths.

```sh
ruff check .
ruff format --check .
python -m pytest tests/unit --cov=cloudflow_guard --cov-report=term-missing
python -m pytest tests/integration
python -m build --no-isolation
```

## 7 — Beta decision

Requires reviewed candidate and separate explicit authorization for external
publication and outreach. Repeat Phase 6 checks on a clean checkout. Conduct
the [user study](PRODUCT_SPEC.md), document friction and prioritize fixes
in ROADMAP.md. Record evidence for a continue, revise or stop decision.
No automatic publishing.
