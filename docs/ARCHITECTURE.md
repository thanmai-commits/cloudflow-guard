# CloudFlow Guard architecture

See the [implemented Phase 2 flow](#implemented-phase-2-flow) for current
behavior. The full scenario pipeline below is the v0.1.0 design target.

## Proposed scenario pipeline

One CLI process owns the run. A short-lived Python process runs the application.
Floci supplies SQS. SQLite records the business effects.

```mermaid
flowchart LR
  Y[YAML] --> V[Strict validation]
  V --> E[Run engine]
  E -->|Create and send| Q[Local Floci SQS]
  E -->|Start trusted adapter| W[Python worker]
  Q -->|Receive| W
  W -->|Commit then acknowledge| Q
  W -->|Write| D[(SQLite)]
  D -->|Read only after exit| A[Assertions]
  A --> C[Cleanup]
  E -->|Error| C
  C --> R[Reports and exit code]
```

## Execution sequence

1. cli.py uses Typer for version, doctor, validate and run. Only doctor and
   run contact Floci. Doctor checks connectivity without creating queues.
   config.py validates the [schema](PRODUCT_SPEC.md) offline. Validate the
   explicit worker file and report destination before acquiring resources.
2. engine.py starts a monotonic deadline, allocates a private temporary
   directory and enters the existing `owned_queue` context. The adapter
   generates the UUID name and handles queue cleanup on context exit.
3. adapters/sqs.py checks absence by exact name, creates a standard queue,
   checks the returned URL and verifies a fresh random ownership tag supplied
   at creation. Wait for readiness within budget. Send the same JSON body
   three times for the demo, recording each distinct SendMessage ID. Abort
   on missing, repeated or uncertain results. Never retry an ambiguous send.
4. worker.py starts the chosen adapter with the remaining budget. The worker
   polls until it has processed the expected distinct message IDs. Process
   every delivery, including repeated business keys. Commit before deleting
   each message. Exit successfully only after all acknowledgements.
5. Verify the completion evidence and read the ledger. Compare both metrics
   independently. An assertion mismatch exits 1 only for a valid observation.
6. In a finally block, stop and reap the worker, close handles, recheck
   ownership, delete only the verified queue and remove only this run's
   temporary directory. Attempt subsequent cleanup even if one step fails.
   Reserve a separate bounded cleanup budget, proposed five seconds.
7. Rich, JSON and JUnit reporters consume one result containing run ID,
   scenario, status, duration, input counts, expected and actual values,
   execution errors and cleanup details. Use a unique subdirectory under
   --report-dir (default reports) outside temporary state. Write atomically
   per file. JUnit uses failure for mismatches and error for broken runs.
   Any execution, cleanup or reporting error takes precedence and exits 2.
   Preserve earlier mismatches, identify missing or stale reports on stderr
   and treat the process exit as authoritative. Only a complete pass exits 0.

## Trusted Python adapter contract

Proposed argv, each item passed separately using subprocess with shell disabled.

```text
<sys.executable> <absolute-worker.py> --queue-url <validated-url> --endpoint http://127.0.0.1:4566 --state-dir <absolute-private-dir> --expected-inputs 3
```

Use a new process group, no stdin, bounded diagnostic capture and a minimal
environment. Terminate then kill and reap on timeout or interruption. Require
a single foreground worker with no detached descendants. Adapters run with
the user's permissions and can bypass safeguards. Review their code first.

Proposed completion receipt in state-dir/consumed.json is a JSON array of
distinct SQS MessageId strings written after acknowledgement. Require exact
set and count agreement with send responses. This catches an early successful
exit after just one payment. It relies on honest adapter instrumentation.
Message IDs prove input coverage only. The business key is order_id.

## Observation contract

The worker closes state-dir/payments.sqlite3 before exit. Use a regular file
inside the private directory, reject symlinks, require a settled single-file
database and open through an escaped [SQLite read-only URI](https://www.sqlite.org/uri.html)
with mode=ro. No create fallback. assertions/sqlite.py uses fixed SQL.

```sql
SELECT order_id, amount_cents FROM payments LIMIT 11
```

Require a payments table with text order_id and integer amount_cents.
Check actual storage types and bound reads and query time. For the single
order fixture, count every row and sum integer cents in Python. Flag unrelated
orders or wrong amounts as assertion failures. Empty valid tables yield zero.
Missing, malformed, locked or unreadable state is an execution error. More
than ten rows exceeds the scenario's maximum expected count and fails with
a lower bound, without claiming an exact sum.

The buggy worker inserts on every delivery. The safe worker enforces UNIQUE
on order_id and uses INSERT ... ON CONFLICT(order_id) DO NOTHING inside a
transaction. SQLite arbitrates competing inserts atomically. This protects
the local ledger only. An external payment and a local commit would require
a different consistency design.

## Local boundary and emulator risks

- Bind Compose to 127.0.0.1:4566 only, without a Docker socket or AWS mounts.
  Use a dedicated disposable instance. Configure FLOCI_BASE_URL to the exact
  numeric HTTP origin. [Floci SQS](https://floci.io/floci/services/sqs/)
  documents localhost by default, optional AWS-shaped outputs and permissive
  queue inputs. Require exact string equality to the fixed origin and to
  origin/000000000000/generated-name for queue URLs. Reject alternate hosts,
  ports, userinfo, encoding tricks, query strings, fragments and redirects
  before transmission. Never follow an emulator-supplied destination.
- safety.py supplies the same client policy to runner and samples. Isolate AWS
  configuration with per-session overrides for profile and file paths, use
  /dev/null for both files, restrict model loading to SDK data and bypass
  metadata credential discovery with explicit dummy keys and us-east-1. Use a fresh Boto3 session,
  [Botocore configuration](https://botocore.amazonaws.com/v1/documentation/api/latest/reference/config.html)
  with empty proxies, total_max_attempts=1 and short connect/read limits
  capped by remaining time. Guard the final request destination on every
  attempt. Bound the full run as well as individual operations.
- [CreateQueue can return an existing queue](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_CreateQueue.html).
  Require explicit absence, exclusive emulator use and matching ownership
  before deletion. A lookup error is not absence. On uncertain creation or
  unsafe URL, retain the generated name for manual inspection, fail closed
  and never perform broad deletion. Crashes can leave resources behind.
- Floci lists required actions including tagging. Test create-time tag
  behavior, account mapping, message IDs, visibility and deletion against
  the selected digest. API support alone cannot establish AWS parity.
  [Installation notes](https://floci.io/floci/getting-started/installation/)
  specify Docker 23+ and Compose v2+. Verify both image platforms separately.
  See [Phase 2 image verification](TECHNOLOGY_STACK.md).

## Implemented Phase 2 flow

```mermaid
flowchart LR
  D[Doctor] --> H[GET /_floci/health]
  D --> C[Isolated Boto3 client]
  C --> L[ListQueues]
  T[Integration tests] --> C
  T --> A[Check exact name absent]
  A --> Q[Create standard queue with random tag]
  Q --> V[Validate URL, tag and lookup]
  V --> B[Test body]
  B --> F[Finally recheck owner]
  F --> R[Delete verified queue]
  R --> P[Confirm absent by list and lookup]
```

Only integration tests enter the ownership context. The adapter generates
independent UUIDs for the name and ownership tag. A failed lookup other than
QueueDoesNotExist aborts creation. A rejected creation URL leaves the queue
for manual investigation. With a validated creation URL, cleanup rechecks
the tag even when the test raises. Errors propagate to the caller. ListQueues
is a single-page connectivity probe for a small dedicated emulator.

The client uses two-second connect and three-second read timeouts, one
attempt, no proxies, and ignores configured endpoint overrides. It validates
the final JSON API target before transport. No process environment changes
are needed. Doctor reports credential configuration, not a credential audit.
The listener and local operator must be trusted. A tag check and deletion
are separate operations, so exclusive use matters. This is SDK-level routing
protection, not network isolation for arbitrary programs.
