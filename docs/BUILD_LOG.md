# Build log

## 2026-12-16 — Phase 0, pending owner review

Initial main branch had no commits, tracked files or configured remote.
Only .git and .venv were present. No application, tests or Compose definition.
Reviewed official sources linked in the [spec](PRODUCT_SPEC.md) and
[architecture](ARCHITECTURE.md). Drafted those documents, AGENTS.md,
the [plan](IMPLEMENTATION_PLAN.md) and this log.

### Inspection commands

```sh
pwd
ls -a
git status --short
git status -sb
git ls-files
git remote
git --version
uname -sm
sw_vers
which python3.12 docker gh
which uv pyenv
ls -d /opt/homebrew/opt/python@3.12 /Library/Frameworks/Python.framework/Versions/3.12
ls -a .venv
.venv/bin/python -c 'import platform,sqlite3;print(platform.python_version(),platform.machine(),sqlite3.sqlite_version)'
.venv/bin/python -m pip list
docker --version
docker compose version
docker info --format '{{.ServerVersion}} {{.Architecture}} {{.OperatingSystem}}'
docker image ls --filter 'reference=*floci*' --digests
gh --version
```

- macOS 27.3 arm64, Git 2.54.0, gh 2.107.0. Python 3.12 missing from
  PATH and checked install locations. Neither uv nor pyenv found on PATH.
  Existing .venv uses 3.15.3 arm64, SQLite 3.55.0, pip 26.3.1 and
  boto3/botocore 1.45.1. Pip disabled its unwritable cache. No packages changed.
- Docker CLI and Desktop engine 29.10.1 aarch64, Compose v5.8.1. Sandbox
  first denied Docker socket access. Approved read-only retry succeeded.
  No matching cached Floci reference appeared. No pull or service startup.
- Proceed conditionally with one standard queue and one ledger. Require
  input receipts to catch partial processing, plus independent payment checks.
  Validate ownership and local routing before trusting queue responses.
- No runtime tests possible yet. No image pin, dependency compatibility
  certification, CI results or external feedback. Floci upstream identifies
  MIT licensing. No code vendored. Full dependency review awaits resolution.
  Python 3.12 setup is the first implementation blocker.

Documentation verification — git status --short -uall listed exactly the five
requested files. An inline .venv/bin/python check passed for five Markdown
headings, balanced code fences and resolving relative links. No pytest run.

## 2026-12-16 — Phase 0 approved, Phase 1 pending review

Added pyproject.toml, requirements-dev.lock, .gitignore, README.md, LICENSE,
src/cloudflow_guard/{__init__,cli,doctor}.py and tests/unit/test_cli.py.
Copied the standard Apache-2.0 license text including appendix from installed
s3transfer's LICENSE.txt. No implementation code reused. Reviewed installed
dependency metadata via importlib.metadata.distributions. Observed MIT, ISC,
BSD, Apache-2.0 and PSF-2.0 terms. No obvious conflict for separately installed
dependencies. Windows-only colorama was outside the tested platforms.

Preserved the existing Python 3.15.3 .venv per owner request. Set the minimum
to 3.12 and separately verified the wheel with project-local CPython 3.12.16.
Only Typer and Rich are runtime dependencies. The development extra includes
build tools and planned SDK and schema dependencies. The script entry point
loads the Typer app and version comes from distribution metadata.

Sandbox network failures required approved retries for downloads. Local
tooling and temporary verification files live under ignored .tools.
Principal commands executed from the root (cache and verbosity flags omitted):

```sh
.venv/bin/python -m pip install --target .tools uv
.tools/bin/uv --cache-dir .tools/cache pip compile pyproject.toml --extra dev --universal --generate-hashes -o requirements-dev.lock
.tools/bin/uv --cache-dir .tools/cache python install 3.12 --install-dir .tools/python --no-bin
.tools/python/cpython-3.12.16*/bin/python3.12 -m venv .tools/check
.tools/check/bin/python -m pip install --require-hashes -r requirements-dev.lock
source .venv/bin/activate
python -m pip install --require-hashes -r requirements-dev.lock
python -m pip install --no-index --no-deps --no-build-isolation -e .
python -m pip check
cloudflow version
cloudflow --help
cloudflow doctor
ruff format src tests
ruff check .
ruff format --check .
python -m pytest -q tests/unit --cov=cloudflow_guard
python -m build --no-isolation
unzip -Z1 dist/*.whl
.tools/check/bin/python -m pip install --no-index --no-deps dist/*.whl
.tools/check/bin/python -m pip check
.tools/check/bin/cloudflow version
.tools/check/bin/python -m pytest -q tests/unit
git status --short -uall
```

Ruff lint and formatting passed. Built sdist and wheel. Both environments
passed pip check, printed CloudFlow Guard 0.1.0.dev1 and passed 16 unit tests.
Editable install reported 100% statement coverage (57 statements). The
sandbox denied Docker engine access initially. Approved doctor retry detected
Docker CLI and engine 29.10.1 and Compose 5.8.1. Floci health unreachable,
exit 2 as expected. Tests simulate healthy, malformed and unavailable
responses. No live positive Floci check, Linux run or SQS operations.
Doctor probes tool availability and health only. Phase 2 remains gated.

## 2026-12-16 — Phase 1.5 compatibility audit

Initial main had no commits and 14 untracked project files. Preserved source,
tests, license and historical log. No nested agent files, interpreter pins,
CI workflows, integration tests or Compose configuration existed. Reviewed
the package, lock, environment configs, instructions, docs and unit tests.
Both original environments passed 16 tests before changes.

Verified Python.org releases and support dates, PyPI latest stable versions,
Python metadata, yanks and advisories. See [matrix](TECHNOLOGY_STACK.md).
The offline cache lacked Twine. Approved downloads supplied wheels and local
3.13/3.14 runtimes. No system or Homebrew changes. Tested candidate dependencies
before adopting the manifest. Kept the Python floor, narrowed runtime ranges,
pinned the backend and added Twine. Final lock pins and hashes match candidate.

Principal verification commands (repeated per environment where applicable):

```sh
git status --short -uall
sw_vers
uname -m
brew --version
brew list --versions python@3.15
docker --version
docker compose version
.venv/bin/python -m pytest -q
.tools/check/bin/python -m pytest -q
python3.15 -m venv .tools/audit/candidate
.tools/bin/uv --cache-dir .tools/cache python install 3.13 3.14 --install-dir .tools/python --no-bin
.tools/bin/uv --cache-dir .tools/cache pip compile pyproject.toml --extra dev --universal --generate-hashes -o requirements-dev.lock --offline -q
mv .venv .venv-phase1
python3.15 -m venv .venv
source .venv/bin/activate
python -m pip install --find-links .tools/audit/mac --require-hashes -r requirements-dev.lock -q
python -m pip install --no-deps --no-build-isolation -e . -q
python -m pip check
cloudflow --help
cloudflow version
cloudflow doctor
ruff check .
ruff format --check .
python -m pytest --cov=cloudflow_guard -q
python -m build --no-isolation
python -m twine check --strict dist/*
```

Also ran pip download with binary-only hashes, uv pip install with
--python-platform x86_64-manylinux_2_28 for each minor, and installed the
built wheel using pip install --no-index --no-deps --force-reinstall dist/*.whl
in each audit environment. All four passed 16 tests, help/version, pip check,
Twine and offline SDK, strict Pydantic, native YAML and SQLite smoke checks.
Primary .venv had 100% statement coverage (57 statements). Ruff and both
builds passed. Sandbox denied Docker socket access. Approved retry confirmed
engine connectivity and exit 2 for unreachable Floci. Linux execution pending.

Original .tools/check and its 3.12 interpreter remain intact. The ignored
.venv-phase1 backup contains absolute paths and must return to its original
.venv location before reuse. Original lock saved in .tools/audit/original.lock.
Phase 2 remains gated.
