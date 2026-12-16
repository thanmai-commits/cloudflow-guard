# Run reports, schema version 1

`cloudflow run` reserves `<report-dir>/<run_id>/` before starting the engine.
The default root is `reports`. Invalid scenarios, CLI usage errors or an
unusable destination can exit 2 before any file exists. A missing worker
after reservation produces an error report without acquiring a queue.

## JSON fields

| Field | Meaning |
| --- | --- |
| schema_version | Integer format version, currently 1 |
| scenario, run_id | Validated scenario name and unique 32-character UUID hex |
| duration_seconds | Monotonic seconds from engine start through cleanup, rounded to six decimals, excluding report I/O |
| messages_sent | Distinct confirmed send responses. A partial count is a lower bound if a request was ambiguous |
| messages_consumed | Number of IDs after exact receipt validation |
| expected | Scenario payment_count and total_cents |
| observed | Exact payment_count and total_cents, or payment_count_lower_bound when the 11-row observation limit is reached |
| assertions | PASS, FAIL or SKIP per count, total, order identity and individual amount check |
| execution | not_started for invalid worker selection, incomplete before observation or complete once observations exist |
| cleanup | not_required when no queue required teardown, unknown for uncertain creation, succeeded after cleanup (including confirmed queue absence) or failed if a cleanup step raised |
| errors | Sanitized category and message pairs. No exception text, worker output, credentials or file paths |
| status | PASS (0), FAIL (1) or ERROR (2). Operational errors override assertion mismatches |

Unavailable numbers are JSON null. A valid empty ledger has count and total
zero. Monetary values are integer cents. An incomplete receipt cannot provide
a verified consumed count. More than ten rows fails count and skips checks
requiring a complete ledger. Keep scenario names free of sensitive information.

## Verified example

This is the actual report.json from the local buggy control on 2026-12-16.
The count and total failed even though all three messages were acknowledged.

```json
{
  "scenario": "duplicate-order",
  "run_id": "9affb575e8144c43b2c906d647ab15ae",
  "duration_seconds": 0.210038,
  "messages_sent": 3,
  "messages_consumed": 3,
  "expected": {
    "payment_count": 1,
    "total_cents": 10000
  },
  "observed": {
    "payment_count": 3,
    "payment_count_lower_bound": null,
    "total_cents": 30000
  },
  "assertions": {
    "payment_count": "FAIL",
    "total_cents": "FAIL",
    "order_id": "PASS",
    "amount_cents": "PASS"
  },
  "cleanup": "succeeded",
  "execution": "complete",
  "errors": [],
  "schema_version": 1,
  "status": "FAIL"
}
```

## JUnit and publication

Each assertion maps to a testcase. Passed checks have no child element,
mismatches contain failure and unavailable checks contain skipped. Each
operational error adds a testcase with error. Suite counts include all
cases. Suite time is the same duration in seconds as JSON. The example
produced four cases, two failures, zero errors and zero skips.

The writer walks directories relative to open descriptors, refusing symlinks
and parent traversal. It exclusively creates a private run directory, stages
both files, flushes and syncs them, then hard-links each to its final name
without replacement. Each publication is atomic individually. **The pair is
not a transaction.** A second link can fail after the first becomes visible.
On error the writer attempts to unlink its own files after identity checks.
Use a trusted local root and consume artifacts after the command exits. On
a publication error discard both paths for that ID even if one remains.
Forced termination may interrupt cleanup. Never infer success from a file
alone.
