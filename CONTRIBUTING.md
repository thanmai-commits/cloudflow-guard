# Contributing to CloudFlow Guard

Read the [spec](docs/PRODUCT_SPEC.md), [architecture](docs/ARCHITECTURE.md),
[code of conduct](CODE_OF_CONDUCT.md) and [security policy](SECURITY.md).
Use synthetic orders and reviewed adapters. Reproduce a problem on a topic
branch with the smallest scenario and record the exact exit, expected
effect, observed effect, cleanup and platform. Sanitize paths and logs.

## Development install

Use a clean checkout or reuse a working development environment. On a new
checkout, select an installed CPython 3.12–3.15 and run from the root.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --require-hashes --only-binary=:all: -r requirements-dev.lock
python -m pip install --no-index --no-deps --no-build-isolation -e .
python -m pip check
cloudflow version
cloudflow validate scenarios/duplicate-order.yaml
```

The editable install exposes the Typer entry point in
`src/cloudflow_guard/cli.py`. Reinstall it after metadata changes.
Review the [technology policy](docs/TECHNOLOGY_STACK.md) before changing
dependencies. Use the uv command at the top of the lock with a populated
cache, review every changed pin, hash, advisory and license, and rerun
all supported minors.

## Verification

```sh
ruff check .
ruff format --check .
python -m pytest -q -rs tests/unit --cov=cloudflow_guard --cov-report=term-missing --cov-fail-under=80
git diff --check
```

Unit tests run without Docker. For live tests use the [dedicated emulator](README.md#run-local-infrastructure).
Keep it running between checks. Use a new output root for each control pair.

```sh
cloudflow doctor
python -m pytest -q tests/integration
python -I scripts/check_controls.py "reports/check-$(python -c 'import uuid; print(uuid.uuid4().hex)')"
```

The script checks exit 1 for buggy, 0 for safe, both JSON and JUnit pairs
and the queue set. For the **separate** outage check, first ensure no other
runs are active on the healthy dedicated service. Expect exit 2 within
the test and successful doctor after recovery.

```sh
(
  set -e
  trap 'docker compose unpause floci' EXIT
  docker compose pause floci
  python -m pytest -q tests/outage/check_unavailable.py
)
cloudflow doctor
```

## Packaging

Use an empty output directory. Download only locked wheels for the clean
consumer install. The wheel contains the CLI and library. Run demo commands
from a checkout or unpacked source distribution for examples and Compose.

```sh
work=$(mktemp -d)
python -m build --no-isolation --outdir "$work/dist"
python -m twine check --strict "$work"/dist/*
python -m pip download --only-binary=:all: --require-hashes -r requirements-dev.lock -d "$work/wheels"
python -m venv "$work/consumer"
"$work/consumer/bin/python" -m pip install --no-index --find-links "$work/wheels" "$work"/dist/*.whl
python scripts/check_dist.py "$work/dist" "$work/consumer"
```

## Submit a small pull request

Add a regression that fails before a fix. Describe the behavior, explain
the decision and attach sanitized results and skipped checks. Keep runtime
state, secrets and environment directories out of Git. Update relevant
docs and both handover files for milestones. The
[workflow](https://github.com/thanmai-commits/cloudflow-guard/blob/main/.github/workflows/ci.yml)
must pass before release review. Never post a suspected vulnerability in a PR.
