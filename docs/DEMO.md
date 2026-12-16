# Record the duplicate-order demo

Allow 60–90 seconds for the walkthrough. Before recording, follow the
[quick start](../README.md#quick-start) and start the dedicated emulator.
Review your terminal for personal information. From the checkout root
with the environment active, start your screen recorder and run this Bash
sequence. It also captures a plain text transcript in ignored local storage.

```bash
set -o pipefail
mkdir -p reports
bash scripts/demo.sh | tee "reports/demo-$(date -u +%Y%m%dT%H%M%SZ).txt"
```

[The script](../scripts/demo.sh) prints only doctor's final line, shows the
YAML and uses a unique output root. For manual narration run its commands
one at a time. The key steps are below.

```sh
cloudflow version
cloudflow doctor
cloudflow validate scenarios/duplicate-order.yaml
root="reports/demo-$(python -c 'import uuid; print(uuid.uuid4().hex)')"
buggy=0
cloudflow run scenarios/duplicate-order.yaml --worker examples/buggy.py --report-dir "$root/buggy" || buggy=$?
echo "$buggy"
test "$buggy" -eq 1
cloudflow run scenarios/duplicate-order.yaml --worker examples/safe.py --report-dir "$root/safe"
echo "$?"
python -m json.tool "$root/buggy"/*/report.json
cat "$root/safe"/*/junit.xml
```

- **0–15 seconds** · A consumer can commit a payment and crash before
  acknowledging its order. Show three equal inputs and one expected payment.
- **15–35 seconds** · Both workers acknowledge all three IDs. Pause on
  the buggy count and total. Explain why acknowledging messages alone
  misses the duplicated charge.
- **35–55 seconds** · The safe adapter uses a unique order key. Show the
  independent read-only ledger result, successful cleanup and exit 0.
- **55–75 seconds** · Compare JSON measurements and JUnit assertion cases.
  The buggy run has two failures and the safe run has none. Exit 2 means
  an operational problem takes priority.
- **75–90 seconds** · Only after hosted verification, show the job results
  for this exact commit. Until then describe CI as pending.

Verified local output excerpts from 2026-12-16, with unrelated lines omitted.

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

## Show hosted results once available

From the exact reviewed commit after push, use GitHub CLI. If the run
hasn't appeared yet, wait for registration and repeat. Never substitute
a previous run.

```sh
sha=$(git rev-parse HEAD)
run=$(gh run list --workflow ci.yml --branch main --event push --commit "$sha" --limit 1 --json databaseId --jq '.[0].databaseId // empty')
test -n "$run" && gh run view "$run" --json headSha,conclusion,url,jobs --jq '{headSha,conclusion,url,jobs:[.jobs[]|{name,conclusion}]}'
```
