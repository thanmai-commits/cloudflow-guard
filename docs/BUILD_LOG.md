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

## 2026-12-16 — Phase 2 local Floci and endpoint safety

Started on clean main at aa0506d with 16 passing unit tests. Darwin arm64,
macOS 27.3, Python 3.15.3, Docker 29.10.1 and Compose 5.8.1. Initial doctor
with socket access passed Docker and failed Floci (2). No existing project
container or port listener. Verified upstream release, image index and native
architecture as recorded in [technology stack](TECHNOLOGY_STACK.md).
Compose binds loopback and uses temporary storage and the image health check.
Promoted the already locked Boto3 to runtime. Offline uv recompilation left
the lock unchanged. Doctor now performs read-only ListQueues. Integration
tests own tagged queues through a scoped adapter. No message injection.

### Commands executed

```sh
git status -sb
git log -2 --oneline
.venv/bin/python -m pytest -q
.venv/bin/cloudflow doctor
docker info --format '{{.Architecture}}'
docker ps -a --filter label=com.docker.compose.project=cloudflow-guard
lsof -nP -iTCP:4566 -sTCP:LISTEN
docker buildx imagetools inspect floci/floci:2.7.0
docker pull --platform linux/arm64 floci/floci:2.7.0
docker image inspect floci/floci:2.7.0 --format '{{.Architecture}} {{json .Config.Healthcheck}} {{json .Config.Volumes}}'
docker compose config
docker compose up -d --wait --wait-timeout 45
docker compose ps
docker inspect cloudflow-guard-floci-1 --format '{{.State.Health.Status}} {{json .Mounts}} {{.HostConfig.Privileged}}'
.tools/bin/uv --cache-dir .tools/cache pip compile pyproject.toml --extra dev --universal --generate-hashes -o requirements-dev.lock --offline -q
source .venv/bin/activate
python -m pip install --no-index --no-deps --no-build-isolation -e . -q
python -m pip check
cloudflow version
cloudflow --help
.venv/bin/cloudflow doctor
ruff check .
ruff format --check .
python -m pytest -q tests/unit --cov=cloudflow_guard
.venv/bin/python -m pytest -qs tests/integration --tb=short
python -m build --no-isolation
python -m twine check --strict dist/*
git diff --check
```

Also queried the GitHub release API, Docker Hub tag API and loopback
/_floci/health with curl. A Python bind check confirmed port availability.
Sandbox DNS, socket and loopback restrictions required approved retries.
The blocked integration attempt raised two fixture errors instead of skipping.
An initial SDK probe failed before queue creation because the Boto3 client
does not implement the context manager protocol. Switched to contextlib.closing.
Ruff flagged nested contexts, corrected before final checks.

### Results

Container healthy, no host mounts, privileged false. Doctor exit 0 including
SQS ListQueues. Final live suite on the Mac (3.15.3) passed 2 tests in 0.13s.
CreateQueue and GetQueueUrl agreed on the numeric origin and account. Example
creation and deletion both confirmed for
http://127.0.0.1:4566/000000000000/cloudflow-075a069204054abfb91d3234b13bbc4d.
The intentional assertion failure cleaned up cloudflow-8114d3d84357438bb483d428d647242b
while cloudflow-f1f24d101d964eea9e3f07fd2e9852c0 remained until its own
scope ended. A final independent ListQueues returned zero queues.

65 unit tests passed, 165 statements covered (100%). Ruff, formatting,
pip check, wheel and source build and strict Twine validation passed.
Installed the wheel with python -m pip install --no-cache-dir --no-index
--no-deps --force-reinstall dist/*.whl in isolated py12, py13, py14 and
candidate environments. All passed pip check and 65 unit tests each.
Linux AMD64 manifest verified only. No Linux host tests. Left the dedicated
emulator running for manual checks. Phase 3 requires separate approval.

## 2026-12-16 — Phase 2 synchronization and handover

`git status --short --branch -uall`, `git branch -vv`, `git log --oneline
--decorate -6` and `git rev-parse HEAD origin/main` showed main at aa0506d,
zero divergence from its tracking ref and no staged changes. Sandbox DNS
blocked the first remote query. An authorized read-only retry of
`git ls-remote --symref origin HEAD refs/heads/main` confirmed GitHub HEAD
and main at aa0506dfb8968da4b86b4329959fb36d33bd5b1d. Phase 2 was local
working-tree content. No commit, push, installation or infrastructure change.

Reviewed implementation, tests and earlier verification evidence. No missing
Phase 2 criterion identified. Added [current status](PROJECT_STATUS.md) and
a milestone handover protocol. Updated the README, spec, plan, architecture
and compatibility table to separate delivered work from the beta target.

Checkpoint commands from the repository root:

```sh
.venv/bin/cloudflow version
.venv/bin/python -m pip check
.venv/bin/python -m pytest -q tests/unit --cov=cloudflow_guard
.venv/bin/ruff check .
.venv/bin/ruff format --check .
docker compose config -q
git status --ignored -s
git diff --check
```

Version 0.1.0.dev1, CPython 3.15.3, 65 passed in 0.29s, 165/165 statements
covered. Dependency, Ruff, Compose configuration and whitespace checks
passed. Pip disabled its unwritable cache. Live integration and distribution
results above are from Phase 2. No live rerun or release attempt here.

### Proposed Phase 2 commit scope

```text
AGENTS.md
README.md
compose.yaml
docs/ARCHITECTURE.md
docs/BUILD_LOG.md
docs/IMPLEMENTATION_PLAN.md
docs/PRODUCT_SPEC.md
docs/PROJECT_STATUS.md
docs/TECHNOLOGY_STACK.md
pyproject.toml
src/cloudflow_guard/adapters/__init__.py
src/cloudflow_guard/adapters/sqs.py
src/cloudflow_guard/cli.py
src/cloudflow_guard/doctor.py
src/cloudflow_guard/safety.py
tests/integration/test_floci.py
tests/unit/test_cli.py
tests/unit/test_safety.py
tests/unit/test_sqs.py
```

## 2026-12-16 — Phase 3 acceptance

Started on clean main at 43dcb4c (also cached origin/main), CPython 3.15.3
arm64. Baseline 65 passed. Sandbox denied Docker socket access. Authorized
inspection confirmed the existing healthy pinned container. No setup repeated.
Promoted installed PyYAML and Pydantic to runtime. Offline lock regeneration
changed no pins. Scoped contexts own client, private state and queue. SIGALRM
bounds blocking SDK groups on the POSIX main thread and gives verified queue
teardown a separate five seconds. No automatic retry on uncertain sends.

```sh
source .venv/bin/activate
.tools/bin/uv --cache-dir .tools/cache pip compile pyproject.toml --extra dev --universal --generate-hashes -o requirements-dev.lock --offline -q
cloudflow validate scenarios/duplicate-order.yaml
ruff check .
ruff format --check .
python -m pip check
python -m pytest -q tests/unit --tb=short
python -m pytest -qs tests/integration --tb=short
docker compose pause floci
trap 'docker compose unpause floci' EXIT
python -m pytest -q tests/outage --tb=short
docker compose unpause floci
trap - EXIT
cloudflow doctor
```

Offline validation, lint, formatting and dependency checks passed. 109 unit
tests passed. All four live tests passed including the two Phase 2 regressions.
Received identical JSON with three distinct matching send IDs. The partial
send test interrupted the second request after a real first send and preserved
a separate queue. Independent ListQueues returned zero. The separate live
outage test passed in 3.16s with the service paused. Doctor passed again after
unpause. Phase 3 gate passed before beginning authorized Phase 4.

## 2026-12-16 — Phase 4 acceptance

Following the Phase 3 gate, added engine.execute with explicit worker selection,
a bounded foreground subprocess, and independent completion and ledger checks.
Sample workers share the same receive, transaction and acknowledgement loop.
The safe path uses SQLite uniqueness and a targeted conflict clause. No CLI
run command, reports, commit or publication in this milestone.

The first read-only test helper used a parameter name that collided with the
sqlite3 uri keyword. Renamed the helper argument and verified that an actual
write through the observer connection fails. Direct pytest collection initially
could not import the example consumer. Added examples to pytest's search path
and verified both pytest entry points. The Phase 3 outage file was renamed to
tests/outage/check_unavailable.py for explicit selection so recursive healthy
test discovery cannot accidentally require an outage. Collection checked
after rename. The paused test ran during Phase 3 only.

```sh
source .venv/bin/activate
ruff check .
ruff format --check .
python -m pip check
pytest -q tests/unit
python -m pytest -q tests/unit --cov=cloudflow_guard --cov-report=term-missing --tb=short
python -m pytest --collect-only -q tests/outage/check_unavailable.py
cloudflow validate scenarios/duplicate-order.yaml
cloudflow doctor
python -m pytest -qs tests/integration --tb=short
python -m build --no-isolation
python -m twine check --strict dist/*
git diff --check
```

144 unit tests passed (97% on src/cloudflow_guard). Tests cover a worker
ignoring TERM, bounded output, malformed state, actual read-only access,
commit visibility before acknowledgement, failed insert and incorrect
receipt IDs. Seven live tests passed in 1.02s on CPython 3.15.3. A real
partial worker acknowledged one message and exited zero. The engine rejected
its incomplete receipt. The full runs verified exact ID sets and independent
database totals under the same scenario.

| Adapter | Run ID | Acknowledged | Rows | Cents | Result |
| --- | --- | ---: | ---: | ---: | --- |
| buggy | 53970816f76f40299f3fc551d8ec6ca6 | 3 | 3 | 30000 | Count and total mismatch |
| safe | bd3203a3bb6e492bb7d3431e47a0b7a9 | 3 | 1 | 10000 | Passed |

Both queues absent by listing and direct lookup. Independent final ListQueues
returned zero. Floci left running. Ruff, pip check, wheel and sdist builds,
strict Twine checks passed. Pip warned about an unwritable cache and disabled
it. Because runtime metadata changed, verified wheel requirements and used
the existing isolated py12, py13, py14 and candidate environments for:

```sh
python -m pip install --no-cache-dir --no-index --no-deps --force-reinstall dist/*.whl -q
python -m pip check
cloudflow validate scenarios/duplicate-order.yaml
python -m pytest -q tests/unit --tb=short
```

All four wheel checks passed 144 tests each. No other packages changed.
Linux execution remains unverified. Phase 5 awaits approval.

## 2026-12-16 — Phase 5 CLI, reporting and worker cleanup

Started on clean main at 08e8825 matching the cached upstream. Reused
CPython 3.15.3, dependencies, lock and running Floci 2.7.0. The sandbox
blocked the Docker socket. Authorized access confirmed healthy local SQS.
Only Phase 5 was authorized.

The new descendant regression failed on the previous worker implementation.
A TERM-ignoring child with closed capture streams wrote its delayed marker
after the parent exited. Observing the leader without reaping preserves the
group ID until termination. Darwin returned EPERM for a zombie-only group,
confirmed independently outside the sandbox. Handled that condition only on
Darwin after confirming exit. Python 3.12 on this Mac lacked waitid and its
kqueue needed explicit closing. Both paths now pass the regression. Spawn
and reap defer Ctrl+C. No signal follows reaping. Trusted same-group workers
only, with no competing child reaper.

The engine records confirmed progress through cleanup. The CLI renders one
sanitized snapshot after teardown. Per-run descriptor-relative writes stage
both artifacts, publish each without replacement and attempt rollback on
partial failure. Standard library and existing dependencies only. Ruff
initially flagged option defaults and exception boundaries. Used annotated
Typer options and explicit redaction at the CLI boundary.

### Verification commands

```sh
source .venv/bin/activate
docker compose ps
cloudflow doctor
cloudflow version
cloudflow validate scenarios/duplicate-order.yaml
cloudflow run --help
python -m pytest -q tests/unit/test_worker.py -k exited_leader --tb=short
ruff check .
ruff format --check .
python -m pip check
python -m pytest -q tests/unit --cov=cloudflow_guard --cov-report=term-missing --tb=short
python -m pytest -qs tests/integration --tb=short
cloudflow run scenarios/duplicate-order.yaml --worker examples/buggy.py --report-dir reports/buggy
cloudflow run scenarios/duplicate-order.yaml --worker examples/safe.py --report-dir reports/safe
python -m build --no-isolation
python -m twine check --strict dist/*
PYTHONPATH=src .tools/audit/py12/bin/python -m pytest -q tests/unit/test_worker.py tests/unit/test_reports.py --tb=short
git diff --check
```

The separately executed outage sequence used an EXIT trap to resume service.

```sh
set -e
docker compose pause floci
trap 'docker compose unpause floci' EXIT
.venv/bin/python -m pytest -q tests/outage/check_unavailable.py --tb=short
docker compose unpause floci
trap - EXIT
.venv/bin/cloudflow doctor
```

167 unit tests passed in 4.16s, 703 of 728 statements covered (97% rounded).
Nine live tests passed in 1.95s. Two outage tests passed in 6.30s, including
CLI exit 2, with successful doctor after unpause. On Python 3.12 the targeted
checks passed 39 cases and skipped only the waitid-specific test. No Linux
run or fresh compatibility setup. Ruff, formatting, pip check, build, strict
Twine and whitespace checks passed. Pip disabled its unwritable cache.

### Final direct CLI results

| Control | Run ID | Sent / consumed | Rows / cents | Exit | JUnit |
| --- | --- | --- | --- | --- | --- |
| buggy | 9affb575e8144c43b2c906d647ab15ae | 3 / 3 | 3 / 30000 | 1 | 4 cases, 2 failures |
| safe | 0c70c56723c3443eaf225d8df9d2d1f0 | 3 / 3 | 1 / 10000 | 0 | 4 cases, 0 failures |

Parsed both report pairs under reports/<control>/<run_id>/ and matched IDs,
measurements, status, cleanup, durations and case counts. The live CLI tests
preserved an independent queue. Final ListQueues found zero remaining queues.
Floci stayed healthy. Generated reports are ignored. The [schema](REPORTS.md)
contains the actual buggy JSON. Controlled failures covered interrupted
execution, lost receipts, failed deletion, failed second publication, invalid
state, output isolation and secret redaction. Phase 6 and release work remain
pending approval.
