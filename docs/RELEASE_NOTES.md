# CloudFlow Guard v0.1.0 — Experimental public beta

CloudFlow Guard checks whether a local SQS consumer produces duplicate payments when it processes the same order more than once.

A worker can commit a payment and crash before it acknowledges the message. A retry can then charge the customer again. This beta sends three distinct messages with identical order data through Floci. It validates the YAML offline, runs an explicitly selected Python worker, verifies the acknowledged IDs and independently reads the SQLite payment ledger.

| Worker | Sent / consumed | Payments | Total cents | Verdict | Exit |
| --- | --- | ---: | ---: | --- | ---: |
| Buggy | 3 / 3 | 3 | 30000 | FAIL | 1 |
| Safe | 3 / 3 | 1 | 10000 | PASS | 0 |

The safe worker enforces a unique order ID. Both runs cleaned up their queues. Operational errors take priority and return 2. Each completed run writes JSON and JUnit XML under its own directory in `reports/`.

## Try it locally

Use CPython 3.12–3.15 with SQLite 3.37+, Docker and Compose. Start Docker and reserve port 4566 for this project. Run from a terminal with an installed Python minor, for example 3.12.

```sh
git clone --branch v0.1.0 --depth 1 https://github.com/thanmai-commits/cloudflow-guard.git
cd cloudflow-guard
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install .
docker compose up -d --wait --wait-timeout 60
cloudflow doctor
bash scripts/demo.sh
docker compose down
```

The demo handles the expected buggy exit 1. Use the checkout or the attached source distribution for the example assets. The wheel contains the CLI and library. Python package version 0.1.0 is offered here as a GitHub prerelease.

## Evidence and limits

[Ubuntu AMD64 CI](https://github.com/thanmai-commits/cloudflow-guard/actions/runs/49903463886) passed 170 unit tests on each Python minor, nine live Floci tests, two outage tests and a fresh wheel installation. The demo also passed on macOS ARM64.

Use synthetic data and trusted foreground workers only. Workers run with your permissions and have no sandbox. The experiment covers logical duplicates and simulated payments. AWS redelivery timing, production safety and cleanup after forced termination are outside its guarantees.

## Help evaluate the beta

Would you keep this test in CI alongside your pytest fixtures? Tell us where installation or adaptation got in the way. We will prioritize reproducible safety and reliability issues and seek evidence from three independent teams before expanding scope.

[Evaluation guide](https://github.com/thanmai-commits/cloudflow-guard/blob/main/docs/EVALUATION.md) · [Contributing](https://github.com/thanmai-commits/cloudflow-guard/blob/main/CONTRIBUTING.md) · [Report a vulnerability privately](https://github.com/thanmai-commits/cloudflow-guard/security/advisories/new) · [Apache-2.0](https://github.com/thanmai-commits/cloudflow-guard/blob/main/LICENSE)
