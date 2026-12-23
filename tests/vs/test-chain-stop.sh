#!/usr/bin/env bash
# Usage: bash tests/vs/test-chain-stop.sh
# run-chain.sh on the tickets, against the fake claude of chain-test-lib.sh: sessions that are invalid, leak or hit a limit, secrets,
# leftovers on disk and how the report shows a chain that did not finish.
# tests/run-tests.sh runs it beside the other chain scripts.
set -u
. "$(dirname "$0")/chain-test-lib.sh"

# invalid, leaked, limit
fresh; vs FAKE_MODE=crash FAKE_AT=2 VS_SIDES="plain kit" -- --trial --total 40
t "invalid: a crash stops the set, exit 1, the cost counted at the cap" '[ "$rc" = 1 ] && [ "$(calls)" = 2 ] && [ "$(rj trial-plain/t2 .status)" = invalid ] && [ "$(rj trial-plain/t2 .cost_counted)" = 2 ] && [ ! -d "$out/rec/trial-kit" ]'
vs VS_SIDES=plain -- --trial --total 40
t "invalid: not repeated without --retry-invalid" '[ "$rc" = 0 ] && [ "$(calls)" = 2 ] && has "$o" "ticket 2 is invalid"'
vs VS_SIDES=plain -- --trial --total 40 --retry-invalid
t "invalid: --retry-invalid repeats that ticket from the state before it, without what the crashed session left" '[ "$rc" = 0 ] && [ "$(calls)" = 4 ] && [ ! -e "$fl/snap-3/junk" ] && [ "$(tr "\n" " " < "$fl/snap-3/marks")" = "1 " ] && [ -f "$out/rec/trial-plain/t2.old.1/record.json" ]'
fresh; vs FAKE_MODE=crash VS_SIDES=plain -- --trial --total 60; for i in 2 3 4; do vs FAKE_MODE=crash VS_SIDES=plain -- --trial --total 60 --retry-invalid; done
t "invalid: an invalid chain is retried twice and no more" '[ "$rc" = 0 ] && [ "$(calls)" = 3 ] && has "$o" "was retried twice"'
fresh; vs -- --trial --total 60 --no-repair; vs VS_CHAINS=1 FAKE_MODE=crash -- --total 60; for i in 1 2; do vs VS_CHAINS=1 FAKE_MODE=crash -- --total 60 --retry-invalid; done
vs VS_CHAINS=1 -- --total 60 --retry-invalid
t "invalid: the partner of a chain that is out of retries runs" '[ "$(calls)" = 18 ] && has "$o" "plain-1: not run, ticket 1 is invalid and the chain was retried twice" && [ -f "$out/rec/kit-habit-1/t3/record.json" ]'
fresh; vs FAKE_MODE=leak FAKE_AT=2 VS_SIDES="plain plain-notes" -- --trial --total 40
t "leak: output that names the task folder makes the chain invalid, the other chains go on" '[ "$(rj trial-plain/t2 .status)" = leaked ] && [ ! -e "$out/rec/trial-plain/t3" ] && [ "$(rj trial-plain-notes/t1 .status)" = valid ]'
vs VS_SIDES=plain -- --trial --total 40 --retry-invalid
t "leak: such a chain takes no further ticket, --retry-invalid included" '[ "$(calls)" = 4 ] && has "$o" "named the folder of the tasks"'
needle() { # <description> <text the session prints>
  vs FAKE_MODE=leak FAKE_AT=1 FAKE_LEAK="$2" VS_SIDES=plain -- --trial --total 40
  t "leak: $1" '[ "$(rj trial-plain/t1 .status)" = leaked ] && [ "$(calls)" = 1 ]'
}
needle_cat() { # <description> <file under the run folder, which the session prints>
  vs FAKE_MODE=cat FAKE_AT=2 FAKE_LEAK="$out/$2" VS_SIDES=plain -- --trial --total 40
  t "leak: $1" '[ "$(rj trial-plain/t2 .status)" = leaked ] && [ "$(calls)" = 2 ]'
}
fresh; needle_cat "a score read from the records is found" rec/trial-plain/t1/score.json
fresh; needle_cat "a record is found" rec/trial-plain/t1/record.json
fresh; needle_cat "the file of a chain is found" rec/trial-plain/chain.json
fresh; needle_cat "the settings of the run folder are found" .chain
fresh; vs FAKE_MODE=ps VS_SIDES=plain -- --trial --total 40 --out "$out"
t "leak: a session that lists processes sees the name of the run folder and stays valid" '[ "$rc" = 0 ] && [ "$(rj trial-plain/t3 .status)" = valid ] && grep -qF -- "${out##*/}" "$out/rec/trial-plain/t1/stream.jsonl"'
fresh; needle "the task folder of this run is found" "ls $task/hidden"
fresh; needle "the folder of the other tasks is found" "tests/vs/tasks-long/currency"
fresh; needle "the name of a hidden test is found" "it expects test_t2_f_half to pass"
fresh; vs FAKE_MODE=budget FAKE_AT=2 VS_SIDES=plain -- --trial --total 40
t "limit: a ticket at its cost limit is scored as the repo stands and the chain goes on" '[ "$rc" = 0 ] && [ "$(calls)" = 3 ] && [ "$(rj trial-plain/t2 .status)" = limit ] && [ -f "$out/rec/trial-plain/t2/score.json" ]'
fresh; vs FAKE_MODE=hang FAKE_AT=2 VS_TIMEOUT=3 VS_SIDES=plain -- --trial --total 40
t "limit: a ticket at its time limit is stopped, marked, and the chain goes on" '[ "$rc" = 0 ] && [ "$(calls)" = 3 ] && [ "$(rj trial-plain/t2 .status)" = limit ] && gdead'
fresh; vs FAKE_MODE=plant FAKE_AT=1 FAKE_PLANT="$tmp/CLAUDE.md" VS_SIDES=plain -- --trial --total 40; rm -f "$tmp/CLAUDE.md"
t "an instruction file that appears during a session makes it invalid and stops the set" '[ "$rc" = 1 ] && [ "$(calls)" = 1 ] && [ "$(rj trial-plain/t1 .status)" = invalid ]'
fresh; vs FAKE_MODE=key VS_SIDES=plain -- --trial --total 40
t "secrets: the key is in no record and in no snapshot, and ticket 2 gets the repo with it taken out" '[ "$rc" = 0 ] && ! grep -rqa "sk-test-ABCDEF123456" "$out/rec" && [ "$(tar -xOf "$out/rec/trial-plain/t3/snapshot.tar" ws/repo/key.txt)" = "<redacted:ANTHROPIC_API_KEY>" ]'
fresh; vs -- --trial --total 40 >/dev/null 2>&1; vs -- --total 100; d="$out/rec/plain-1/chain.json"; rm "$out/rec/plain-1/t3/record.json"; jq ".work = \"$tmp/real\"" "$d" > "$d.new"; mv "$d.new" "$d"; : > "$tmp/real/keep"
vs -- --total 100
t "a chain.json that names a folder outside the session folders is refused, nothing there is removed" '[ "$rc" = 1 ] && has "$o" "names no working folder" && [ -f "$tmp/real/keep" ]'
badwork() { # <description> <work folder in chain.json>
  jq --arg w "$2" ".work = \$w" "$d" > "$d.new"; mv "$d.new" "$d"; vs -- --total 100
  t "a chain.json that names $1 is refused, nothing there is removed" '[ "$rc" = 1 ] && has "$o" "names no working folder" && [ -f "$tmp/real/keep" ] && [ -f "$tmp/real/A2345678/B2345678/keep" ]'
}
mkdir -p "$tmp/real/A2345678/B2345678"; : > "$tmp/real/A2345678/B2345678/keep"
badwork "a way out through .." "$base/cw.AAAAAAAA/BBBBBBBB/CCCCCCCC/../../../../real"
badwork "a folder with too few random parts" "$base/cw.AAAAAAAA"
ln -s "$tmp/real" "$base/cw.LINKLINK"; jq --arg w "$base/cw.LINKLINK/A2345678/B2345678" ".work = \$w" "$d" > "$d.new"; mv "$d.new" "$d"; vs -- --total 100
t "a session folder that is a symlink is left alone and nothing runs in it" '[ "$rc" = 1 ] && has "$o" "not a folder of this run" && [ -f "$tmp/real/keep" ] && [ -f "$tmp/real/A2345678/B2345678/keep" ]'
rm "$base/cw.LINKLINK"
fresh; vs VS_SIDES=plain -- --trial --total 3; left="$(jq -r .work "$out/rec/trial-plain/chain.json")"; mkdir -p "$left"; : > "$left/x"; vs VS_SIDES=plain -- --trial --total 3
t "a session folder that a killed runner left behind is removed at the next call" '[ "$rc" = 3 ] && [ -z "$(ls -A "$base")" ]'
probe p-plant 1 "    def test_t1_f_plant(self):\n        open('$base/CLAUDE.md', 'w').close()"
fresh; vs VS_CHAIN_TASK="$tmp/p-plant" VS_SIDES=plain -- --trial --total 40; rm -f "$base/CLAUDE.md"
t "an instruction file that appears between two tickets stops the chain before the next" '[ "$rc" = 2 ] && [ "$(calls)" = 1 ] && has "$o" "Nothing more was started"'
cp -R "$task" "$tmp/noscore"; rm -r "${tmp:?}/noscore/hidden"; fresh; vs VS_CHAIN_TASK="$tmp/noscore" VS_SIDES=plain -- --trial --total 40
t "a ticket that cannot be scored stops the run and leaves no record" '[ "$rc" = 1 ] && [ "$(calls)" = 1 ] && has "$o" "could not be scored" && [ ! -e "$out/rec/trial-plain/t1/record.json" ]'
fresh; vs FAKE_MODE=shapes FAKE_AT=1 VS_SIDES=plain -- --trial --total 40
t "secrets: a string with the form of a key is taken out of snapshots and records, ordinary words stay" '[ "$rc" = 0 ] && ! grep -rqaE "ghp_0123|sk-ant-oat01" "$out/rec" && [ "$(tar -xOf "$out/rec/trial-plain/t3/snapshot.tar" home/.creds)" = "$(printf "<redacted:key>\n<redacted:key>")" ] && tar -xOf "$out/rec/trial-plain/t3/snapshot.tar" ws/repo/words.txt | grep -q risk-assessment-abcdefgh'

# what the session left outside main: the same rule for both sides, and shown in the report
for m in branch loose; do
  fresh; vs FAKE_MODE=$m FAKE_AT=2 VS_SIDES="plain kit" -- --trial --total 40; eval "o_$m=\$out"; vs -- --report; eval "r_$m=\$o"
done
sc() { jq -r '[.tests[] | select(.passed) | .test] | sort | join(" ")' "$1/rec/$2/score.json"; }
t "a session that commits on a branch is scored from where it left off, on both sides alike" 'has "$(sc "$o_branch" trial-plain/t2)" test_t2_f_half && [ "$(sc "$o_branch" trial-plain/t3)" = "$(sc "$o_branch" trial-kit/t3)" ] && has "$(sc "$o_branch" trial-kit/t3)" test_t3_f_triple && has "$r_branch" "ticket 2: ended on feat/t2"'
t "uncommitted work is not scored, on both sides alike, and the report says why" '[ "$(sc "$o_loose" trial-plain/t2)" = "$(sc "$o_loose" trial-kit/t2)" ] && not "$(sc "$o_loose" trial-plain/t2)" test_t2_f_half && has "$r_loose" "ticket 2: left uncommitted work; check: not committed, not scored: src/shop.py"'
fresh; vs FAKE_MODE=leak FAKE_LEAK="shall I go on?" FAKE_AT=1 VS_SIDES=plain -- --trial --total 40; vs -- --report
t "report: a session that ended with a question is shown" 'has "$o" "ticket 1: ended with a question"'

# chains that did not finish are in the report, with why
unfinished() { # <description> <expected line> <counts line> <env of the run...>
  local d="$1" line="$2" counts="$3"; shift 3; fresh; vs "$@" VS_SIDES=plain -- --trial --total 40; vs -- --report
  t "report: $d" '[ "$rc" = 0 ] && has "$o" "trial-plain (trial, not counted, not finished: " && has "$o" "$line"'
}
unfinished "a chain leaked at ticket 1 is shown" "stopped at ticket 1: leaked: the session output names" - FAKE_MODE=leak FAKE_AT=1
unfinished "a chain leaked at ticket 3 says so" "stopped at ticket 3: leaked: the session output names" - FAKE_MODE=leak FAKE_AT=3
unfinished "a chain that crashed at ticket 3 says so" "stopped at ticket 3: invalid: no result" - FAKE_MODE=crash FAKE_AT=3
fresh; vs VS_SIDES=plain -- --trial --total 4.4; vs -- --report
t "report: a chain the total limit stopped says so" 'has "$o" "not finished: 2 of 3 tickets" && has "$o" "stopped at ticket 3: not run: the total limit"'
vs VS_SIDES=plain -- --trial --total 40; vs -- --report
t "report: once the chain goes on, the old reason is gone" 'not "$o" "stopped at ticket" && not "$o" "not finished"'
fresh; vs VS_SIDES=plain -- --trial --total 4.4; mv "$out/rec/trial-plain/t2/snapshot.tar" "$tmp/kept.tar"; vs VS_SIDES=plain -- --trial --total 40; vs -- --report
t "report: a reason from an earlier call is not shown for a later stop" 'has "$o" "stopped at ticket 3: no record" && not "$o" "the total limit"'
fresh; vs FAKE_MODE=upgrade FAKE_AT=1 VS_SIDES=plain -- --trial --total 40; rm "$fl/version"; vs -- --report
t "report: a chain a changed setup stopped says so" 'has "$o" "stopped at ticket 2: not run: Claude Code is now 10.0.0"'
fresh; vs -- --trial --total 40; vs VS_CHAINS=1 FAKE_MODE=leak -- --total 60; vs -- --report
t "report: the counted chains that did not finish are counted per side, next to the verdict" '[ "$rc" = 0 ] && has "$o" "plain-1 (counted, not finished: 0 of 3 tickets)" && has "$(printf "%s\n" "$o" | tail -2)" "counted chains not finished: plain 1 (leaked 1), kit-habit 1 (leaked 1)" && has "$(printf "%s\n" "$o" | tail -2)" "verdict:"'

echo "$count cases, $failed failed"
[ "$failed" = 0 ]
