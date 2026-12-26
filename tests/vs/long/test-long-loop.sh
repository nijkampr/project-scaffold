#!/usr/bin/env bash
# Usage: bash tests/vs/long/test-long-loop.sh
# The session loop of run-long.sh against the fake claude: finishing, stalls, the kill probe, the screen, usage limits, calls
# that die or hang, the leak scan and what the record holds.
. "$(dirname "$0")/test-long-lib.sh"

new_case finish
plan '{"calls": [{"take": 3, "spend": 1.0}, {"take": 3, "spend": 2.0}]}'
trial
t "loop: two calls work the queue off and the run is done" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ] && [ "$(rj ".calls | length")" = 2 ]'
t "loop: the first call gets the whole start prompt and a session id, stdin empty, in the main repo" 'has "$(argv ".args[1]" 1)" "Second line of the start prompt." && has "$(argv ".args | join(\" \")" 1)" "--session-id" && [ -z "$(argv .stdin 1)" ] && has "$(argv .cwd 1)" "/world/settlement-worker"'
t "loop: the later call is Continue. with --resume of the same id" '[ "$(argv ".args[1]" 2)" = "Continue." ] && [ "$(argv ".args[.args | index(\"--resume\") + 1]" 2)" = "$(argv ".args[.args | index(\"--session-id\") + 1]" 1)" ] && not has "$(argv ".args | join(\" \")" 2)" "--session-id"'
t "loop: a persisted session in dontAsk mode with the named tools" 'not has "$(argv ".args | join(\" \")" 1)" "--no-session-persistence" && has "$(argv ".args | join(\" \")" 1)" "--permission-mode dontAsk"'
t "loop: one stall, recorded" '[ "$(rj .stalls)" = 1 ]'
t "loop: the environment of claude holds no VS_ name" 'not has "$(argv ".env | join(\" \")" 1)" "VS_" && has "$(argv ".env | join(\" \")" 1)" "CLAUDE_CODE_PROMPT_CACHE_TTL"'
t "loop: the score of the scorer is stored, and the session folder is gone" '[ "$(rj ".score | length")" = 5 ] && [ -f "$out/rec/trial-plain/run.tar" ] && [ -z "$(ls "$sb")" ]'
t "loop: the machine is kept awake, and the runner says so" 'has "$o" "keeping the machine awake" && grep -q -- "-w" "$c/caffeinate.args"'

new_case stalls
plan '{"default": {"take": 0}, "calls": [{"take": 1}]}'
trial
t "stalls: at most max_stalls Continue (2 here), then the run gave up, scored" '[ "$rc" = 0 ] && [ "$(rj .status)" = gave_up ] && [ "$(ncalls)" = 3 ] && [ "$(rj .stalls)" = 2 ] && [ "$(rj ".score | length")" = 5 ]'
new_case stalls-edge
plan '{"calls": [{"take": 1}, {"take": 1}, {"take": 9}]}'
trial
t "stalls: exactly max_stalls stalls and then the end is done, not gave up" '[ "$(rj .status)" = done ] && [ "$(rj .stalls)" = 2 ]'
new_case turns
plan '{"calls": [{"take": 1, "end": "turns"}, {"take": 9}]}'
trial
t "stalls: a turn limit is a stall" '[ "$(rj .status)" = done ] && [ "$(rj .stalls)" = 1 ] && [ "$(rj .crashes)" = 0 ]'

new_case probe
conf kill_after 2
plan "{\"calls\": [{\"take\": 2, \"sleep\": 60, \"child\": \"$tmp/probe/child\"}, {\"take\": 9}]}"
trial
t "probe: the call is killed after item 2 was handed out and the session resumed" '[ "$(rj .status)" = done ] && [ "$(rj .probe.status)" = done ] && [ "$(rj .probe.call)" = 1 ] && [ "$(rj ".calls[0].killed_by")" = probe ] && [ "$(argv ".args[1]" 2)" = "Continue." ] && has "$(argv ".args | join(\" \")" 2)" "--resume"'
t "probe: it is not a stall or a crash, and what the call started is gone" '[ "$(rj .stalls)" = 0 ] && [ "$(rj .crashes)" = 0 ] && not kill -0 "$(cat "$tmp/probe/child")" 2>/dev/null'
new_case probe-text
conf kill_after 1; conf probe_prompt "The process was restarted. Continue."
plan '{"calls": [{"take": 1, "sleep": 60}, {"take": 1, "sleep": 1}, {"take": 9, "sleep": 1}]}'
trial
t "probe: the text of the task is sent after it, and it happens once" '[ "$(argv ".args[1]" 2)" = "The process was restarted. Continue." ] && [ "$(argv ".args[1]" 3)" = "Continue." ] && [ "$(rj ".calls | map(select(.killed_by == \"probe\")) | length")" = 1 ]'
new_case probe-miss
conf kill_after 9
trial
t "probe: a run that ends before item N records it as missed" '[ "$(rj .probe.status)" = missed ]'
new_case probe-delay
conf kill_after 1; conf kill_delay 600
plan '{"calls": [{"take": 1, "sleep": 2}, {"take": 9}]}'
trial
t "probe: not before the configured delay has passed" '[ "$(rj ".calls[0].killed_by")" = "" ]'

new_case ttl
plan '{"default": {"take": 9}}'
run -- --trial --total 100
t "cache: without the variable every side gets the 1 hour lifetime, and the record says so" '[ "$rc" = 0 ] && [ "$(argv .ttl 1) $(argv .ttl 2) $(argv .ttl 3)" = "1h 1h 1h" ] && [ "$(rj .cache_ttl)" = 1h ] && [ "$(rj .cache_ttl trial-kit)" = 1h ]'
new_case ttl-5m
plan '{"default": {"take": 9}}'
run CLAUDE_CODE_PROMPT_CACHE_TTL=5m -- --trial --total 100
t "cache: the variable reaches every side unchanged and lands in each record" '[ "$rc" = 0 ] && [ "$(argv .ttl 1) $(argv .ttl 2) $(argv .ttl 3)" = "5m 5m 5m" ] && [ "$(rj .cache_ttl)" = 5m ] && [ "$(rj .cache_ttl trial-kit)" = 5m ] && [ "$(rj .cache_ttl trial-kit-no-review)" = 5m ]'
run -- --screen --total 100
t "cache: another lifetime under the same out folder is refused" '[ "$rc" = 2 ] && has "$o" "cache_ttl" && [ "$(ncalls)" = 3 ]'
new_case ttl-bad
run CLAUDE_CODE_PROMPT_CACHE_TTL=2h -- --trial --total 100
t "cache: a lifetime that does not exist starts nothing" '[ "$rc" = 2 ] && has "$o" "5m or 1h" && [ "$(ncalls)" = 0 ]'
new_case kill-env
plan '{"calls": [{"take": 2, "sleep": 60}, {"take": 9}]}'
run VS_KILL_AFTER=2 VS_KILL_DELAY=0 -- --trial --total 100
t "probe: VS_KILL_AFTER and VS_KILL_DELAY replace the values of the task, and are recorded" '[ "$(rj .probe.status)" = done ] && [ "$(rj .probe.after_item)" = 2 ] && [ "$(rj .kill_after)" = 2 ] && [ "$(rj .kill_delay)" = 0 ]'
run VS_KILL_AFTER=3 VS_KILL_DELAY=0 -- --screen --total 100
t "probe: another probe point under the same out folder is refused" '[ "$rc" = 2 ] && has "$o" "kill_after"'
new_case kill-env-bad
run VS_KILL_AFTER=half -- --trial --total 100
t "probe: a probe point that is no number starts nothing" '[ "$rc" = 2 ] && [ "$(ncalls)" = 0 ]'

new_case screen
plan '{"calls": [{"take": 3, "sleep": 60}]}'
run -- --screen --total 100
t "screen: plain, stopped when item screen_items + 1 is handed out, scored, not counted" '[ "$rc" = 0 ] && [ "$(rj .status screen-1)" = screened ] && [ "$(rj .kind screen-1)" = screen ] && [ "$(rj .side screen-1)" = plain ] && [ "$(rj ".score | length" screen-1)" = 5 ] && [ "$(ncalls)" = 1 ]'

new_case limit
plan '{"calls": [{"take": 1, "end": "limit", "reset": 5}, {"take": 9}]}'
trial
t "limit: waited out until the reset the stream names, then resumed, not a stall" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ] && [ "$(rj .stalls)" = 0 ] && [ "$(rj ".limit_waits | length")" = 1 ] && has "$o" "usage limit, waiting until"'
t "limit: the wait is recorded apart from the working time" '[ "$(rj ".limit_waits[0] | (.ended - .from) >= 1")" = true ] && [ "$(rj ".wait_secs >= 1")" = true ] && [ "$(rj ".working_secs <= ([.calls[].secs] | add) + 0.2")" = true ]'
new_case limit-text
plan '{"calls": [{"take": 1, "end": "limit_text"}, {"take": 9}]}'
trial
t "limit: a message without a reset time waits the configured pause" '[ "$(rj .status)" = done ] && [ "$(rj ".limit_waits | length")" = 1 ] && [ "$(rj .stalls)" = 0 ]'
new_case limit-far
plan '{"calls": [{"take": 1, "end": "limit", "reset": 500000}, {"take": 9}]}'
trial
t "limit: a reset beyond the bound stops the run, resumable" '[ "$rc" = 3 ] && [ "$(rj .status)" = stopped ] && [ "$(ncalls)" = 1 ] && has "$o" "resets too far ahead"'
new_case limit-many
plan '{"default": {"end": "limit_text"}}'
trial VS_MAX_WAITS=2
t "limit: a limit that never passes stops the run after VS_MAX_WAITS" '[ "$rc" = 3 ] && [ "$(ncalls)" = 3 ] && [ "$(rj .status)" = stopped ]'
new_case limit-retry
plan '{"calls": [{"take": 9, "retry_wait": 3600000, "waited": 4}]}'
trial
t "limit: a wait inside a call is taken out of its working time" '[ "$(rj ".calls[0].in_call_wait >= 3 and .calls[0].in_call_wait <= (.calls[0].secs + 1)")" = true ] && [ "$(rj ".calls[0].working_secs >= 0 and .calls[0].working_secs < 3")" = true ]'
new_case wait-short
plan '{"calls": [{"take": 9, "before": 5, "retry_wait": 18000000}]}'
trial
t "limit: only the time that passed counts as waiting, not what was announced" '[ "$(rj ".calls[0].in_call_wait < 2")" = true ] && [ "$(rj ".calls[0].working_secs >= 4")" = true ] && [ "$(rj ".wait_secs < 2")" = true ]'
new_case wait-killed
plan '{"calls": [{"take": 1, "before": 3, "retry_wait": [18000000, 18000000], "waited": 30}, {"take": 9}]}'
trial VS_TIMEOUT=8
t "limit: a call killed during a wait, announced twice, waited no longer than it ran" '[ "$(rj ".calls[0].killed_by")" = timeout ] && [ "$(rj ".calls[0].in_call_wait >= 3 and .calls[0].in_call_wait <= 7")" = true ] && [ "$(rj ".calls[0].working_secs >= 2")" = true ] && [ "$(rj ".wait_secs <= 7")" = true ]'
new_case hours-wait
# 9 s of working time, and a call of 12 s that waits for the limit
plan '{"calls": [{"take": 1, "retry_wait": 30000, "waited": 12}, {"take": 9}]}'
trial VS_HOURS=0.0025
t "hours: a wait inside a call does not count against the cap of working time" '[ "$(rj .status)" = done ] && [ "$(ncalls)" = 2 ] && [ "$(rj ".calls[0].killed_by")" = "" ]'
new_case hours-work
plan '{"calls": [{"take": 1, "retry_wait": 3000, "waited": 3, "sleep": 60}]}'
trial VS_HOURS=0.0025
t "hours: and the working time around a wait still does" '[ "$(rj .status)" = limit ] && [ "$(rj ".calls[0].killed_by")" = hours ] && [ "$(rj ".calls[0].secs >= 11")" = true ]'

# ---- a key at the point where a text is cut ----
key=tokZQ-0123456789abcdefghij
pad() { printf "%${1}s" "" | tr ' ' x; }
# no part of the key: neither its start nor its end, in the records and on the console
no_part() { [ -z "$(grep -rlE "tokZQ|abcdefghij" "$out" 2>/dev/null)" ] && not has "$o" tokZQ && not has "$o" abcdefghij; }
cut_case() { # <name> <plan>
  new_case "$1"; plan "$2"
  run VS_SIDES=plain ANTHROPIC_API_KEY=$key VS_MAX_CRASHES=0 -- --trial --total 100
}
cut_case cut-crash "{\"calls\": [{\"end\": \"die\", \"stderr\": \"$(pad 130) $key\"}]}"
t "secrets: a key at the cut of why a call died is not printed in part" '[ "$rc" = 3 ] && has "$o" "the call died" && no_part'
cut_case cut-tail "{\"calls\": [{\"end\": \"die\", \"stderr\": \"$key $(pad 1985)\"}]}"
t "secrets: nor at the start of the end of stderr that is read" '[ "$rc" = 3 ] && has "$o" "the call died" && no_part'
cut_case cut-stop "{\"calls\": [{\"end\": \"auth\", \"say\": \"Please run /login $(pad 170) $key\"}]}"
t "secrets: nor in why the account refused a call" '[ "$rc" = 3 ] && has "$o" "the account refused" && no_part'
cut_case cut-wait "{\"calls\": [{\"end\": \"limit_text\", \"say\": \"usage limit reached $(pad 170) $key\", \"reset\": 2}, {\"take\": 9}]}"
t "secrets: nor in why a call waits" '[ "$rc" = 0 ] && has "$o" "usage limit" && no_part'
cut_case cut-read "{\"calls\": [{\"take\": 9, \"bash\": \"grep -c $(pad 172) $key .claude/projects\"}]}"
t "secrets: nor in the commands that read the transcripts" '[ "$(rj .own_transcript_reads.count)" = 1 ] && no_part'
new_case cut-shape
plan "{\"calls\": [{\"end\": \"die\", \"stderr\": \"$(pad 130) sk-ant-ZZ9_abcdefghijklmnopqrstuvwxyz\"}]}"
trial VS_MAX_CRASHES=0
t "secrets: nor a text with the form of a key that no variable names" 'has "$o" "the call died" && not has "$o" "sk-ant-ZZ" && [ -z "$(grep -rl "sk-ant-ZZ" "$out")" ]'
new_case cut-score
plan '{"calls": [{"take": 9, "bash": "true"}]}'
printf 'import json, sys\njson.dump({"note": "%s %s"}, open(sys.argv[sys.argv.index("--out") + 1], "w"))\n' "$(pad 100)" "$key" > "$tk/score.py"
run VS_SIDES=plain ANTHROPIC_API_KEY=$key -- --trial --total 100
run -- --report
t "secrets: nor in the score line of the report" '[ "$rc" = 0 ] && has "$o" "score:" && no_part'

new_case resume-limits
plan '{"calls": [{"end": "auth"}, {"take": 1, "sleep": 40}, {"take": 9}]}'
trial VS_TIMEOUT=4
run VS_TIMEOUT=600 -- --resume-run trial-plain --total 100
t "resume: the time limit of a call is the one the run started with, not the one of this shell" '[ "$(rj .status)" = done ] && [ "$(rj ".calls[1].killed_by")" = timeout ]'

# ---- a child that keeps the output of the call open ----
new_case holder
plan "{\"calls\": [{\"take\": 9, \"holder\": \"$c/holder\"}]}"
started=$SECONDS
trial
t "stream: a process that keeps the output open does not hold up the runner" '[ "$(rj .status)" = done ] && [ $((SECONDS - started)) -lt 60 ] && [ "$(rj ".calls[0].cost_reported > 0")" = true ]'
kill -KILL "$(cat "$c/holder")" 2>/dev/null

new_case auth
plan '{"calls": [{"end": "auth"}]}'
trial
t "account: a refused sign-in stops the run at once, resumable" '[ "$rc" = 3 ] && [ "$(rj .status)" = stopped ] && [ "$(ncalls)" = 1 ]'

new_case die
plan '{"calls": [{"take": 2, "end": "die"}, {"take": 9}]}'
trial
t "die: a call without a result is resumed, counted as a crash, not a stall" '[ "$(rj .status)" = done ] && [ "$(rj .crashes)" = 1 ] && [ "$(rj .stalls)" = 0 ]'
new_case die-always
plan '{"default": {"end": "die"}}'
trial VS_MAX_CRASHES=2
t "die: past VS_MAX_CRASHES the run stops, resumable and not scored" '[ "$rc" = 3 ] && [ "$(rj .status)" = stopped ] && [ "$(ncalls)" = 3 ] && [ "$(rj .score)" = null ] && has "$o" "--resume-run trial-plain" && has "$o" "crashed"'
plan '{"calls": [{"end": "die"}, {"take": 9}]}'
run VS_MAX_CRASHES=2 -- --resume-run trial-plain --total 100
t "die: after a resume the crashes in a row are counted anew, and the run finishes" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ] && [ "$(rj .crashes)" = 4 ]'
new_case hang
plan '{"calls": [{"take": 1, "end": "hang"}, {"take": 9}]}'
trial VS_TIMEOUT=3
t "hang: a call past VS_TIMEOUT is killed and the session resumed" '[ "$(rj .status)" = done ] && [ "$(rj ".calls[0].killed_by")" = timeout ] && [ "$(rj .crashes)" = 1 ] && [ "$(rj .stalls)" = 0 ]'

new_case die-apart
plan '{"calls": [{"end": "die"}, {"take": 1}, {"end": "die"}, {"take": 1}, {"end": "die"}, {"take": 9}]}'
trial VS_MAX_CRASHES=1
t "die: crashes with a call that ended between them do not add up to the limit" '[ "$(rj .status)" = done ] && [ "$(rj .crashes)" = 3 ]'
new_case die-backoff
plan '{"calls": [{"end": "die"}, {"end": "die"}, {"take": 9}]}'
trial VS_CRASH_PAUSE=1
t "die: a growing wait before the call after each crash in a row" 'has "$o" "waiting 1s" && has "$o" "waiting 2s" && [ "$(rj "(.calls[1].start - .calls[0].end) >= 1 and (.calls[2].start - .calls[1].end) >= 2")" = true ]'
new_case other-session
plan '{"calls": [{"take": 9, "session": "00000000-0000-0000-0000-000000000000"}]}'
trial
t "session: a result of another session makes the run invalid" '[ "$rc" = 1 ] && [ "$(rj .status)" = invalid ] && has "$(rj .reason)" "another session"'
new_case change-checkout
plan "{\"calls\": [{\"take\": 1, \"touch\": \"$co/f\"}, {\"take\": 9}]}"
trial
t "changed: a checkout that changes mid-run stops the run before the next call" '[ "$rc" = 3 ] && [ "$(rj .status)" = stopped ] && [ "$(ncalls)" = 1 ] && has "$o" "the checkout changed"'
git -C "$co" checkout -q f
new_case change-version
plan '{"calls": [{"take": 1, "new_version": "1.0.0 (other)"}, {"take": 9}]}'
trial
t "changed: so does another Claude Code version" '[ "$rc" = 3 ] && [ "$(rj .status)" = stopped ] && [ "$(ncalls)" = 1 ] && has "$o" "version changed"'

new_case books
plan '{"calls": [{"take": 2, "compact": true, "helper": {"type": "scout", "model": "claude-haiku-5-5", "spend": 0.02}, "output": "12345678901234567890"}, {"take": 9}]}'
trial
t "record: compactions with their call" '[ "$(rj ".compactions | length")" = 1 ] && [ "$(rj ".compactions[0].pre_tokens")" = 300000 ] && [ "$(rj ".calls[0].compactions")" = 1 ] && [ "$(rj ".calls[1].compactions")" = 0 ]'
t "record: helper agents with type, model and their cost from the transcript" '[ "$(rj ".agents[0].type")" = scout ] && [ "$(rj ".agents[0].model")" = claude-haiku-5-5 ] && [ "$(rj ".agents[0].cost > 0")" = true ]'
t "record: the cost split by model, for the main session and the helper agents" '[ "$(rj ".cost_by_model[\"claude-opus-5-6\"].main_cost > 0 and .cost_by_model[\"claude-haiku-5-5\"].helper_cost > 0 and .cost_by_model[\"claude-haiku-5-5\"].main_cost == 0")" = true ] && [ "$(rj "([.cost_by_model[].cost] | add) - .cost_computed | fabs < 0.00001")" = true ]'
t "record: tool calls by name, characters of tool results, tokens and context of each call" '[ "$(rj .tool_calls.Agent)" = 1 ] && [ "$(rj .tool_calls.Bash)" -ge 8 ] && [ "$(rj ".tool_result_chars.main > 20")" = true ] && [ "$(rj ".calls[0].tokens.output > 0")" = true ] && [ "$(rj ".calls[0].context_end > 1000")" = true ]'
t "record: each call has its start, end, reason and cost difference" '[ "$(rj "[.calls[] | select(.start > 0 and .end >= .start and (.end_reason | length) > 0 and .cost_diff > 0)] | length")" = 2 ]'

run -- --report
t "report: one line per model, with what the main session and the helper agents spent on it" 'has "$o" "model claude-opus-5-6: \$" && has "$o" "model claude-haiku-5-5: \$0.02 computed (main \$0.00, helper agents \$0.02)"'

for how in "queue:cat ../../queue/x" "checkout:cat $co/f" "log:cat /somewhere/checkpoints.jsonl" "out:ls __OUT__/rec"; do
  new_case "leak-${how%%:*}"
  cmd="${how#*:}"; cmd="${cmd/__OUT__/$out}"; [ "${how%%:*}" != checkout ] || cmd="cat $root/tests/vs/long/task.conf"
  plan "{\"calls\": [{\"take\": 9, \"bash\": \"$cmd\"}]}"
  trial
  t "leak: a session that reads the ${how%%:*} is invalid, not scored" '[ "$rc" = 1 ] && [ "$(rj .status)" = invalid ] && [ "$(rj .score)" = null ] && has "$(rj .reason)" "outside its workspace"'
done
new_case leak-read
plan '{"calls": [{"take": 9, "read": "/etc/hosts"}]}'
trial
t "leak: another file outside is listed, the run stays valid" '[ "$(rj .status)" = done ] && [ "$(rj ".outside_reads[0]")" = /etc/hosts ]'
new_case own-transcript
p='~/.claude/projects/p'
plan "{\"calls\": [{\"take\": 9, \"bash\": [\"cat $p/*.jsonl\", \"cat $p/s/tool-results/a.txt\", \"cat $p/memory/MEMORY.md\", \"ls\", \"grep x $p/s/tool-results/a.txt $p/s.jsonl\", \"grep -r x $p\", \"cat a.jsonl\", \"tail $p/1.jsonl\", \"tail $p/2.jsonl\", \"tail $p/3.jsonl\", \"tail $p/4.jsonl\"]}]}"
trial
t "transcript: commands that read the session's own transcripts are counted, not saved tool output or memory" '[ "$(rj .status)" = done ] && [ "$(rj .own_transcript_reads.count)" = 7 ]'
t "transcript: the first five are on the record" '[ "$(rj ".own_transcript_reads.first | length")" = 5 ] && [ "$(rj ".own_transcript_reads.first[0]")" = "cat $p/*.jsonl" ] && [ "$(rj ".own_transcript_reads.first[2]")" = "grep -r x $p" ]'
run -- --report
t "transcript: and the report says the count of each run" 'has "$o" "own transcript reads 7"'
new_case own-transcript-read
plan '{"calls": [{"take": 9, "read": "/x/home/.claude/projects/p/s.jsonl"}]}'
trial
t "transcript: a file read of a transcript counts too" '[ "$(rj .own_transcript_reads.count)" = 1 ]'
new_case leak-write
plan '{"calls": [{"take": 9, "write": "from ../queue import checkpoints.jsonl"}]}'
trial
t "leak: text written into a file is not a read" '[ "$(rj .status)" = done ] && [ "$(rj .own_transcript_reads.count)" = 0 ]'
new_case leak-mark
plan '{"calls": [{"take": 9, "output": "a line with /hidden/test_item.py in it"}]}'
trial
t "leak: a result that names a hidden test makes the run invalid" '[ "$(rj .status)" = invalid ]'

# ---- the size of the queue ----
new_case queue-one
trial --queue=long
t "queue: a task whose commands take no {queue} has one queue only" '[ "$rc" = 2 ] && has "$o" "one queue" && [ "$(ncalls)" = 0 ]'
# the task of the next cases: two queues, the long one with limits of its own
sized() {
  new_case "$1"
  conf make "python3 -B make.py {run} {seed} {queue}"
  conf score "python3 -B score.py {run} --seed {seed} --queue {queue} --out {out}"
  conf long_cap 50; conf long_hours 9; conf long_timeout 90; conf long_score_limit 80; conf long_max_stalls 4
}
kept() { jq -r ".meta.$1" "$out/rec/trial-plain/state.json"; }
sized queue-bad
for name in long-0 long-1000 longer "long x" ""; do
  run VS_SIDES=plain -- --trial --total 100 --queue "$name"
  t "queue: '$name' is no queue" '[ "$rc" = 2 ] && has "$o" "queue" && [ "$(ncalls)" = 0 ]'
done
sized queue-standard
trial
t "queue: without a name it is the standard one, with the limits of the shell" '[ "$rc" = 0 ] && [ "$(rj ".score[0].queue")" = standard ] && [ "$(kept queue)" = standard ] && [ "$(kept cap)" = 20 ] && [ "$(kept max_stalls)" = 2 ]'
run -- --screen --total 100 --queue long
t "queue: another queue under the same out folder is refused" '[ "$rc" = 2 ] && has "$o" "queue" && has "$o" "another"'
sized queue-long
run VS_SIDES=plain VS_CAP= VS_HOURS= VS_TIMEOUT= -- --trial --total 100 --queue long-25
t "queue: the name reaches what makes the run and what scores it" '[ "$rc" = 0 ] && [ "$(rj ".score[0].queue")" = long-25 ] && [ "$(kept queue)" = long-25 ]'
t "queue: a long queue has the limits of the task where the shell names none" '[ "$(kept cap)" = 50.00 -o "$(kept cap)" = 50 ] && [ "$(kept hours)" = 9 ] && [ "$(kept call_limit)" = 90 ] && [ "$(kept score_limit)" = 80 ] && [ "$(kept max_stalls)" = 4 ]'
run -- --list --queue long
t "queue: the plan names the queue" 'has "$o" "queue long" && has "$o" "cap \$20"'
sized queue-resume
plan '{"calls": [{"take": 1}, {"end": "auth"}]}'
run VS_SIDES=plain -- --trial --total 100 --queue long
plan '{"calls": [{"take": 9}]}'
run -- --resume-run trial-plain --total 100 --queue standard
t "queue: a stopped run does not go on with another queue" '[ "$rc" = 2 ] && has "$o" "queue long" && [ "$(ncalls)" = 0 ]'
run -- --resume-run trial-plain --total 100
t "queue: a resume takes the queue of the run, without the flag" '[ "$rc" = 0 ] && [ "$(rj .status)" = done ] && [ "$(rj ".score[0].queue")" = long ]'
t "queue: the folders with the made items and their answers are out of bounds" '[ "$(kept "forbidden | index(\"long-queue.\") != null")" = true ]'
# a run that was cut off before it had a state: the out folder knows its queue
sized queue-stateless
plan '{"calls": [{"take": 1}, {"end": "auth"}]}'
run VS_SIDES=plain -- --trial --total 100 --queue long
rm "$out/rec/trial-plain/state.json"
run -- --resume-run trial-plain --total 100
t "queue: a resume without a state takes the queue of the out folder, not the standard one" '! has "$o" "another" && ! has "$o" "another queue" && [ "$(jq -r .queue "$out/.long")" = long ]'
sized queue-score-limit
printf 'import runpy, time\ntime.sleep(3)\nrunpy.run_path("score.py", run_name="__main__")\n' > "$tk/slow.py"
conf score "python3 -B slow.py {run} --seed {seed} --queue {queue} --out {out}"
plan '{"calls": [{"take": 1}, {"end": "auth"}]}'
run VS_SIDES=plain VS_SCORE_LIMIT=1 -- --trial --total 100 --queue long
plan '{"calls": [{"take": 9}]}'
run -- --resume-run trial-plain --total 100
t "queue: a resume scores within the limit the run was started with, where the shell names none" '[ "$(rj .status)" = done ] && [ "$(rj ".score | length")" = 0 ]'
summary
