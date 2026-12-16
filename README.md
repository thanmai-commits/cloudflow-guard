# CloudFlow Guard

CloudFlow Guard tests whether repeated delivery of one business event causes
duplicate side effects. The local example sends separate SQS messages with
identical order data, then counts simulated payments in SQLite. This models
logical duplicates, not AWS replica failures or internal redelivery timing.

**Development build 0.1.0.dev1** provides `version`, `doctor`, `validate`
and `run`. Each completed run produces a terminal verdict, JSON and JUnit XML.
See the [project handover](docs/PROJECT_STATUS.md) for verification evidence.

## Install from a checkout

Develop with CPython 3.15. The tested range on Apple Silicon is 3.12–3.15.
See the [compatibility matrix](docs/TECHNOLOGY_STACK.md) for platform limits.
For a new checkout run `python3.15 -m venv .venv` before activation.

```sh
source .venv/bin/activate
python -m pip install --require-hashes -r requirements-dev.lock
python -m pip install --no-deps --no-build-isolation -e .
python -m pip check
cloudflow version
cloudflow --help
cloudflow validate scenarios/duplicate-order.yaml
```

Validation accepts one UTF-8 mapping up to 16 KiB. Errors exit 2 without
network access. See the [schema](docs/PRODUCT_SPEC.md) and
[example](scenarios/duplicate-order.yaml). The YAML cannot select an executable.

## Run local infrastructure

Use Docker Desktop on Apple Silicon or a compatible Docker engine with Compose.
Check for another listener first. If port 4566 is occupied, inspect its owner.
Leave unrelated services alone. Reuse an existing healthy project instance.

```sh
lsof -nP -iTCP:4566 -sTCP:LISTEN
docker compose config
docker compose up -d --wait --wait-timeout 45
docker compose ps
cloudflow doctor
```

[Compose](compose.yaml) pins floci/floci 2.7.0 by multi-platform digest,
publishes only 127.0.0.1:4566 and stores disposable data in memory. It uses
the image health check without host directories, privileged mode or Docker
socket access. Keep this instance dedicated to CloudFlow Guard.

Doctor checks the active Python, Docker CLI, Compose, local engine socket,
fixed endpoint, [Floci health](https://floci.io/floci/configuration/endpoints/)
and a signed, read-only ListQueues call. It never creates or deletes queues.
Exit 0 means these checks passed. Exit 2 means at least one failed.

The SDK uses explicit dummy credentials and region, isolated configuration,
no proxies and a final HTTP destination check. No AWS login is needed.
The [adapter](src/cloudflow_guard/adapters/sqs.py) verifies queue names,
account and ownership tags before cleanup. See [safety limits](docs/ARCHITECTURE.md).
These checks cannot sandbox other code or authenticate a local listener.

## Compare the example workers

From the checkout root with the environment active and doctor passing,
run each command separately. The first deliberately exits 1. Select only
trusted Python workers. They run with your permissions and are **not sandboxed**.

```sh
cloudflow run scenarios/duplicate-order.yaml --worker examples/buggy.py --report-dir reports/buggy
echo $?
cloudflow run scenarios/duplicate-order.yaml --worker examples/safe.py --report-dir reports/safe
echo $?
```

| Verified control | Sent | Consumed | Payment rows | Total cents | Verdict | Exit |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| [Buggy](examples/buggy.py) | 3 | 3 | 3 | 30000 | FAIL | 1 |
| [Safe](examples/safe.py) | 3 | 3 | 1 | 10000 | PASS | 0 |

The [shared consumer](examples/order_worker.py) commits each transaction
before acknowledging the input. Only the safe worker enforces a unique order
ID. The engine checks the exact acknowledged IDs and independently reads the
ledger. See the [adapter contract](docs/ARCHITECTURE.md#trusted-python-adapter-contract).

## Exit codes and reports

- **0** — All assertions, cleanup and required reports succeeded.
- **1** — At least one business assertion failed after valid execution,
  successful cleanup and reporting.
- **2** — Invalid input, interruption or an operational error. This takes
  precedence over mismatches. Inspect the terminal diagnostic first.

The default output root is `reports`. Each run creates a private directory
under the selected root. Use `<root>/<run_id>/report.json` for measurements
and `<root>/<run_id>/junit.xml` for CI test cases. See the [schema and real
example](docs/REPORTS.md). Use a local path without symlinks or parent
traversal. Ignore incomplete artifacts if publication fails.

### CI shell example

After installing from the lock in a dedicated job with Docker, run the safe
control and keep its exit code. Configure the CI test collector to read
`reports/ci/*/junit.xml` even on failure. Use a clean workspace per job.

```sh
set -eu
trap 'docker compose down' EXIT
docker compose up -d --wait --wait-timeout 45
cloudflow doctor
cloudflow run scenarios/duplicate-order.yaml --worker examples/safe.py --report-dir reports/ci
```

### Current limits

Use a dedicated loopback Floci instance, a POSIX main thread, default child
reaping, SQLite 3.37+ and a filesystem supporting hard links. macOS ARM64
was tested. Linux execution is pending. Detached descendants and arbitrary
code containment are outside the trusted worker contract. Forced termination
can leave queues, temporary files or incomplete reports.

## Test and shut down

```sh
python -m pytest -q tests/unit
python -m pytest -qs tests/integration
```

Unit tests are the default and require no Docker or network. Integration tests
require the real emulator and fail when unavailable. They create temporary
queues, including a second queue to verify cleanup isolation. Leave the service
up between runs. When finished, `docker compose down` removes the project
container and its disposable state.

The outage check runs separately because it requires the opposite service
state. Only when the dedicated instance is idle and healthy, run this
subshell to pause and automatically resume it without discarding data.

```sh
(
  set -e
  docker compose pause floci
  trap 'docker compose unpause floci' EXIT
  python -m pytest -q tests/outage/check_unavailable.py
)
cloudflow doctor
```

### Troubleshooting

- If the engine check fails, start Docker Desktop and verify local socket
  permissions. Remote Docker contexts are outside the supported setup.
- For health failures check `docker compose ps` and `docker compose logs floci`.
  A healthy container alone does not prove that SQS requests work.
- If ListQueues fails, verify the pinned image and the exact FLOCI_BASE_URL.
  A different account, hostname or FIFO queue can cause validation failure.
  Do not loosen URL checks or supply AWS credentials.
- If ownership cannot be verified, investigate the specific run name.
  Never delete by prefix. A hard crash can leave temporary queues behind.

## Contributing

The cloudflow script points to the Typer app in src/cloudflow_guard/cli.py.
Keep diagnostic I/O in doctor.py and Docker-free tests in tests/unit.
Editable installs pick up Python edits. Reinstall after changing entry points.
To update pins, review pyproject.toml and rerun the command at the top of
requirements-dev.lock using uv 0.13.16. Review hashes and licenses before merging.

```sh
ruff check .
ruff format --check .
python -m pytest tests/unit --cov=cloudflow_guard
python -m build --no-isolation
python -m twine check --strict dist/*
```

Include the problem, changes and verification results with contributions.
See the [spec](docs/PRODUCT_SPEC.md), [architecture](docs/ARCHITECTURE.md)
and [plan](docs/IMPLEMENTATION_PLAN.md). Licensed under [Apache-2.0](LICENSE).
