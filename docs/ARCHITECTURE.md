# CloudFlow Guard architecture

The candidate implements the local [SQS boundary](#implemented-phase-2-flow),
scenario loader, Python execution API and [CLI reporting](REPORTS.md).

## Execution pipeline

One Python process owns each run. A short-lived trusted Python adapter runs
the application. Floci supplies SQS and SQLite records simulated effects.

```mermaid
flowchart TD
  Y[YAML scenario] --> V[CLI validation]
  V --> R[Reserve private report directory]
  R --> E[Execution engine checks trusted worker path]
  E --> Q[Own local Floci SQS queue and inject copies]
  E -->|After confirmed sends| W[Trusted Python worker]
  Q -->|Receive| W
  W -->|Commit| D[(SQLite ledger)]
  W -->|Acknowledge after commit| Q
  W -->|Exit and receipt| A[Check exact message IDs]
  A --> O[Independent payment observation]
  D -->|Read only| O
  O --> C[Clean up owned queue, client and state]
  E -->|Execution errors| C
  C --> S[Snapshot confirmed progress and cleanup]
  S --> J[Publish JSON and JUnit XML]
  J --> T[Terminal verdict and exit code]
```

## Execution sequence

1. `load_scenario(path)` reads at most 16 KiB plus one byte. A SafeLoader
   subclass rejects duplicate keys, merges, explicit tags, anchors and aliases.
   Frozen strict models forbid extra keys at every level. The CLI command
   `cloudflow validate` exits 0 for a valid file and 2 for invalid input.
2. `execute(scenario, worker=path)` checks the readable regular .py file
   before creating resources. Each run has a UUID, monotonic deadline,
   private temporary directory and an independently named owned queue.
3. The engine serializes compact sorted JSON once. Every SendMessage needs
   HTTP 200, a matching SQS body checksum and a fresh nonempty ID. MD5 is
   used only for the protocol checksum. Ambiguous sends abort without retry.
4. The worker receives the remaining time budget. Its receipt must match
   the injected IDs before SQLite inspection. Business mismatches populate
   `result.observation.failures`. Only an empty tuple gives `result.passed`.
   An incomplete run, bad state or cleanup error raises instead.
5. Context managers unwind on success, failure and Python exceptions including
   KeyboardInterrupt. Worker timeout triggers group termination and a 250 ms
   grace period before kill and a one-second reap wait. Verified queue cleanup
   has a separate five-second budget including a final exact-name lookup.
   Only QueueDoesNotExist confirms removal after a successful delete. The client closes and private state is
   removed even if queue deletion raises. Abrupt process death or uncertain
   creation may require manual investigation of the named queue.

Blocking SDK groups use POSIX SIGALRM and ITIMER_REAL on the main thread.
An active interval timer is refused. File and OS operations still depend
on the host.

## CLI reporting boundary

The run command validates YAML and reserves a new report directory before
acquiring SQS resources. The CLI calls the existing engine once with a
fresh Progress object. Confirmed sends, verified receipt count and SQLite
observations survive later errors. ExitStack unwinds queue, client and
temporary directory in reverse order. Failed cleanup forces an error even when
all business checks passed. Python callers may still use `execute` directly
without writing files.

After cleanup the CLI takes one snapshot. JSON, JUnit and Rich consume the
same assertion outcomes. A file publication error overrides the verdict.
Only the terminal reports publication failure because neither artifact can be
relied on at that point. See [schema and publication rules](REPORTS.md).

## Trusted Python adapter contract

Worker argv, each item passed separately using subprocess with shell disabled.

```text
<sys.executable> <absolute-worker.py> --queue-url <validated-url> --endpoint http://127.0.0.1:4566 --state-dir <absolute-private-dir> --expected-inputs 3
```

To test another implementation, adapt the [example consumer](../examples/order_worker.py)
to call the application, acknowledge only committed inputs, and expose the
actual closed ledger and receipt described below. Keep queue selection and
assertions in the runner. No plugin loader, arbitrary SQL or YAML commands
are supported. If the worker cannot expose genuine local effects, a synthetic
second ledger would test only the adapter.

The worker starts in the private directory in a new process group with no
stdin, no shell and only a fixed PATH and two Python isolation flags. Combined
stdout and stderr are drained continuously. Only the last 4096 bytes are
retained in memory for a nonzero exit. The Python exception may contain this
tail. CLI reports use fixed messages and omit exception strings. Do not print
secrets.

The runner observes exit without reaping via waitid with WNOWAIT, or a
kqueue process event on macOS Python 3.12. The leader's reserved PID protects
the group ID until TERM and KILL have been sent, including after normal exit.
Darwin can return EPERM for a group with only an exited, unreaped leader.
This case is tolerated only after confirming exit on Darwin. The runner
defers Ctrl+C during spawn and bounded cleanup, then reaps the direct child.
It requires default SIGCHLD handling and exclusive ownership of that child.

Require one trusted foreground worker. Descendants that change credentials,
leave the group or detach are outside the contract. A process group is no
sandbox. Adapters have the user's permissions and can bypass safeguards.
SIGKILL of the runner or a host crash can prevent cleanup.

The completion receipt in state-dir/consumed.json is a JSON array of
distinct SQS MessageId strings written after acknowledgement (16 KiB maximum). Require exact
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

Declare order_id TEXT and amount_cents INTEGER in an ordinary payments table.
Use rollback journaling. Reject WAL [header versions](https://www.sqlite.org/fileformat2.html)
and journal sidecars before opening, since even [read-only WAL](https://www.sqlite.org/wal.html)
may create files. Both state files must be regular, single-link files. The
observer uses query-only mode, a progress deadline, a 64 KiB SQLite length
limit and a bounded integrity check. Schema inspection uses pragma_table_list
(SQLite 3.37+).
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
  with client-side UDP monitoring disabled in the SDK session, empty proxies, total_max_attempts=1 and short connect/read limits
  under the engine network budget. Guard the final request destination on every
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
  R --> P[Confirm missing by exact lookup]
  P --> X[Live tests also check queue listing]
```

The engine and integration tests enter the ownership context. The adapter generates
independent UUIDs for the name and ownership tag. A failed lookup other than
QueueDoesNotExist aborts creation. A rejected creation URL leaves the queue
for manual investigation. With a validated creation URL, cleanup rechecks
the tag even when the test raises. Only one deletion attempt is made. Errors propagate to the caller. ListQueues
is a single-page connectivity probe for a small dedicated emulator.

The client uses two-second connect and three-second read timeouts, one
attempt, no proxies, and ignores configured endpoint overrides. It validates
the final JSON API target before transport. No process environment changes
are needed. Doctor reports credential configuration, not a credential audit.
The listener and local operator must be trusted. A tag check and deletion
are separate operations, so exclusive use matters. This is SDK-level routing
protection, not network isolation for arbitrary programs.
