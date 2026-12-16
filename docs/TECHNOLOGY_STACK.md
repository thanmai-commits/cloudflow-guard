# Technology stack and compatibility

Reviewed 2026-12-16. Recheck upstream before changing versions.

## Python policy

Use CPython 3.15 locally. The [download index](https://www.python.org/downloads/)
and [release record](https://www.python.org/downloads/release/python-3153/)
identify 3.15.3, released December 8, as the latest stable patch at review.
Prefer supported security patches within each minor. No exact patch is required.

| CPython tested | Role | Phase 4 macOS ARM64 wheel unit tests | Linux AMD64 |
| --- | --- | --- | --- |
| 3.15.3 | Primary development | 144 passed | Wheels resolved |
| 3.14.11 | Supported | 144 passed | Wheels resolved |
| 3.13.18 | Supported | 144 passed | Wheels resolved |
| 3.12.16 | Consumer minimum | 144 passed | Wheels resolved |

3.12 remains inside [upstream security support](https://devguide.python.org/versions/)
until October 2028 and passes the same tests. Keep requires-python >=3.12
and Ruff py312 aligned. Earlier minors are unsupported. Newer minors,
prereleases, alternative implementations and free-threaded builds are outside
the verified matrix. Package metadata allows future minors without promising
support. No hosted CI exists yet. Run all four minors when introducing CI.

## Dependencies

The selected versions below matched the latest stable PyPI releases on the
audit date. Links lead to upstream distribution metadata. The Python column
shows declared minimums. All permit the tested range. Some classifiers stop
at 3.14, including Boto3 and Botocore. The evidence for 3.15 is local tests
and an offline stubbed client call, with live Floci checks on 3.15 in Phase 2.

| Package | Previous requirement | Selected | Python | Role and decision |
| --- | --- | --- | --- | --- |
| [Typer](https://pypi.org/project/typer/0.29.3/) | >=0.16 | 0.29.3 | >=3.11 | CLI, allow tested 0.29 line from .3 |
| [Rich](https://pypi.org/project/rich/15.0.0/) | >=13 | 15.0.0 | >=3.9 | Rendering, allow 15.x |
| [Boto3](https://pypi.org/project/boto3/) | >=1.36 | 1.45.1 | >=3.10 | Runtime SDK, >=1.45.1,<1.46 |
| [Botocore](https://pypi.org/project/botocore/) | via Boto3 | 1.45.1 | >=3.10 | Let SDK select compatible core |
| [Pydantic](https://pypi.org/project/pydantic/) | >=2,<3 | 2.14.4 | >=3.10 | Runtime scenario validation |
| [Pydantic Core](https://pypi.org/project/pydantic-core/) | via Pydantic | 2.50.5 | >=3.10 | Native validator, keep paired |
| [PyYAML](https://pypi.org/project/PyYAML/) | >=6 | 6.0.5 | >=3.10 | Runtime safe parsing |
| [pytest](https://pypi.org/project/pytest/) | >=8 | 9.2.0 | >=3.10 | Test runner |
| [pytest-cov](https://pypi.org/project/pytest-cov/) | >=6 | 7.1.0 | >=3.9 | Coverage |
| [Ruff](https://pypi.org/project/ruff/) | >=0.11 | 0.17.7 | >=3.7 | Lint and format |
| [build](https://pypi.org/project/build/) | >=1.2 | 1.6.1 | >=3.10 | Build both distributions |
| [setuptools](https://pypi.org/project/setuptools/) | >=77 | 84.2.1 | >=3.10 | Pin backend for isolated builds too |
| [wheel](https://pypi.org/project/wheel/) | unconstrained | 0.48.0 | >=3.9 | Development archive tooling |
| [packaging](https://pypi.org/project/packaging/) | transitive | 26.4 | >=3.10 | Metadata and version handling |
| [Twine](https://pypi.org/project/twine/) | absent | 7.0.0 | >=3.10 | Add dev-only strict distribution checks |
| [pip](https://pypi.org/project/pip/) | environment | 26.3.1 | >=3.10 | Primary installer |
| [uv](https://pypi.org/project/uv/) | local tool | 0.13.16 | >=3.8 | Existing lock generator |

All 54 resolved releases returned no listed vulnerabilities or yanks in
[PyPI release JSON](https://docs.pypi.org/api/json/) at review. This is
point-in-time registry evidence, not a security guarantee. Review advisories,
maintenance and licenses again on lock changes. No existing direct pin needed
a newer release. The CLI uses Boto3 for local diagnostics. Phase 3 uses Pydantic and PyYAML at runtime.

## Reproducibility and platform boundaries

Follow the [README](../README.md) for hashed installs. Use pip with the lock,
then --no-deps --no-build-isolation for editable installs and build with
--no-isolation. Only regenerate the lock during reviewed changes. Compare
pins and hashes and test before replacing environments. The dev extra is
resolver input. Consumer ranges permit updates within tested release lines.

- Tested macOS 27.3 arm64 with Homebrew 7.0.21 and its python@3.15 formula.
  Native wheels included Pydantic Core, PyYAML, coverage and Ruff. No local
  compilation required. The other Python minors used project-local runtimes.
- Linux checks targeted x86_64 manylinux glibc 2.28 with platform markers,
  including Linux-only dependencies. No Linux runtime or GitHub runner ran.
- Docker Desktop engine and CLI 29.10.1 and Compose 5.8.1 responded locally.
  The pinned Floci deployment below was verified locally.
- For [GitHub Actions](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions),
  verify maintained releases and upstream full commit SHAs, supported runner
  images and APIs. Keep least privilege. No image or action selected here.

## Phase 2 infrastructure decision

[Floci 2.7.0](https://github.com/floci-io/floci/releases/tag/2.7.0) was the
latest stable release at review on 2026-12-16. The [official installation
guide](https://floci.io/floci/getting-started/installation/) identifies
floci/floci. [Registry metadata](https://hub.docker.com/v2/repositories/floci/floci/tags/2.7.0)
and docker buildx imagetools inspect agreed on the OCI index digest in
[compose.yaml](../compose.yaml).

```text
sha256:a1e100040c3930a17ac3cf475a26688bd9c11b87ddfed37a3064259312338687
```

The index contains linux/arm64 and linux/amd64. Docker Desktop ran the native
ARM64 variant. AMD64 execution remains untested. The image supplies
/usr/local/bin/healthcheck.sh. Its [health endpoint](https://floci.io/floci/configuration/endpoints/)
returned UP, aws, version 2.7.0 and SQS running on port 4566.

[Floci SQS](https://floci.io/floci/services/sqs/) supports JSON and Query.
Verified ListQueues, CreateQueue with tags, GetQueueUrl, ListQueueTags and
DeleteQueue via Boto3 JSON. Documented send, receive, visibility and message
deletion operations remain untested. The default host can be localhost and
the AWS strategy can return remote-looking URLs. Use the numeric base URL
and floci strategy explicitly. Emulator responses do not establish AWS parity.

## Phases 3 and 4

The locked PyYAML 6.0.5 and Pydantic 2.14.4 are runtime requirements for
offline validation. No lock changes or new third-party libraries were needed.
The subprocess and deadline controls target POSIX main-thread execution.
Use SQLite 3.37+ for [table introspection](https://www.sqlite.org/pragma.html#pragma_table_list).
All four tested macOS interpreters used SQLite 3.55.0. Only the primary
3.15.3 environment ran live Floci worker tests.
