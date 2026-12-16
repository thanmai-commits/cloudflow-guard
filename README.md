# CloudFlow Guard

**Does processing the same order three times produce three payments?**
CloudFlow Guard sends duplicate order events to a local SQS emulator, runs
your Python worker and checks the payment ledger independently. A single
command returns a verdict and machine-readable evidence for CI.

**Experimental v0.1.0 candidate** · [Verification status](docs/PROJECT_STATUS.md)
· [60–90 second demo](docs/DEMO.md) · [Report schema](docs/REPORTS.md)

## Why test the effect?

[Standard SQS queues can deliver a message more than once](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues-at-least-once-delivery.html).
A consumer can commit a payment and crash before acknowledging the message.
Even if every delivery eventually gets acknowledged, a customer could be
charged twice. This experiment uses separate message IDs with identical
order data and simulated payments. It makes that business invariant testable
without an AWS account.

Backend developers and SREs can compare handlers or keep a regression in CI
when a local worker can expose its real effects through SQLite.

| Tool | How it fits |
| --- | --- |
| [Floci](https://floci.io/floci/services/sqs/) | Supplies the local SQS API used by both the runner and worker. CloudFlow Guard adds a scenario, lifecycle and business assertions. |
| [Moto](https://docs.getmoto.org/en/latest/docs/services/sqs.html) | Mocks SQS operations for tests. This demo uses a separate Floci service and worker process. |
| [pytest fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) | Can implement this entire check. Keep an existing fixture if it's simpler. The CLI standardizes inputs, exits and reports across workers. |
| [AWS Lambda Powertools](https://docs.aws.amazon.com/powertools/python/latest/utilities/idempotency/) | Helps applications implement idempotency. An independent ledger check can test the resulting effect. |

## How it works

```mermaid
flowchart TD
  Y[YAML scenario] --> V[CLI validation]
  V --> E[Execution engine]
  E -->|Send equal payloads| Q[Local Floci SQS]
  E -->|Start| W[Trusted Python worker]
  Q -->|Distinct messages| W
  W -->|Commit| D[(SQLite ledger)]
  W -->|Acknowledge| Q
  W -->|Receipt| O[Verify IDs and independently observe payments]
  D -->|Read only| O
  O --> C[Clean up owned resources]
  E -->|Execution error| C
  C --> R[Publish JSON and JUnit]
  R --> T[Terminal verdict and exit code]
```

## Quick start

From a reviewed [repository checkout](https://github.com/thanmai-commits/cloudflow-guard),
use standard CPython 3.12–3.15 with SQLite 3.37+ and Docker with Compose.
Run in a POSIX shell from the checkout root. Select an installed Python
minor, for example `python3.12`. Keep the checkout for its example assets.
For a hash-locked development install use [CONTRIBUTING.md](CONTRIBUTING.md).

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install .
python -m pip check
cloudflow version
cloudflow validate scenarios/duplicate-order.yaml
```

Validation works offline. Expect `CloudFlow Guard 0.1.0` and
`Valid scenario: duplicate-order (v1)`.

## Run local infrastructure

Start Docker. Reserve port 4566 for this project and reuse a healthy project
instance. If another listener owns it, leave that service alone.

```sh
docker compose config -q
docker compose up -d --wait --wait-timeout 60
docker compose ps
cloudflow doctor
```

[Compose](compose.yaml) pins Floci 2.7.0 by digest on 127.0.0.1:4566 with
disposable in-memory data and no Docker socket mount. Doctor checks Docker
tools, a local engine socket, Floci health and a signed read-only ListQueues.
If it exits 2, check the failed line, local Docker access and Compose state.
Never supply AWS credentials or loosen URL checks to fix connectivity.

## Scenario

[duplicate-order.yaml](scenarios/duplicate-order.yaml) asks for one payment
from three copies. [Strict validation](docs/PRODUCT_SPEC.md) accepts one UTF-8
mapping up to 16 KiB. The worker is selected separately on the command line.

```yaml
version: 1
name: duplicate-order
service: sqs
payload:
  order_id: order-001
  amount_cents: 10000
copies: 3
expect:
  payment_count: 1
  total_cents: 10000
timeout_seconds: 15
```

## Compare the example workers

Run the commands individually in an interactive shell. The first deliberately
exits 1. Both examples are trusted Python programs with your permissions.

```sh
cloudflow run scenarios/duplicate-order.yaml --worker examples/buggy.py --report-dir reports/buggy
echo "$?"
cloudflow run scenarios/duplicate-order.yaml --worker examples/safe.py --report-dir reports/safe
echo "$?"
```

| Verified worker | Sent | Consumed | Payment rows | Total cents | Verdict | Exit |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| [Buggy](examples/buggy.py) | 3 | 3 | 3 | 30000 | FAIL | 1 |
| [Safe](examples/safe.py) | 3 | 3 | 1 | 10000 | PASS | 0 |

The [shared consumer](examples/order_worker.py) commits each transaction
before acknowledgement. Only the safe worker enforces uniqueness on order ID.
The engine compares acknowledged IDs with every injected ID, then opens
the closed ledger read-only. See the [adapter contract](docs/ARCHITECTURE.md#trusted-python-adapter-contract).

## Exit codes and reports

| Exit | Meaning |
| --- | --- |
| 0 PASS | Complete execution, assertions, cleanup and both reports succeeded. |
| 1 FAIL | Valid execution with a business mismatch. Cleanup and reporting succeeded. |
| 2 ERROR | Invalid input, interruption or operational failure. Takes priority over mismatches. |

Find measurements and sanitized errors in `<report-dir>/<run_id>/report.json`
and assertion test cases in `<report-dir>/<run_id>/junit.xml`. The default
root is `reports`. The CLI prints the unique directory. Invalid input may
produce no files. Discard partial publications. See [schema and real
example](docs/REPORTS.md).

## CI integration

After installation in a fresh, dedicated CI job with Docker, gate on the
safe worker's exit and collect `reports/ci/*/junit.xml` even on failure.

```sh
set -eu
trap 'docker compose down' EXIT
docker compose up -d --wait --wait-timeout 60
cloudflow doctor
cloudflow run scenarios/duplicate-order.yaml --worker examples/safe.py --report-dir reports/ci
```

The [workflow](.github/workflows/ci.yml) also checks the intentionally
failing control, a controlled outage, coverage and package installation.
See [hosted runs](https://github.com/thanmai-commits/cloudflow-guard/actions)
and the [current release gate](docs/PROJECT_STATUS.md).

## Supported environments

The unit suite ran on macOS ARM64 and hosted Ubuntu AMD64 with CPython
3.12–3.15. [Hosted CI](https://github.com/thanmai-commits/cloudflow-guard/actions/runs/49903463886)
passed the live Floci, outage and installed CLI checks on Linux AMD64 with
Python 3.15.2. See the [matrix](docs/TECHNOLOGY_STACK.md) for limits. Use a POSIX main thread with default child reaping, no existing
interval timer, SQLite 3.37+ and a local filesystem supporting hard links.

## Security and limitations

- **Workers are trusted code and are not sandboxed.** Review adapters and
  dependencies. Detached descendants, competing child reapers and forced
  termination can leave processes or state behind.
- Use a dedicated local listener. The SDK uses dummy keys, isolated settings
  and fixed loopback routing. Never sweep queues. Inspect uncertain creation
  or deletion individually. Use trusted paths without symlinks or traversal.
- Keep data synthetic and scenario names non-sensitive. A receipt depends
  on honest instrumentation. This models logical duplicates. It cannot
  reproduce AWS internal redelivery timing, certify AWS parity or prove a
  production payment system is safe. See [security guidance](SECURITY.md).

## Test and shut down

Leave the dedicated service up between runs. When finished, use
`docker compose down` to remove its container and disposable state.
See [test and outage instructions](CONTRIBUTING.md#verification) before
pausing the service.

## Contributing

Start with [contribution instructions](CONTRIBUTING.md), the
[code of conduct](CODE_OF_CONDUCT.md) and [roadmap](ROADMAP.md).
Feedback from three independent teams is [pending](docs/EVALUATION.md).

## License

[Apache-2.0](LICENSE)
