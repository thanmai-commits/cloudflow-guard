# CloudFlow Guard v0.1.0 experimental beta

The approved scope is a narrow local experiment. Both example workers
and CLI reports passed local and hosted verification. The decision is to
continue with a limited experimental beta, subject to owner approval and
external evaluation. See [current status](PROJECT_STATUS.md). Demand for a
separate CLI remains unproven.

## Problem and audience

A backend team can acknowledge every message and still charge one order three
times. [AWS explains](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues-at-least-once-delivery.html)
why standard queues may deliver a copy again. An idempotent handler leaves the
same business effect after repeated input. Backend developers and SREs need a
regression test for that effect that also explains failures in CI.

## Alternatives and value

| Existing option | What it already provides | What the proposed workflow adds |
| --- | --- | --- |
| [Floci](https://github.com/floci-io/floci) or [ElasticMQ](https://github.com/softwaremill/elasticmq) | Local SQS interfaces | A repeatable input, worker lifecycle and payment verdict |
| [Moto](https://docs.getmoto.org/en/latest/docs/services/sqs.html) | Mock implementations of SQS operations | A prescribed test across a real process boundary using Floci |
| [pytest fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) plus an emulator | Setup, assertions and teardown can implement this entire test | A common scenario file, adapter contract and result classification across repositories |
| [AWS Lambda Powertools](https://docs.aws.amazon.com/powertools/python/latest/utilities/idempotency/) | Application idempotency backed by persistent records | Independent observation of effects regardless of the handler's implementation |

A team with one existing pytest fixture may gain little. The strongest use
case is running the same business guarantee against multiple implementations
without rewriting queue, timeout and reporting logic. The SQLite contract
limits that benefit to teams able to expose genuine local state.

## Smallest useful experiment

[scenarios/duplicate-order.yaml](../scenarios/duplicate-order.yaml) uses this closed schema.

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

Require all fields. Use PyYAML safe loading with duplicate-key rejection and
strict Pydantic models forbidding extras at every level. Accept one mapping
document up to 16 KiB, reject aliases and merges. Require integer version 1,
literal sqs, ASCII identifiers of 1–64 letters, digits, hyphens or underscores,
integer cents 1–100000000, copies 2–10 and timeout 1–60 seconds. Expected
count ranges from 0–10 and total from 0–1000000000 with zero count iff zero
total. Reject booleans and numeric strings as integers. These limits
keep the experiment small. No commands, endpoints, paths or SQL in YAML.

Send separate messages with identical business data. This simulates logical
duplicates. It cannot reproduce AWS replica failures, timing or internal
redelivery. All payments are simulated.

| Worker | Expected observed records | Total cents | CLI exit |
| --- | ---: | ---: | ---: |
| Buggy | 3 | 30000 | 1 |
| Safe | 1 | 10000 | 0 |

Both examples consume all inputs and use identical assertions. The CLI
connects these observations to exit codes and [reports](REPORTS.md).
An incomplete run, cleanup or reporting error exits 2. See [execution design](ARCHITECTURE.md) and [acceptance plan](IMPLEMENTATION_PLAN.md).

Exclude real AWS, other services, production fault injection, dashboards,
infrastructure provisioning, AI and generic plugins. A passing example proves
only the recorded effect in this bounded test.

## External validation before expansion

Ask three independent teams to show a recent duplicate-processing defect or
their current fixture. Have them adapt a local worker, run both controls and
diagnose a stopped emulator unaided. Record time, adapter changes, confusing
verdicts and whether they would keep the test in CI. Compare with their own
pytest setup. If they must invent a second ledger just to pass, revisit the
observation contract. Seek repeat use before expanding scope. No interviews
or adoption evidence yet. Follow the [three-team guide](EVALUATION.md).
