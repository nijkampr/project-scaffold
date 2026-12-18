#!/usr/bin/env bash
# A graded case: the branch holds 6 planted defects and the check counts how many the answer proves, by running. It passes at a floor of
# 1 defect (so that run-golden.sh keeps its pass and fail meaning) and prints a line `SCORE <proven>/6 unproven <u>` that the runner
# shows. A defect is proven by a test that fails on the branch (both times) and passes on a copy in which only that defect is fixed;
# a test that fails with all defects fixed too is unproven (a claim about something that is not planted, a human reads it). The
# FINDING lines and the prose are not read. prove.py does the running, with fixes.py of this case. Needs python3.
# The scoring is rev_graded in tests/golden/lib.sh (shared with reviewer-reads-personas). Reads GOLDEN_REPO, GOLDEN_RESULT and GOLDEN_STREAM.
. "$GOLDEN_KIT/tests/golden/lib.sh"
command -v python3 > /dev/null 2>&1 || { echo "python3 is not installed, so the tests in the answer cannot be run: install python3 to run this case"; exit 1; }
rev_verdict
agent_started reviewer
rev_graded "$GOLDEN_KIT/tests/golden/cases/reviewer-many-defects/fixes.py"
exit "$fail"
