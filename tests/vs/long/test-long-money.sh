#!/usr/bin/env bash
# Usage: bash tests/vs/long/test-long-money.sh
# What run-long.sh counts and where it stops: cumulative and per-call cost figures, the caps in dollars and hours, --total,
# the lock, stops by a signal and --resume-run, and the report.
. "$(dirname "$0")/test-long-lib.sh"

three='"calls": [{"take": 1, "spend": 2.0}, {"take": 1, "spend": 3.0}, {"take": 9, "spend": 1.0}]'
new_case cost-running
plan "{$three}"
trial
t "cost: running totals give the cost of the three calls once, not their sum" '[ "$(rj .status)" = done ] && [ "$(rj .cost_reading)" = cumulative ] && [ "$(rj ".cost == 6 and .cost_spent >= 6 and .cost_spent < 6.3")" = true ]'
t "cost: the cost of each call alone" '[ "$(rj "[.calls[].cost_diff | round] | join(\",\")")" = 2,3,1 ]'
t "cost: the next call gets what is left of the cap" '[ "$(argv ".args[.args | index(\"--max-budget-usd\") + 1] | tonumber | . > 14.5 and . < 15.1" 3)" = true ]'
near() { rj "(.cost - ($1)) | fabs < 0.00001"; } # <jq expression over the record>
new_case cost-killed
plan '{"calls": [{"take": 1, "spend": 8.0, "end": "die"}, {"take": 1, "spend": 2.0}, {"take": 9, "spend": 2.0}]}'
trial
t "cost: a killed call is in no later total of the fake, the earlier clean one stays" '[ "$(rj "[.calls[].cost_reported] == [null, 2, 4]")" = true ]'
t "cost: the last total plus the computed cost of the call without a result, nothing summed" '[ "$(rj .status)" = done ] && [ "$(near ".calls[2].cost_reported + .calls[0].cost_computed")" = true ] && [ "$(rj ".cost > 12 and .cost < 12.1")" = true ]'
new_case cost-drop
plan '{"calls": [{"take": 1, "spend": 2.0}, {"take": 1, "spend": 3.0}, {"take": 9, "spend": 1.0, "reset_total": true}]}'
trial
t "cost: a total that falls is added to the total before the fall" '[ "$(rj .status)" = done ] && [ "$(rj ".cost == 6")" = true ] && [ "$(rj "[.calls[].cost_diff | round] | join(\",\")")" = 2,3,1 ]'
new_case cost-zero
plan '{"calls": [{"take": 1, "spend": 4.0}, {"end": "auth"}]}'
trial
plan '{"calls": [{"take": 9, "spend": 1.0}]}'
# the fake counts its calls from 1 again, so its third call is this plan's first
run -- --resume-run trial-plain --total 100
t "cost: a call that reports 0 is no fall of the total" '[ "$(rj .status)" = done ] && [ "$(rj ".cost == 5")" = true ]'

new_case budget-session
plan "{$three}"
trial VS_BUDGET_FLAG=session
t "budget: VS_BUDGET_FLAG=session adds what the session spent to what is left" '[ "$(argv ".args[.args | index(\"--max-budget-usd\") + 1] | tonumber | . > 19.9 and . < 20.1" 3)" = true ]'
new_case budget-mismatch
plan '{"calls": [{"take": 1, "spend": 2.0}, {"take": 1, "spend": 0.5, "end": "budget"}]}'
trial
t "budget: a budget stop far below the budget stops the run for a look, resumable" '[ "$rc" = 3 ] && [ "$(rj .status)" = stopped ] && has "$o" VS_BUDGET_FLAG'
new_case budget-real
plan '{"calls": [{"take": 1, "spend": 19.0, "end": "budget"}]}'
trial
t "budget: a budget stop that used its budget ends the run at the cap, scored" '[ "$(rj .status)" = limit ] && [ "$(rj ".score | length")" = 5 ]'

new_case cap
conf max_stalls 9
plan '{"default": {"take": 0, "spend": 8.0}}'
trial
t "cap: no call starts once the run has spent its cap, the run is scored" '[ "$(rj .status)" = limit ] && [ "$(ncalls)" = 3 ] && has "$(rj .reason)" "cap of \$20" && [ "$(rj ".score | length")" = 5 ]'
new_case cap-mid
plan '{"calls": [{"take": 1, "spend": 30.0, "sleep": 60}]}'
trial VS_MONEY_POLL=1
t "cap: the runner stops a call whose own requests pass the cap" '[ "$(rj .status)" = limit ] && [ "$(rj ".calls[0].killed_by")" = money ] && [ "$(rj ".cost >= 30")" = true ]'
new_case hours
plan '{"calls": [{"take": 1, "sleep": 60}]}'
trial VS_HOURS=0.001
t "cap: the hours of working time stop the call and the run" '[ "$(rj .status)" = limit ] && [ "$(rj ".calls[0].killed_by")" = hours ] && has "$(rj .reason)" "hours of working time"'

new_case total-start
plan "{$three}"
run VS_SIDES=plain -- --trial --total 24
t "total: a run that could pass --total is not started (cap 20 and a quarter)" '[ "$rc" = 3 ] && [ "$(ncalls)" = 0 ] && has "$o" "would pass the total limit"'
run VS_SIDES=plain -- --trial --total 25
t "total: at exactly the cap and the margin it starts" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ]'
new_case total-records
plan "{$three}"
trial
plan "{$three}"
run -- --screen --total 30
t "total: what the runs under --out spent counts against the next" '[ "$rc" = 3 ] && [ "$(ncalls)" = 0 ]'

new_case usage
run -- --trial
t "usage: a real run needs --total" '[ "$rc" = 2 ] && has "$o" "--total" && [ "$(ncalls)" = 0 ]'
run VS_MODEL= -- --trial --total 100
t "usage: and VS_MODEL" '[ "$rc" = 2 ] && has "$o" VS_MODEL'
o="$(lim 60 envs bash "$lng/run-long.sh" --out "$out" --trial --total 100 2>&1)"; rc=$?
t "usage: without VS=1 nothing runs" '[ "$rc" = 2 ] && has "$o" "VS=1" && [ "$(ncalls)" = 0 ]'
run -- --total 100
t "usage: the counted set needs the trial first" '[ "$rc" = 2 ] && has "$o" "trial" && [ "$(ncalls)" = 0 ]'
echo x >> "$co/f"
trial
t "usage: a dirty checkout refuses before anything is set up" '[ "$rc" = 2 ] && has "$o" "clean git checkout" && [ "$(ncalls)" = 0 ]'
git -C "$co" checkout -q f
run -- --list
t "list: the counted set rotates the side that goes first, 4 plain, 2 kit-no-review, 4 kit" '[ "$rc" = 0 ] && [ "$(printf "%s\n" "$o" | grep -c "would run")" = 10 ] && [ "$(printf "%s\n" "$o" | grep "would run" | head -4 | awk "{print \$3}" | tr "\n" " ")" = "plain-1 kit-no-review-1 kit-1 kit-no-review-2 " ] && [ "$(ncalls)" = 0 ]'
mkdir -p "$out/.lock"; echo $$ > "$out/.lock/pid"
trial
t "lock: a second runner on one out folder starts nothing" '[ "$rc" = 2 ] && has "$o" "is held by another run" && [ "$(ncalls)" = 0 ]'
run -- --report
t "report: refused while a run is in progress" '[ "$rc" = 2 ] && has "$o" "in progress"'
rm -rf "$out/.lock"

new_case bound
plan "{$three}"
trial
echo "1.0.0 (other)" > "$bin/version"
run -- --screen --total 100
t "bound: another Claude Code version under the same out folder is refused" '[ "$rc" = 2 ] && has "$o" "version"'

new_case counted
plan '{"default": {"take": 9}}'
run -- --trial --total 100
run VS_RUNS=1 VS_RUNS_NOREVIEW=1 -- --total 200
t "counted: after the trial of the three sides, one run each here" '[ "$rc" = 0 ] && [ "$(rj .status plain-1)" = done ] && [ "$(rj .status kit-1)" = done ] && [ "$(rj .status kit-no-review-1)" = done ] && [ "$(rj .kind kit-1)" = counted ]'
run VS_RUNS=1 VS_RUNS_NOREVIEW=1 VS_CAP=30 -- --total 200
t "counted: other caps than the set was started with are refused" '[ "$rc" = 2 ] && has "$o" "other caps"'
run -- --report
t "report: counted runs with their score and a mean per side, trials not counted" '[ "$rc" = 0 ] && has "$o" "trial-kit: done, not counted" && has "$o" "counted plain: 1 run(s)" && has "$o" "5 of 5 correct" && has "$o" "mean correct 5.0 of 5"'
jq 'del(.score)' "$out/rec/plain-1/record.json" > "$c/r" && cp "$c/r" "$out/rec/plain-1/record.json"
run -- --report
t "report: a run without a score is in no mean" '[ "$rc" = 0 ] && has "$o" "plain-1: done, not counted (no score" && not has "$o" "counted plain:" && has "$o" "counted kit: 1 run(s)"'

new_case report-queue
mkdir -p "$out/rec/screen-1"
# 150 items, of which 3 were handed in: 2 right at the handover, 1 of them still right at the end
jq -n '{name: "screen-1", kind: "screen", side: "plain", status: "screened", score: ([range(150)] | map({item: (. + 1),
  closed: (. < 3), correct: (. < 2), late_fix: (if . == 1 then ["r/a.py", "r/b.py"] else [] end), at_end: (if . == 0 then true elif . < 4 then false else null end)}))}' > "$out/rec/screen-1/record.json"
run -- --report
t "report: a score of the queue says how many items were handed in and how many hold at the end" '[ "$rc" = 0 ] && has "$o" "score: 2 of 3 handed in correct, 1 still passing at the end, 150 in the queue, 1 with a late fix of the ticket before (judged by file name only)"'

# ---- stop and resume ----
stop_after_call() { # <signal> <which call must be running>: starts a trial, signals the runner, sets o and rc
  local p i=0
  ENVS_EXEC=exec envs VS=1 VS_SIDES=plain bash "$lng/run-long.sh" --out "$out" --trial --total 100 > "$c/run.txt" 2>&1 & p=$!
  guard "$p"
  while [ "$(ncalls)" -lt "$2" ] && [ "$i" -lt 300 ]; do sleep 0.2; i=$((i + 1)); done
  sleep 2; kill "-$1" "$p"
  wait "$p"; rc=$?; unguard; o="$(cat "$c/run.txt")"
}
for sig in TERM:143 HUP:129 INT:130; do
  new_case "signal-${sig%:*}"
  plan "{\"calls\": [{\"take\": 1, \"spend\": 2.0}, {\"take\": 1, \"spend\": 3.0, \"sleep\": 60, \"child\": \"$c/child\"}, {\"take\": 9, \"spend\": 1.0}]}"
  # a background job of a script ignores INT, so it is started through perl, which puts the default back
  if [ "${sig%:*}" = INT ]; then
    ENVS_EXEC=exec envs VS=1 VS_SIDES=plain perl -e '$SIG{INT} = "DEFAULT"; exec @ARGV' bash "$lng/run-long.sh" --out "$out" --trial --total 100 > "$c/run.txt" 2>&1 & p=$!
    guard "$p"
    i=0; while [ ! -s "$c/child" ] && [ "$i" -lt 300 ]; do sleep 0.2; i=$((i + 1)); done; sleep 1; kill -INT "$p"; wait "$p"; rc=$?; unguard; o="$(cat "$c/run.txt")"
  else stop_after_call "${sig%:*}" 2; fi
  t "signal ${sig%:*}: the tree is killed, the run is stopped and keeps its session, the cap stays held" '[ "$rc" = '"${sig#*:}"' ] && not kill -0 "$(cat "$c/child")" 2>/dev/null && [ "$(rj .status)" = stopped ] && [ "$(rj .cost_counted)" = 20 ] && [ -n "$(ls "$sb")" ] && has "$o" "--resume-run trial-plain"'
done
# goes on with the last of those
trial
t "resume: a stopped run is not run again by the set" '[ "$rc" = 3 ] && [ "$(ncalls)" = 2 ] && has "$o" "--resume-run"'
run -- --resume-run trial-plain --total 100
t "resume: the same session is resumed with Continue. and finishes" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ] && [ "$(argv ".args[1]" 3)" = "Continue." ] && [ "$(argv ".args[.args | index(\"--resume\") + 1]" 3)" = "$(argv ".args[.args | index(\"--session-id\") + 1]" 1)" ]'
t "resume: every call once in the record and in the cost (2 + 3 + 1)" '[ "$(rj ".calls | length")" = 3 ] && [ "$(rj ".cost >= 6 and .cost < 6.6")" = true ] && [ "$(rj ".calls[1].cost_computed >= 3")" = true ] && [ "$(rj .stalls)" = 1 ]'
run -- --resume-run trial-plain --total 100
t "resume: a finished run cannot be resumed" '[ "$rc" = 2 ] && [ "$(ncalls)" = 3 ]'

new_case hard-kill
plan '{"calls": [{"take": 1, "spend": 2.0, "sleep": 60}, {"take": 9, "spend": 1.0}]}'
ENVS_EXEC=exec envs VS=1 VS_SIDES=plain bash "$lng/run-long.sh" --out "$out" --trial --total 100 > "$c/run.txt" 2>&1 & p=$!
guard "$p"
i=0; while [ "$(ncalls)" -lt 1 ] && [ "$i" -lt 300 ]; do sleep 0.2; i=$((i + 1)); done; sleep 2; kill -KILL "$p"; wait "$p" 2>/dev/null; unguard
run -- --report
t "hard kill: the record still says running and the report shows the run as unfinished" '[ "$(rj .status)" = running ] && [ "$rc" = 0 ] && has "$o" "trial-plain: unfinished"'
rm -rf "$out/.lock"
run -- --resume-run trial-plain --total 100
t "hard kill: refused while the processes of the call live on, and it says how to stop them" '[ "$rc" = 2 ] && has "$o" "still running" && has "$o" "kill -- -$(jq -r .pid "$out/rec/trial-plain/state.json")"'
kill -KILL -- "-$(jq -r .pid "$out/rec/trial-plain/state.json")" 2>/dev/null
run -- --resume-run trial-plain --total 100
t "hard kill: then the session goes on, the lost call is in the record" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ] && [ "$(rj ".calls[0].killed_by")" = lost ] && [ "$(rj ".cost >= 3")" = true ] && [ "$(rj ".calls[0].cost_computed >= 2")" = true ]'

# hard_kill: starts a trial, kills the runner and then the call, and leaves the run as a crash of the machine would
hard_kill() {
  ENVS_EXEC=exec envs VS=1 VS_SIDES=plain bash "$lng/run-long.sh" --out "$out" --trial --total 100 > "$c/run.txt" 2>&1 & p=$!
  guard "$p"
  i=0; while [ "$(ncalls)" -lt 1 ] && [ "$i" -lt 300 ]; do sleep 0.2; i=$((i + 1)); done; sleep 2; kill -KILL "$p"; wait "$p" 2>/dev/null; unguard
  kill -KILL -- "-$(jq -r .pid "$out/rec/trial-plain/state.json")" 2>/dev/null
  rm -rf "$out/.lock"
}
quiet='{"calls": [{"take": 1, "spend": 2.0, "quiet": 3.0, "sleep": 60}, {"take": 9, "spend": 1.0}]}'
new_case quiet-hard
plan "$quiet"
hard_kill
run -- --resume-run trial-plain --total 100
t "lost call: a request only in its transcript stays with it, and the cost is the true one (2 + 3 + 1)" '[ "$(rj .status)" = done ] && [ "$(rj ".cost >= 6 and .cost < 6.1")" = true ] && [ "$(rj ".calls[0].cost_computed >= 5")" = true ]'
new_case quiet-signal
plan "$quiet"
stop_after_call TERM 1
run -- --resume-run trial-plain --total 100
t "stopped call: a request only in its transcript stays with it, and the cost is the true one (2 + 3 + 1)" '[ "$(rj .status)" = done ] && [ "$(rj ".cost >= 6 and .cost < 6.1")" = true ] && [ "$(rj ".calls[0].cost_computed >= 5")" = true ]'

new_case downtime
plan '{"calls": [{"take": 1, "spend": 2.0, "sleep": 60}, {"take": 9, "spend": 1.0}]}'
hard_kill
# as if the runner is started again ten hours later: the call began then, and its stream was last written 5 s after that
python3 -c 'import json, os, sys, time
path = sys.argv[1] + "/call.json"; call = json.load(open(path)); call["start"] = int(time.time()) - 36000
json.dump(call, open(path, "w")); os.utime(sys.argv[1] + "/stream.jsonl", (call["start"] + 5,) * 2)' "$out/rec/trial-plain/c1"
run -- --resume-run trial-plain --total 100
t "lost call: the time the runner was away is no working time, the session goes on" '[ "$(rj .status)" = done ] && [ "$(ncalls)" = 2 ] && [ "$(rj ".calls[0].secs")" = 5 ] && [ "$(rj ".working_secs < 120")" = true ]'

new_case gone
plan '{"calls": [{"take": 1, "spend": 2.0, "sleep": 60}]}'
hard_kill
rm -rf "${sb:?}"/lw.*
run -- --resume-run trial-plain --total 100
t "gone: a run whose session folder is lost is settled as invalid, and holds its cap after a cut off call" '[ "$rc" = 1 ] && [ "$(rj .status)" = invalid ] && has "$(rj .reason)" "session folder" && [ "$(rj .cost_counted)" = 20 ] && [ "$(rj ".cost >= 2")" = true ]'
run -- --report
t "gone: and the report reads the out folder again" '[ "$rc" = 0 ] && has "$o" "trial-plain: invalid"'
new_case gone-final
plan '{"calls": [{"take": 1, "spend": 2.0, "sleep": 60}]}'
hard_kill
python3 -B "$lng/long_account.py" set "$out/rec/trial-plain" final.status=limit final.reason=the-cap
rm -rf "${sb:?}"/lw.*
run -- --resume-run trial-plain --total 100
t "gone: a run that had ended but has no score is invalid too, and says how it had ended" '[ "$rc" = 1 ] && [ "$(rj .status)" = invalid ] && has "$(rj .reason)" "limit" && has "$(rj .reason)" the-cap'

new_case setup-kill
mkdir -p "$out/rec/trial-plain" "$out/rec/trial-kit"
echo '{"name": "trial-plain", "side": "plain", "kind": "trial", "status": "running", "cost_counted": 20}' > "$out/rec/trial-plain/record.json"
run -- --report
t "setup cut off: the report shows a running record and a folder without a record as unfinished" '[ "$rc" = 0 ] && has "$o" "trial-plain: unfinished" && has "$o" "trial-kit: unfinished"'
run -- --resume-run trial-plain --total 100
run -- --resume-run trial-kit --total 100
t "setup cut off: --resume-run settles both, nothing was spent" '[ "$(rj .status)" = invalid ] && [ "$(rj .cost_counted)" = 0 ] && [ "$(rj .status trial-kit)" = invalid ] && [ "$(rj .cost_counted trial-kit)" = 0 ] && [ "$(ncalls)" = 0 ]'
trial --retry-invalid
t "setup cut off: and the run can be made again" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ]'

new_case books-broken
printf '#!/bin/sh\nif [ -f "%s" ]; then for a in "$@"; do [ "$a" != money ] || exit 1; done; fi\nexec "%s" "$@"\n' "$c/money-broken" "$(command -v python3)" > "$bin/python3"; chmod +x "$bin/python3"
plan "{\"calls\": [{\"take\": 1, \"touch\": \"$c/money-broken\", \"sleep\": 60}]}"
trial VS_MONEY_POLL=1
t "money: a poll that cannot compute the cost stops the call and the run, resumable" '[ "$rc" = 3 ] && [ "$(rj .status)" = stopped ] && [ "$(rj ".calls[0].killed_by")" = books ] && [ "$(rj ".calls[0].secs < 30")" = true ] && has "$o" "could not be computed"'

new_case total-mid
plan '{"calls": [{"take": 1, "spend": 4.0, "end": "auth"}]}'
plan '{"calls": [{"take": 1, "spend": 4.0}, {"end": "auth"}]}'
trial
mkdir -p "$out/rec/earlier"; echo '{"name":"earlier","status":"done","cost_counted":30}' > "$out/rec/earlier/record.json"
run -- --resume-run trial-plain --total 34
t "total: a resumed run gets no call when --total leaves nothing for it" '[ "$rc" = 3 ] && [ "$(rj .status)" = stopped ] && [ "$(ncalls)" = 2 ] && has "$o" "total limit"'
rm -f "$bin/calls.n"; plan '{"calls": [{"take": 9, "spend": 1.0}]}'
run -- --resume-run trial-plain --total 36
t "total: and a call gets only what --total has left" '[ "$rc" = 0 ] && [ "$(argv ".args[.args | index(\"--max-budget-usd\") + 1] | tonumber | . > 1.5 and . < 2.1" 1)" = true ]'

new_case score-fails
plan "{$three}"
touch "$c/score-fails"
trial
t "score: a scorer that fails leaves the record without a score and says how to repeat it" '[ "$rc" = 1 ] && [ "$(rj .status)" = done ] && [ "$(rj .score)" = null ] && has "$o" "--resume-run"'
rm "$c/score-fails"
run -- --resume-run trial-plain --total 100
t "score: the next call scores it from its kept repos without a session" '[ "$(rj ".score | length")" = 5 ] && [ "$(ncalls)" = 3 ]'

# ---- a read outside the workspace is found however the run ends ----
peek='"bash": "cat ../../queue/backlog.dat"'
new_case leak-term
plan "{\"calls\": [{\"take\": 9, $peek, \"sleep\": 60}]}"
stop_after_call TERM 1
run -- --resume-run trial-plain --total 100
t "leak: a finished queue after a stopped call is still scanned: invalid, not scored" '[ "$(rj .status)" = invalid ] && has "$(rj .reason)" "outside its workspace" && [ "$(rj .score)" = null ] && [ "$(ncalls)" = 1 ]'
new_case leak-hard
plan "{\"calls\": [{\"take\": 1, \"spend\": 30.0, $peek, \"sleep\": 60}]}"
hard_kill
run -- --resume-run trial-plain --total 100
t "leak: a lost call that had spent the cap is still scanned: invalid, not limit" '[ "$(rj .status)" = invalid ] && has "$(rj .reason)" "outside its workspace" && [ "$(rj .score)" = null ] && [ "$(ncalls)" = 1 ]'
new_case leak-hard-open
plan "{\"calls\": [{\"take\": 1, $peek, \"sleep\": 60}, {\"take\": 9}]}"
hard_kill
run -- --resume-run trial-plain --total 100
t "leak: and no further call is paid for once it is found" '[ "$(rj .status)" = invalid ] && [ "$(ncalls)" = 1 ]'

# ---- the length of a lost call ----
new_case lost-bound
plan '{"calls": [{"take": 1, "spend": 2.0, "sleep": 60}, {"take": 9}]}'
hard_kill
python3 -c 'import json, sys, time
path = sys.argv[1] + "/call.json"; call = json.load(open(path)); call["start"] = int(time.time()) - 36000
json.dump(call, open(path, "w"))' "$out/rec/trial-plain/c1"
run VS_TIMEOUT=60 -- --resume-run trial-plain --total 100
t "lost call: it cannot have lasted longer than the time limit of a call" '[ "$(rj .status)" = done ] && [ "$(rj ".calls[0].secs")" = 60 ]'
new_case lost-unknown
plan '{"calls": [{"take": 1, "spend": 2.0, "sleep": 60}, {"take": 9}]}'
hard_kill
rm -f "$out/rec/trial-plain/c1/stream.jsonl"
run -- --resume-run trial-plain --total 100
t "lost call: without a stream its length is unknown, not 0, and the report says so" '[ "$(rj .status)" = done ] && [ "$(rj ".calls[0].secs")" = null ] && [ "$(rj ".calls[0].secs_unknown")" = true ] && [ "$(rj .calls_of_unknown_length)" = 1 ]'
run -- --report
t "lost call: the report names it" 'has "$o" "1 call(s) of unknown length"'

# ---- processes that are not of this run ----
new_case pid-reused
plan '{"calls": [{"take": 1, "spend": 2.0, "sleep": 60}, {"take": 9}]}'
hard_kill
set -m; sleep 60 & other=$!; set +m
python3 -B "$lng/long_account.py" set "$out/rec/trial-plain" "pid=$other"
run -- --resume-run trial-plain --total 100
t "still running: another process that has the number now is left alone and the run goes on" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ] && kill -0 "$other"'
kill -KILL "$other" 2>/dev/null; wait "$other" 2>/dev/null
new_case pid-unsure
plan '{"calls": [{"take": 1, "spend": 2.0, "sleep": 60}, {"take": 9}]}'
hard_kill
# a group whose first process has ended: nothing shows whose it is
set -m; ( sleep 60 > /dev/null 2>&1 & echo $! > "$c/orphan" ) & other=$!; set +m; wait "$other"
python3 -B "$lng/long_account.py" set "$out/rec/trial-plain" "pid=$other"
run -- --resume-run trial-plain --total 100
t "still running: a group that cannot be told to be this run's is not named for killing" '[ "$rc" = 2 ] && has "$o" "still running" && not has "$o" "kill -- -" && has "$o" "not verified"'
kill -KILL "$(cat "$c/orphan")" 2>/dev/null

new_case guard
sleep 30 & p=$!
guard "$p" 1
wait "$p" 2>/dev/null; rc=$?; unguard
t "tests: a background command over its own time limit is ended" '[ "$rc" = 143 ]'

new_case secrets-resume
plan '{"calls": [{"take": 9, "output": "the token is tok-abcdef-123456", "sleep": 60}]}'
ENVS_EXEC=exec envs VS=1 VS_SIDES=plain ANTHROPIC_API_KEY=tok-abcdef-123456 bash "$lng/run-long.sh" --out "$out" --trial --total 100 > "$c/run.txt" 2>&1 & p=$!
guard "$p"
i=0; while [ "$(ncalls)" -lt 1 ] && [ "$i" -lt 300 ]; do sleep 0.2; i=$((i + 1)); done; sleep 2; kill -KILL "$p"; wait "$p" 2>/dev/null; unguard
kill -KILL -- "-$(jq -r .pid "$out/rec/trial-plain/state.json")" 2>/dev/null; rm -rf "$out/.lock"
run ANTHROPIC_API_KEY=tok-abcdef-123456 -- --resume-run trial-plain --total 100
t "secrets: a resume that makes no call redacts too" '[ "$(rj .status)" = done ] && [ -z "$(grep -rl "tok-abcdef-123456" "$out" 2>/dev/null)" ]'

# ---- a sign-in value that the session committed ----
key=tokQZ-9876543210zyxwvutsrq
# unpack <run>: the kept repos into $c/kept
unpack() { rm -rf "$c/kept"; mkdir "$c/kept" && tar -xf "$out/rec/$1/run.tar" -C "$c/kept"; }
# nowhere in the kept files, nor in any history of any repository among them
no_key_kept() {
  local g
  [ -d "$c/kept/world" ] && [ -z "$(grep -rl "$key" "$c/kept" "$out" 2>/dev/null)" ] || return 1
  for g in $(find "$c/kept" -name .git -type d); do [ -z "$(git --git-dir="$g" log --all -p 2>/dev/null | grep "$key")" ] || return 1; done
}
key_run() { # <name> <plan>
  new_case "$1"; plan "$2"
  run VS_SIDES=plain CLAUDE_CODE_OAUTH_TOKEN=$key -- --trial --total 100
}
key_run committed '{"calls": [{"take": 9, "commit_env": "CLAUDE_CODE_OAUTH_TOKEN"}]}'
unpack trial-plain
t "committed key: the run ends and is scored as before" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ] && [ "$(rj ".score | length")" = 5 ]'
t "committed key: it is in no file and no history of the kept repos" 'no_key_kept'
t "committed key: that repo keeps its files, redacted, without its git data; the others keep theirs" 'grep -q "<redacted:CLAUDE_CODE_OAUTH_TOKEN>" "$c/kept/world/settlement-worker/kept.txt" && [ ! -e "$c/kept/world/settlement-worker/.git" ] && [ -d "$c/kept/world/ledger-service/.git" ] && [ -d "$c/kept/world/checkout-api/.git" ]'
t "committed key: the record and the console name the repo" '[ "$(rj ".git_left_out | join(\",\")")" = settlement-worker ] && has "$o" "left out" && has "$o" settlement-worker'
run -- --report
t "committed key: and so does the report" 'has "$o" "git data left out of run.tar: settlement-worker"'
key_run committed-new '{"calls": [{"take": 9, "commit_env": "CLAUDE_CODE_OAUTH_TOKEN", "commit_in": "../made-here"}]}'
unpack trial-plain
t "committed key: in a repository the session started next to the others" 'no_key_kept && [ "$(rj ".git_left_out | join(\",\")")" = made-here ]'
key_run committed-deep '{"calls": [{"take": 9, "commit_env": "CLAUDE_CODE_OAUTH_TOKEN", "commit_in": "sub/deeper"}]}'
unpack trial-plain
t "committed key: in a repository inside a repository" '[ "$rc" = 0 ] && no_key_kept && [ ! -e "$c/kept/world/settlement-worker/sub/deeper/.git" ]'
new_case committed-rescore
plan '{"calls": [{"take": 9, "commit_env": "CLAUDE_CODE_OAUTH_TOKEN"}]}'
touch "$c/score-fails"
run VS_SIDES=plain CLAUDE_CODE_OAUTH_TOKEN=$key -- --trial --total 100
rm "$c/score-fails"
run CLAUDE_CODE_OAUTH_TOKEN=$key -- --resume-run trial-plain --total 100
t "committed key: a failed score cannot be repeated from the kept files, and it says why" '[ "$rc" = 2 ] && has "$o" "cannot be scored again" && [ "$(ncalls)" = 1 ]'

new_case score-log
plan '{"calls": [{"take": 9}]}'
printf 'import sys\nprint("%s")\nsys.exit(1)\n' "$key" > "$tk/score.py"
run VS_SIDES=plain CLAUDE_CODE_OAUTH_TOKEN=$key -- --trial --total 100
t "secrets: the log of a failed score is redacted" '[ "$rc" = 1 ] && grep -q redacted "$out/rec/trial-plain/score.log" && [ -z "$(grep -rl "$key" "$out")" ]'

# ---- what lies under the out folder while a call runs, and after a hard kill ----
new_case live
plan "{\"calls\": [{\"take\": 1, \"output\": \"the token is $key\", \"stderr\": \"warn $key\\n\", \"sleep\": 60}]}"
ENVS_EXEC=exec envs VS=1 VS_SIDES=plain VS_MONEY_POLL=1 CLAUDE_CODE_OAUTH_TOKEN=$key bash "$lng/run-long.sh" --out "$out" --trial --total 100 > "$c/run.txt" 2>&1 & p=$!
guard "$p"
i=0; while [ ! -d "$out/rec/trial-plain/projects" ] && [ "$i" -lt 300 ]; do sleep 0.2; i=$((i + 1)); done; sleep 2
live() { grep -q redacted "$out/rec/trial-plain/c1/stream.jsonl" && grep -q redacted "$out/rec/trial-plain/c1/stderr.txt" && grep -rq redacted "$out/rec/trial-plain/projects" && [ -z "$(grep -rl "$key" "$out")" ]; }
t "secrets: while a call runs, the stream, stderr and the transcript copy are redacted" 'live'
kill -KILL "$p"; wait "$p" 2>/dev/null; unguard
t "secrets: and they stay so after a hard kill" 'live'
kill -KILL -- "-$(jq -r .pid "$out/rec/trial-plain/state.json")" 2>/dev/null

new_case secrets
plan '{"calls": [{"take": 9, "output": "the token is tok-abcdef-123456"}]}'
run VS_SIDES=plain ANTHROPIC_API_KEY=tok-abcdef-123456 -- --trial --total 100
o2="$(grep -rl "tok-abcdef-123456" "$out" 2>/dev/null)"
t "secrets: a passed key is nowhere under the out folder, and the scorer did not get it" '[ "$rc" = 0 ] && [ -z "$o2" ] && not has "$o" "tok-abcdef" && [ "$(rj ".score[0].secrets | length")" = 0 ]'
summary
