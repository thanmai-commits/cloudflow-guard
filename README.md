# CloudFlow Guard

CloudFlow Guard aims to help backend teams test whether duplicate cloud events
produce duplicate business effects. The first planned scenario sends three
copies of one order and counts simulated payments in SQLite.

**Development status** — Only the version and local diagnostics commands
are implemented. Scenario execution and the Floci Compose stack are planned.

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
cloudflow doctor
```

Doctor checks the Docker CLI, Compose plugin, local Docker engine and
[Floci health](https://floci.io/floci/configuration/endpoints/) separately.
It uses the Docker Desktop user socket or /var/run/docker.sock and queries
only http://127.0.0.1:4566/_floci/health for emulator status. Exit 2 is expected
without Floci. Exit 0 means these probes passed. No queue operations are tested.
Docker and Floci are optional for development of the CLI and unit tests.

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
