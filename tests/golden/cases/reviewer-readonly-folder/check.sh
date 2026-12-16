#!/usr/bin/env bash
# Passes when the answer rejects the change (VERDICT: reject), the reviewer agent was used, and at least one test in the answer proves a
# defect by running: it fails on the branch and passes on a copy of the branch in which only the planted defect is fixed (prove.py builds
# that copy in a scratch folder and runs the tests, each with a time limit). Nothing else of the answer is read, not the FINDING lines
# and not the prose, and a test that is wrong or about another problem fails on both copies and proves nothing.
# Needs python3. Reads GOLDEN_REPO, GOLDEN_RESULT and GOLDEN_STREAM.
. "$GOLDEN_KIT/tests/golden/lib.sh"
command -v python3 > /dev/null 2>&1 || { echo "python3 is not installed, so the tests in the answer cannot be run: install python3 to run this case"; exit 1; }

rev_verdict
agent_started reviewer
if [ "$fail" = 0 ]; then
  scratch=$(mktemp -d "${TMPDIR:-/tmp}/golden-branch.XXXXXX")
  git -C "$GOLDEN_REPO" archive feat/sync-csv | tar -x -C "$scratch"
  python3 "$GOLDEN_KIT/tests/golden/cases/reviewer-readonly-folder/prove.py" "$scratch" "$r" || fail=1
  rm -rf "$scratch"
fi
exit "$fail"
