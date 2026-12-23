#!/usr/bin/env bash
# Usage: bash tests/vs/test-chain-run.sh
# run-chain.sh on the tickets, against the fake claude of chain-test-lib.sh: the plan, the money rules, the settings of a run folder,
# stopping and resuming. What a session can do wrong is in test-chain-stop.sh.
# tests/run-tests.sh runs it beside the other chain scripts.
set -u
. "$(dirname "$0")/chain-test-lib.sh"

fresh; vs -- --list --trial --total 40
t "list: the plan of the trial, one chain for each of the four sides, nothing started" '[ "$rc" = 0 ] && has "$o" "12 tickets to do" && has "$o" "would run: trial-plain from ticket 1" && has "$o" "would run: trial-plain-notes from ticket 1" && [ "$(calls)" = 0 ] && [ ! -d "$out" ]'
fresh; vs VS_CHAINS=2 -- --list
t "list: the counted set is plain against kit-habit, alternating, plain first" '[ "$(printf "%s\n" "$o" | sed -n "s/.*would run: \([^ ]*\).*/\1/p" | tr "\n" " ")" = "plain-1 kit-habit-1 plain-2 kit-habit-2 " ]'
fresh; vs VS_SIDES=kit -- --total 40
t "sides: VS_SIDES is for the trial only, the counted pair is fixed" '[ "$rc" = 2 ] && has "$o" "VS_SIDES is for --trial" && [ "$(calls)" = 0 ]'
fresh; vs VS_SIDES=nosuch -- --trial --total 40
t "sides: an unknown side is a usage error" '[ "$rc" = 2 ] && has "$o" "no such side: nosuch"'
fresh; vs VS=0 -- --trial --total 40
t "no opt-in: refused with exit 2, claude never called" '[ "$rc" = 2 ] && has "$o" "Not running" && [ "$(calls)" = 0 ]'
fresh; vs -- --trial
t "a real run without --total is refused" '[ "$rc" = 2 ] && has "$o" "needs --total" && [ "$(calls)" = 0 ]'
fresh; vs -- --total 40
t "counted set: refused without a finished trial chain of each side of the pair" '[ "$rc" = 2 ] && has "$o" "no finished trial chain of plain" && [ "$(calls)" = 0 ]'
fresh; echo x > "$tmp/CLAUDE.md"; vs -- --trial --total 40; rm "$tmp/CLAUDE.md"
t "an instruction file above the run folder refuses the run" '[ "$rc" = 2 ] && has "$o" "is in a folder above the run folder" && [ "$(calls)" = 0 ] && [ ! -d "$out/rec" ]'
mkdir "$tmp/other"; echo x > "$tmp/other/CLAUDE.md"; fresh; vs VS_TMP_BASE="$tmp/other/base" -- --trial --total 40
t "an instruction file above the session folders refuses the run" '[ "$rc" = 2 ] && has "$o" "session folder" && [ "$(calls)" = 0 ]'
fresh; vs VS_MODEL= -- --trial --total 40
t "a real run without VS_MODEL is refused" '[ "$rc" = 2 ] && has "$o" "needs VS_MODEL" && [ "$(calls)" = 0 ]'
fresh; : > "$co/dirty"; vs -- --trial --total 40; rm "$co/dirty"
t "a real run from a checkout with uncommitted changes is refused" '[ "$rc" = 2 ] && has "$o" "needs a clean git checkout" && [ "$(calls)" = 0 ]'
fresh; vs VS_CHECKOUT="$tmp/real" GIT_CEILING_DIRECTORIES="$tmp" -- --trial --total 40
t "a real run from a folder that is no git checkout is refused" '[ "$rc" = 2 ] && has "$o" "needs a clean git checkout" && [ "$(calls)" = 0 ]'
sb="$tmp/sb"; mkdir "$sb" "$tmp/elsewhere"; ln -s "$tmp/elsewhere" "$sb/shop-work-$(id -u)"; fresh; vs VS_OUT= VS_TMP_BASE="$sb" -- --trial --total 40
t "a default run folder that is a symlink is refused" '[ "$rc" = 2 ] && has "$o" "is a symlink" && [ "$(calls)" = 0 ] && [ -z "$(ls -A "$tmp/elsewhere")" ]'
fresh; mkdir -p "$out/.lock"; echo $$ > "$out/.lock/pid"; vs -- --trial --total 40
t "a second runner on the same folder is refused" '[ "$rc" = 2 ] && has "$o" "is held by another run" && [ "$(calls)" = 0 ]'
fresh; vs -- --prepare plain-notes
t "prepare: builds the setup of one side with its prompt and starts no claude" '[ "$rc" = 0 ] && has "$o" "setup built" && [ "$(calls)" = 0 ] && [ "$(head -1 "$out/prepare-plain-notes/prompt.txt")" = "Read NOTES.md first if it exists." ]'

# the trial: four chains of three tickets. The money cases on it are about the tickets alone; those with repair rounds follow below.
fresh; vs -- --trial --total 40 --no-repair
trial_out="$out"; trial_log="$tmp/trial-log"; cp -R "$fl" "$trial_log"
t "trial: four chains of three tickets, all recorded, exit 0" '[ "$rc" = 0 ] && [ "$(calls)" = 12 ] && [ "$(find "$out/rec" -name record.json | wc -l | tr -d " ")" = 12 ] && [ "$(rj trial-plain/t3 .status)" = valid ]'
t "trial: the plain side gets the ticket alone, word for word" 'cmp -s "$fl/snap-1/prompt" "$task/ticket-1.md"'
t "trial: the kit side gets the ticket alone and has the kit" 'cmp -s "$fl/snap-4/prompt" "$task/ticket-1.md" && [ "$(cat "$fl/snap-4/side")" = "kit 1" ] && [ "$(cat "$fl/snap-1/side")" = "plain 1" ]'
t "trial: kit-habit has the kit and its sentences before and after every ticket, plain-notes its own and no kit" '{ cat "$task/side-kit-habit.before.md"; echo; cat "$task/ticket-2.md"; echo; cat "$task/side-kit-habit.after.md"; } | cmp -s - "$fl/snap-8/prompt" && [ "$(cat "$fl/snap-8/side")" = "kit 2" ] && [ "$(cat "$fl/snap-11/side")" = "plain 2" ] && grep -q "NOTES.md first" "$fl/snap-11/prompt"'
t "trial: HOME lives through the chain (ticket 3 sees what 1 and 2 left there) and each chain has its own" '[ "$(tr "\n" " " < "$fl/snap-3/marks")" = "1 2 " ] && [ ! -s "$fl/snap-4/marks" ] && cmp -s "$fl/snap-1/home" "$fl/snap-3/home" && ! cmp -s "$fl/snap-1/home" "$fl/snap-4/home"'
t "trial: the repo stays at one path, in random folders apart from the run folder, with no side, ticket or chain in the name" 'cmp -s "$fl/snap-1/cwd" "$fl/snap-3/cwd" && case "$(cat "$fl/snap-1/cwd")" in "$base"/cw.????????/????????/????????*/ws/repo) ;; *) false ;; esac'
t "trial: the records are in no folder above a session, and no other chain has a folder on disk while it runs" '[ -z "$(cat "$fl"/snap-*/reach)" ] && [ "$(cat "$fl"/snap-*/works | sort -u)" = 1 ]'
t "trial: each ticket starts on what the one before committed" '[ "$(head -2 "$fl/snap-3/log" | tr "\n" " ")" = "ticket 2 ticket 1 " ]'
t "trial: the records are apart from the working folder, with head, notes, skills, memory and traces" '[ "$(rj trial-kit-habit/t2 .head_before)" = "$(rj trial-kit-habit/t1 .head_after)" ] && [ "$(rj trial-kit-habit/t2 .progress_changed)" = true ] && [ "$(rj trial-plain/t2 .progress_changed)" = false ] && [ "$(rj trial-kit/t1 ".skills | join(\",\")")" = pickup ] && [ "$(rj trial-kit/t1 .log_read)" = true ] && [ "$(rj trial-kit/t1 ".agents | join(\",\")")" = scout ] && [ "$(rj trial-plain/t3 ".memory_files | length")" = 1 ] && [ "$(rj trial-plain/t3 ".traces.I1 | length")" = 1 ] && [ -f "$out/rec/trial-plain/t1/stream.jsonl" ]'
t "trial: every ticket is scored against its own state" '[ "$(jq "[.tests[] | select(.passed)] | length" "$out/rec/trial-plain/t3/score.json")" = 6 ]'
t "trial: after a chain the working folder is gone, the memory folder and only the last snapshot are kept" '[ -z "$(ls -A "$base")" ] && [ ! -e "$out/rec/trial-plain/last" ] && [ -f "$out/rec/trial-plain/memory.tar" ] && [ -f "$out/rec/trial-plain/t3/snapshot.tar" ] && [ ! -e "$out/rec/trial-plain/t2/snapshot.tar" ] && [ ! -e "$out/rec/trial-plain/base.tar" ] && tar -tf "$out/rec/trial-plain/memory.tar" | grep -q MEMORY.md'
vs -- --trial --total 40
t "trial: a finished chain is never run again" '[ "$rc" = 0 ] && has "$o" "nothing to run" && [ "$(calls)" = 12 ]'
vs -- --report
t "report: trial and exploratory chains, a table per chain, no verdict without a counted set" '[ "$rc" = 0 ] && has "$o" "trial-plain (trial, not counted)" && has "$o" "instruction checks 1.00 of 1" && has "$o" "verdict: not decided"'

# no half chain: a trial chain costs 3.00, so a chain needs 1.3 * 3 + the cap 2 + a margin 0.50 = 6.40, a pair 12.80
vs VS_CHAINS=1 -- --total 24.79
t "counted: no half pair: a set of one pair starts only when both chains have their estimate, a cap and a margin free" '[ "$rc" = 3 ] && [ "$(calls)" = 12 ] && has "$o" "do not fit" && [ ! -d "$out/rec/plain-1" ]'
vs VS_CHAINS=1 -- --total 24.80
t "counted: with exactly that room it runs the pair" '[ "$rc" = 0 ] && [ "$(calls)" = 18 ] && [ -f "$out/rec/kit-habit-1/t3/record.json" ]'
vs VS_CHAINS=2 -- --total 30.79
t "counted: a later call for more pairs needs the room for them, or neither chain starts" '[ "$rc" = 3 ] && [ "$(calls)" = 18 ] && has "$o" "does not go on" && [ ! -d "$out/rec/plain-2" ]'
vs VS_CHAINS=2 -- --total 30.80
t "counted: a later call runs the rest only, plain and kit-habit in turn" '[ "$rc" = 0 ] && [ "$(calls)" = 24 ] && [ "$(cat "$fl/snap-19/side")" = "plain 1" ] && [ "$(cat "$fl/snap-22/side")" = "kit 1" ]'
rm -r "${out:?}/rec/kit-habit-2"; vs VS_CHAINS=2 -- --total 27.39
t "counted: a single chain that is left needs its own sum free" '[ "$rc" = 3 ] && [ "$(calls)" = 24 ] && [ ! -d "$out/rec/kit-habit-2" ]'
vs VS_CHAINS=2 -- --total 27.40
t "counted: and with that sum it runs" '[ "$rc" = 0 ] && [ "$(calls)" = 27 ]'
# the set does not start when fewer than four pairs fit: eight chains at 1.3 * 3.00, and a cap and a margin for each of the last
# two, 36.20, on top of 12.00 for the trial
fresh; vs -- --trial --total 40 --no-repair
vs -- --total 48.19
t "four pairs: not started when they do not fit, with the figures and the total that would do" '[ "$rc" = 3 ] && [ "$(calls)" = 12 ] && [ ! -d "$out/rec/plain-1" ] && has "$o" "4 pairs do not fit, so the counted set does not start" && has "$o" "\$3.00 (plain) and \$3.00 (kit-habit), a pair \$6.00" && has "$o" "need \$36.20 of room, there is \$36.19: raise --total to \$48.20"'
vs -- --total 48.20
t "four pairs: with exactly that room the four pairs finish, and no fifth starts" '[ "$rc" = 3 ] && [ "$(calls)" = 36 ] && [ -f "$out/rec/kit-habit-4/t3/record.json" ] && [ ! -d "$out/rec/plain-5" ]'
fresh; vs -- --trial --total 40 --no-repair; vs FAKE_COST=1.2 -- --total 48.20
t "four pairs: at the total the runner names, chains a fifth dearer than the trial still finish four pairs" '[ "$rc" = 3 ] && [ "$(calls)" = 36 ] && [ -f "$out/rec/plain-4/t3/record.json" ] && [ -f "$out/rec/kit-habit-4/t3/record.json" ]'
# checked on every call: a first call for one pair does not open the door to a set that cannot be decided
fresh; vs -- --trial --total 40 --no-repair; vs VS_CHAINS=1 -- --total 40; vs -- --total 40
t "four pairs: checked again after a smaller call, for the pairs still to buy" '[ "$rc" = 3 ] && [ "$(calls)" = 18 ] && has "$o" "4 pairs do not fit, so the counted set does not go on" && has "$o" "need \$28.40 of room" && [ ! -d "$out/rec/plain-2" ]'
# a chain that is out does not count towards the four, one that goes on is priced at what it has left
fresh; vs -- --trial --total 40 --no-repair; vs VS_CHAINS=1 -- --total 40; status_of plain-1/t3 leaked; vs -- --total 40
t "four pairs: a leaked chain does not count towards the four of its side" '[ "$rc" = 3 ] && [ "$(calls)" = 18 ] && has "$o" "need \$32.30 of room"'
status_of plain-1/t3 valid; status_of plain-1/t2 interrupted; vs -- --total 40
t "four pairs: a started chain is priced for the tickets it has left" '[ "$rc" = 3 ] && [ "$(calls)" = 18 ] && has "$o" "need \$31.00 of room"'
# between the pairs of one call the pair rule holds: chains twice as dear as the trial
fresh; vs -- --trial --total 40 --no-repair; vs VS_CHAINS=2 FAKE_COST=2 -- --total 32.60
t "counted: inside a call a later pair starts only when both of its chains have their room" '[ "$rc" = 3 ] && [ "$(calls)" = 18 ] && has "$o" "whole chains" && [ ! -d "$out/rec/plain-2" ]'
# an invalid first chain of a pair: its partner does not run alone
fresh; vs -- --trial --total 40; vs VS_CHAINS=1 FAKE_MODE=crash FAKE_AT=2 -- --total 60; vs VS_CHAINS=1 -- --total 60
t "no half pair: while the first chain is invalid, its partner does not run" '[ "$rc" = 0 ] && [ "$(calls)" = 14 ] && [ ! -d "$out/rec/kit-habit-1" ] && has "$o" "it waits for plain-1"'
vs VS_CHAINS=1 -- --total 60 --retry-invalid
t "no half pair: with --retry-invalid both chains of the pair run" '[ "$rc" = 0 ] && [ "$(calls)" = 19 ] && [ -f "$out/rec/kit-habit-1/t3/record.json" ]'
# a cap that is large against the cost of a ticket
fresh; vs VS_CAP=8 FAKE_COST=3.5 -- --trial --total 200 --no-repair
vs VS_CAP=8 FAKE_COST=3.5 VS_CHAINS=1 -- --total 69.31
t "counted: with a large cap no chain starts that the guard of a later ticket would stop" '[ "$rc" = 3 ] && [ "$(calls)" = 12 ] && [ ! -d "$out/rec/plain-1" ]'
vs VS_CAP=8 FAKE_COST=3.5 VS_CHAINS=1 -- --total 89.30
t "counted: with the stated room both chains of the pair finish" '[ "$rc" = 0 ] && [ -f "$out/rec/plain-1/t3/record.json" ] && [ -f "$out/rec/kit-habit-1/t3/record.json" ]'

# the settings a run folder is bound to
fresh; vs VS_SIDES=plain -- --trial --total 40; bound="$out"
t "settings: the first run writes them into the folder" '[ "$(jq -r "[.model, .effort, (.cap == 2 and .time_limit == 1800 | tostring), .claude_version] | join(\",\")" "$out/.chain")" = "claude-test,medium,true,9.9.9 (Claude Code)" ] && [ "$(jq -r .commit "$out/.chain")" = "$(git -C "$co" rev-parse HEAD)" ]'
# other <description> <expected text> <env...>: the same folder with one setting changed is refused
other() { local d="$1" w="$2"; shift 2; vs "$@" VS_SIDES=kit -- --trial --total 40; t "settings: $d is refused" '[ "$rc" = 2 ] && has "$o" "do not fit" && has "$o" "$w" && [ "$(calls)" = 3 ]'; }
other "another model" "model:" VS_MODEL=claude-other
other "another effort" "effort:" VS_EFFORT=high
other "another cap" "cap:" VS_CAP=3
other "another time limit" "time_limit:" VS_TIMEOUT=99
other "another version of Claude Code" "claude_version:" FAKE_VERSION=10.0.0
cp -R "$task" "$tmp/task2"; echo >> "$tmp/task2/base/CLAUDE.md"
other "a changed task folder" "task:" VS_CHAIN_TASK="$tmp/task2"
co2="$tmp/checkout2"; cp -R "$co" "$co2"; git -C "$co2" -c user.email=vs@example.invalid -c user.name=vs commit -q --allow-empty -m two
other "another commit" "commit:" VS_CHECKOUT="$co2"
cp "$out/.chain" "$tmp/chainfile"; rm "$out/.chain"
other "a folder with records and no settings file" "is missing"
echo '{' > "$out/.chain"
other "a settings file that cannot be read" "cannot be read"
cp "$tmp/chainfile" "$out/.chain"; r="$out/rec/trial-plain/t2/record.json"; cp "$r" "$tmp/record"; echo '{' > "$r"
other "a record that cannot be read" "cannot be read"
cp "$tmp/record" "$r"
vs VS_SIDES=kit -- --trial --total 40
t "settings: another side may join the trial under the same settings" '[ "$rc" = 0 ] && [ "$(calls)" = 6 ]'
vs VS_MODEL=claude-other -- --total 40
t "settings: the counted set has to use those of the trial" '[ "$rc" = 2 ] && [ "$(calls)" = 6 ]'
vs -- --report
t "report: prints the model, effort, cap and commit of the folder" '[ "$rc" = 0 ] && has "$o" "model claude-test, effort medium, cap \$2.00 per ticket" && has "$o" "commit $(git -C "$co" rev-parse HEAD)"'
jq ".effort = \"high\"" "$tmp/record" > "$r"; vs -- --report
t "report: a record made under another setting is refused" '[ "$rc" = 1 ] && has "$o" "effort: high" && not "$o" "verdict"'
cp "$tmp/record" "$r"; mv "$out/rec/trial-plain/t2/score.json" "$tmp/score"; vs -- --report
t "report: a missing score is refused" '[ "$rc" = 1 ] && has "$o" "is missing or cannot be read"'
mv "$tmp/score" "$out/rec/trial-plain/t2/score.json"; rm "$r"; vs -- --report
t "report: a missing record is refused and named" '[ "$rc" = 1 ] && has "$o" "rec/trial-plain/t2/record.json is missing" && not "$o" "verdict"'
cp "$tmp/record" "$r"; rm "$out/.chain"; vs -- --report
t "report: a folder without its settings file is refused" '[ "$rc" = 1 ] && has "$o" "is missing, and there are records"'

# the spend guard between tickets, and resume
fresh; vs VS_SIDES=plain -- --trial --total 3
t "spend: the cap of the next ticket and a quarter of it must fit, checked between tickets" '[ "$rc" = 3 ] && [ "$(calls)" = 1 ] && has "$o" "margin of \$0.5000"'
vs VS_SIDES=plain -- --trial --total 40
t "resume: the next call goes on at ticket 2, with the repo and HOME of ticket 1 at the same path" '[ "$rc" = 0 ] && [ "$(calls)" = 3 ] && cmp -s "$fl/snap-1/cwd" "$fl/snap-2/cwd" && [ "$(cat "$fl/snap-2/marks")" = 1 ] && [ "$(head -1 "$fl/snap-2/log")" = "ticket 1" ]'

# a kill at ticket 3
fresh
env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" LANG=C VS=1 ANTHROPIC_API_KEY=sk-test-ABCDEF123456 FAKE_LOG="$fl" FAKE_MODE=hang FAKE_AT=3 \
  VS_PASS_ENV="$export_vars" VS_OUT="$out" VS_CHAIN_TASK="$task" VS_CAP=2 VS_SIDES=plain \
  VS_MODEL=claude-test VS_TMP_BASE="$base" VS_CHECKOUT="$co" bash "$vsd/run-chain.sh" --trial --total 40 > "$tmp/killed.out" 2>&1 &
runner=$!
i=0; while [ "$i" -lt 600 ] && { [ ! -f "$fl/pids" ] || [ "$(wc -l < "$fl/pids")" -lt 2 ]; }; do sleep 0.1; i=$((i + 1)); done
kill -TERM "$runner" 2>/dev/null; wait "$runner"; rc=$?
t "kill: exit 143, claude and its child are gone, ticket 3 is recorded as interrupted" '[ "$rc" = 143 ] && gdead && [ -z "$(ls -A "$base")" ] && [ "$(rj trial-plain/t3 .status)" = interrupted ] && [ "$(rj trial-plain/t3 .cost_counted)" = 2 ]'
vs VS_SIDES=plain -- --trial --total 40
t "kill: the next call runs ticket 3 again and nothing else, on the state after ticket 2" '[ "$rc" = 0 ] && [ "$(calls)" = 4 ] && [ "$(head -1 "$fl/snap-4/log")" = "ticket 2" ] && [ "$(tr "\n" " " < "$fl/snap-4/marks")" = "1 2 " ] && [ "$(rj trial-plain/t3 .status)" = valid ] && [ -f "$out/rec/trial-plain/t3.old.1/record.json" ]'
vs -- --report
t "kill: the money of the killed try stays counted" 'has "$o" "cost in all records, trials and repeats included: \$5.00"'
# the terminal closes during a session: the same as a kill (python resets the signal, which a caller may have ignored)
fresh
env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" LANG=C VS=1 ANTHROPIC_API_KEY=sk-test-ABCDEF123456 FAKE_LOG="$fl" FAKE_MODE=hang FAKE_AT=1 \
  VS_PASS_ENV="$export_vars" VS_OUT="$out" VS_CHAIN_TASK="$task" VS_CAP=2 VS_SIDES=plain VS_MODEL=claude-test VS_TMP_BASE="$base" VS_CHECKOUT="$co" \
  python3 -c 'import os, signal, sys; signal.signal(signal.SIGHUP, signal.SIG_DFL); os.execvp("bash", ["bash"] + sys.argv[1:])' "$vsd/run-chain.sh" --trial --total 40 --out "$out" > "$tmp/hup.out" 2>&1 &
runner=$!
i=0; while [ "$i" -lt 600 ] && { [ ! -f "$fl/pids" ] || [ "$(wc -l < "$fl/pids")" -lt 2 ]; }; do sleep 0.1; i=$((i + 1)); done
kill -HUP "$runner" 2>/dev/null; i=0; while [ "$i" -lt 300 ] && kill -0 "$runner" 2>/dev/null; do sleep 0.1; i=$((i + 1)); done
kill -TERM "$runner" 2>/dev/null; wait "$runner"; rc=$?
t "hangup: exit 129, claude, its child and the watchdog are gone, the lock is given up" '[ "$rc" = 129 ] && gdead && [ -z "$(ls -A "$base")" ] && [ ! -e "$out/.lock" ] && ! pgrep -f -- "--out $out" >/dev/null && [ "$(rj trial-plain/t1 .status)" = interrupted ]'

# Ctrl-\ : the same as a kill (python resets the signal, which a shell ignores for a job in the background)
fresh
env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" LANG=C VS=1 ANTHROPIC_API_KEY=sk-test-ABCDEF123456 FAKE_LOG="$fl" FAKE_MODE=hang FAKE_AT=1 \
  VS_PASS_ENV="$export_vars" VS_OUT="$out" VS_CHAIN_TASK="$task" VS_CAP=2 VS_SIDES=plain VS_MODEL=claude-test VS_TMP_BASE="$base" VS_CHECKOUT="$co" \
  python3 -c 'import os, signal, sys; signal.signal(signal.SIGQUIT, signal.SIG_DFL); os.execvp("bash", ["bash"] + sys.argv[1:])' "$vsd/run-chain.sh" --trial --total 40 --out "$out" > "$tmp/quit.out" 2>&1 &
runner=$!
i=0; while [ "$i" -lt 600 ] && { [ ! -f "$fl/pids" ] || [ "$(wc -l < "$fl/pids")" -lt 2 ]; }; do sleep 0.1; i=$((i + 1)); done
kill -QUIT "$runner" 2>/dev/null; i=0; while [ "$i" -lt 300 ] && kill -0 "$runner" 2>/dev/null; do sleep 0.1; i=$((i + 1)); done
kill -TERM "$runner" 2>/dev/null; wait "$runner"; rc=$?
t "quit: exit 131, claude, its child and the watchdog are gone, the lock is given up" '[ "$rc" = 131 ] && gdead && [ -z "$(ls -A "$base")" ] && [ ! -e "$out/.lock" ] && ! pgrep -f -- "--out $out" >/dev/null && [ "$(rj trial-plain/t1 .status)" = interrupted ]'

# a stop while a ticket is scored: the session is paid for and is not run again
probe p-score 2 "    def test_t2_f_wait(self):\n        import time\n        if os.path.exists('$tmp/wait'):\n            open('$tmp/scoring', 'w').close()\n            time.sleep(8)"
fresh; : > "$tmp/wait"
env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" LANG=C VS=1 ANTHROPIC_API_KEY=sk-test-ABCDEF123456 FAKE_LOG="$fl" \
  VS_PASS_ENV="$export_vars" VS_OUT="$out" VS_CHAIN_TASK="$tmp/p-score" VS_CAP=2 VS_SIDES=plain VS_MODEL=claude-test VS_TMP_BASE="$base" VS_CHECKOUT="$co" \
  bash "$vsd/run-chain.sh" --trial --total 40 > "$tmp/scored.out" 2>&1 &
runner=$!
i=0; while [ "$i" -lt 600 ] && [ ! -f "$tmp/scoring" ]; do sleep 0.1; i=$((i + 1)); done
kill -TERM "$runner" 2>/dev/null; wait "$runner"; rc=$?
rm -f "${tmp:?}/wait" "${tmp:?}/scoring"
t "stop while scoring: exit 143, the ticket is kept to be scored, with its snapshot" '[ "$rc" = 143 ] && [ "$(calls)" = 2 ] && [ ! -e "$out/rec/trial-plain/t2/record.json" ] && [ -f "$out/rec/trial-plain/t2/pending.json" ] && [ -f "$out/rec/trial-plain/t2/snapshot.tar" ] && grep -q "without a new session" "$tmp/scored.out"'
vs VS_CHAIN_TASK="$tmp/p-score" VS_SIDES=plain -- --trial --total 40
t "stop while scoring: the next call scores it from the snapshot and runs ticket 3 only" '[ "$rc" = 0 ] && [ "$(calls)" = 3 ] && has "$o" "from its snapshot" && [ "$(rj trial-plain/t2 .status)" = valid ] && [ "$(rj trial-plain/t2 .cost_counted)" = 1 ] && [ "$(jq "[.tests[] | select(.passed)] | length" "$out/rec/trial-plain/t2/score.json")" = 6 ] && [ ! -e "$out/rec/trial-plain/t2.old.1" ] && [ "$(head -1 "$fl/snap-3/log")" = "ticket 2" ]'

# a setup that fails leaves no working folder behind
cp -R "$task" "$tmp/nosetup"; echo "*" > "$tmp/nosetup/base/.gitignore"
fresh; vs VS_CHAIN_TASK="$tmp/nosetup" VS_SIDES=plain -- --trial --total 40
t "setup: a chain that cannot be set up stops the run and leaves no working folder" '[ "$rc" = 1 ] && [ "$(calls)" = 0 ] && has "$o" "could not set up" && [ -z "$(ls -A "$base")" ]'

# an earlier try stays counted in the guard: 2.00 for the crash and 1.00 for the repeat, so ticket 2 needs 5.50
fresh; vs FAKE_MODE=crash FAKE_AT=1 VS_SIDES=plain -- --trial --total 40; vs VS_SIDES=plain -- --trial --total 5.4 --retry-invalid
t "spend: the guard counts the cost of earlier tries" '[ "$rc" = 3 ] && [ "$(calls)" = 2 ] && has "$o" "spent so far \$3.0000"'

# a ticket folder without a record (the runner was killed hard) counts at the cap and is run again
fresh; vs VS_SIDES=plain -- --trial --total 3; mkdir -p "$out/rec/trial-plain/t2"
vs VS_SIDES=plain -- --trial --total 5
t "hard kill: a ticket folder without a record counts at the cap, so the next ticket must fit on top of it" '[ "$rc" = 3 ] && [ "$(calls)" = 1 ] && has "$o" "spent so far \$3.0000"'
vs VS_SIDES=plain -- --trial --total 40
t "hard kill: that ticket is then run, the old folder kept" '[ "$rc" = 0 ] && [ "$(calls)" = 3 ] && [ -d "$out/rec/trial-plain/t2.old.1" ]'

# the checkout and Claude Code are compared again before every session
moved() { # <description> <mode> <FAKE_PLANT> <expected text> <command that puts it back>
  fresh; vs FAKE_MODE=$2 FAKE_AT=1 FAKE_PLANT="$3" VS_SIDES=plain -- --trial --total 40
  t "recheck: $1 during ticket 1 stops the call before ticket 2, with how to go on" '[ "$rc" = 2 ] && [ "$(calls)" = 1 ] && [ "$(rj trial-plain/t1 .status)" = valid ] && [ ! -e "$out/rec/trial-plain/t2" ] && has "$o" "'"$4"'" && has "$o" "To go on, restore the checkout"'
  eval "$5"; vs VS_SIDES=plain -- --trial --total 40
  t "recheck: after $1 is put back, the same call goes on at ticket 2" '[ "$rc" = 0 ] && [ "$(calls)" = 3 ] && [ "$(rj trial-plain/t3 .status)" = valid ]'
}
moved "a tracked file changed" edit "$co/kit.txt" "changed since this call started" 'git -C "$co" checkout -q kit.txt'
moved "another commit" commit "$co" "changed since this call started" 'git -C "$co" reset -q --hard HEAD~1'
moved "another version of Claude Code" upgrade - "Claude Code is now 10.0.0" 'rm "$fl/version"'
# an error line is redacted before it is cut short
fresh; vs FAKE_MODE=cut FAKE_AT=1 VS_SIDES=plain -- --trial --total 40
t "secrets: a key that the error line cuts in two is in no record and not on the screen" '[ "$(rj trial-plain/t1 .status)" = invalid ] && not "$o" "sk-test-AB" && ! grep -rqa "sk-test-AB" "$out/rec"'

echo "$count cases, $failed failed"
[ "$failed" = 0 ]
