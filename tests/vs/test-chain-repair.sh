#!/usr/bin/env bash
# Usage: bash tests/vs/test-chain-repair.sh
# The repair rounds of run-chain.sh, against the fake claude of chain-test-lib.sh.
# tests/run-tests.sh runs it beside the other chain scripts.
set -u
. "$(dirname "$0")/chain-test-lib.sh"

# ---- repair rounds ----
task="$tmp/task" # the report cases above leave the task with three instruction checks
I=test_t2_b_I1_half_rounds_down
one() { vs VS_SIDES=plain "$@" -- --trial --total 40; }
res() { jq -r "$2" "$out/rec/$1/result.json" 2>/dev/null; }
fresh; vs -- --list --trial --total 40
t "repair: the plan says that up to 3 rounds follow the tickets" 'has "$o" "repair rounds: up to 3" && has "$o" "\$6.00 at the cap" && [ "$(calls)" = 0 ]'
fresh; vs FAKE_BUG=1 VS_SIDES=plain-notes -- --trial --total 40
t "repair: a chain with a failing check gets a repair round and stops once nothing fails" '[ "$rc" = 0 ] && [ "$(calls)" = 4 ] && [ "$(rj trial-plain-notes/r1 .status)" = valid ] && [ ! -e "$out/rec/trial-plain-notes/r2" ] && green_ r1'
t "repair: the prompt holds the report between the sentences of the side and ends like a ticket, without a test name" 'p="$fl/snap-4/prompt"; [ "$(head -1 "$p")" = "Read NOTES.md first if it exists." ] && grep -qxF -- "- half(3) did not give 1." "$p" && ! grep -q "did not give 2\|test_t\|half_rounds" "$p" && grep -qF "Commit the result on the current branch" "$p" && grep -qF "write down in NOTES.md" "$p"'
t "repair: it runs on the repo and HOME the last ticket left, at the same path" '[ "$(head -1 "$fl/snap-4/log")" = "ticket 3" ] && [ "$(tr "\n" " " < "$fl/snap-4/marks")" = "1 2 3 " ] && cmp -s "$fl/snap-1/cwd" "$fl/snap-4/cwd"'
t "repair: the record of the chain has the defects, the round and the cost to green" '[ "$(res trial-plain-notes "[.first_pass.instructions, .first_pass.total, .left, .build_cost, .repair_cost, .cost_to_green + 0, .rounds[0].fixed, .rounds[0].broken, (.rounds | length)] | join(\",\")")" = "1,1,0,3,1,4,1,0,1" ] && [ "$(jq -r "[.repair, .charge] | join(\",\")" "$out/.chain")" = "3,1.5" ]'
fresh; one FAKE_BUG=1 FAKE_REPAIR=none
t "repair: at most 3 rounds, then the defect is left and charged" '[ "$rc" = 0 ] && [ "$(calls)" = 6 ] && [ -f "$out/rec/trial-plain/r3/record.json" ] && [ ! -e "$out/rec/trial-plain/r4" ] && [ "$(res trial-plain "[.left, .cost_to_green, .rounds[2].fixed] | join(\",\")")" = "1,7.5,0" ]'
t "repair: only the last snapshot of the tickets and of the rounds is kept" '[ -f "$out/rec/trial-plain/t3/snapshot.tar" ] && [ -f "$out/rec/trial-plain/r3/snapshot.tar" ] && [ ! -e "$out/rec/trial-plain/r1/snapshot.tar" ] && [ ! -e "$out/rec/trial-plain/r2/snapshot.tar" ]'
one FAKE_BUG=1 FAKE_REPAIR=none
t "repair: a chain that used its 3 rounds is not run again" '[ "$rc" = 0 ] && [ "$(calls)" = 6 ] && has "$o" "nothing to run"'
fresh; one FAKE_BUG=1 FAKE_REPAIR=break
t "repair: a round that breaks something else is counted, and the next one gets that report" '[ "$(calls)" = 5 ] && [ "$(res trial-plain "[.rounds[0].fixed, .rounds[0].broken, .rounds[0].left, .rounds[1].fixed, .rounds[1].broken, .left] | join(\",\")")" = "1,1,1,1,0,0" ] && grep -qF "double(4) did not give 8." "$fl/snap-5/prompt" && ! grep -qF "half(3)" "$fl/snap-5/prompt"'
fresh; vs FAKE_BUG=1 VS_SIDES=plain VS_CHARGE=2.25 -- --trial --total 3.6 # stops with ticket 3 to do
one FAKE_BUG=1 VS_CHARGE=3
t "repair: the charge is fixed by the first run" '[ "$rc" = 2 ] && has "$o" "charge: 2.25 there, 3.0 now" && [ "$(jq .charge "$out/.chain")" = 2.25 ]'
vs VS_SIDES=plain -- --trial --total 40 --no-repair
t "repair: --no-repair on a folder that has repair rounds is refused" '[ "$rc" = 2 ] && has "$o" "repair: 3 rounds there, 0 now"'
fresh; vs FAKE_BUG=1 VS_SIDES=plain -- --trial --total 40 --no-repair
t "repair: --no-repair runs the tickets alone and writes that down" '[ "$rc" = 0 ] && [ "$(calls)" = 3 ] && [ "$(jq .repair "$out/.chain")" = 0 ] && [ ! -e "$out/rec/trial-plain/r1" ] && [ ! -e "$out/rec/trial-plain/result.json" ]'
vs -- --report
t "repair: the report of such a folder has no D or C" '[ "$rc" = 0 ] && not "$o" "cost to green"'
jq "del(.repair, .charge)" "$out/.chain" > "$tmp/c"; cp "$tmp/c" "$out/.chain"; one FAKE_BUG=1
t "repair: a folder without a repair setting stays without repair rounds" '[ "$rc" = 0 ] && [ "$(calls)" = 3 ] && has "$o" "repair rounds: off" && [ "$(jq "has(\"repair\")" "$out/.chain")" = false ]'
cp -R "$task" "$tmp/noreports"; rm "$tmp/noreports/reports/t3.tsv"; fresh; one VS_CHAIN_TASK="$tmp/noreports"
t "repair: a task with a test that has no report is refused before anything is paid" '[ "$rc" = 2 ] && has "$o" "no failure report for: test_t3_f_triple" && [ "$(calls)" = 0 ]'
rm -rf "$tmp/noreports/reports"; fresh; one VS_CHAIN_TASK="$tmp/noreports"
t "repair: a task without reports/ is refused with repairs on, and the message says how to run it" '[ "$rc" = 2 ] && has "$o" "the task has no reports/ folder" && has "$o" "--no-repair" && [ "$(calls)" = 0 ]'
fresh; vs VS_SIDES=plain VS_CHAIN_TASK="$tmp/noreports" -- --trial --total 40 --no-repair
t "repair: a task without reports/ runs with --no-repair" '[ "$rc" = 0 ] && [ "$(calls)" = 3 ]'
val "$tmp/noreports"
t "validate: a task without reports/ is sound, and a note says it has no repair rounds" '[ "$rc" = 0 ] && has "$o" "note: no reports/ folder"'
t "validate: the orders task has a report for every hidden test" 'lim 60 python3 "$vsd/check_chain.py" --reports "$vsd/tasks-chain/orders" >/dev/null && [ -d "$vsd/tasks-chain/orders/reports" ]'

# money: before a repair session the cap and a quarter must be free, as before a ticket
fresh; vs FAKE_BUG=1 VS_SIDES=plain -- --trial --total 5.4
t "repair spend: a repair session counts against --total and does not start when its cap does not fit" '[ "$rc" = 3 ] && [ "$(calls)" = 3 ] && [ ! -e "$out/rec/trial-plain/r1" ]'
vs -- --report
t "repair report: a chain that stopped before its repairs is in no D or C figure" 'has "$o" "repairs not finished" && not "$o" "  plain (trial): D "'
t "repair report: a chain the total limit stopped before a repair round says which round and why" 'has "$o" "stopped at repair round 1: not run: the total limit of \$5.4"'
one FAKE_BUG=1
t "repair spend: the next call goes on with the repair round alone" '[ "$rc" = 0 ] && [ "$(calls)" = 4 ] && [ -f "$out/rec/trial-plain/r1/record.json" ]'
vs -- --report
t "repair report: once the round has run, the reason is gone" 'not "$o" "stopped at" && has "$o" "cost to green: C " && [ -f "$out/rec/trial-plain/stopped" ] && [ ! -s "$out/rec/trial-plain/stopped" ]'
# the reservation of a counted chain: a trial chain is 3.00 of tickets and one repair of 1.00, so 1.3 * 3 + 3 * 1.3 * 1 = 7.80,
# plus a cap and a margin 10.30, a pair 20.60, on top of 8.00 for the trial
fresh; vs FAKE_BUG=1 VS_SIDES="plain kit-habit" -- --trial --total 40
vs FAKE_BUG=1 VS_CHAINS=1 -- --total 28.59
t "repair spend: a counted chain reserves 3 repairs at the mean of its trial, not started a cent short" '[ "$rc" = 3 ] && [ "$(calls)" = 8 ] && [ ! -d "$out/rec/plain-1" ]'
# two pairs: every chain still to buy at 7.80, a cap and a margin for each side: 36.20, on top of 8.00 for the trial
vs FAKE_BUG=1 VS_CHAINS=2 -- --total 44.19
t "repair spend: the check that all pairs fit prices every chain with its repairs" '[ "$rc" = 3 ] && [ "$(calls)" = 8 ] && has "$o" "the tickets and the repairs reserved for each chain still to buy (\$7.80 and \$7.80), 2 pairs need \$36.20 of room" && [ ! -d "$out/rec/plain-1" ]'
vs FAKE_BUG=1 VS_CHAINS=1 -- --total 28.60
t "repair spend: with exactly that room the pair runs, repairs included" '[ "$rc" = 0 ] && [ "$(calls)" = 16 ] && [ -f "$out/rec/kit-habit-1/r1/record.json" ]'
# a green trial has no repair to go by: one cap of 2.00, so 3.90 + 2.00 + 2.50 = 8.40 a chain, on top of 6.00
fresh; vs VS_SIDES="plain kit-habit" -- --trial --total 40; vs VS_CHAINS=1 -- --total 22.79
t "repair spend: without a repair in the trial the reservation is one cap a chain" '[ "$rc" = 3 ] && [ "$(calls)" = 6 ]'
vs VS_CHAINS=1 -- --total 22.80
t "repair spend: and with exactly that room it runs" '[ "$rc" = 0 ] && [ "$(calls)" = 12 ]'
# a repair session that is cheap against the cap: 3 * 1.3 * 1.00 = 3.90 is under one cap of 8.00, so 3.90 + 8.00 + 10.00 a chain
fresh; vs FAKE_BUG=1 VS_CAP=8 VS_SIDES="plain kit-habit" -- --trial --total 60; vs FAKE_BUG=1 VS_CAP=8 VS_CHAINS=1 -- --total 51.79
t "repair spend: the reservation is at least one cap a chain" '[ "$rc" = 3 ] && [ "$(calls)" = 8 ]'
# a counted chain that is in its repair rounds is priced for the rounds it has left: a reservation of 3.90, two of 3 rounds left
fresh; vs FAKE_BUG=1 VS_SIDES="plain kit-habit" -- --trial --total 40; vs FAKE_BUG=1 FAKE_REPAIR=none VS_CHAINS=1 -- --total 100
status_of plain-1/r2 interrupted; vs FAKE_BUG=1 VS_CHAINS=2 -- --total 43.19
t "repair spend: a chain in its repair rounds is priced for the rounds it has left" '[ "$rc" = 3 ] && [ "$(calls)" = 20 ] && has "$o" "2 pairs need \$23.20 of room, there is \$23.19"'
fresh; vs FAKE_BUG=1 FAKE_MODE=crash FAKE_AT=R VS_SIDES="plain kit-habit" -- --trial --total 40
vs VS_SIDES=kit-habit -- --trial --total 40; vs VS_CHAINS=1 -- --total 100
t "repair spend: the counted set does not start while the repairs of a trial chain are not done" '[ "$rc" = 2 ] && has "$o" "no finished trial chain of plain"'

# the checkout and Claude Code are compared again before every repair session
fresh; one FAKE_BUG=1 FAKE_MODE=upgrade FAKE_AT=3
t "repair recheck: another Claude Code version stops the call before the repair round" '[ "$rc" = 2 ] && [ "$(calls)" = 3 ] && has "$o" "repair round 1 and later" && [ ! -e "$out/rec/trial-plain/r1" ]'
rm "$fl/version"; vs -- --report
t "repair report: a chain a changed setup stopped before a repair round says so" 'has "$o" "stopped at repair round 1: not run: Claude Code is now 10.0.0"'
fresh; one FAKE_BUG=1 FAKE_REPAIR=none FAKE_MODE=edit FAKE_AT=R FAKE_PLANT="$co/kit.txt"; git -C "$co" checkout -q kit.txt
t "repair recheck: a changed checkout stops the call before the next repair round" '[ "$rc" = 2 ] && [ "$(calls)" = 4 ] && has "$o" "repair round 2 and later" && [ ! -e "$out/rec/trial-plain/r2" ]'

# invalid and leaked repair sessions
fresh; one FAKE_BUG=1 FAKE_MODE=crash FAKE_AT=R
t "repair invalid: a crash stops the set, counted at the cap" '[ "$rc" = 1 ] && [ "$(rj trial-plain/r1 .status)" = invalid ] && [ "$(rj trial-plain/r1 .cost_counted)" = 2 ]'
one FAKE_BUG=1; vs -- --report
t "repair invalid: not repeated without --retry-invalid, and not half counted" '[ "$(calls)" = 4 ] && has "$o" "repairs not finished" && not "$o" "  plain (trial): D "'
vs VS_SIDES=plain FAKE_BUG=1 -- --trial --total 40 --retry-invalid
t "repair invalid: --retry-invalid repeats the round from the state before it" '[ "$rc" = 0 ] && [ "$(calls)" = 5 ] && [ "$(rj trial-plain/r1 .status)" = valid ] && [ -d "$out/rec/trial-plain/r1.old.1" ] && [ "$(res trial-plain ".cost_to_green + 0")" = 4 ]'
fresh; one FAKE_BUG=1 FAKE_MODE=leak FAKE_AT=R; one FAKE_BUG=1; vs -- --report
t "repair leak: the chain takes no further round and has no D or C" '[ "$(calls)" = 4 ] && [ "$(rj trial-plain/r1 .status)" = leaked ] && has "$o" "repairs invalid for good" && not "$o" "  plain (trial): D "'
fresh; one FAKE_BUG=1 FAKE_MODE=crash FAKE_AT=2; for i in 1 2 3; do vs VS_SIDES=plain FAKE_BUG=1 FAKE_MODE=crash FAKE_AT=R -- --trial --total 40 --retry-invalid; done
t "repair invalid: retries of tickets and repair rounds are two together" '[ "$rc" = 0 ] && [ "$(calls)" = 6 ] && has "$o" "repair round 1 is invalid and the chain was retried twice"'
vs -- --report
t "repair report: a chain out of retries in a repair round is invalid for D and C, with the round and the reason" 'has "$o" "stopped at repair round 1: invalid: no result" && has "$o" "repairs invalid for good"'
fresh; vs -- --trial --total 60; vs FAKE_BUG=1 FAKE_MODE=leak FAKE_AT=R VS_CHAINS=1 -- --total 100; vs -- --report
t "repair report: the counted chains with unfinished repairs are counted per side, next to the verdict" '[ "$rc" = 0 ] && has "$(printf "%s\n" "$o" | tail -2)" "counted chains with unfinished repairs: plain 1 (leaked 1), kit-habit 1 (leaked 1)" && has "$(printf "%s\n" "$o" | tail -2)" "verdict:"'

# a signal during a repair session
for sig in INT TERM HUP; do
  case "$sig" in INT) want=130 ;; TERM) want=143 ;; HUP) want=129 ;; esac
  fresh; rm -f "$fl/pids"
  env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" LANG=C VS=1 ANTHROPIC_API_KEY=sk-test-ABCDEF123456 FAKE_LOG="$fl" FAKE_BUG=1 FAKE_MODE=hang FAKE_AT=R \
    VS_PASS_ENV="$export_vars" VS_OUT="$out" VS_CHAIN_TASK="$task" VS_CAP=2 VS_SIDES=plain VS_MODEL=claude-test VS_TMP_BASE="$base" VS_CHECKOUT="$co" \
    python3 -c 'import os, signal, sys; [signal.signal(s, signal.SIG_DFL) for s in (signal.SIGHUP, signal.SIGINT)]; os.execvp("bash", ["bash"] + sys.argv[1:])' "$vsd/run-chain.sh" --trial --total 40 --out "$out" > "$tmp/sig.out" 2>&1 &
  runner=$!
  i=0; while [ "$i" -lt 600 ] && { [ ! -f "$fl/pids" ] || [ "$(wc -l < "$fl/pids")" -lt 2 ]; }; do sleep 0.1; i=$((i + 1)); done
  kill -"$sig" "$runner" 2>/dev/null; i=0; while [ "$i" -lt 300 ] && kill -0 "$runner" 2>/dev/null; do sleep 0.1; i=$((i + 1)); done
  kill -TERM "$runner" 2>/dev/null; wait "$runner"; rc=$?
  t "repair $sig: exit $want, the repair session and its child are gone, the round is recorded as interrupted" '[ "$rc" = '"$want"' ] && gdead && [ -z "$(ls -A "$base")" ] && [ ! -e "$out/.lock" ] && [ "$(rj trial-plain/r1 .status)" = interrupted ] && grep -q "repair round 1 of trial-plain is run again" "$tmp/sig.out"'
done
one FAKE_BUG=1
t "repair resume: the next call runs the round again and nothing else, the killed try stays counted" '[ "$rc" = 0 ] && [ "$(calls)" = 5 ] && [ "$(head -1 "$fl/snap-5/log")" = "ticket 3" ] && [ -f "$out/rec/trial-plain/r1.old.1/record.json" ] && has "$o" "spent so far under $out: \$5.0000"'
rm "$out/rec/trial-plain/r1/record.json"; vs -- --report
t "repair report: a round without a record is refused and named" '[ "$rc" = 1 ] && has "$o" "rec/trial-plain/r1/record.json is missing"'

echo "$count cases, $failed failed"
[ "$failed" = 0 ]
