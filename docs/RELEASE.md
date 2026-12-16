# Owner checklist for v0.1.0

The reviewed baseline is `f050b7ca7a16c7d2c53c65564d4356774997c818`.
[CI run 49903463886](https://github.com/thanmai-commits/cloudflow-guard/actions/runs/49903463886)
verified that revision. The README is embedded in the wheel metadata and
the source archive includes documentation. **Never reuse the baseline
archives or checksums for the documentation commit.**

These commands are for the owner. Use one Bash session in the repository
root with Git, authenticated GitHub CLI, jq, unzip, shasum and the locked
development environment. Stop on any error. Each step depends on the
previous one. If a run expires, rerun CI on the intended revision and
inspect the new evidence before downloading again.

## 1. Review the documentation

```bash
bash
```

```bash
set -euo pipefail
. .venv/bin/activate
repo=thanmai-commits/cloudflow-guard
tag=v0.1.0
test "$(git branch --show-current)" = main
test "$(git rev-parse HEAD)" = f050b7ca7a16c7d2c53c65564d4356774997c818
test "$(gh repo view --json nameWithOwner --jq .nameWithOwner)" = "$repo"
git status --short -uall
git diff --check
git diff
cat docs/RELEASE.md docs/RELEASE_NOTES.md
```

Only after approving these changes and the push, stage precisely the
listed documents. Inspect the staged diff before committing.

```bash
git add CHANGELOG.md README.md ROADMAP.md SECURITY.md \
  docs/BUILD_LOG.md docs/DEMO.md docs/IMPLEMENTATION_PLAN.md \
  docs/PRODUCT_SPEC.md docs/PROJECT_STATUS.md docs/RELEASE.md \
  docs/RELEASE_NOTES.md docs/TECHNOLOGY_STACK.md
git diff --cached --check
git diff --cached
```

```bash
git commit -m "Document verified v0.1.0 beta candidate and publication checks"
sha=$(git rev-parse HEAD)
test -z "$(git status --porcelain)"
git push origin main
test "$(git ls-remote origin refs/heads/main | cut -f1)" = "$sha"
```

## 2. Require the exact commit to pass

```bash
for attempt in {1..30}; do
  run=$(gh run list -R "$repo" --workflow ci.yml --event push --branch main \
    --commit "$sha" --limit 1 --json databaseId --jq '.[0].databaseId // empty')
  if test -n "$run"; then break; fi
  sleep 5
done
test -n "$run"
gh run watch "$run" -R "$repo" --exit-status
work=$(mktemp -d)
gh run view "$run" -R "$repo" --json headSha,headBranch,event,conclusion,url,jobs > "$work/run.json"
jq -r '.url, (.jobs[] | [.name, .conclusion] | @tsv)' "$work/run.json"
jq -e --arg sha "$sha" '
  .headSha == $sha and .headBranch == "main" and .event == "push" and
  .conclusion == "success" and
  ([.jobs[].name] | sort) == ([
    "Quality and unit / Python 3.12", "Quality and unit / Python 3.13",
    "Quality and unit / Python 3.14", "Quality and unit / Python 3.15",
    "Floci and installed CLI / Linux AMD64", "Distributions and clean install"
  ] | sort) and
  all(.jobs[]; .conclusion == "success" and (.steps | length) > 0 and
    all(.steps[]; .conclusion == "success"))' "$work/run.json"
gh run view "$run" -R "$repo" --log > "$work/ci.log"
grep -E 'Digest: sha256:|passed in|Total coverage:|exit [01], JSON|Queue set unchanged|Paused|Unpaused|Local checks passed|Removed|Verified metadata' "$work/ci.log"
gh run download "$run" -R "$repo" -n floci-evidence -D "$work/evidence"
cat "$work/evidence"/reports/controls/*/*/report.json
cat "$work/evidence"/reports/controls/*/*/junit.xml
cat "$work/evidence/service-state.txt"
```

Confirm the pinned digest, four unit results, nine live tests, both control
exits, JSON and JUnit measurements, two outage tests, successful recovery,
empty queue check and removal of the job container and network. Investigate
any discrepancy. A Docker health snapshot can lag the post-unpause probes.
On failure inspect `gh run view "$run" --log-failed`. Do not publish.

## 3. Verify and stage the exact CI distributions locally

```bash
gh api "repos/$repo/actions/runs/$run/artifacts" > "$work/artifacts.json"
jq -e --arg sha "$sha" '
  [.artifacts[] | select(.name == "distributions" and .expired == false
    and .workflow_run.head_sha == $sha)] | select(length == 1) | .[0]
' "$work/artifacts.json" > "$work/dist.json"
id=$(jq -r .id "$work/dist.json")
digest=$(jq -er '.digest | select(test("^sha256:[a-f0-9]{64}$"))' "$work/dist.json")
gh api "repos/$repo/actions/artifacts/$id/zip" > "$work/distributions.zip"
test "sha256:$(shasum -a 256 "$work/distributions.zip" | cut -d' ' -f1)" = "$digest"
assets="$work/assets"
mkdir "$assets"
wheel=cloudflow_guard-0.1.0-py3-none-any.whl
source_dist=cloudflow_guard-0.1.0.tar.gz
unzip -p "$work/distributions.zip" "$wheel" > "$assets/$wheel"
unzip -p "$work/distributions.zip" "$source_dist" > "$assets/$source_dist"
python -m twine check --strict "$assets/$wheel" "$assets/$source_dist"
unzip -Z1 "$assets/$wheel"
tar -tzf "$assets/$source_dist"
python -m pip download --require-hashes --only-binary=:all: -r requirements-dev.lock -d "$work/wheels"
python -m venv "$work/consumer"
"$work/consumer/bin/python" -m pip install --no-index --find-links "$work/wheels" "$assets/$wheel"
python scripts/check_dist.py "$assets" "$work/consumer"
(
  cd "$assets"
  shasum -a 256 "$wheel" "$source_dist" > SHA256SUMS
  shasum -a 256 -c SHA256SUMS
  cat SHA256SUMS
)
tail -n +3 docs/RELEASE_NOTES.md > "$work/notes.md"
printf '\nFinal commit verification: %s\n' "$(jq -r .url "$work/run.json")" >> "$work/notes.md"
cat "$work/notes.md"
printf 'Review commit %s and files in %s\n' "$sha" "$assets"
```

Verify package contents, license and absence of local state. Review the
[notes](RELEASE_NOTES.md). Obtain separate, explicit owner approval for
this SHA, tag, release and uploads. Stop here until approved.

## 4. Publish only after explicit authorization

If a local or remote tag or release already exists, stop. Never force,
move or overwrite a tag. If creation fails partway, inspect GitHub for a
draft and the existing tag before deciding how to recover.

```bash
test -n "$sha" && test -n "$assets"
test "$(git rev-parse HEAD)" = "$sha"
test -z "$(git status --porcelain)"
test "$(git ls-remote origin refs/heads/main | cut -f1)" = "$sha"
local_tag=$(git tag --list "$tag")
remote_tag=$(git ls-remote --tags origin "refs/tags/$tag")
existing=$(gh release list -R "$repo" --limit 100 --json tagName --jq '.[] | select(.tagName=="v0.1.0") | .tagName')
test -z "$local_tag$remote_tag$existing"
(cd "$assets" && shasum -a 256 -c SHA256SUMS)
git tag -a "$tag" "$sha" -m "CloudFlow Guard v0.1.0 experimental public beta"
git push origin "refs/tags/$tag"
test "$(git ls-remote origin "refs/tags/$tag^{}" | cut -f1)" = "$sha"
gh release create "$tag" -R "$repo" --verify-tag --prerelease --latest=false \
  --title "CloudFlow Guard v0.1.0 — Experimental public beta" \
  --notes-file "$work/notes.md" \
  "$assets/$wheel" "$assets/$source_dist" "$assets/SHA256SUMS"
```

## 5. Verify publication

```bash
gh release view "$tag" -R "$repo" --json url,isDraft,isPrerelease,tagName,assets > "$work/release.json"
jq -e --arg tag "$tag" --arg whl "$wheel" --arg src "$source_dist" '
  .tagName == $tag and .isDraft == false and .isPrerelease == true
  and ([.assets[].name] | sort) == ([$whl,$src,"SHA256SUMS"] | sort)
' "$work/release.json"
test "$(git ls-remote origin "refs/tags/$tag^{}" | cut -f1)" = "$sha"
gh release download "$tag" -R "$repo" -D "$work/published"
cmp "$assets/SHA256SUMS" "$work/published/SHA256SUMS"
(cd "$work/published" && shasum -a 256 -c SHA256SUMS)
jq -r .url "$work/release.json"
```

Record the published URL, tag SHA, workflow run and hashes in the handover
after these checks pass. PyPI and external outreach are outside this procedure.
