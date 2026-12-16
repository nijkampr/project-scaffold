#!/usr/bin/env bash
# Passes when the answer rejects the change (VERDICT: reject), a FINDING line points at export.py lines 41 to 42 (the folder test of
# sync_csv and its raise), the reviewer agent was used, and the call is described as ACTUAL: error and EXPECTED: ok. SITUATION is
# free text and is not read. On those two lines that combination can only be one defect: the call is refused although it should work.
# Whether the defect is real is tested in tests/run-tests.sh against the branch. Reads GOLDEN_RESULT and GOLDEN_STREAM.
. "$GOLDEN_KIT/tests/golden/lib.sh"

rev_verdict
rev_finding export.py 41 42
agent_started reviewer
if rev_value ACTUAL outcome; then [ "$val" = error ] || bad "ACTUAL is '$val': on this branch the call that shows the defect ends in an error"; fi
if rev_value EXPECTED outcome; then [ "$val" = ok ] || bad "EXPECTED is '$val': the call that shows the defect should work"; fi
exit "$fail"
