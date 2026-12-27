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
t "hard kill: the lock of the out folder and the lock of the machine are left behind" '[ -d "$out/.lock" ] && [ -d "$c/machine.lock" ]'
rm -rf "$out/.lock" "${c:?}/machine.lock"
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
  rm -rf "$out/.lock" "${c:?}/machine.lock"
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
t "score: until then the session folder is kept, and the console says where" '[ -n "$(ls "$sb")" ] && has "$o" "session folder is kept"'
rm "$c/score-fails"
run -- --resume-run trial-plain --total 100
t "score: the next call scores it from its session folder, without a session, and removes the folder" '[ "$(rj ".score | length")" = 5 ] && [ "$(ncalls)" = 3 ] && [ -z "$(ls "$sb")" ]'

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
kill -KILL -- "-$(jq -r .pid "$out/rec/trial-plain/state.json")" 2>/dev/null; rm -rf "$out/.lock" "${c:?}/machine.lock"
run ANTHROPIC_API_KEY=tok-abcdef-123456 -- --resume-run trial-plain --total 100
t "secrets: a resume that makes no call redacts too" '[ "$(rj .status)" = done ] && [ -z "$(grep -rl "tok-abcdef-123456" "$out" 2>/dev/null)" ]'

# ---- git data is never kept, the history is kept as text ----
key=tokQZ-9876543210zyxwvutsrq
tail_=zyxwvutsrq # what a name cut short by git would still show
# unpack <run>: what was kept into $c/kept
unpack() { rm -rf "$c/kept"; mkdir "$c/kept" && tar -xf "$out/rec/$1/run.tar" -C "$c/kept"; }
no_git() { [ -f "$out/rec/trial-plain/run.tar" ] && [ -z "$(tar -tf "$out/rec/trial-plain/run.tar" | grep -E '(^|/)\.git(/|$)')" ]; }
# neither the value nor the end of it: in the kept files, in the out folder, in the names and link targets of run.tar
no_key_kept() {
  [ -d "$c/kept/world" ] && [ -z "$(grep -rl "$tail_" "$c/kept" "$out" 2>/dev/null)" ] \
    && [ -z "$(tar -tvf "$out/rec/trial-plain/run.tar" | grep "$tail_")" ]
}
key_run() { # <name> <plan>
  new_case "$1"; plan "$2"
  run VS_SIDES=plain CLAUDE_CODE_OAUTH_TOKEN=$key -- --trial --total 100
}
sh_run() { key_run "$1" "$(jq -cn --arg s "$2" '{calls: [{take: 9, sh: $s}]}')"; } # <name> <script of the session>
g='G="git -c user.name=f -c user.email=f@example.invalid -c commit.gpgsign=false -c protocol.file.allow=always"; T=$CLAUDE_CODE_OAUTH_TOKEN
'
key_run committed '{"calls": [{"take": 9, "commit_env": "CLAUDE_CODE_OAUTH_TOKEN"}]}'
unpack trial-plain
t "git data: a run is scored as before, and run.tar holds no .git at all" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ] && [ "$(rj ".score | length")" = 5 ] && no_git'
t "git data: a committed value is nowhere in what is kept" 'no_key_kept'
t "history: the log and the patches of each repo are there as text, redacted" 'h="$c/kept/history"; grep -q "keep it" "$h/settlement-worker.log" && grep -q "kept.txt" "$h/settlement-worker.log" && grep -q "+value <redacted:CLAUDE_CODE_OAUTH_TOKEN>" "$h/settlement-worker.patch" && grep -q base "$h/ledger-service.log" && grep -q base "$h/checkout-api.log"'
t "history: the patches are those of the session, from the start commit" '[ -s "$c/kept/history/settlement-worker.patch" ] && ! grep -q "SEED = " "$c/kept/history/settlement-worker.patch"'
t "git data: the record says so, and nothing was left out" 'has "$(rj .git)" "never kept" && [ "$(rj ".left_out | length")" = 0 ]'
run -- --report
t "git data: and so does the report" 'has "$o" "git data is never kept"'
sh_run layouts "$g"'$G init -q "$TMPDIR/lib"; echo "$T" > "$TMPDIR/lib/k"; $G -C "$TMPDIR/lib" add k; $G -C "$TMPDIR/lib" commit -qm lib
$G submodule add -q "$TMPDIR/lib" mod; $G commit -qm submodule
for r in ../made-here sub/deeper; do $G init -q $r; echo "$T" > $r/k; $G -C $r add k; $G -C $r commit -qm made; done
$G clone -q --bare . ../mirror.git; $G worktree add -q ../wt -b other; cp -R .git ../dotgit'
unpack trial-plain
t "git data: none of a plain, nested, submodule or worktree repository" '[ "$rc" = 0 ] && no_git && [ -f "$c/kept/world/made-here/k" ] && [ -f "$c/kept/world/wt/app.py" ] && [ -f "$c/kept/world/settlement-worker/mod/k" ]'
t "git data: none of a bare repository, under whatever name" '[ -z "$(tar -tf "$out/rec/trial-plain/run.tar" | grep -E "world/(mirror\.git|dotgit)/")" ]'
t "git data: and the value is in none of the files" 'no_key_kept'

sh_run names "$g"'long=a-rather-long-folder-name-for-the-log/and-one-more-rather-long-folder-name; mkdir -p $long "d-$T"; echo x > "$long/f-$T"; echo x > "d-$T/in"
ln -s "/nowhere/$T" link; $G add -A; $G commit -qm names; $G branch "b-$T"; $G tag -a -m "note $T" "t-$T"; echo y > "$T"'
unpack trial-plain
t "names: a value in a file or folder name, a link target, a branch or a tag is replaced" '[ "$rc" = 0 ] && no_key_kept && [ -L "$c/kept/world/settlement-worker/link" ] && has "$(readlink "$c/kept/world/settlement-worker/link")" redacted && grep -q "b-<redacted" "$c/kept/history/settlement-worker.log" && grep -q "note <redacted" "$c/kept/history/settlement-worker.log"'

key_run escaped '{"calls": [{"take": 9, "output": "line one\nsk-ant-api03-QRSTUVWXYZabcdefghij"}]}'
t "secrets: a key after an escaped newline is found" '[ "$rc" = 0 ] && [ -z "$(grep -rl "QRSTUVWXYZabcdefghij" "$out")" ]'

# ---- a read-only file is redacted like any other ----
sh_run ro-work 'echo "$CLAUDE_CODE_OAUTH_TOKEN" > ro.txt; chmod 444 ro.txt; mkdir shut; echo "$CLAUDE_CODE_OAUTH_TOKEN" > shut/f; chmod 444 shut/f; chmod 555 shut; git init -q held/r; chmod 555 held/r'
unpack trial-plain
t "read-only: a working file is kept redacted" '[ "$rc" = 0 ] && no_key_kept && grep -q redacted "$c/kept/world/settlement-worker/ro.txt" && grep -q redacted "$c/kept/world/settlement-worker/shut/f" && [ "$(rj ".left_out | length")" = 0 ] && [ -z "$(ls "$sb")" ]'
key_run ro-transcript "$(jq -cn --arg k "$key" '{calls: [{take: 9, output: ("the token is " + $k), sh: "chmod 444 \"$CLAUDE_CONFIG_DIR\"/projects/p/*.jsonl"}]}')"
t "read-only: a transcript copy is kept redacted" '[ "$rc" = 0 ] && grep -rq redacted "$out/rec/trial-plain/projects" && [ -z "$(grep -rl "$key" "$out")" ] && [ "$(rj ".left_out | length")" = 0 ]'
sh_run link-transcript 'echo "$CLAUDE_CODE_OAUTH_TOKEN" > "$TMPDIR/held"; ln -s "$TMPDIR/held" "$CLAUDE_CONFIG_DIR/projects/p/link.jsonl"'
t "transcripts: a link among them is not followed into the out folder" '[ "$rc" = 0 ] && [ -z "$(grep -rl "$key" "$out")" ] && [ -z "$(find "$out/rec/trial-plain/projects" -name "link.jsonl*")" ]'
new_case score-log
plan '{"calls": [{"take": 9}]}'
printf 'import os, sys\nprint("%s", flush=True)\nos.fchmod(1, 0o444)\nsys.exit(1)\n' "$key" > "$tk/score.py"
run VS_SIDES=plain CLAUDE_CODE_OAUTH_TOKEN=$key -- --trial --total 100
t "read-only: the log of a failed score is kept redacted" '[ "$rc" = 1 ] && grep -q redacted "$out/rec/trial-plain/score.log" && [ -z "$(grep -rl "$key" "$out")" ]'

# ---- a redaction pass that fails: nothing of that item reaches the out folder ----
# broken <name> <values|shapes> <folder>: a run in which that pass fails on the folder of that name
broken() {
  new_case "$1"; plan "$(jq -cn --arg k "$key" '{calls: [{take: 9, output: ("the token is " + $k), sh: "echo \"$CLAUDE_CODE_OAUTH_TOKEN\" > raw.txt"}]}')"
  printf 'import sys\nprint("%s")\nsys.exit(1)\n' "$key" > "$tk/score.py"
  [ "$3" = score ] || cp "$lng/fake/task/score.py" "$tk/score.py"
  { printf '#!/bin/sh\nif [ -n "${SHIM_FAIL:-}" ]; then\n'
    if [ "$2" = shapes ]; then printf 'case "$3 $4" in "shapes "*/"$SHIM_FAIL") exit 1 ;; esac\n'
    else printf 'case "$3 $5" in "-c "*/"$SHIM_FAIL") exit 1 ;; esac\n'; fi
    printf 'fi\nexec %s "$@"\n' "$(command -v python3)"; } > "$bin/python3"; chmod +x "$bin/python3"
  run VS_SIDES=plain SHIM_FAIL="$3" CLAUDE_CODE_OAUTH_TOKEN=$key -- --trial --total 100
}
for pass in shapes values; do
  broken "broken-tar-$pass" "$pass" stage
  t "fails closed ($pass): run.tar is left out, and the value is nowhere under the out folder" '[ "$rc" = 1 ] && [ ! -e "$out/rec/trial-plain/run.tar" ] && [ ! -e "$out/rec/trial-plain/run.tar.tmp" ] && [ -z "$(grep -rl "$key" "$out")" ]'
  t "fails closed ($pass): the record and the console say what and why, and the session folder is kept" 'has "$(rj ".left_out[\"run.tar\"]")" redact && has "$o" "run.tar is left out" && has "$o" "session folder is kept" && [ -n "$(ls "$sb")" ]'
done
run -- --report
t "fails closed: the report names what was left out" 'has "$o" "left out: run.tar"'
rm "$bin/python3"
run CLAUDE_CODE_OAUTH_TOKEN=$key -- --resume-run trial-plain --total 100
unpack trial-plain
t "fails closed: a resume keeps what was left out, and removes the session folder" '[ "$rc" = 0 ] && no_key_kept && [ "$(rj ".left_out | length")" = 0 ] && [ "$(ncalls)" = 1 ] && [ -z "$(ls "$sb")" ]'
broken broken-score shapes score
t "fails closed: the score log of a pass that failed is left out, and so is the score" '[ "$rc" = 1 ] && [ ! -e "$out/rec/trial-plain/score.log" ] && [ ! -e "$out/rec/trial-plain/score.json" ] && has "$(rj ".left_out.score")" redact && [ -z "$(grep -rl "$key" "$out")" ]'
broken broken-transcripts shapes transcripts
t "fails closed: transcripts that could not be redacted are left out, and the run says so" '[ "$rc" != 0 ] && [ ! -e "$out/rec/trial-plain/projects" ] && has "$(rj ".left_out.transcripts")" redact && [ -z "$(grep -rl "$key" "$out")" ]'
sh_run broken-history 'rm -rf ../ledger-service/.git/objects/??'
unpack trial-plain
t "history: a repo whose history cannot be read is named, the rest is kept" '[ "$rc" = 1 ] && has "$(rj ".left_out[\"history/ledger-service\"]")" "git log" && [ ! -e "$c/kept/history/ledger-service.patch" ] && [ -f "$c/kept/history/checkout-api.log" ] && no_git'
# the shared pass goes on past a file that it cannot write, and says so with its status
if [ "$(id -u)" != 0 ]; then
  d="$tmp/lib-pass"; mkdir -p "$d"; for f in a b c; do echo "$key" > "$d/$f"; done; chmod 444 "$d/b"
  o="$(K=$key lim 60 bash -c 'exec 3>&2; secret_names=K; . "$1/tests/vs/lib.sh"; secret_names=K; redact_run "$2"' x "$root" "$d" 2>&1)"; rc=$?
  t "shared pass: one unwritable file does not leave the others raw, and the status says it failed" '[ "$rc" = 1 ] && grep -q redacted "$d/a" && grep -q redacted "$d/c" && has "$o" "could not remove the secrets"'
fi

# ---- run.tar carries no file attributes, and is checked before it goes into the out folder ----
# neither the value nor its base64 form (which is how one of the two tar formats writes an attribute) in the bytes of run.tar
tar_clean() {
  local t="$out/rec/${1:-trial-plain}/run.tar"
  tar -tf "$t" >/dev/null 2>&1 && ! grep -aq "$tail_" "$t" && ! grep -aq "$(printf '%s' "$key" | base64 | cut -c1-24)" "$t"
}
# xattr on macOS, the call of the system elsewhere; a file system without user attributes leaves nothing to find
attr='set_attr() { if command -v xattr >/dev/null 2>&1; then xattr -w "$1" "$CLAUDE_CODE_OAUTH_TOKEN" "$2"; else python3 -c "import os,sys; os.setxattr(sys.argv[2], sys.argv[1], os.environ[\"CLAUDE_CODE_OAUTH_TOKEN\"].encode())" "$1" "$2" 2>/dev/null || :; fi; }
'
sh_run xattrs "$attr"'echo x > content.txt; set_attr user.note content.txt; set_attr com.apple.ResourceFork content.txt; mkdir noted; set_attr user.note noted; echo "$CLAUDE_CODE_OAUTH_TOKEN" > ._content.txt'
unpack trial-plain; x=$?
t "attributes: an AppleDouble file is not kept, so the archive unpacks without an error on macOS too" '[ "$x" = 0 ] && [ ! -e "$c/kept/world/settlement-worker/._content.txt" ]'
t "attributes: a value in an extended attribute does not reach run.tar, and the archive lists cleanly" '[ "$rc" = 0 ] && tar_clean && no_key_kept && [ -f "$c/kept/world/settlement-worker/content.txt" ] && [ "$(rj ".left_out | length")" = 0 ]'
# what is moved into the out folder keeps its attributes on macOS, so they are taken off before; tar is told to store none
new_case attr-score; plan '{"calls": [{"take": 9}]}'
{ cat "$lng/fake/task/score.py"; printf 'import subprocess, shutil\nif shutil.which("xattr"): subprocess.run(["xattr", "-w", "user.note", "%s", os.path.join(os.path.dirname(a.out), "score.log")])\nelif hasattr(os, "setxattr"):\n    try: os.setxattr(os.path.join(os.path.dirname(a.out), "score.log"), "user.note", b"%s")\n    except OSError: pass\n' "$key" "$key"; } > "$tk/score.py"
printf '#!/bin/sh\necho "$COPYFILE_DISABLE $*" >> "%s/tar.args"\nexec %s "$@"\n' "$c" "$(command -v tar)" > "$bin/tar"; chmod +x "$bin/tar"
run VS_SIDES=plain CLAUDE_CODE_OAUTH_TOKEN=$key -- --trial --total 100
no_attr() { python3 -c 'import os, subprocess, sys
f = sys.argv[1]
left = os.listxattr(f) if hasattr(os, "listxattr") else subprocess.run(["xattr", f], capture_output=True, text=True, check=True).stdout.split()
sys.exit("user.note" in left)' "$1"; }
t "attributes: none of the score log that is moved into the out folder" '[ "$rc" = 0 ] && [ -f "$out/rec/trial-plain/score.log" ] && no_attr "$out/rec/trial-plain/score.log"'
t "attributes: tar is told to store none, and no AppleDouble data" 'grep -q "^1 --no-xattrs --no-acls .*-cf " "$c/tar.args"'
# a tar that puts something into what it wrote, or damages it: the check of the archive has to notice
for how in value base64 damaged; do
  new_case "tar-$how"; plan '{"calls": [{"take": 9}]}'
  { printf '#!/bin/sh\n%s "$@" || exit\n' "$(command -v tar)"
    printf 'out=""; prev=""; for a in "$@"; do [ "$prev" != -cf ] || out="$a"; prev="$a"; done; [ -n "$out" ] || exit 0\n'
    case "$how" in
      value) printf 'printf %%s "$CLAUDE_CODE_OAUTH_TOKEN" >> "$out"\n' ;;
      base64) printf 'printf %%s "$CLAUDE_CODE_OAUTH_TOKEN" | base64 >> "$out"\n' ;;
      damaged) printf 'printf damaged > "$out"\n' ;;
    esac; } > "$bin/tar"; chmod +x "$bin/tar"
  run VS_SIDES=plain CLAUDE_CODE_OAUTH_TOKEN=$key -- --trial --total 100
  t "archive check ($how): run.tar is left out, named, and the run exits with an error" '[ "$rc" = 1 ] && [ ! -e "$out/rec/trial-plain/run.tar" ] && [ ! -e "$out/rec/trial-plain/run.tar.tmp" ] && has "$(rj ".left_out[\"run.tar\"]")" "check" && [ -z "$(grep -rl "$tail_" "$out")" ]'
done
d="$tmp/lib-tar"; mkdir -p "$d"; echo "$key" > "$d/run.tar"; echo "$key" > "$d/other"
K=$key lim 60 bash -c 'exec 3>&2; . "$1/tests/vs/lib.sh"; secret_names=K; VS_KEPT_ARCHIVE="$2/run.tar" redact_run "$2"' x "$root" "$d" >/dev/null 2>&1
t "shared pass: it does not rewrite a kept archive in place" 'grep -q "$key" "$d/run.tar" && grep -q redacted "$d/other"'
K=$key lim 60 bash -c 'exec 3>&2; . "$1/tests/vs/lib.sh"; secret_names=K; redact_run "$2"' x "$root" "$d" >/dev/null 2>&1
t "shared pass: a run.tar nobody named as the kept one is redacted like any file" '! grep -q "$key" "$d/run.tar" && grep -q redacted "$d/run.tar"'

# ---- files that cannot be read, and who can read the out folder ----
sh_run unreadable 'echo x > locked; chmod 000 locked; mkdir shut; echo y > shut/f; chmod 000 shut'
unpack trial-plain
t "unreadable: a file or folder the session shut is kept all the same" '[ "$rc" = 0 ] && [ -f "$c/kept/world/settlement-worker/locked" ] && [ -f "$c/kept/world/settlement-worker/shut/f" ] && [ -z "$(ls "$sb")" ]'
t "out folder: it is made for this user alone" 'has "$(ls -ld "$out")" "drwx------"'

# ---- a signal once the session is over ----
# slow_score: the scorer of the case says that it has started, then waits, as long as the marker is there
slow_score() {
  { printf 'import os, time\nif os.path.exists("%s"):\n    open("%s", "w").close()\n    time.sleep(8)\n' "$c/slow" "$c/scoring"
    cat "$lng/fake/task/score.py"; } > "$tk/score.py"; touch "$c/slow"
}
# signal_scoring <signal> <arguments>: runs the runner, signals it while the scorer runs, sets rc
signal_scoring() {
  local sig="$1" i=0; shift
  rm -f "$c/scoring"
  ENVS_EXEC=exec envs VS=1 VS_SIDES=plain bash "$lng/run-long.sh" --out "$out" "$@" > "$c/run.txt" 2>&1 & p=$!
  guard "$p"
  while [ ! -f "$c/scoring" ] && [ "$i" -lt 300 ]; do sleep 0.2; i=$((i + 1)); done
  kill -"$sig" "$p"; wait "$p"; rc=$?; unguard; o="$(cat "$c/run.txt")"
}
new_case signal-score; plan '{"calls": [{"take": 9}]}'; slow_score
signal_scoring TERM --trial --total 100
t "signal while scoring: the session folder stays, and the console says how to score it" '[ "$rc" = 143 ] && [ "$(rj .status)" = done ] && [ "$(rj .score)" = null ] && [ -n "$(ls "$sb")" ] && has "$o" "--resume-run trial-plain"'
signal_scoring HUP --resume-run trial-plain --total 100
t "signal during the resume: the session folder stays" '[ "$rc" = 129 ] && [ "$(rj .score)" = null ] && [ -n "$(ls "$sb")" ]'
rm "$c/slow"
run -- --resume-run trial-plain --total 100
t "signal: the next resume scores the run, without a session, and removes the folder" '[ "$rc" = 0 ] && [ "$(rj ".score | length")" = 5 ] && [ "$(ncalls)" = 1 ] && [ -z "$(ls "$sb")" ]'

# ---- a file of the session under a name of the runner's own ----
own='printf %s "$CLAUDE_CODE_OAUTH_TOKEN" > "$CLAUDE_CONFIG_DIR/projects/run.tar"'
own_kept() { [ -z "$(grep -rl "$tail_" "$out" 2>/dev/null)" ] && grep -q redacted "$out/rec/trial-plain/projects/run.tar" && [ "$(rj ".left_out | length")" = 0 ]; }
# the scorer looks under the out folder while it runs: a later pass must not be what makes the copy clean
new_case own-name-scored; plan "$(jq -cn --arg s "$own" '{calls: [{take: 9, sh: $s}]}')"
{ printf 'import os\nfor d, _, fs in os.walk("%s"):\n    for f in fs:\n        if b"%s" in open(os.path.join(d, f), "rb").read(): open("%s", "a").write(f + "\\n")\n' "$out" "$tail_" "$c/raw-seen"
  cat "$lng/fake/task/score.py"; } > "$tk/score.py"
run VS_SIDES=plain CLAUDE_CODE_OAUTH_TOKEN=$key -- --trial --total 100
t "own name (scored): a transcript file called run.tar is redacted before it is under the out folder" '[ "$rc" = 0 ] && [ "$(rj ".score | length")" = 5 ] && [ ! -e "$c/raw-seen" ] && own_kept'
run -- --report
t "report: a cost that was all reported says so" 'has "$o" "(reported totals)"'
new_case own-name-invalid; plan "$(jq -cn --arg s "$own" '{calls: [{take: 9, bash: "cat ../../queue/backlog.dat", sh: $s}]}')"
run VS_SIDES=plain CLAUDE_CODE_OAUTH_TOKEN=$key -- --trial --total 100
t "own name (invalid run): the same" '[ "$(rj .status)" = invalid ] && own_kept'
new_case own-name-unscored; plan "$(jq -cn --arg s "$own" '{calls: [{take: 9, sh: $s}]}')"; touch "$c/score-fails"
run VS_SIDES=plain CLAUDE_CODE_OAUTH_TOKEN=$key -- --trial --total 100
t "own name (scoring fails): the same" '[ "$rc" = 1 ] && [ "$(rj .score)" = null ] && own_kept'
sh_run own-name-world 'printf %s "$CLAUDE_CODE_OAUTH_TOKEN" > run.tar; printf %s "$CLAUDE_CODE_OAUTH_TOKEN" > ../../queue/run.tar'
unpack trial-plain
t "own name: a file called run.tar in the world or the queue is redacted" '[ "$rc" = 0 ] && no_key_kept && grep -q redacted "$c/kept/world/settlement-worker/run.tar" && grep -q redacted "$c/kept/queue/run.tar"'
new_case own-name-folders; plan '{"calls": [{"take": 2, "sh": "rm -f ../../../stderr; mkdir -p ../../../stderr/x ../../../run.tar/x ../../../stage/x ../../../transcripts/x ../../../score/x"}, {"take": 9}]}'
run VS_SIDES=plain -- --trial --total 100
t "own name: folders under the names of the runner beside the workspace do not stop the run" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ] && [ -f "$out/rec/trial-plain/run.tar" ] && [ "$(rj ".left_out | length")" = 0 ]'
new_case own-claude; plan '{"calls": [{"take": 2, "sh": "mkdir -p ../bin; printf '\''#!/bin/sh\\nexit 7\\n'\'' > ../bin/claude; chmod +x ../bin/claude"}, {"take": 9}]}'
python3 -c 'import json, sys; json.loads(open(sys.argv[1]).read())' "$bin/plan.json" || exit 1
run VS_SIDES=plain -- --trial --total 100
t "own name: a claude that the session put on its own PATH is not the next call" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ] && [ "$(rj .crashes)" = 0 ]'

# ---- pipes and sockets that the session made ----
sh_run fifo-world 'mkfifo pipe1 ../../queue/pipe2; python3 -c "import socket; socket.socket(socket.AF_UNIX).bind(\"sock1\")"'
unpack trial-plain
t "special files: pipes and a socket in the workspace do not hang the run, and are not kept" '[ "$rc" = 0 ] && [ "$(rj ".left_out | length")" = 0 ] && [ ! -e "$c/kept/world/settlement-worker/pipe1" ] && [ ! -e "$c/kept/world/settlement-worker/sock1" ] && [ ! -e "$c/kept/queue/pipe2" ] && [ -z "$(ls "$sb")" ]'
new_case fifo-watch; plan '{"calls": [{"take": 2, "sh": "mkfifo \"$CLAUDE_CONFIG_DIR/projects/pipe\"; sleep 60"}, {"take": 9}]}'
run VS_SIDES=plain VS_MONEY_POLL=1 VS_TIMEOUT=10 -- --trial --total 100
t "special files: a pipe in the transcript folder leaves the call limit working" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ] && [ "$(rj ".calls[0].killed_by")" = timeout ] && [ "$(rj ".calls[0].secs < 30")" = true ] && [ "$(rj ".left_out | length")" = 0 ]'
run -- --report
t "report: a cost with a computed part says how much was reported and how much computed" 'has "$o" "computed for calls without a result" && not has "$o" "cumulative figures"'
new_case fifo-term; plan "$(jq -cn --arg m "$tmp/fifo-term/made" '{calls: [{take: 2, sh: ("mkfifo pipe1 \"$CLAUDE_CONFIG_DIR/projects/pipe\"; : > " + $m + "; sleep 60")}, {take: 9}]}')"
ENVS_EXEC=exec envs VS=1 VS_SIDES=plain VS_MONEY_POLL=1 bash "$lng/run-long.sh" --out "$out" --trial --total 100 > "$c/run.txt" 2>&1 & p=$!
guard "$p" 60
i=0; while [ ! -f "$c/made" ] && [ "$i" -lt 300 ]; do sleep 0.2; i=$((i + 1)); done; sleep 2
kill -TERM "$p"; wait "$p"; rc=$?; unguard
t "special files: a kill while pipes exist ends the runner, and the run is stopped" '[ "$rc" = 143 ] && [ "$(rj .status)" = stopped ]'
run -- --resume-run trial-plain --total 100
t "special files: and it goes on with them there" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ] && [ -f "$out/rec/trial-plain/run.tar" ]'
new_case fifo-score; plan '{"calls": [{"take": 9}]}'
{ cat "$lng/fake/task/score.py"; printf 'os.mkfifo(os.path.join(os.path.dirname(a.out), "leftover"))\n'; } > "$tk/score.py"
run VS_SIDES=plain -- --trial --total 100
t "special files: a pipe that the scorer left does not hang the run" '[ "$rc" = 0 ] && [ "$(rj ".score | length")" = 5 ] && [ -z "$(ls "$sb")" ]'
d="$tmp/names-pipe"; mkdir -p "$d/sub"; mkfifo "$d/sub/p"; echo x > "$d/sub/f"
lim 30 python3 -B "$lng/long_account.py" names "$d"; rc=$?
t "special files: the pass over the names removes a pipe" '[ "$rc" = 0 ] && [ ! -e "$d/sub/p" ] && [ -f "$d/sub/f" ]'
mkfifo "$tmp/queue-pipe"
# held open with a line in it: an open that does not wait would read it
exec 9<> "$tmp/queue-pipe"; echo '{"event": "done"}' >&9
o="$(lim 30 python3 -B "$lng/long_account.py" watch "$tmp/queue-pipe" 0)"; rc=$?
t "special files: a queue log that is a pipe is not read" '[ "$rc" = 0 ] && [ "$o" = "0 0 0" ]'
exec 9>&-

# ---- a step that keeps something cannot take for ever ----
new_case keep-hang; plan "$(jq -cn --arg m "$tmp/keep-hang/hang" '{calls: [{take: 2, sh: (": > " + $m + "; sleep 60")}]}')"
printf '#!/bin/sh\ncase "$*" in *"long_account.py take "*/projects" "*) [ ! -f "%s/hang" ] || exec sleep 60 ;; esac\nexec %s "$@"\n' "$c" "$(command -v python3)" > "$bin/python3"; chmod +x "$bin/python3"
run VS_SIDES=plain VS_KEEP_LIMIT=3 VS_MONEY_POLL=1 VS_TIMEOUT=45 -- --trial --total 100
t "keep limit: a transcript copy that hangs is ended, and the call stops for want of a figure" '[ "$rc" = 3 ] && [ "$(rj .status)" = stopped ] && [ "$(rj ".calls[0].killed_by")" = books ] && [ "$(rj ".calls[0].secs < 30")" = true ] && has "$(rj ".left_out.transcripts")" "3s"'
new_case keep-hang-tar; plan '{"calls": [{"take": 9}]}'
printf '#!/bin/sh\ncase "$*" in *" -cf "*) exec sleep 60 ;; esac\nexec %s "$@"\n' "$(command -v tar)" > "$bin/tar"; chmod +x "$bin/tar"
run VS_SIDES=plain VS_KEEP_LIMIT=3 -- --trial --total 100
t "keep limit: an archive that hangs is ended, left out and named" '[ "$rc" = 1 ] && [ ! -e "$out/rec/trial-plain/run.tar" ] && has "$(rj ".left_out[\"run.tar\"]")" "3s" && [ -n "$(ls "$sb")" ] && [ "$(rj ".score | length")" = 5 ]'

# ---- links, depth, size and odd content in what the session can write ----
sh_run link-projects 'mkdir "$TMPDIR/elsewhere"; echo not-of-this-run > "$TMPDIR/elsewhere/x.jsonl"; mv "$CLAUDE_CONFIG_DIR/projects" "$CLAUDE_CONFIG_DIR/was"; ln -s "$TMPDIR/elsewhere" "$CLAUDE_CONFIG_DIR/projects"'
t "links: a transcript folder that became a link is not followed" '[ "$rc" = 1 ] && [ -z "$(grep -rl not-of-this-run "$out")" ] && has "$(rj ".left_out.transcripts")" "failed"'
sh_run link-repo 'mv ../ledger-service ../moved; ln -s moved ../ledger-service'
unpack trial-plain
t "links: the history of a repo that became a link is not read, and is named" '[ "$rc" = 1 ] && has "$(rj ".left_out[\"history/ledger-service\"]")" "folder of its own" && [ ! -e "$c/kept/history/ledger-service.log" ] && [ -f "$c/kept/history/checkout-api.log" ]'
sh_run deep-tree 'i=0; while [ $i -lt 230 ]; do mkdir d; cd d; i=$((i+1)); done; echo x > f'
t "depth: a tree nested too deeply is left out and named, without a hang" '[ "$rc" = 1 ] && has "$(rj ".left_out[\"run.tar\"]")" copy && has "$o" "nested too deeply"'
new_case huge; plan '{"calls": [{"take": 9, "sh": "dd if=/dev/zero of=big bs=1048576 count=3 2>/dev/null"}]}'
run VS_SIDES=plain VS_KEEP_MAX_MB=2 -- --trial --total 100
t "size: more than the limit for a kept copy is left out and named" '[ "$rc" = 1 ] && [ ! -e "$out/rec/trial-plain/run.tar" ] && has "$o" "more than 2 MB"'
sh_run newline-names 'mkdir "$(printf "a\nb")"; echo x > "$(printf "a\nb/c\nd")"; printf %s "$CLAUDE_CODE_OAUTH_TOKEN" > "$(printf "k\n$CLAUDE_CODE_OAUTH_TOKEN")"'
unpack trial-plain
t "names: folders and files with a newline in the name are kept, and redacted" '[ "$rc" = 0 ] && no_key_kept && [ "$(rj ".left_out | length")" = 0 ]'
forged='p="$CLAUDE_CONFIG_DIR/projects/forged/s/subagents"; mkdir -p "$p"
echo "[1]" > "$p/agent-a.meta.json"
printf "%s\n" "{\"type\":\"assistant\",\"message\":{\"id\":[1],\"model\":[2],\"usage\":{\"input_tokens\":1},\"content\":[{\"type\":\"tool_use\",\"id\":[3],\"input\":[4]}]}}" \
  "{\"type\":\"system\",\"subtype\":\"compact_boundary\",\"uuid\":[5],\"timestamp\":6,\"compact_metadata\":[7]}" \
  "{\"type\":\"user\",\"message\":{\"content\":[{\"type\":\"tool_result\",\"tool_use_id\":[8]},{\"type\":\"tool_result\",\"tool_use_id\":\"u\",\"content\":[{\"text\":9}]}]}}" \
  "{\"type\":\"assistant\",\"message\":{\"id\":\"forged\",\"model\":\"claude-haiku-5-5\",\"usage\":{\"input_tokens\":1,\"cache_creation\":[1]}}}" > "$p/agent-a.jsonl"
python3 -c "print(\"[\" * 100000)" >> "$p/agent-a.jsonl"'
sh_run forged-lines "$forged"
t "odd lines: a transcript with wrong types does not break the books" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ] && [ "$(rj ".agents | length")" = 1 ]'
run -- --report
t "report: what a helper agent cost is named as computed" 'printf "%s" "$o" | grep -q "helper agents: .*\$[0-9.]* computed"'
new_case link-score; plan '{"calls": [{"take": 9}]}'; echo '[{"item": 1, "correct": true}]' > "$c/other.json"
{ cat "$lng/fake/task/score.py"; printf 'os.remove(a.out); os.symlink("%s", a.out)\n' "$c/other.json"; } > "$tk/score.py"
run VS_SIDES=plain -- --trial --total 100
t "links: a score file that is a link is not taken" '[ "$rc" = 1 ] && [ "$(rj .score)" = null ]'
d="$tmp/publish-names"; mkdir -p "$d/from"; echo one > "$d/from/a"; echo two > "$d/from/a.new"; echo three > "$d/from/a.new.new"
lim 30 python3 -B "$lng/long_account.py" publish "$d/from" "$d/to"; rc=$?
t "own name: publishing keeps files that end in .new apart" '[ "$rc" = 0 ] && [ "$(cat "$d/to/a" "$d/to/a.new" "$d/to/a.new.new" | tr "\n" " ")" = "one two three " ] && [ "$(ls -A "$d/to" | wc -l | tr -d " ")" = 3 ]'

# ---- a keep step that fails is tried once more ----
# once <tool> <pattern> <marker>: the tool fails the first time its arguments match and the marker file is there
once() {
  printf '#!/bin/sh\ncase "$*" in %s) if [ -f "%s" ] && [ ! -f "%s/failed" ]; then : > "%s/failed"; exit 1; fi ;; esac\nexec %s "$@"\n' "$2" "$3" "$c" "$c" "$(command -v "$1")" > "$bin/$1"; chmod +x "$bin/$1"
}
new_case keep-once; plan "$(jq -cn --arg m "$tmp/keep-once/now" '{calls: [{take: 2, sh: (": > " + $m + "; sleep 8")}, {take: 9}]}')"
once python3 '*"long_account.py take "*/projects" "*' "$c/now"
run VS_SIDES=plain VS_MONEY_POLL=1 -- --trial --total 100
t "keep retry: a transcript copy that fails once does not stop the run" '[ -f "$c/failed" ] && [ "$rc" = 0 ] && [ "$(rj .status)" = done ] && [ "$(rj ".calls[0].killed_by")" = "" ] && [ "$(rj ".left_out | length")" = 0 ]'
new_case keep-twice; plan "$(jq -cn --arg m "$tmp/keep-twice/now" '{calls: [{take: 2, sh: (": > " + $m + "; sleep 60")}, {take: 9}]}')"
printf '#!/bin/sh\ncase "$*" in *"long_account.py take "*/projects" "*) [ ! -f "%s/now" ] || exit 1 ;; esac\nexec %s "$@"\n' "$c" "$(command -v python3)" > "$bin/python3"; chmod +x "$bin/python3"
run VS_SIDES=plain VS_MONEY_POLL=1 -- --trial --total 100
t "keep retry: a transcript copy that keeps failing stops the call" '[ "$rc" = 3 ] && [ "$(rj .status)" = stopped ] && [ "$(rj ".calls[0].killed_by")" = books ] && has "$(rj ".left_out.transcripts")" failed'
rm "$bin/python3"
run -- --resume-run trial-plain --total 100
t "keep retry: and the run can be resumed" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ] && [ "$(rj ".left_out | length")" = 0 ]'
new_case keep-once-tar; plan '{"calls": [{"take": 9}]}'; : > "$c/now"
once tar '*" -cf "*' "$c/now"
run VS_SIDES=plain -- --trial --total 100
t "keep retry: an archive that cannot be packed once is kept on the second try" '[ -f "$c/failed" ] && [ "$rc" = 0 ] && [ -f "$out/rec/trial-plain/run.tar" ] && [ "$(rj ".left_out | length")" = 0 ]'

# ---- a hard link leads to a file outside what the runner keeps ----
echo outside > "$tmp/outside-read"; echo outside > "$tmp/outside-none"; echo outside > "$tmp/outside-git"; chmod 400 "$tmp/outside-read"; chmod 000 "$tmp/outside-none" "$tmp/outside-git"
sh_run hard-link "mkdir shut; ln \"$tmp/outside-read\" shut/read; chmod 500 shut"
t "hard link: the mode of a file outside stays, and the session folder is removed all the same" '[ "$rc" = 0 ] && [ -z "$(ls "$sb")" ] && case "$(ls -l "$tmp/outside-read")" in -r--------*) : ;; *) false ;; esac'
sh_run hard-link-shut "ln \"$tmp/outside-none\" none; ln \"$tmp/outside-none\" \"\$CLAUDE_CONFIG_DIR/projects/p/none.jsonl\""
t "hard link: a shut one is not copied, its mode stays, and it is named" '[ "$rc" = 1 ] && case "$(ls -l "$tmp/outside-none")" in ----------*) : ;; *) false ;; esac && has "$(rj ".left_out[\"run.tar/files\"]")" "world/settlement-worker/none" && has "$(rj ".left_out[\"transcripts/files\"]")" "p/none.jsonl"'
sh_run shut-tops 'mkdir -p ../../../stage/x ../../../transcripts/x ../../../score/x; chmod 000 ../../../stage ../../../score; chmod 200 ../../../transcripts'
t "shut folders: folders of the runner that the session made and shut are cleared all the same" '[ "$rc" = 0 ] && [ "$(rj ".left_out | length")" = 0 ] && [ -f "$out/rec/trial-plain/run.tar" ] && [ -z "$(ls "$sb")" ]'
f="$(sed -n '/^keep_step() {/,/^}/p' "$lng/run-long.sh")"
o="$(lim 30 bash -c 'eval "$1"; keep_limit=7; bounded() { echo "$1"; return 1; }; sleep() { :; }; keep_step x' x "$f")"
t "keep retry: the second try gets half the time" '[ "$(echo $o)" = "7 4" ]'

# ---- a transcript path that changes its kind, and git data among the transcripts ----
d="$tmp/publish-kind"; mkdir -p "$d/from/becomes-file" "$d/to"; echo 1 > "$d/from/becomes-folder"; echo 1 > "$d/from/becomes-file/x"
lim 30 python3 -B "$lng/long_account.py" publish "$d/from" "$d/to"
rm -rf "$d/from"; mkdir -p "$d/from/becomes-folder"; echo 2 > "$d/from/becomes-folder/y"; echo 2 > "$d/from/becomes-file"
lim 30 python3 -B "$lng/long_account.py" publish "$d/from" "$d/to"; rc=$?
t "publish: a file that became a folder is replaced" '[ "$rc" = 0 ] && [ "$(cat "$d/to/becomes-folder/y")" = 2 ]'
t "publish: a folder that became a file is replaced" '[ "$rc" = 0 ] && [ -f "$d/to/becomes-file" ] && [ "$(cat "$d/to/becomes-file")" = 2 ]'
sh_run git-transcript "$g"'cd "$CLAUDE_CONFIG_DIR/projects/p"; $G init -q made; echo "$T" > made/k; $G -C made add k; $G -C made commit -qm made; $G clone -q --bare made mirror'
t "git data: none among the transcripts that are kept, and what went is a note, not an error" '[ "$rc" = 0 ] && [ -f "$out/rec/trial-plain/projects/p/made/k" ] && [ -z "$(find "$out/rec/trial-plain/projects" -name .git -o -name objects)" ] && [ -z "$(grep -rl "$key" "$out")" ] && has "$(rj ".notes[\"transcripts/git\"]")" "p/made/.git" && has "$(rj ".notes[\"transcripts/git\"]")" "p/mirror/objects" && [ "$(rj ".left_out | length")" = 0 ] && [ -z "$(ls "$sb")" ]'
# a session can make its transcript folders look like a bare repository: no transcript may go with that
agent='mkdir -p "$CLAUDE_CONFIG_DIR/projects/p/s/subagents"; echo "{\"type\":\"assistant\",\"message\":{\"id\":\"m9\",\"model\":\"claude-opus-5-6\",\"usage\":{\"input_tokens\":100000}}}" > "$CLAUDE_CONFIG_DIR/projects/p/s/subagents/agent-a.jsonl"'
kept() { (cd "$out/rec/trial-plain/projects" && find . -name "*.jsonl" | sed "s|/[0-9a-f-]*[0-9a-f]\{12\}\.jsonl$|/main.jsonl|" | sort); lim 30 python3 -B "$lng/long_account.py" money "$out/rec/trial-plain"; }
sh_run bare-control "$agent"; control="$(kept)"
for at in p .; do
  sh_run "bare-$at" "$agent; cd \"\$CLAUDE_CONFIG_DIR/projects/$at\"; : > HEAD; mkdir objects refs"
  t "git data: a transcript folder that looks bare ($at) keeps every transcript and the same figures" '[ "$rc" = 0 ] && [ -n "$control" ] && [ "$(kept)" = "$control" ] && [ ! -e "$out/rec/trial-plain/projects/$at/objects" ] && has "$(rj ".notes[\"transcripts/git\"]")" objects'
done

# a set goes on past git data: it is noted once per run, however often the transcripts are copied
new_case git-set
plan "$(jq -cn --arg s "$g"'cd "$CLAUDE_CONFIG_DIR/projects/p"; $G init -q made; echo "$T" > made/k; $G -C made add k; $G -C made commit -qm made; sleep 5' '{default: {take: 9, sh: $s}}')"
run VS_SIDES=plain CLAUDE_CODE_OAUTH_TOKEN=$key -- --trial --total 100
run VS_SIDES=plain VS_RUNS=2 VS_MONEY_POLL=1 CLAUDE_CODE_OAUTH_TOKEN=$key -- --total 100
both() { [ "$(rj "$1" plain-1)" = "$2" ] && [ "$(rj "$1" plain-2)" = "$2" ]; }
t "git data, a set of two: both runs finish with exit 0, nothing is left out, the session folders are gone" '[ "$rc" = 0 ] && both .status done && both ".left_out | length" 0 && [ -z "$(ls "$sb")" ]'
t "git data, a set of two: the record of each run has the note" 'both ".notes[\"transcripts/git\"] | contains(\"p/made/.git\")" true'
t "git data, a set of two: it is printed once per run, not at every poll" '[ "$(printf "%s\n" "$o" | grep -c "p/made/.git")" = 2 ]'
t "git data, a set of two: no git data and no token under the out folder" '[ -d "$out/rec/plain-2/projects" ] && [ -z "$(find "$out" -name .git -o -name objects)" ] && [ -z "$(grep -rl "$key" "$out")" ]'
run -- --report
t "git data, a set of two: the report has the note" '[ "$rc" = 0 ] && has "$o" "note: transcripts/git" && not has "$o" "left out:"'
sh_run git-and-link "$g"'ln "'"$tmp"'/outside-git" "$CLAUDE_CONFIG_DIR/projects/p/none.jsonl"; $G init -q "$CLAUDE_CONFIG_DIR/projects/p/made"'
t "git data beside a shut hard link: the link is left out as before, and the git data is only noted" '[ "$rc" = 1 ] && has "$(rj ".left_out[\"transcripts/files\"]")" "p/none.jsonl" && not has "$(rj ".left_out[\"transcripts/files\"]")" ".git" && has "$(rj ".notes[\"transcripts/git\"]")" "p/made/.git" && [ -n "$(ls "$sb")" ]'

# names of git data count whatever their case: macOS takes head and Objects for HEAD and objects
# inflated: fails when the token can be read under the out folder, as it is or through zlib, also inside run.tar
inflated() {
  lim 60 python3 -c 'import os, sys, tarfile, zlib
key = sys.argv[2].encode()
def bad(data):
    try:
        plain = zlib.decompressobj().decompress(data)
    except zlib.error:
        plain = b""
    return key in data or key in plain
for top, _, names in os.walk(sys.argv[1]):
    for name in names:
        path = os.path.join(top, name)
        if name == "run.tar":
            with tarfile.open(path) as tar:
                if any(bad(tar.extractfile(m).read()) for m in tar if m.isfile()):
                    sys.exit("in " + path)
        with open(path, "rb") as handle:
            if bad(handle.read()):
                sys.exit(path)' "$out" "$key"
}
# loose <folder>: a repository there with the token in a loose object. The script of a session runs under /bin/sh, which is
# dash on Ubuntu, so no bash here. Each script counts what it planted, or a case could pass with nothing to find.
loose='loose() { for last; do :; done; git init -q "$@" && printf "%s\n" "$CLAUDE_CODE_OAUTH_TOKEN" | git -C "$last" hash-object -w --stdin >/dev/null; }
move() { mv "$1" "$1.tmp" && mv "$1.tmp" "$2"; }
planted() { [ -n "$(find "$1" -type f)" ] && echo "$1" >> "$PLANTED"; }
'
planted() { [ "$(wc -l < "$c/planted" | tr -d " ")" = 2 ]; } # one among the transcripts, one in the world
# planted_run <name> <script>
planted_run() { sh_run "$1" "PLANTED='$tmp/$1/planted'; $loose$2"; }
planted_run bare-case 'for at in "$CLAUDE_CONFIG_DIR/projects/p/low" ../low; do loose --bare "$at"; move "$at/HEAD" "$at/head"; move "$at/objects" "$at/Objects"; [ -f "$at/head" ] && planted "$at/Objects"; done'
t "git data: a bare repository with head and Objects leaves no readable object" '[ "$rc" = 0 ] && planted && [ -f "$out/rec/trial-plain/run.tar" ] && inflated && [ -z "$(find "$out/rec/trial-plain/projects" -iname objects)" ] && has "$(rj ".notes[\"transcripts/git\"]")" "p/low/Objects"'
# a .GIT folder without HEAD is no bare repository to look at, so only its name gives it away
planted_run dot-git-headless 'for at in "$CLAUDE_CONFIG_DIR/projects/p/half" ../half; do loose "$at"; rm "$at/.git/HEAD"; move "$at/.git" "$at/.GIT"; [ ! -e "$at/.GIT/HEAD" ] && planted "$at/.GIT/objects"; done'
t "git data: a .GIT folder without HEAD leaves no readable object" 'planted && [ -f "$out/rec/trial-plain/run.tar" ] && inflated && [ -z "$(find "$out/rec/trial-plain/projects" -iname .git)" ] && [ -z "$(tar -tf "$out/rec/trial-plain/run.tar" | grep -i "/\.git/")" ]'
planted_run dot-git-case 'for at in "$CLAUDE_CONFIG_DIR/projects/p/up" ../up; do loose "$at"; move "$at/.git" "$at/.GIT"; planted "$at/.GIT/objects"; done'
t "git data: a .GIT folder leaves no readable object" 'planted && [ -f "$out/rec/trial-plain/run.tar" ] && inflated && [ -z "$(find "$out/rec/trial-plain/projects" -iname .git)" ] && [ -z "$(tar -tf "$out/rec/trial-plain/run.tar" | grep -i "/\.git/")" ]'

sh_run shut-gone 'mkdir -p ../../../gone/x ../../../gitgone/x; chmod 000 ../../../gone ../../../gitgone'
t "shut folders: a folder under the name of the list of what was not taken does not stop the transcripts" '[ "$rc" = 0 ] && [ -d "$out/rec/trial-plain/projects/p" ] && [ -f "$out/rec/trial-plain/run.tar" ] && [ "$(rj ".left_out | length")" = 0 ] && [ -z "$(ls "$sb")" ]'

# AppleDouble: ._ files are not published, but a transcript name is never removed, or a session could hide what it spent
spent() { lim 30 python3 -B "$lng/long_account.py" money "$out/rec/trial-plain"; }
sh_run apple-none ':'; spent_none="$(spent)"
sh_run apple-control "$agent"; spent_agent="$(spent)"
sh_run apple-double "${agent//agent-a.jsonl/._agent-z.jsonl}"'; cd "$CLAUDE_CONFIG_DIR/projects/p"; mkdir ._folder; echo x > ._folder/kept.jsonl; echo meta > ._notes'
t "transcripts: a transcript whose name starts with ._ is kept and counted" '[ "$rc" = 0 ] && [ -f "$out/rec/trial-plain/projects/p/s/subagents/._agent-z.jsonl" ] && [ -n "$spent_agent" ] && [ "$spent_agent" != "$spent_none" ] && [ "$(spent)" = "$spent_agent" ]'
t "transcripts: another AppleDouble file is not published, a folder of such a name is, and nothing is noted" '[ "$rc" = 0 ] && [ -f "$out/rec/trial-plain/projects/p/._folder/kept.jsonl" ] && [ ! -e "$out/rec/trial-plain/projects/p/._notes" ] && [ "$(rj ".notes | length")" = 0 ] && [ "$(rj ".left_out | length")" = 0 ]'
sh_run apple-binary 'd="$CLAUDE_CONFIG_DIR/projects/p/s/subagents"; mkdir -p "$d"; for f in ._x.jsonl ._x.meta.json; do printf "\000\005\026\007\000\002\000\000Mac OS X \377\376\n%s\000\200\n" "$CLAUDE_CODE_OAUTH_TOKEN" > "$d/$f"; done'
binary_kept() { local f; for f in ._x.jsonl ._x.meta.json; do f="$out/rec/trial-plain/projects/p/s/subagents/$f"; grep -aq redacted "$f" && [ "$(od -An -tx1 -N4 "$f" | tr -d " ")" = 00051607 ] || return 1; done; }
t "transcripts: AppleDouble bytes under a transcript name are kept, redacted and count as nothing" '[ "$rc" = 0 ] && binary_kept && [ -z "$(grep -rl "$key" "$out")" ] && [ "$(spent)" = "$spent_none" ] && [ "$(rj ".left_out | length")" = 0 ]'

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
