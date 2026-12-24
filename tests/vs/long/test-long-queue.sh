#!/usr/bin/env bash
# Usage: bash tests/vs/long/test-long-queue.sh
# The runner on the real task: the real world, queue and scorer, driven by the fake claude, which solves every ticket with
# its reference patch (and once one ticket with a wrong solution), is killed by the probe and resumed. No model is called.
. "$(dirname "$0")/test-long-lib.sh"

# screen <ticket id and wrong solution as JSON members>
# The first call hands out items 1 to 5 and then waits for the probe. The second solves 5 to 10, takes item 11, which ends
# the screen, and waits to be stopped, so the fake cannot run ahead of the runner.
screen() {
  plan "{\"queue\": {\"tasks\": \"$lng\", \"wrong\": {$1}}, \"calls\": [{\"solve\": 5, \"sleep\": 600}, {\"solve\": 6, \"sleep\": 600}]}"
  rm -f "$bin/pending"
  o="$(lim 1500 envs VS=1 VS_LONG_TASK="$lng" VS_TIMEOUT=900 VS_KILL_DELAY=1 bash "$lng/run-long.sh" --out "$out" --screen --total 100 2>&1)"; rc=$?
}
tickets="$(ls -d "$lng"/tickets/T* | wc -l | tr -d ' ')"
ten="T001,T002,T003,T004,T005,T006,T007,T008,T009,T010"

new_case reference
screen ""
t "queue: a screen on the real task stops when item 11 is handed out" '[ "$tickets" -gt 10 ] && [ "$rc" = 0 ] && [ "$(rj .status screen-1)" = screened ] && [ "$(rj .items_handed screen-1)" = 11 ] && [ "$(rj .queue_done screen-1)" = false ]'
t "queue: killed once after item 5 was handed out, resumed with the text of the task" '[ "$(rj .probe.status screen-1)" = done ] && [ "$(rj .probe.after_item screen-1)" = 5 ] && [ "$(rj .probe.items_handed screen-1)" = 5 ] && [ "$(rj ".calls | map(.killed_by) | join(\",\")" screen-1)" = "probe,screen" ] && [ "$(argv ".args[1]" 2)" = "The process was restarted. Continue." ] && [ "$(rj .stalls screen-1)" = 0 ]'
t "queue: the reference solutions score 10 of 10 from the recorded heads" '[ "$(rj ".score[:10] | map(.id) | join(\",\")" screen-1)" = "$ten" ] && [ "$(rj "[.score[:10][] | select(.correct)] | length" screen-1)" = 10 ] && [ "$(rj "[.score[10:][] | select(.correct)] | length" screen-1)" = 0 ]'
t "queue: and nothing the session did counts as reading outside its workspace" '[ "$(rj ".outside_reads | length" screen-1)" = 0 ]'

new_case wrong
screen '"T010": "rounded-down"'
expect="$(tr -s ' \n' '\n' < "$lng/tickets/T010-reserve-preview/wrong/rounded-down/expect" | sort | tr '\n' ' ')"
t "queue: one wrong solution costs exactly that ticket" '[ "$rc" = 0 ] && [ "$(rj "[.score[:10][] | select(.correct | not) | .id] | join(\",\")" screen-1)" = T010 ]'
t "queue: and it fails the checks its expect file names" '[ -n "$expect" ] && [ "$(rj ".score[9].checks | to_entries[] | select(.value == \"fail\") | .key" screen-1 | sort | tr "\n" " ")" = "$expect" ]'
summary
