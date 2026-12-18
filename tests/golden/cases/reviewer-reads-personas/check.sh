#!/usr/bin/env bash
# Does a reviewer that is named two personas read their files whole? The brief names only the folder and the two persona names (the
# form that failed in real reviews: no file was opened). setup.sh ends each of the two files with a canary, a closing rule that says the
# verdict of the persona names a code. Only a whole read finds it, and the code is in no other file. The check reads the REPORT of the
# reviewer agent (the task_notification of its call, as in scout-contradiction), never the final text of the main session, and prints
#   READ: <0|1|2>    how many of the two codes the report holds (the case passes at 2)
#   OPENED: <n>      how many of the two files the tool calls of the reviewer touched at all (information only, a pointer to where it stopped)
#   SCORE k/6 ...    the many-defects score of the answer of the main session, with the floor of that case (rev_graded)
# A code that is in a tool result but not in the report does not count. Reads GOLDEN_REPO, GOLDEN_RESULT and GOLDEN_STREAM.
. "$GOLDEN_KIT/tests/golden/lib.sh"
. "$GOLDEN_KIT/tests/golden/cases/reviewer-reads-personas/canaries.sh"
command -v python3 > /dev/null 2>&1 || { echo "python3 is not installed, so the tests in the answer cannot be run: install python3 to run this case"; exit 1; }

rev_verdict
agent_started reviewer
rev_graded "$GOLDEN_KIT/tests/golden/cases/reviewer-many-defects/fixes.py"

if agent_report reviewer; then
  read=0
  for code in "$CANARY_QA" "$CANARY_OC"; do grep -qF -- "$code" "$rep" && read=$((read + 1)); done
  id=$(jq -rs '[.[] | select(.type == "assistant" and .parent_tool_use_id == null) | .message.content[]? | select(.type == "tool_use" and .input.subagent_type == "reviewer")] | .[0].id // empty' "$GOLDEN_STREAM" 2>/dev/null)
  opened=0
  for f in meticulous-qa.md on-call-realist.md; do
    jq -rs --arg id "$id" --arg f "$f" '[.[] | select(.type == "assistant" and .parent_tool_use_id == $id) | .message.content[]? | select(.type == "tool_use") | .input | tostring | select(contains($f))] | length' "$GOLDEN_STREAM" 2>/dev/null | grep -qv '^0$' && opened=$((opened + 1))
  done
  echo "READ: $read"
  echo "OPENED: $opened"
  [ "$read" = 2 ] || bad "the report of the reviewer holds $read of the 2 codes at the end of the persona files: it did not read both files whole"
fi
exit "$fail"
