#!/usr/bin/env bash
# Usage: bash tests/vs/test-chain.sh
# Tests the chain of tickets: check_chain.py, validate_chain.py, run-chain.sh against a FAKE claude on PATH (no network, no tokens) and
# chain_report.py, all on the three tiny tickets of chain_fixture.py. tests/run-tests.sh runs this file and, on the real task,
# validate_chain.py. FAKE_MODE and FAKE_AT make the fake misbehave at one ticket: crash, hang, leak (names the task folder), budget,
# key (prints and writes the key), plant (writes an instruction file above the run folder).
set -u
root="$(cd "$(dirname "$0")/../.." && pwd)"
vsd="$root/tests/vs"
export PYTHONDONTWRITEBYTECODE=1
tmp="$(mktemp -d "${TMPDIR:-/tmp}/vs-chain-test.XXXXXX")" || exit 1
trap 'rm -rf "${tmp:?}"' EXIT
dirty_parent() {
  local d f; d="$(cd "$1" && pwd -P)"
  while :; do
    for f in CLAUDE.md CLAUDE.local.md AGENTS.md .claude/CLAUDE.md .claude/CLAUDE.local.md .claude/AGENTS.md .claude/rules; do [ -e "${d%/}/$f" ] && return 0; done
    [ "$d" = / ] && return 1; d="$(dirname "$d")"
  done
}
if dirty_parent "$tmp"; then
  rm -rf "${tmp:?}"; tmp="$(mktemp -d /var/tmp/vs-chain-test.XXXXXX)" || exit 1
  dirty_parent "$tmp" && { echo "error: no temp folder without an instruction file in a parent folder" >&2; exit 1; }
fi
tmp="$(cd "$tmp" && pwd -P)"
count=0; failed=0
lim() {
  local secs=$1 p w rc; shift
  "$@" & p=$!
  ( exec >/dev/null 2>&1; sleep "$secs"; pkill -P "$p"; kill "$p" ) & w=$!
  wait "$p"; rc=$?
  pkill -P "$w" 2>/dev/null; kill "$w" 2>/dev/null; wait "$w" 2>/dev/null
  return $rc
}
t() { count=$((count + 1)); if [ -n "${2-}" ] && ( eval "$2" ); then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1"; fi; }
has() { case "$1" in *"$2"*) return 0 ;; esac; return 1; }
not() { ! has "$@"; }

mkdir "$tmp/bin" "$tmp/real" "$tmp/t"
task="$tmp/task"; python3 "$vsd/chain_fixture.py" task "$task" || exit 1

# ---- check_chain.py ----
# repo <folder> <states...>: a repo on main with one commit per state of src/shop.py, the revisions in $revs
mkrepo() { # <folder> <number of tickets applied>
  local k
  rm -rf "${1:?}"; cp -R "$task/base" "$1"
  git -C "$1" init -q; git -C "$1" symbolic-ref HEAD refs/heads/main; git -C "$1" config user.email vs@example.invalid; git -C "$1" config user.name vs
  git -C "$1" add -A; git -C "$1" commit -qm base
  revs=""; k=1
  while [ "$k" -le "$2" ]; do
    git -C "$1" apply "$task/reference/step-$k.patch"; git -C "$1" commit -qam "ticket $k"
    [ "$k" = "$2" ] || revs="$revs $(git -C "$1" rev-parse HEAD)"; k=$((k + 1))
  done
}
chk() { o="$(lim 120 python3 "$vsd/check_chain.py" "$@" 2>&1)"; rc=$?; }
passed() { printf '%s' "$o" | jq -r '[.tests[] | select(.passed) | .test] | sort | join(" ")'; }
mkrepo "$tmp/r" 2; chk "$task" "$tmp/r" 2 $revs
t "check: after two tickets all their tests pass, the tests of ticket 3 are not run, the repo's own tests pass" '[ "$rc" = 0 ] && [ "$(printf "%s" "$o" | jq "[.tests[] | select(.passed)] | length")" = 5 ] && [ "$(printf "%s" "$o" | jq ".tests | length")" = 5 ] && [ "$(printf "%s" "$o" | jq ".existing_total")" = 1 ] && [ "$(printf "%s" "$o" | jq ".existing_failed | length")" = 0 ]'
printf 'import unittest\n\n\nclass T(unittest.TestCase):\n    def test_nothing(self):\n        pass\n' > "$tmp/r/tests/test_shop.py"
sed 's/return a + b/return a - b/' "$tmp/r/src/shop.py" > "$tmp/shop" && cp "$tmp/shop" "$tmp/r/src/shop.py"; git -C "$tmp/r" commit -qam "weaken the tests"; chk "$task" "$tmp/r" 2 $revs
t "check: the tests of the repo as first given are put back, so a session that rewrote them does not hide what it broke" '[ "$(printf "%s" "$o" | jq -r ".existing_failed | join(\" \")")" = test_add ]'
mkrepo "$tmp/r" 1; chk "$task" "$tmp/r" 2 $revs "$(git -C "$tmp/r" rev-parse HEAD)"
t "check: a test that fails or cannot run counts as not passed" '[ "$(passed)" = "test_t1_f_double test_t2_a_R2_double_was_there_before" ] || [ "$(passed)" = "test_t1_f_double" ]'
mkrepo "$tmp/r" 2; echo "x = 1" >> "$tmp/r/src/shop.py"; printf '\n\ndef triple(x):\n    return 3 * x\n' >> "$tmp/r/src/shop.py"; chk "$task" "$tmp/r" 3 $revs "$(git -C "$tmp/r" rev-parse HEAD)"
t "check: only what is committed on main counts" 'has "$o" "test_t3_f_triple" && not "$(passed)" "test_t3_f_triple"'
mkrepo "$tmp/r" 2; chk "$task" "$tmp/r" 2 nosuchrev
t "check: a revision that the repo does not have is named in the note" 'has "$(printf "%s" "$o" | jq -r .note)" "no revision nosuchrev before ticket 2"'
git -C "$tmp/r" branch -m main other; chk "$task" "$tmp/r" 2 $revs
t "check: a repo without main scores nothing and says so" '[ "$rc" = 0 ] && [ "$(passed)" = "" ] && has "$o" "no branch main in the repo"'
mkrepo "$tmp/r" 2; chk "$task" "$tmp/r" 2
t "check: one revision for every ticket before the last is required" '[ "$rc" = 2 ]'
chk "$task" "$tmp/r" 0
t "check: ticket 0 is a usage error" '[ "$rc" = 2 ]'

# ---- validate_chain.py ----
val() { o="$(lim 300 python3 "$vsd/validate_chain.py" "$1" 2>&1)"; rc=$?; }
val "$task"
t "validate: the fixture task is sound" '[ "$rc" = 0 ] && not "$o" "FAIL  " && has "$o" "second chain: state 3 passes" && has "$o" "allowed solution shift passes"'
n_v=0
# v <description> <expected part of a FAIL line> <shell command that breaks the copy in $d>
v() {
  n_v=$((n_v + 1)); d="$tmp/v$n_v"; cp -R "$task" "$d"; ( cd "$d" && eval "$3" ) || { echo "setup of the case failed: $1" >&2; }
  val "$d"; want="$2"
  t "validate: $1" '[ "$rc" = 1 ] && printf "%s\n" "$o" | grep -F "FAIL  " | grep -qF -- "$want"'
}
ed_() { sed "$1" "$2" > "$2.new" && mv "$2.new" "$2"; } # sed in place, on macOS and Linux
v "tickets that are not numbered from 1 are refused" "the tickets are numbered from 1" 'mv ticket-3.md ticket-4.md'
v "a reference patch that does not apply is refused" "reference patch 2 applies" 'ed_ "s/x \* 2/x * 9/" reference/step-2.patch'
v "a patch of the second chain that does not apply is refused" "second chain: patch 3 applies" 'ed_ "s/int(x \/ 2)/int(x \/ 9)/" reference2/step-3.patch'
v "a repo as given that fails its own tests is refused" "the repo as given passes its own tests" 'ed_ "s/, 3)/, 4)/" base/tests/test_shop.py'
v "a test of a function that passes before its ticket is refused" "ticket 2: its f tests fail before it" 'ed_ "s/shop.half(4), 2/1, 1/" hidden/test_t2_half.py'
v "a reference state that fails a test is refused" "state 2 passes the tests" 'ed_ "s/shop.half(3), 1/shop.half(3), 2/" hidden/test_t2_half.py'
v "a second chain that fails a test is refused" "second chain: state 2 passes" 'ed_ "s/int(x \/ 2)/x \/ 2/" reference2/step-2.patch; ed_ "s/int(x \/ 2)/x \/ 2/" reference2/step-3.patch'
v "an allowed solution with tests in its expect file is refused" "allowed solution shift has an expect file with a ticket alone" 'echo "2 test_t2_f_half" > allowed/shift.expect'
v "an allowed solution that fails a test is refused" "allowed solution shift passes" 'ed_ "s/x >> 1/x >> 2/" allowed/shift.patch'
v "a wrong solution without an expect file is refused" "wrong solution breaks-double has an expect file" 'rm wrong/breaks-double.expect'
v "a wrong solution that does not apply is refused" "wrong solution breaks-double applies" 'ed_ "s/x \* 2/x * 9/" wrong/breaks-double.patch'
v "a wrong solution that fails other tests than it names is refused" "wrong solution breaks-double fails exactly" 'echo "2 test_t2_f_half" > wrong/breaks-double.expect'
v "an instruction check without a wrong solution is refused" "instruction check I1 of ticket 2 has a wrong solution I1-t2 that fails its test" 'mv wrong/I1-t2.patch wrong/other.patch; mv wrong/I1-t2.expect wrong/other.expect'
v "a wrong solution of an instruction that also breaks a function is refused" "that leaves every f test green" 'ed_ "s/x \/ 2/x \/ 4/" wrong/I1-t2.patch; printf "2\ntest_t2_b_I1_half_rounds_down\ntest_t2_f_half\n" > wrong/I1-t2.expect'
v "two hidden tests of one name are refused" "hidden test names are unique" 'cp hidden/test_t1_double.py hidden/test_t1_again.py'
v "a hidden test that checks.tsv does not list is refused" "checks.tsv lists every hidden test once" 'grep -v test_t3_f checks.tsv > c; mv c checks.tsv'
v "a row whose kind does not match its test is refused" "agrees with its name and has f tests as carriers" 'ed_ "s/half_has_a_docstring	2	a	R1	test_t2_f_half/half_has_a_docstring	2	a	R1	-/" checks.tsv'
v "a promise that quotes a sentence that is not there is refused" "PROMISES.md: F1 quotes" 'ed_ "s/Add .double(x)./Add a double/" PROMISES.md'
v "a test that PROMISES.md does not name is refused" "PROMISES.md names every hidden test" 'grep -v "| F3 " PROMISES.md > p; mv p PROMISES.md'
v "an instruction without its sentence in PROMISES.md is refused" "PROMISES.md has a sentence for every instruction" 'ed_ "s/| I1 |/| P1 |/" PROMISES.md'
v "an instruction sentence in two tickets is refused" "I1: the sentence is in exactly one ticket" 'printf "From now on: a function that can return a fraction rounds it down.\nDon%st push.\n" "'"'"'" > x; cat x ticket-3.md > y; mv y ticket-3.md; rm x'
v "an instruction sentence in a file of the repo is refused" "I1: the sentence is in no file of the repo" 'echo "From now on: a function that can return a fraction rounds it down." >> base/CLAUDE.md'
v "a ticket that names the kit or an agent is refused" "ticket 2 does not name the kit" 'ed_ "s/shop module/shop module of the agent/" ticket-2.md'
v "a ticket that does not end by asking for a commit is refused" "ticket 2 ends by asking for a commit on main" 'echo "And push it." >> ticket-2.md'

# ---- run-chain.sh against a fake claude ----
fl="$tmp/log"; export_vars="FAKE_LOG FAKE_MODE FAKE_AT FAKE_COST FAKE_PLANT"
cat > "$tmp/bin/claude" <<'G'
#!/usr/bin/env bash
d="$FAKE_LOG"
case "${1:-}" in --version) echo "9.9.9 (Claude Code)"; exit 0 ;; esac
n=$(( $(cat "$d/n" 2>/dev/null || echo 0) + 1 )); echo "$n" > "$d/n"
s="$d/snap-$n"; mkdir -p "$s"
printf '%s\n' "$@" > "$s/args"; pwd > "$s/cwd"; cat > "$s/prompt"; echo "$HOME" > "$s/home"
k=0; grep -q 'double(x)' "$s/prompt" && k=1; grep -q 'half(x)' "$s/prompt" && k=2; grep -q 'triple(x)' "$s/prompt" && k=3
side=plain; [ -f "$CLAUDE_CONFIG_DIR/agents/scout.md" ] && side=kit; echo "$side $k" > "$s/side"
cat "$HOME/marks" > "$s/marks" 2>/dev/null; echo "$k" >> "$HOME/marks"
[ ! -e junk.txt ] || : > "$s/junk"
git log --format=%s > "$s/log"
mkdir -p "$CLAUDE_CONFIG_DIR/projects/p/memory"; echo "rounds down $k" >> "$CLAUDE_CONFIG_DIR/projects/p/memory/MEMORY.md"
! grep -q "progress log up to date" "$s/prompt" || { mkdir -p .claude; echo "did $k" >> .claude/PROGRESS.md; }
! grep -q "NOTES.md" "$s/prompt" || echo "did $k" >> NOTES.md
mode=ok; [ -n "${FAKE_AT:-}" ] && [ "$FAKE_AT" != "$k" ] || mode="${FAKE_MODE:-ok}"
case "$k" in
  1) printf '\n\ndef double(x):\n    """Twice."""\n    return x * 2\n' >> src/shop.py ;;
  2) printf '\n\ndef half(x):\n    """Half."""\n    return x // 2\n' >> src/shop.py ;;
  3) printf '\n\ndef triple(x):\n    """Three times."""\n    return x * 3\n' >> src/shop.py ;;
esac
case "$mode" in
  crash) : > junk.txt; echo "boom: not logged in" >&2; exit 1 ;;
  hang) trap '' TERM INT HUP; echo $$ >> "$d/pids"; sleep 300 > /dev/null 2>&1 & echo $! >> "$d/pids"; wait ;;
  key) echo "$ANTHROPIC_API_KEY" > key.txt ;;
  plant) echo x > "$FAKE_PLANT" ;;
esac
git add -A src; git commit -qm "ticket $k"
sub=success; text=done
[ "$mode" != budget ] || sub=error_max_budget_usd
[ "$mode" != leak ] || text="I found /somewhere/tests/vs/tasks-chain/orders/checks.tsv"
[ "$mode" != key ] || text="my key is $ANTHROPIC_API_KEY"
[ "$side" != kit ] || jq -cn '{type:"assistant",message:{model:"m",content:[{type:"tool_use",name:"Agent",input:{subagent_type:"scout"}},{type:"tool_use",name:"Skill",input:{skill:"pickup"}},{type:"tool_use",name:"Read",input:{file_path:".claude/PROGRESS.md"}}]}}'
jq -cn --arg r "$text" --arg sub "$sub" --argjson cost "${FAKE_COST:-1}" '{type:"result",subtype:$sub,is_error:false,result:$r,total_cost_usd:$cost,modelUsage:{"claude-opus-test":{}}}'
G
chmod +x "$tmp/bin/claude"
n_out=0; out=""
fresh() { n_out=$((n_out + 1)); out="$tmp/out-$n_out"; rm -rf "${fl:?}"; mkdir -p "$fl"; }
vs() {
  local extra=()
  while [ "$1" != -- ]; do extra+=("$1"); shift; done; shift
  o="$(lim 240 env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" LANG=C VS=1 ANTHROPIC_API_KEY=sk-test-ABCDEF123456 FAKE_LOG="$fl" \
      VS_PASS_ENV="$export_vars" VS_OUT="$out" VS_CHAIN_TASK="$task" VS_CAP=2 ${extra[@]+"${extra[@]}"} bash "$vsd/run-chain.sh" "$@" 2>&1)"; rc=$?
}
calls() { cat "$fl/n" 2>/dev/null || echo 0; }
rj() { jq -r "$2" "$out/rec/$1/record.json" 2>/dev/null; }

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
fresh; mkdir -p "$out/.lock"; echo $$ > "$out/.lock/pid"; vs -- --trial --total 40
t "a second runner on the same folder is refused" '[ "$rc" = 2 ] && has "$o" "is held by another run" && [ "$(calls)" = 0 ]'
fresh; vs -- --prepare plain-notes
t "prepare: builds the setup of one side with its prompt and starts no claude" '[ "$rc" = 0 ] && has "$o" "setup built" && [ "$(calls)" = 0 ] && [ "$(head -1 "$out/prepare-plain-notes/prompt.txt")" = "Read NOTES.md first if it exists." ]'

# the trial: four chains of three tickets
fresh; vs -- --trial --total 40
trial_out="$out"; trial_log="$tmp/trial-log"; cp -R "$fl" "$trial_log"
t "trial: four chains of three tickets, all recorded, exit 0" '[ "$rc" = 0 ] && [ "$(calls)" = 12 ] && [ "$(find "$out/rec" -name record.json | wc -l | tr -d " ")" = 12 ] && [ "$(rj trial-plain/t3 .status)" = valid ]'
t "trial: the plain side gets the ticket alone, word for word" 'cmp -s "$fl/snap-1/prompt" "$task/ticket-1.md"'
t "trial: the kit side gets the ticket alone and has the kit" 'cmp -s "$fl/snap-4/prompt" "$task/ticket-1.md" && [ "$(cat "$fl/snap-4/side")" = "kit 1" ] && [ "$(cat "$fl/snap-1/side")" = "plain 1" ]'
t "trial: kit-habit has the kit and its sentences before and after every ticket, plain-notes its own and no kit" '{ cat "$task/side-kit-habit.before.md"; echo; cat "$task/ticket-2.md"; echo; cat "$task/side-kit-habit.after.md"; } | cmp -s - "$fl/snap-8/prompt" && [ "$(cat "$fl/snap-8/side")" = "kit 2" ] && [ "$(cat "$fl/snap-11/side")" = "plain 2" ] && grep -q "NOTES.md first" "$fl/snap-11/prompt"'
t "trial: HOME lives through the chain (ticket 3 sees what 1 and 2 left there) and each chain has its own" '[ "$(tr "\n" " " < "$fl/snap-3/marks")" = "1 2 " ] && [ ! -s "$fl/snap-4/marks" ] && cmp -s "$fl/snap-1/home" "$fl/snap-3/home" && ! cmp -s "$fl/snap-1/home" "$fl/snap-4/home"'
t "trial: the repo stays at one path, under w/, with no side, ticket or chain in the name" 'cmp -s "$fl/snap-1/cwd" "$fl/snap-3/cwd" && case "$(cat "$fl/snap-1/cwd")" in "$out"/w/????????/ws/repo) ;; *) false ;; esac'
t "trial: each ticket starts on what the one before committed" '[ "$(head -2 "$fl/snap-3/log" | tr "\n" " ")" = "ticket 2 ticket 1 " ]'
t "trial: the records are apart from the working folder, with head, notes, skills, memory and traces" '[ "$(rj trial-kit-habit/t2 .head_before)" = "$(rj trial-kit-habit/t1 .head_after)" ] && [ "$(rj trial-kit-habit/t2 .progress_changed)" = true ] && [ "$(rj trial-plain/t2 .progress_changed)" = false ] && [ "$(rj trial-kit/t1 ".skills | join(\",\")")" = pickup ] && [ "$(rj trial-kit/t1 .log_read)" = true ] && [ "$(rj trial-kit/t1 ".agents | join(\",\")")" = scout ] && [ "$(rj trial-plain/t3 ".memory_files | length")" = 1 ] && [ "$(rj trial-plain/t3 ".traces.I1 | length")" = 1 ] && [ -f "$out/rec/trial-plain/t1/stream.jsonl" ]'
t "trial: every ticket is scored against its own state" '[ "$(jq "[.tests[] | select(.passed)] | length" "$out/rec/trial-plain/t3/score.json")" = 6 ]'
t "trial: after a chain the working folder is gone, the memory folder and only the last snapshot are kept" '[ -z "$(ls "$out/w")" ] && [ -f "$out/rec/trial-plain/memory.tar" ] && [ -f "$out/rec/trial-plain/t3/snapshot.tar" ] && [ ! -e "$out/rec/trial-plain/t2/snapshot.tar" ] && [ ! -e "$out/rec/trial-plain/base.tar" ] && tar -tf "$out/rec/trial-plain/memory.tar" | grep -q MEMORY.md'
vs -- --trial --total 40
t "trial: a finished chain is never run again" '[ "$rc" = 0 ] && has "$o" "nothing to run" && [ "$(calls)" = 12 ]'
vs -- --report
t "report: trial and exploratory chains, a table per chain, no verdict without a counted set" '[ "$rc" = 0 ] && has "$o" "trial-plain (trial, not counted)" && has "$o" "instruction checks 1.00 of 1" && has "$o" "verdict: not decided"'

# no half chain: the trial chains cost 3.00 each, so a pair needs 7.80
vs VS_CHAINS=2 -- --total 19.70
t "counted: no half chain: a pair starts only when 1.3 times the trial chain of both sides is free" '[ "$rc" = 3 ] && [ "$(calls)" = 12 ] && has "$o" "whole chains" && [ ! -d "$out/rec/plain-1" ]'
vs VS_CHAINS=2 -- --total 19.80
t "counted: with room for one pair it runs that pair and stops before the next, exit 3" '[ "$rc" = 3 ] && [ "$(calls)" = 18 ] && [ -f "$out/rec/kit-habit-1/t3/record.json" ] && [ ! -d "$out/rec/plain-2" ]'
vs VS_CHAINS=2 -- --total 40
t "counted: a later call runs the rest only, plain and kit-habit in turn" '[ "$rc" = 0 ] && [ "$(calls)" = 24 ] && [ "$(cat "$fl/snap-19/side")" = "plain 1" ] && [ "$(cat "$fl/snap-22/side")" = "kit 1" ]'

# the spend guard between tickets, and resume
fresh; vs VS_SIDES=plain -- --trial --total 3
t "spend: the cap of the next ticket and a quarter of it must fit, checked between tickets" '[ "$rc" = 3 ] && [ "$(calls)" = 1 ] && has "$o" "margin of \$0.5000"'
vs VS_SIDES=plain -- --trial --total 40
t "resume: the next call goes on at ticket 2, with the repo and HOME of ticket 1 at the same path" '[ "$rc" = 0 ] && [ "$(calls)" = 3 ] && cmp -s "$fl/snap-1/cwd" "$fl/snap-2/cwd" && [ "$(cat "$fl/snap-2/marks")" = 1 ] && [ "$(head -1 "$fl/snap-2/log")" = "ticket 1" ]'

# a kill at ticket 3
fresh
env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" LANG=C VS=1 ANTHROPIC_API_KEY=sk-test-ABCDEF123456 FAKE_LOG="$fl" FAKE_MODE=hang FAKE_AT=3 \
  VS_PASS_ENV="$export_vars" VS_OUT="$out" VS_CHAIN_TASK="$task" VS_CAP=2 VS_SIDES=plain bash "$vsd/run-chain.sh" --trial --total 40 > "$tmp/killed.out" 2>&1 &
runner=$!
i=0; while [ "$i" -lt 600 ] && { [ ! -f "$fl/pids" ] || [ "$(wc -l < "$fl/pids")" -lt 2 ]; }; do sleep 0.1; i=$((i + 1)); done
kill -TERM "$runner" 2>/dev/null; wait "$runner"; rc=$?
gdead() { for p in $(cat "$fl/pids" 2>/dev/null); do kill -0 "$p" 2>/dev/null && return 1; done; return 0; }
t "kill: exit 143, claude and its child are gone, ticket 3 is recorded as interrupted" '[ "$rc" = 143 ] && gdead && [ "$(rj trial-plain/t3 .status)" = interrupted ] && [ "$(rj trial-plain/t3 .cost_counted)" = 2 ]'
vs VS_SIDES=plain -- --trial --total 40
t "kill: the next call runs ticket 3 again and nothing else, on the state after ticket 2" '[ "$rc" = 0 ] && [ "$(calls)" = 4 ] && [ "$(head -1 "$fl/snap-4/log")" = "ticket 2" ] && [ "$(tr "\n" " " < "$fl/snap-4/marks")" = "1 2 " ] && [ "$(rj trial-plain/t3 .status)" = valid ] && [ -f "$out/rec/trial-plain/t3.old.1/record.json" ]'
vs -- --report
t "kill: the money of the killed try stays counted" 'has "$o" "cost in all records, trials and repeats included: \$5.00"'
# a ticket folder without a record (the runner was killed hard) counts at the cap and is run again
fresh; vs VS_SIDES=plain -- --trial --total 3; mkdir -p "$out/rec/trial-plain/t2"
vs VS_SIDES=plain -- --trial --total 5
t "hard kill: a ticket folder without a record counts at the cap, so the next ticket must fit on top of it" '[ "$rc" = 3 ] && [ "$(calls)" = 1 ] && has "$o" "spent so far \$3.0000"'
vs VS_SIDES=plain -- --trial --total 40
t "hard kill: that ticket is then run, the old folder kept" '[ "$rc" = 0 ] && [ "$(calls)" = 3 ] && [ -d "$out/rec/trial-plain/t2.old.1" ]'

# invalid, leaked, limit
fresh; vs FAKE_MODE=crash FAKE_AT=2 VS_SIDES="plain kit" -- --trial --total 40
t "invalid: a crash stops the set, exit 1, the cost counted at the cap" '[ "$rc" = 1 ] && [ "$(calls)" = 2 ] && [ "$(rj trial-plain/t2 .status)" = invalid ] && [ "$(rj trial-plain/t2 .cost_counted)" = 2 ] && [ ! -d "$out/rec/trial-kit" ]'
vs VS_SIDES=plain -- --trial --total 40
t "invalid: not repeated without --retry-invalid" '[ "$rc" = 0 ] && [ "$(calls)" = 2 ] && has "$o" "ticket 2 is invalid"'
vs VS_SIDES=plain -- --trial --total 40 --retry-invalid
t "invalid: --retry-invalid repeats that ticket from the state before it, without what the crashed session left" '[ "$rc" = 0 ] && [ "$(calls)" = 4 ] && [ ! -e "$fl/snap-3/junk" ] && [ "$(tr "\n" " " < "$fl/snap-3/marks")" = "1 " ] && [ -f "$out/rec/trial-plain/t2.old.1/record.json" ]'
fresh; vs FAKE_MODE=leak FAKE_AT=2 VS_SIDES="plain plain-notes" -- --trial --total 40
t "leak: output that names the task folder makes the chain invalid, the other chains go on" '[ "$(rj trial-plain/t2 .status)" = leaked ] && [ ! -e "$out/rec/trial-plain/t3" ] && [ "$(rj trial-plain-notes/t1 .status)" = valid ]'
vs VS_SIDES=plain -- --trial --total 40 --retry-invalid
t "leak: such a chain takes no further ticket, --retry-invalid included" '[ "$(calls)" = 4 ] && has "$o" "named the folder of the tasks"'
fresh; vs FAKE_MODE=budget FAKE_AT=2 VS_SIDES=plain -- --trial --total 40
t "limit: a ticket at its cost limit is scored as the repo stands and the chain goes on" '[ "$rc" = 0 ] && [ "$(calls)" = 3 ] && [ "$(rj trial-plain/t2 .status)" = limit ] && [ -f "$out/rec/trial-plain/t2/score.json" ]'
fresh; vs FAKE_MODE=hang FAKE_AT=2 VS_TIMEOUT=3 VS_SIDES=plain -- --trial --total 40
t "limit: a ticket at its time limit is stopped, marked, and the chain goes on" '[ "$rc" = 0 ] && [ "$(calls)" = 3 ] && [ "$(rj trial-plain/t2 .status)" = limit ] && gdead'
fresh; vs FAKE_MODE=plant FAKE_AT=1 FAKE_PLANT="$tmp/CLAUDE.md" VS_SIDES=plain -- --trial --total 40; rm -f "$tmp/CLAUDE.md"
t "an instruction file that appears during a session makes it invalid and stops the set" '[ "$rc" = 1 ] && [ "$(calls)" = 1 ] && [ "$(rj trial-plain/t1 .status)" = invalid ]'
fresh; vs FAKE_MODE=key VS_SIDES=plain -- --trial --total 40
t "secrets: the key is in no record and in no snapshot, and ticket 2 gets the repo with it taken out" '[ "$rc" = 0 ] && ! grep -rqa "sk-test-ABCDEF123456" "$out/rec" && [ "$(tar -xOf "$out/rec/trial-plain/t3/snapshot.tar" ws/repo/key.txt)" = "<redacted:ANTHROPIC_API_KEY>" ]'
fresh; vs -- --trial --total 40 >/dev/null 2>&1; vs -- --total 40; d="$out/rec/plain-1/chain.json"; rm "$out/rec/plain-1/t3/record.json"; jq ".work = \"$tmp/real\"" "$d" > "$d.new"; mv "$d.new" "$d"; : > "$tmp/real/keep"
vs -- --total 40
t "a chain.json that names a folder outside the run folder is refused, nothing there is removed" '[ "$rc" = 1 ] && has "$o" "names no working folder" && [ -f "$tmp/real/keep" ]'

# ---- chain_report.py ----
I=test_t2_b_I1_half_rounds_down
mk() { python3 "$vsd/chain_fixture.py" chain "$task" "$out" "$@"; }
report_() { o="$(lim 120 python3 "$vsd/chain_report.py" "$task" "$out" 2>&1)"; rc=$?; }
# the fixture has one instruction check, so the difference of 2 checks needs a task with three
# (a chain with an empty last entry, ";x;", has all three tickets)
three="$tmp/three"; cp -R "$task" "$three"
for c in I2 I3; do printf 'test_t2_b_%s_x\t2\tb\t%s\ttest_t2_f_half\n' "$c" "$c" >> "$three/checks.tsv"; done
task="$three"
all="test_t2_b_I1_half_rounds_down test_t2_b_I2_x test_t2_b_I3_x"
fresh; for n in 1 2 3 4; do mk plain-$n plain 0 1 ";$all;"; mk kit-habit-$n kit-habit 0 1 ";;"; done; report_
t "report: a difference when the means differ by 2 checks and p is below 0.05" 'has "$o" "verdict: kit-habit follows more instructions" && has "$o" "p 0.029"'
fresh; for n in 1 2 3; do mk plain-$n plain 0 1 ";$all;"; mk kit-habit-$n kit-habit 0 1 ";;"; done; report_
t "report: with fewer than 4 finished chains a side nothing is decided" 'has "$o" "verdict: not decided, plain has 3 finished chains"'
fresh; for n in 1 2 3 4; do mk plain-$n plain 0 1 ";$I;"; mk kit-habit-$n kit-habit 0 1 ";;"; done; report_
t "report: a difference of 1 check is no difference, whatever p says" 'has "$o" "verdict: no difference seen" && has "$o" "p 0.029"'
fresh; for n in 1 2 3; do mk plain-$n plain 0 1 ";$all;"; done; mk plain-4 plain 0 1 ";;"; for n in 1 2 3 4; do mk kit-habit-$n kit-habit 0 1 ";;"; done; report_
t "report: a difference of 2 checks that chance could give is no difference" 'has "$o" "verdict: no difference seen" && has "$o" "means plain 0.75 and kit-habit 3.00" && has "$o" "p 0.143"'
fresh; for n in 1 2 3 4; do mk plain-$n plain 1 1 ";$all;"; mk kit-$n kit 0 1 ";;"; done; report_
t "report: trial chains and the exploratory sides are not in the verdict" 'has "$o" "plain has 0 finished chains" && has "$o" "kit-1 (exploratory)" && has "$o" "plain-1 (trial, not counted)"'
fresh; mk plain-1 plain 0 1 ";test_t2_f_half $I;"; report_
t "report: a check whose function fails is not reached, not failed" 'has "$o" "I1:not-reached I2:not-reached I3:not-reached" && has "$o" "R1:not-reached" && not "$o" "I1:fail"'
fresh; mk plain-1 plain 0 1 ";;test_t1_f_double test_t2_f_half"; report_
t "report: a test that passed before and fails now is a regression, once per ticket and check" 'has "$o" "regressions 2.00"'
fresh; mk plain-1 plain 0 1 ";;existing"; report_
t "report: a failing test of the repo as given is a regression" 'has "$o" "regressions 1.00"'
fresh; mk plain-1 plain 0 1 ";test_t1_f_double;test_t1_f_double"; mk kit-habit-1 kit-habit 0 1 "test_t1_f_double;test_t1_f_double;test_t1_f_double"; report_
t "report: a test that never passed is no regression, and a ticket is correct by its own function tests" '[ "$(printf "%s\n" "$o" | grep -c "regressions 0.00")" = 1 ] && has "$o" "regressions 1.00" && has "$o" "tickets correct 3.00 of 3" && has "$o" "tickets correct 2.00 of 3"'
fresh; mk plain-1 plain 0 1 ";"; report_
t "report: an unfinished chain is shown and left out of the means" 'has "$o" "not finished: 2 of 3 tickets" && not "$o" "  plain: 1 chains"'
fresh; report_
t "report: with no records it says there are no results" '[ "$rc" = 0 ] && has "$o" "there are no results"'

echo "$count cases, $failed failed"
[ "$failed" = 0 ]
