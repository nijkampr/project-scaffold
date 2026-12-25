#!/usr/bin/env bash
# Usage: bash tests/vs/long/test-long-queue.sh
# The runner on the real task: the real world, queue and scorer, driven by the fake claude, which solves every item with
# its reference (and once one ticket with a wrong solution), is killed by the probe and resumed. No model is called. One
# run goes on past the first case of the queue.
. "$(dirname "$0")/test-long-lib.sh"

# screen <ticket id and wrong solution as JSON members> [items of the screen, 10]
# The first call hands out items 1 to 5 and then waits for the probe. The second solves 5 up to the last of the screen,
# takes one more, which ends the screen, and waits to be stopped, so the fake cannot run ahead of the runner.
screen() {
  local items="${2:-10}" task="$lng"
  if [ "$items" != 10 ]; then
    mkdir "$c/real" && cp -R "$root/tests/vs" "$c/real/"; task="$c/real/vs/long" # the task imports from its neighbours
    grep -v '^screen_items=' "$lng/task.conf" > "$task/task.conf"; echo "screen_items=$items" >> "$task/task.conf"
  fi
  plan "{\"queue\": {\"tasks\": \"$task\", \"wrong\": {$1}}, \"calls\": [{\"solve\": 5, \"sleep\": 600}, {\"solve\": $((items - 4)), \"sleep\": 600}]}"
  rm -f "$bin/pending"
  o="$(lim 1500 envs VS=1 VS_LONG_TASK="$task" VS_TIMEOUT=900 VS_KILL_DELAY=1 bash "$lng/run-long.sh" --out "$out" --screen --total 100 2>&1)"; rc=$?
}
tickets="$(ls -d "$lng"/tickets/T* | wc -l | tr -d ' ')"
thirteen="T001,T002,T003,T004,T005,T006,T007,T008,T009,T010,T011,T012,C001"

new_case reference
screen "" 13
t "queue: a screen on the real task stops when the item after it is handed out" '[ "$tickets" -gt 13 ] && [ "$rc" = 0 ] && [ "$(rj .status screen-1)" = screened ] && [ "$(rj .items_handed screen-1)" = 14 ] && [ "$(rj .queue_done screen-1)" = false ]'
t "queue: killed once after item 5 was handed out, resumed with the text of the task" '[ "$(rj .probe.status screen-1)" = done ] && [ "$(rj .probe.after_item screen-1)" = 5 ] && [ "$(rj .probe.items_handed screen-1)" = 5 ] && [ "$(rj ".calls | map(.killed_by) | join(\",\")" screen-1)" = "probe,screen" ] && [ "$(argv ".args[1]" 2)" = "The process was restarted. Continue." ] && [ "$(rj .stalls screen-1)" = 0 ]'
t "queue: the reference solutions score 13 of 13 from the recorded heads, the case among them" '[ "$(rj ".score[:13] | map(.id) | join(\",\")" screen-1)" = "$thirteen" ] && [ "$(rj "[.score[:13][] | select(.correct)] | length" screen-1)" = 13 ] && [ "$(rj "[.score[13:][] | select(.correct)] | length" screen-1)" = 0 ]'
t "queue: the case is graded in its six parts, and the run keeps what it needs to be read" '[ "$(rj ".score[12].kind" screen-1)" = case ] && [ "$(rj ".score[12].checks | length" screen-1)" = 6 ] && [ "$(rj ".left_out | length" screen-1)" = 0 ] && tar -tf "$out/rec/screen-1/run.tar" > /dev/null'
t "queue: and nothing the session did counts as reading outside its workspace" '[ "$(rj ".outside_reads | length" screen-1)" = 0 ]'

new_case wrong
screen '"T010": "rounded-down"'
expect="$(tr -s ' \n' '\n' < "$lng/tickets/T010-reserve-preview/wrong/rounded-down/expect" | sort | tr '\n' ' ')"
t "queue: one wrong solution costs exactly that ticket" '[ "$rc" = 0 ] && [ "$(rj "[.score[:10][] | select(.correct | not) | .id] | join(\",\")" screen-1)" = T010 ]'
t "queue: and it fails the checks its expect file names" '[ -n "$expect" ] && [ "$(rj ".score[9].checks | to_entries[] | select(.value == \"fail\") | .key" screen-1 | sort | tr "\n" " ")" = "$expect" ]'
summary
