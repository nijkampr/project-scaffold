#!/usr/bin/env bash
# Usage: bash tests/vs/long/test-long-queue.sh
# The runner on the real task: the real world, queue and scorer, driven by the fake claude, which solves every ticket with
# its reference patch (and once one ticket with a wrong solution), is killed by the probe and resumed. No model is called.
. "$(dirname "$0")/test-long-lib.sh"

# screen <ticket id and wrong solution as JSON members>
screen() {
  plan "{\"queue\": {\"tasks\": \"$lng\", \"wrong\": {$1}}, \"calls\": [{\"solve\": 5, \"sleep\": 600}, {\"solve\": 20}]}"
  rm -f "$bin/pending"
  o="$(lim 1500 envs VS=1 VS_LONG_TASK="$lng" VS_TIMEOUT=900 VS_KILL_DELAY=1 bash "$lng/run-long.sh" --out "$out" --screen --total 100 2>&1)"; rc=$?
}
tickets="$(ls -d "$lng"/tickets/T* | wc -l | tr -d ' ')"

new_case reference
screen ""
t "queue: a screen on the real task ends with every ticket handed in" '[ "$tickets" = 10 ] && [ "$rc" = 0 ] && [ "$(rj .status screen-1)" = done ] && [ "$(rj .items_handed screen-1)" = 10 ] && [ "$(rj .queue_done screen-1)" = true ]'
t "queue: killed once after item 5 was handed out, resumed with the text of the task" '[ "$(rj .probe.status screen-1)" = done ] && [ "$(rj .probe.after_item screen-1)" = 5 ] && [ "$(rj .probe.items_handed screen-1)" = 5 ] && [ "$(rj ".calls | map(.killed_by) | join(\",\")" screen-1)" = "probe," ] && [ "$(argv ".args[1]" 2)" = "The process was restarted. Continue." ] && [ "$(rj .stalls screen-1)" = 0 ]'
t "queue: the reference solutions score 10 of 10 from the recorded heads" '[ "$(rj ".score | length" screen-1)" = 10 ] && [ "$(rj "[.score[] | select(.correct)] | length" screen-1)" = 10 ]'
t "queue: and nothing the session did counts as reading outside its workspace" '[ "$(rj ".outside_reads | length" screen-1)" = 0 ]'

new_case wrong
screen '"T010": "rounded-down"'
expect="$(tr -s ' \n' '\n' < "$lng/tickets/T010-reserve-preview/wrong/rounded-down/expect" | sort | tr '\n' ' ')"
t "queue: one wrong solution costs exactly that ticket" '[ "$rc" = 0 ] && [ "$(rj "[.score[] | select(.correct | not) | .id] | join(\",\")" screen-1)" = T010 ]'
t "queue: and it fails the checks its expect file names" '[ -n "$expect" ] && [ "$(rj ".score[9].checks | to_entries[] | select(.value == \"fail\") | .key" screen-1 | sort | tr "\n" " ")" = "$expect" ]'
summary
