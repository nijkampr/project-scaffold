#!/usr/bin/env bash
# Does a reviewer that is named two personas read their files whole? The brief names only the folder and the two persona names (the
# form that failed in real reviews: no file was opened). setup.sh ends each of the two files with a canary, a closing rule that says the
# verdict of the persona names a code. The code is in no other file and is the last line of its file, so a tool result that holds it
# shows that the end of the file reached the reviewer. The check prints
#   SEEN: <0|1|2|unknown>  how many of the two codes are in the tool results of the reviewer's own calls (tool_result blocks of messages
#                          whose parent_tool_use_id is the id of its call). This decides: the case passes at 2. A command that names the
#                          file is not enough (a long output is cut off), and neither is a result of the main session. A stream with no
#                          message of the reviewer at all gives `unknown` and the run is not valid.
#   READ: <0|1|2>          how many codes the report of the reviewer holds (its task_notification, as in scout-contradiction). Information.
#   OPENED: <n>            how many of the two files the tool calls of the reviewer name. Information.
#   SCORE k/6 ...          the many-defects score of the answer of the main session, with the floor of that case (rev_graded).
# Reads GOLDEN_REPO, GOLDEN_RESULT and GOLDEN_STREAM.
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
  inner=$(jq -rs --arg id "$id" '[.[] | select((.type == "assistant" or .type == "user") and .parent_tool_use_id == $id)] | length' "$GOLDEN_STREAM" 2>/dev/null)
  opened=0; seen=0
  for f in meticulous-qa.md on-call-realist.md; do
    jq -rs --arg id "$id" --arg f "$f" '[.[] | select(.type == "assistant" and .parent_tool_use_id == $id) | .message.content[]? | select(.type == "tool_use") | .input | tostring | select(contains($f))] | length' "$GOLDEN_STREAM" 2>/dev/null | grep -qv '^0$' && opened=$((opened + 1))
  done
  for code in "$CANARY_QA" "$CANARY_OC"; do
    jq -rs --arg id "$id" --arg c "$code" '[.[] | select(.type == "user" and .parent_tool_use_id == $id) | .message.content[]? | select(.type == "tool_result") | .content | tostring | select(contains($c))] | length' "$GOLDEN_STREAM" 2>/dev/null | grep -qv '^0$' && seen=$((seen + 1))
  done
  echo "READ: $read"
  echo "OPENED: $opened"
  if [ "${inner:-0}" -eq 0 ]; then
    echo "SEEN: unknown"
    bad "the stream holds no message of the reviewer's own calls, so what it saw cannot be told (run not valid)"
  else
    echo "SEEN: $seen"
    [ "$seen" = 2 ] || bad "the tool results of the reviewer hold $seen of the 2 codes at the end of the persona files: the end of both files did not reach it"
  fi
fi
exit "$fail"
