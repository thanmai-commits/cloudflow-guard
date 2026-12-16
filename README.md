# CloudFlow Guard

CloudFlow Guard aims to help backend teams test whether duplicate cloud events
produce duplicate business effects. The first planned scenario sends three
copies of one order and counts simulated payments in SQLite.

**Development build 0.1.0.dev1** supports `cloudflow version` and
`cloudflow doctor`. Integration tests exercise the local SQS queue lifecycle.
Scenario validation, worker execution and payment reports are still planned.
See the [project handover](docs/PROJECT_STATUS.md) for evidence and next steps.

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
```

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
