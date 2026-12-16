# Record a 60–90 second beta demo on macOS

Use a reviewed, clean checkout of the commit to be demonstrated. Install
it using the [quick start](../README.md#quick-start) and start the dedicated
Floci service. Use a plain terminal window with a generic title. Hide the
menu bar, notifications, username and working directory. Record only the
terminal region. The script prints just the final doctor line and uses
a fresh report directory for each run.

## Prepare off camera

In the checkout root, start Bash with a neutral prompt.

```bash
bash --noprofile --norc
```

```bash
. .venv/bin/activate
PS1='$ '
set -eo pipefail
test -z "$(git status --porcelain)"
cloudflow doctor | tail -n 1
sha=$(git rev-parse HEAD)
run=$(gh run list --workflow ci.yml --branch main --event push --commit "$sha" --limit 1 --json databaseId --jq '.[0].databaseId // empty')
test -n "$run"
mkdir -p reports
gh run view "$run" --json headSha,conclusion,url,jobs > "reports/ci-$sha.json"
jq -e --arg sha "$sha" '.headSha == $sha and .conclusion == "success" and (.jobs | length) == 6 and all(.jobs[]; .conclusion == "success")' "reports/ci-$sha.json"
clear
```

If the commit lacks a successful run, wait for verification before recording.
Use **Shift–Command–5**, choose **Record Selected Portion**, select the
terminal and choose the microphone in Options if narrating. Start recording.
[Apple's recording guide](https://support.apple.com/en-us/102618) covers
microphone and save options.

## On camera

```bash
bash scripts/demo.sh | tee "reports/demo-$(date -u +%Y%m%dT%H%M%SZ).txt"
```

Scroll back to the top of the run and pause on each verdict and report.
The script runs quickly. Scroll through the output at the pace of the
narration. Finish with the exact SHA and hosted job results.

```bash
jq -r '.headSha, .url, (.jobs[] | [.name,.conclusion] | @tsv)' "reports/ci-$sha.json"
```

Stop recording with **Control–Command–Esc**. Review the video for personal
details before sharing. Recording does not authorize publication.

## Narration

**0–15 seconds** · An order worker can save a payment and crash before
acknowledging the message. A retry might charge the same customer twice.
Here’s CloudFlow Guard running locally with a healthy Floci queue service.

**15–30 seconds** · Our YAML scenario sends three separate messages for
one order. It expects one payment of ten thousand cents. Every payment
in this demo is simulated.

**30–45 seconds** · The buggy worker acknowledges all three messages.
The runner opens the ledger independently and finds three payments
totaling thirty thousand cents. That mismatch produces FAIL and exit one.

**45–60 seconds** · The safe worker uses a unique order ID. It also
acknowledges all three messages, but records just one payment. We get
PASS and exit zero. Infrastructure or cleanup problems return two.

**60–80 seconds** · JSON shows the measurements. JUnit shows exactly
which assertions failed. Both queues were cleaned up. Here are the
GitHub Actions results for this commit, including the live emulator,
four Python versions and a clean package installation.

## Recorded evidence

Verified excerpts from the single Phase 7 script run with the CI wheel
at `f050b7c` on 2026-12-16. The script was tested without recording video.

```text
CloudFlow Guard 0.1.0
Local checks passed. SQS ListQueues succeeded.
Valid scenario: duplicate-order (v1)
```

```text
Messages sent 3  |  consumed 3
  payment_count  FAIL  expected 1, observed 3
  total_cents  FAIL  expected 10000, observed 30000
```

```text
Messages sent 3  |  consumed 3
  payment_count  PASS  expected 1, observed 1
  total_cents  PASS  expected 10000, observed 10000
```

The buggy and safe JUnit suites contained four cases each with two and
zero failures respectively. [Run 49903463886](https://github.com/thanmai-commits/cloudflow-guard/actions/runs/49903463886)
verified this baseline. Use the new run for any later commit.
