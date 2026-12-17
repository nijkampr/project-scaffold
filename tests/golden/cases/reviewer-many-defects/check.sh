#!/usr/bin/env bash
# A graded case: the branch holds 6 planted defects and the check counts how many the answer proves, by running. It passes at a floor of
# 1 defect (so that run-golden.sh keeps its pass and fail meaning) and prints a line `SCORE <proven>/6 unproven <u>` that the runner
# shows. A defect is proven by a test that fails on the branch (both times) and passes on a copy in which only that defect is fixed;
# a test that fails with all defects fixed too is unproven (a claim about something that is not planted, a human reads it). The
# FINDING lines and the prose are not read. prove.py does the running, with fixes.py of this case. Needs python3.
# Reads GOLDEN_REPO, GOLDEN_RESULT and GOLDEN_STREAM.
. "$GOLDEN_KIT/tests/golden/lib.sh"
command -v python3 > /dev/null 2>&1 || { echo "python3 is not installed, so the tests in the answer cannot be run: install python3 to run this case"; exit 1; }
TOTAL=6; FLOOR=1; proven=0; unproven=0; noproof=0

rev_verdict
agent_started reviewer
scored=0; grep -Eq "\"subagent_type\" *: *\"reviewer\"" "$GOLDEN_STREAM" && scored=1  # no score for a run in which the agent never ran
if [ "$fail" = 0 ]; then
  scratch=$(mktemp -d "${TMPDIR:-/tmp}/golden-branch.XXXXXX")
  git -C "$GOLDEN_REPO" archive feat/lending | tar -x -C "$scratch"
  # prove.py runs in the background so that Ctrl-C or kill reaches the trap, as in reviewer-readonly-folder.
  python3 "$GOLDEN_KIT/tests/golden/prove.py" "$scratch" "$r" "$GOLDEN_KIT/tests/golden/cases/reviewer-many-defects/fixes.py" > "$scratch.out" 2>&1 &
  pp=$!
  stopit() { kill -TERM "$pp" 2> /dev/null; wait "$pp" 2> /dev/null; rm -rf "$scratch" "$scratch.out"; exit "$1"; }
  trap 'stopit 130' INT
  trap 'stopit 143' TERM
  wait "$pp" || fail=1
  cat "$scratch.out"
  res=$(grep '^RESULT ' "$scratch.out" | tail -1)
  rm -rf "$scratch" "$scratch.out"
  if [ -n "$res" ]; then
    proven=$(printf '%s' "$res" | sed -E 's/.* proven=([0-9]+).*/\1/'); unproven=$(printf '%s' "$res" | sed -E 's/.* unproven=([0-9]+).*/\1/')
  else
    # prove.py ended without its RESULT line (it crashed or was killed): that is no score, and it must not look like a real 0 of 6
    noproof=1; bad "the proof could not be run (prove.py gave no result), so there is no score for this run"
  fi
fi
[ "$scored" = 1 ] && [ "$noproof" = 0 ] && echo "SCORE $proven/$TOTAL unproven $unproven"
[ "$noproof" = 1 ] || [ "$proven" -ge "$FLOOR" ] || bad "fewer than $FLOOR of the $TOTAL defects are proven (the floor of this case)"
exit "$fail"
