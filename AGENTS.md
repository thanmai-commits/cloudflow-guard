# Working on CloudFlow Guard

Read [the spec](docs/PRODUCT_SPEC.md), [architecture](docs/ARCHITECTURE.md),
[plan](docs/IMPLEMENTATION_PLAN.md) and [build log](docs/BUILD_LOG.md) first.
Work on one approved phase at a time. Explain decisions in plain language.
Stop for explicit review before advancing. Never commit, push, publish, change
visibility or install system packages without explicit approval.

## Engineering rules

- Follow [the technology policy](docs/TECHNOLOGY_STACK.md). Inspect the interpreter
  first. Preserve existing environments and keep local state and secrets out of Git.
- Keep the CLI thin. Separate validation, I/O, orchestration and verdicts.
  Prefer small typed functions and standard library primitives.
- Use only the dedicated loopback Floci instance with dummy credentials.
  Never read personal AWS configuration. Validate returned URLs before use.
  Never sweep queues or mount the Docker socket into the emulator.
- YAML is data. Execute only explicitly selected trusted Python adapters with
  argument lists and deadlines. Derive assertions from read-only observations.
  Preserve exit codes 0 pass, 1 assertion failure, 2 configuration or runtime error.
- Follow the verification commands for the active milestone. Keep unit tests
  Docker-free. Require real Floci for integration and exercise both workers.
  Review dependency licenses and verify action SHAs upstream before adoption.
- Update docs/BUILD_LOG.md with evidence, decisions and blockers. End each phase
  with the problem, files, design walkthrough, commands run, results, manual
  checks and expectations, limitations, proposed commit and three learning questions.

## Technology Selection and Version Management

- Consult docs/TECHNOLOGY_STACK.md. Prefer supported, compatible stable releases.
  Verify upstream release notes, registry metadata, advisories and platform
  artifacts when adding technology. Require explicit approval for prereleases.
- Choose versions for technical requirements. Document evidence, exceptions
  and verification in the stack document and build log. Avoid unrelated upgrades.
- Keep package ranges, build pins, Ruff target and the hashed development lock
  consistent. Test isolated candidates on supported minors before switching.
  Use locked dependencies and non-isolated builds. Keep a rollback path.
- Verify current supported images and actions upstream. Pin tested multi-platform
  image digests and full action commit SHAs. Align CI with supported Python minors.
- Obtain explicit approval before destructive changes, system-wide installations
  or major architectural migrations.
