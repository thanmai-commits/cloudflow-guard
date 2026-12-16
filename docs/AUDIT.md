# Candidate audit · 2026-12-16

## Security review

| Boundary | Inspection and regression evidence |
| --- | --- |
| Network | Doctor uses direct HTTP without redirects. The SQS client enforces the numeric origin at creation and before sending, validates account and standard queue names, ignores proxies and configured endpoints, uses dummy keys and null SDK config files. The redirect and alternate destination tests intercept transport. |
| SDK telemetry | **Fixed.** Inherited AWS_CSM_ENABLED could direct Botocore metrics through a separate UDP publisher. A mocked socket recorded a send before the fix. The per-session config store now forces csm_enabled off. No external probe was sent. |
| Queue ownership | Random name and independent tag, pre-create absence check and tag recheck before delete. Uncertain create or unsafe URL leaves cleanup unknown. Ambiguous sends abort without retry. **Fixed.** A fake successful delete that left the queue visible could produce PASS. Require an exact missing-queue response within the cleanup budget. Never delete a second time. Other errors override assertions. |
| YAML | SafeLoader with size and schema limits, rejected duplicates, anchors, aliases, tags and merges. **Fixed.** Unknown keys appeared in validation diagnostics. Print only the enclosing schema path. Valid scenario names remain visible. |
| Execution | Explicit regular .py path, argument vector, minimal environment and POSIX process group. Deadline, interruption, descendant and stale-child tests passed on applicable platforms. The leader remains unreaped until group signals finish. External reapers, detached or hostile code and hard shutdown are outside this contract. |
| State | Private settled files, single links, escaped read-only SQLite URI, rejected sidecars and WAL, fixed bounded queries and verified receipt IDs. This assumes an honest foreground worker with no concurrent writer. |
| Reporting | Exclusive descriptor-relative paths and no-follow opens, hard links without replacement, identity-checked rollback and error precedence tested. Files publish separately. The CLI omits raw worker errors. Python callers must keep exception tails private. |

The local listener and filesystem must be trusted. Ownership checks and
deletion are separate requests. Use a dedicated emulator, inspect uncertain
resources individually and never sweep by name. No sandbox or production
AWS parity is implied. See [design](ARCHITECTURE.md).

## Inventory and advisories

Run `python scripts/audit_lock.py` in the locked development environment.
On 2026-12-16 the script used CPython 3.15.3 and packaging 26.4 to query the
[PyPI release JSON advisory source](https://docs.pypi.org/api/json/)
for each of 54 unique package/version pairs in
[requirements-dev.lock](../requirements-dev.lock), including conditional
dependencies. For each pin, GET `https://pypi.org/pypi/{name}/{version}/json`,
check non-withdrawn `vulnerabilities`, compare every SHA-256 against non-yanked
`urls` and inspect `info.requires_python`, license expressions and classifiers.
All 830 hashes matched, no active listed vulnerability was returned and
all declared Python ranges allowed 3.12–3.15. No dependency change was
indicated. The date identifies the live data snapshot. The API has no
pinned scanner executable.

The same review checked names, versions and license metadata. The runtime
group follows installed Requires-Dist edges without dev extras on the
tested platforms. Conditional Windows entries are included in the lock review.

| Scope | Declared terms | Locked packages |
| --- | --- | --- |
| Runtime | MIT | annotated-doc, annotated-types, jmespath, markdown-it-py, mdurl, pydantic, pydantic-core, PyYAML, rich, typer, typing-inspection, urllib3 |
| Runtime | Apache-2.0 | boto3, botocore, s3transfer, tzdata |
| Runtime | BSD-2-Clause / BSD-3-Clause | pygments / python-dateutil |
| Runtime | ISC / PSF-2.0 | shellingham / typing-extensions |
| Development | MIT | build, charset-normalizer, iniconfig, jaraco-classes, jaraco-context, jaraco-functools, jeepney, keyring, more-itertools, nh3, pluggy, pyproject-hooks, pytest, pytest-cov, ruff, setuptools, wheel |
| Development | Apache-2.0 | coverage, id, readme-renderer, requests, requests-toolbelt, rfc3986, twine |
| Development | BSD-3-Clause | idna, pycparser, pywin32-ctypes, secretstorage |
| Development | MIT-0 / MPL-2.0 | cffi / certifi |
| Development | Apache-2.0 OR BSD-3-Clause / Apache-2.0 OR BSD-2-Clause | cryptography / packaging |
| Development | Public domain with BSD and GPL exceptions | docutils (reviewed installed COPYING file) |
| Windows conditional | BSD | colorama (Typer and test tools) |

The Apache-2.0 distribution does not bundle these libraries. Preserve
upstream notices and review file-specific terms before redistributing
dependencies. This is a metadata review, with no legal clearance implied.
Advisory coverage excludes unreported flaws, system libraries, Docker image
layers and future resolutions within consumer ranges.

## Git inspection

Scanned tracked files, nonignored pending files and all locally reachable
commit messages and blobs for common cloud credentials, tokens, private
key headers, credential-bearing URLs and private path patterns. Only two
deliberately invalid synthetic URLs in test_safety.py matched. No real
credential identified. This heuristic cannot detect every secret, unknown
remote ref or historical leak outside the local repository. Follow
[SECURITY.md](../SECURITY.md) for confidential reports.
