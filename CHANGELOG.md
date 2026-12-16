# Changelog

## Unreleased · proposed v0.1.0 experimental beta

**Version decision, 2026-12-16.** Use `0.1.0` for distribution metadata and
the installed command, with a proposed `v0.1.0` Git tag. Mark the eventual
[GitHub release as a prerelease](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository).
That flag describes project maturity to GitHub users. Python installers
interpret `0.1.0` as final under [Python version rules](https://packaging.python.org/en/latest/specifications/version-specifiers/).
A Python beta would use a distinct version such as `0.1.0b1`. No PyPI
publication is planned for this candidate.

The [public beta notes](docs/RELEASE_NOTES.md) are a draft. Publication
requires separate approval and a successful CI run on the final commit.

### Highlights

Test a local SQS consumer against three deliveries of one order. Compare
a worker that records every payment with one that enforces a unique order
key. Both acknowledge all inputs. The CLI independently checks SQLite,
verifies queue cleanup and writes JSON and JUnit outcomes for CI.

- Follow the [quick start](README.md#quick-start) from a checkout.
- Use only synthetic data and trusted foreground adapters. Workers execute
  with your permissions. The test models logical duplicates and makes no
  AWS parity or production safety guarantee.
- Try the [evaluation guide](docs/EVALUATION.md) and tell us whether this
  would replace or complement your current fixture.
