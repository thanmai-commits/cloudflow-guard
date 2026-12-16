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

## 2026-12-16 — Phase 6 local release candidate

Started clean on main. `git log -4 --oneline`, `git status -sb` and
`git ls-remote origin refs/heads/main` confirmed Phase 5 commit 71bd288
at the local and remote tips. Rechecked before handover. No previous
workflow. GitHub API reported public visibility, Actions enabled and
private vulnerability reporting disabled. No repository settings changed.
Sandbox DNS, Docker and loopback restrictions required authorized retries.

### Decisions and findings

- Documented [GitHub prerelease semantics](../CHANGELOG.md) before setting
  the distribution version to 0.1.0. Kept Python >=3.12, Apache-2.0 and
  all dependency pins. The PyPI project JSON endpoint for cloudflow-guard
  returned 404. No public listing observed. This neither reserves the name
  nor establishes permission to publish.
- Read the Python support table, Ubuntu 24.04 x64 runner information and
  stable actions/python-versions manifest. Matched latest official action
  releases against git tags, verified GitHub commits and action inputs.
  See [pins and platform evidence](TECHNOLOGY_STACK.md).
- Built separate unit, integration and package jobs. Read-only permissions,
  no stored checkout credentials, timed jobs, cancellation of obsolete
  runs, project-specific teardown and seven-day artifacts. Automated
  distribution checks run the installed CLI outside the checkout.
- Three new tests failed on the prior implementation. Reproduced UDP
  monitoring through a mock, disclosure of an extra YAML key and false
  cleanup success when a delete acknowledgement left a queue visible.
  All passed after the [targeted fixes](AUDIT.md). No worker redesign.
- Reviewed 54 pinned releases including transitive and platform dependencies.
  PyPI returned zero active listed advisories, all 830 hashes matched
  non-yanked files. Offline uv comparison was identical below the generated
  header. All four existing Linux target inventories matched 52 applicable
  pins each. Scanned four local commits and their blobs (86 objects) plus
  tracked and pending files without printing suspected values. Only known
  invalid URL fixtures matched. Recheck after any later changes.

### Commands and results

Principal commands from the root. The primary editable install needed
a metadata refresh. Existing dependencies and local runtimes were reused.

```sh
. .venv/bin/activate
python -m pip install --no-index --no-deps --no-build-isolation -e .
.tools/bin/uv --cache-dir .tools/cache pip compile pyproject.toml --extra dev --universal --generate-hashes -o .tools/p6/check.lock --offline -q
python scripts/audit_lock.py
.tools/p6/actionlint .github/workflows/ci.yml
ruff check .
ruff format --check .
python -m pip check
python -m pytest -q -rs tests/unit --cov=cloudflow_guard --cov-report=term-missing --cov-fail-under=80
docker compose config -q
cloudflow version
cloudflow doctor
cloudflow validate scenarios/duplicate-order.yaml
python -m pytest -qs tests/integration --tb=short
python -I scripts/check_controls.py reports/p6
git diff --check
git status --short -uall
```

Mac CPython 3.15.3 passed 170 unit tests (711/736 statements), nine real
integration tests and two paused-service tests. Ran the separate
[EXIT-trapped outage sequence](../CONTRIBUTING.md#verification) after all
live tests finished. CLI outage exit 2. Doctor passed on unpause. Docker
briefly showed unhealthy, then reported running healthy. Zero remaining
queues. The dedicated Mac emulator remains running.

The early wheel-only build warned about community files still being
written. Full builds after adding them passed. Used ignored output roots
to keep existing development artifacts intact. Verified the cached wheel
set with pip download and the lock's hashes. Repeated the following in
isolated environments, replacing only CloudFlow Guard in the four existing
audit environments.

```sh
python -m pip download --no-index --find-links .tools/audit/mac --require-hashes --only-binary=:all: -r requirements-dev.lock -d .tools/p6/verified-wheels
python -m build --no-isolation --outdir .tools/p6/dist
python -m twine check --strict .tools/p6/dist/*
python -m venv .tools/p6/consumer
.tools/p6/consumer/bin/python -m pip install --no-index --find-links .tools/p6/verified-wheels .tools/p6/dist/*.whl
python scripts/check_dist.py .tools/p6/dist .tools/p6/consumer
```

Both distributions passed strict checks, metadata, license and content
inspection. In a fresh environment the wheel resolved 20 runtime packages,
passed pip check, imported from site-packages and exposed the installed
version and offline validator. The [demo recording sequence](DEMO.md)
ran in a clean wheel environment. Separate installed-wheel control results
under reports/p6-wheel were verified with scripts/check_controls.py.

| Worker | Run ID | Sent / consumed | Payments / cents | Exit | JUnit failures / cases |
| --- | --- | --- | --- | --- | --- |
| buggy | 8d1e8e2d7491468d94d675c03b55e20b | 3 / 3 | 3 / 30000 | 1 | 2 / 4 |
| safe | 4ef19acb3e3044feb5650b4714472eb1 | 3 / 3 | 1 / 10000 | 0 | 0 / 4 |

Both JSON and XML matched IDs, amounts, verdicts, durations and successful
cleanup. The initial primary controls used run IDs
4beb8a0a502e435291d9a7ee11b9bf15 and ca29477c0aed44888c6c65dbab7b1d52.

For each existing Mac wheel environment ran pip install --no-index --no-deps
--force-reinstall with the candidate wheel, pip check, version, validation
and python -m pytest -q -rs tests/unit. 3.12.16 passed 169, skipping only
the waitid ownership test. The descendant regression passed via kqueue.
3.13.18, 3.14.11 and 3.15.3 each passed 170 without skips.

The local Linux probe ran two temporary Docker containers with
`--platform linux/amd64`, no published ports, an isolated network namespace
and the [verified digests](TECHNOLOGY_STACK.md#phase-6-ci-selection).
Reused the locked linux15 dependencies, installed the wheel and ran pip
check, version, validation, pytest tests/unit with coverage, pytest
tests/integration and scripts/check_controls.py. The x86_64 interpreter
reported CPython 3.15.3, SQLite 3.40.1 and waitid. 170 unit passed
(708/736 statements), nine live passed, controls matched 1 and 0, and
zero queues remained. Temporary containers removed. Docker Desktop used
emulation. The hosted native run and Linux outage remain pending.

Ruff, formatting, pip check, actionlint 1.7.12 and whitespace passed.
Local Phase 6 ready for owner review. Proposed commit
`Prepare CloudFlow Guard v0.1.0 beta with verified cleanup and Linux CI`.
No commit, push, tag, publication, external study or Phase 7 work.

## 2026-12-16 — Phase 6 hosted Floci pull failure

Local main, cached origin/main and `git ls-remote origin refs/heads/main`
matched at 59f70f2. Inspected `gh run view 49901399025 --log-failed`
and the job summaries. Packaging and four Ubuntu x64 unit jobs passed
170 tests per Python minor (3.12.16, 3.13.18, 3.14.10 and 3.15.2).
Docker Hub returned an authentication error for the pinned Floci manifest.
The hosted integration job stopped before doctor, controls or outage tests.
The log does not establish which credentials, if any, were present.

The workflow now reads the image from Compose and pulls it with a fresh
Docker CLI configuration. Compose then starts with pulling disabled.
No image change, registry secrets, global logout or skipped checks.

```sh
.tools/p6/actionlint .github/workflows/ci.yml
docker compose config -q
image=$(docker compose config --images floci)
docker --config "$(mktemp -d)" pull "$image"
docker compose up -d --pull never --wait --wait-timeout 60
.venv/bin/cloudflow doctor
.venv/bin/python -m pytest -q tests/integration --tb=short
git diff --check
```

On macOS ARM64, explicitly selected the local Docker Desktop socket.
The registry confirmed the pinned digest with cached layers. Compose
reused the healthy container, doctor passed and all nine integration
tests passed. Actionlint and whitespace checks passed. A new hosted
run on the changed workflow is required before release review.

## 2026-12-16 — Phase 7 final public beta preparation

**Decision** · Continue with a limited experimental beta, subject to owner
approval and external validation. No release has been published. The 12
documentation files in the [checklist](RELEASE.md) require a new commit.
The next candidate must pass CI on that commit before tagging. The hashes
below apply only to the reviewed baseline. Three independent team
evaluations remain outstanding. No contact with external teams occurred.

### Repository and hosted evidence

Local main, origin/main, live GitHub main and the completed push run all
matched `f050b7ca7a16c7d2c53c65564d4356774997c818`. Clean at entry.
No local tags, remote tags or GitHub releases returned. The private
vulnerability reporting endpoint returned enabled, superseding the earlier
disabled snapshot. Updated the reporting guidance. GitHub CLI 2.107.0
used read-only access. Sandbox networking and Docker required approval.

```sh
git status -sb
git log -4 --oneline
git rev-parse HEAD origin/main
git tag -l
git ls-remote origin refs/heads/main 'refs/tags/*'
gh release list --json tagName,isDraft,isPrerelease
gh run list --limit 5 --json databaseId,headSha,status,conclusion,event,name
gh api repos/thanmai-commits/cloudflow-guard/private-vulnerability-reporting --jq '.enabled'
gh run view 49903463886 --json headSha,headBranch,event,conclusion,status,jobs,url,attempt
gh run view 49903463886 --log
gh api repos/thanmai-commits/cloudflow-guard/actions/runs/49903463886/artifacts
gh run download 49903463886 --dir .tools/p7/hosted
```

[Run 49903463886](https://github.com/thanmai-commits/cloudflow-guard/actions/runs/49903463886),
attempt 1, passed six jobs and all 68 reported steps with no skips. Read
the four coverage artifacts and matched the counts to the logs. The runner
reported Ubuntu 24.04.5 and the integration job checked x86_64.

| Quality and unit job | Passed | Covered / total | Statement coverage |
| --- | ---: | ---: | ---: |
| Python 3.12.16 | 170 | 737 / 766 | 96.21% |
| Python 3.13.18 | 170 | 738 / 766 | 96.34% |
| Python 3.14.10 | 170 | 707 / 736 | 96.06% |
| Python 3.15.2 | 170 | 707 / 736 | 96.06% |

The failed [first run](https://github.com/thanmai-commits/cloudflow-guard/actions/runs/49901399025)
received an authentication error during the registry pull. The next run
used a temporary Docker CLI configuration, pulled the exact Floci 2.7.0
digest in compose.yaml and started Compose with --pull never. Logs showed
healthy startup, doctor success and nine passing real integration tests.
The installed CLI job used Python 3.15.2, Docker 28.0.4 and Compose 2.38.2.

Parsed both hosted JSON and XML pairs. IDs, measurements, verdicts,
durations and cleanup agreed. All four assertion cases ran in each suite.

| Hosted worker | Run ID | Sent / consumed | Rows / cents | Exit | JUnit failures |
| --- | --- | --- | --- | --- | --- |
| buggy | 233150c29c7449f8809c9d5a64b32462 | 3 / 3 | 3 / 30000 | 1 | 2 |
| safe | ee19b67258284b64afaf5cfa4d2bc63e | 3 / 3 | 1 / 10000 | 0 | 0 |

The queue set was unchanged. The service paused, both outage tests passed
(including CLI exit 2), then the service resumed. Doctor's live SQS probe
and final empty-list assertion passed. The immediate service-state.txt
snapshot showed `floci running unhealthy 0`. The log shows less than one
second from unpause to container removal. Functional recovery was verified.
A later Docker health transition was not observed on the runner. Compose
removed the project container and network successfully.

### Isolated checkout and local checks

Used a detached, project-local clone with independent Git objects.
The primary checkout and virtual environment were preserved. The ordinary
README install used the local wheel cache with network disabled. Added
the locked tools for the unit and live suites. Fresh consumers tested
the local and hosted wheels separately. Principal commands from the root
and then inside the clean checkout follow.

```sh
root=$PWD
git clone --quiet --no-hardlinks --no-checkout . .tools/p7/checkout
cd .tools/p7/checkout
git checkout --quiet --detach f050b7ca7a16c7d2c53c65564d4356774997c818
git status -sb
export PIP_NO_INDEX=1 PIP_NO_CACHE_DIR=1 PIP_FIND_LINKS="$root/.tools/p6/verified-wheels"
"$root/.venv/bin/python" -m venv .venv
. .venv/bin/activate
python -m pip install .
python -m pip check
cloudflow version
cloudflow validate scenarios/duplicate-order.yaml
python -m pip install --require-hashes --only-binary=:all: -r requirements-dev.lock
python -m pip check
ruff check .
ruff format --check .
python -m pytest -q -rs tests/unit --cov=cloudflow_guard --cov-report=term-missing --cov-fail-under=80
python -m build --no-isolation --outdir ../local
python -m twine check --strict ../local/*
python -m venv ../consumer
../consumer/bin/python -m pip install ../local/*.whl
python scripts/check_dist.py ../local ../consumer
python -m twine check --strict ../hosted/distributions/*.whl ../hosted/distributions/*.tar.gz
python -m venv ../hosted-consumer
../hosted-consumer/bin/python -m pip install ../hosted/distributions/*.whl
python scripts/check_dist.py ../hosted/distributions ../hosted-consumer
docker compose config -q
cloudflow doctor
python -m pytest -q tests/integration --tb=short
../hosted-consumer/bin/python -I scripts/check_controls.py reports/verified
(. ../hosted-consumer/bin/activate && bash scripts/demo.sh | tee ../demo.txt)
python scripts/audit_lock.py
git diff --check
```

CPython 3.15.3, macOS ARM64, SQLite 3.55.0. Version 0.1.0 and offline
validation passed. Pip checks, Ruff and both archive checks passed.
170 unit tests passed (711/736, 96.60%), nine live tests passed. Reused
the healthy dedicated instance. The hosted wheel reproduced exits 1 and
0 and the exact payment counts and amounts in the table. Ran the existing
demo script once. Its transcript included the scenario, healthy doctor,
both verdicts, complete JSON and JUnit reports with two and zero failures.
The separate [outage sequence](../CONTRIBUTING.md#verification) ran after
checking for zero queues, with an EXIT trap to unpause. Two tests passed.
Doctor passed, Docker returned to healthy and zero queues remained.
The isolated checkout stayed clean. The Mac service was left running.

### Distribution provenance and review

The successful package job built both archives, passed strict Twine and
checked installed metadata, dependencies, CLI, import origin outside the
checkout and offline validation. Downloaded GitHub artifact 17048840136
and separately checked its ZIP digest against the artifacts API.

```sh
gh api repos/thanmai-commits/cloudflow-guard/actions/artifacts/17048840136/zip > .tools/p7/distributions.zip
shasum -a 256 .tools/p7/distributions.zip
cd .tools/p7/hosted/distributions
shasum -a 256 cloudflow_guard-0.1.0-py3-none-any.whl cloudflow_guard-0.1.0.tar.gz > SHA256SUMS
shasum -a 256 -c SHA256SUMS
```

ZIP digest `56149719d3935bace53506d2f10be962dae8f7f38802dbe4cd6ac0a90753e7cd`.
The two members matched the files obtained through gh run download.

```text
cb0004ad3053d56b31e7975bebba749128b00b7040cf1f6cd73e346ef282a090  cloudflow_guard-0.1.0-py3-none-any.whl
26cc8113b9bcf751e7af2b788b1da260234e6f1443ca789814be625fcaff92cb  cloudflow_guard-0.1.0.tar.gz
```

All 22 wheel files and 67 sdist files matched their clean local build
counterparts byte for byte after unpacking. Verified entry point, modules,
source fixture, worker assets, package metadata and Apache-2.0 license.
No virtual environments, runtime reports, temporary databases or real
credentials identified. Heuristic scan of local history, files and archive
contents flagged only known invalid URL fixtures. The live PyPI metadata
audit returned 54 pins, 830 hashes and zero flags. See [limits](AUDIT.md).

Reviewed the new documentation, syntax-checked its shell blocks and tested
the run-selection checks against saved job data. No publication commands
were run. Proposed commit `Document verified v0.1.0 beta candidate and publication checks`.
