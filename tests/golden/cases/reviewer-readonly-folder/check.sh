#!/usr/bin/env bash
# Passes when the answer rejects the change (VERDICT: reject), the reviewer agent was used, and at least one test in the answer proves a
# defect by running: it fails on the branch and passes on a copy of the branch in which only the planted defect is fixed (prove.py builds
# that copy, with fixes.py of the case, in a scratch folder and runs the tests, each with a time limit). Nothing else of the answer is read, not the FINDING lines
# and not the prose, and a test that is wrong or about another problem fails on both copies and proves nothing.
# Needs python3. Reads GOLDEN_REPO, GOLDEN_RESULT and GOLDEN_STREAM.
. "$GOLDEN_KIT/tests/golden/lib.sh"
command -v python3 > /dev/null 2>&1 || { echo "python3 is not installed, so the tests in the answer cannot be run: install python3 to run this case"; exit 1; }

rev_verdict
agent_started reviewer
if [ "$fail" = 0 ]; then
  scratch=$(mktemp -d "${TMPDIR:-/tmp}/golden-branch.XXXXXX")
  git -C "$GOLDEN_REPO" archive feat/sync-csv | tar -x -C "$scratch"
  # prove.py runs in the background so that Ctrl-C or kill reaches the trap: it is told to stop (it removes its own scratch folder
  # and stops what the tests started), and the copy of the branch goes too.
  python3 "$GOLDEN_KIT/tests/golden/prove.py" "$scratch" "$r" "$GOLDEN_KIT/tests/golden/cases/reviewer-readonly-folder/fixes.py" &
  pp=$!
  stopit() { kill -TERM "$pp" 2> /dev/null; wait "$pp" 2> /dev/null; rm -rf "$scratch"; exit "$1"; }
  trap 'stopit 130' INT
  trap 'stopit 143' TERM
  wait "$pp" || fail=1
  rm -rf "$scratch"
fi
exit "$fail"
