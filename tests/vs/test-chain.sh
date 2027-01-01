#!/usr/bin/env bash
# Usage: bash tests/vs/test-chain.sh
# Tests the chain of tickets: check_chain.py, validate_chain.py, run-chain.sh against a FAKE claude on PATH (no network, no tokens) and
# chain_report.py, all on the three tiny tickets of chain_fixture.py. tests/run-tests.sh runs this file and, on the real task,
# validate_chain.py. FAKE_MODE and FAKE_AT make the fake misbehave at one ticket: crash, hang, leak (names the task folder), budget,
# key (prints and writes the key), shapes (writes strings that have the form of a key), plant (writes an instruction file above the
# run folder), branch (commits on a branch of its own), loose (commits nothing), ps (prints the command lines of the processes above
# it), cat (prints the file FAKE_LEAK names), edit (changes the file FAKE_PLANT of the checkout), commit (commits in the repo
# FAKE_PLANT), upgrade (another version from then on), cut (a key where the error line is cut short). FAKE_LEAK is the text that
# mode leak prints.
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
t "check: only what is committed counts" 'has "$o" "test_t3_f_triple" && not "$(passed)" "test_t3_f_triple"'
mkrepo "$tmp/r" 2; chk "$task" "$tmp/r" 2 nosuchrev
t "check: a revision that the repo does not have is named in the note" 'has "$(printf "%s" "$o" | jq -r .note)" "no revision nosuchrev before ticket 2"'
note() { printf '%s' "$o" | jq -r .note; }
git -C "$tmp/r" checkout -qb feat/x; git -C "$tmp/r" branch -qf main HEAD~2; chk "$task" "$tmp/r" 2 $revs
t "check: the tip the session left is scored, on a branch of its own too, and nothing is noted about it" '[ "$(passed | wc -w | tr -d " ")" = 5 ] && [ "$(note)" = "" ]'
mkrepo "$tmp/r" 1; git -C "$tmp/r" checkout -qb feat/y; git -C "$tmp/r" apply "$task/reference/step-2.patch"; git -C "$tmp/r" commit -qam two; git -C "$tmp/r" checkout -q main; chk "$task" "$tmp/r" 2 $revs "$(git -C "$tmp/r" rev-parse HEAD)"
t "check: commits on a branch that is not part of HEAD are not scored, and the note names the branch" 'not "$(passed)" "test_t2_f_half" && has "$(note)" "commits that are not in HEAD, not scored: feat/y"'
mkrepo "$tmp/r" 1; git -C "$tmp/r" apply "$task/reference/step-2.patch"; mkdir -p "$tmp/r/src/__pycache__"; : > "$tmp/r/src/__pycache__/x.pyc"; chk "$task" "$tmp/r" 2 "$(git -C "$tmp/r" rev-parse HEAD)"
t "check: uncommitted work is not scored, and the note names the files" 'not "$(passed)" "test_t2_f_half" && has "$(note)" "not committed, not scored: src/shop.py" && not "$(note)" "pycache"'
# hidden tests that probe the checker itself
probe() { # <name> <ticket> <python body of a test> : a copy of the task with one more test in test_t<ticket>_*.py
  local d="$tmp/$1"; cp -R "$task" "$d"
  printf '\n\nclass P%s(unittest.TestCase):\n%b\n' "${1#p-}" "$3" >> "$d"/hidden/test_t$2_*.py
  printf '%s\t%s\tf\t-\t-\n' "$(printf '%s' "$3" | sed -n 's/.*def \(test_[a-zA-Z0-9_]*\).*/\1/p' | head -1)" "$2" >> "$d/checks.tsv"
}
ok_of() { printf '%s' "$o" | jq -r --arg n "$1" '[.tests[] | select(.test == $n) | .passed] | map(tostring) | join(" ")'; }
mkrepo "$tmp/r" 2
probe p-fresh 1 '    def test_t1_f_leaves(self):\n        open(os.path.join(os.environ["VS_REPO"], "left"), "w").close()'
printf '\n\nclass Q(unittest.TestCase):\n    def test_t2_f_clean(self):\n        self.assertFalse(os.path.exists(os.path.join(os.environ["VS_REPO"], "left")))\n' >> "$tmp/p-fresh/hidden/test_t2_half.py"
printf 'test_t2_f_clean\t2\tf\t-\t-\n' >> "$tmp/p-fresh/checks.tsv"
chk "$tmp/p-fresh" "$tmp/r" 2 $revs
t "check: each ticket's tests get a fresh copy of the tree" '[ "$(ok_of test_t2_f_clean)" = true ]'
probe p-both 1 '    def test_t1_f_double(self):\n        self.fail("the other one")'
chk "$tmp/p-both" "$tmp/r" 2 $revs
t "check: a name that passed once and failed once did not pass" '[ "$(ok_of test_t1_f_double)" = "false false" ]'
probe p-slow 1 '    def test_t1_f_slow(self):\n        import time\n        time.sleep(60)'
VS_CHECK_LIMIT=2; export VS_CHECK_LIMIT; s=$SECONDS; chk "$tmp/p-slow" "$tmp/r" 1; unset VS_CHECK_LIMIT
t "check: a run of tests past its time limit is stopped and noted" '[ "$rc" = 0 ] && has "$(note)" "timeout after 2s" && [ $((SECONDS - s)) -lt 40 ]'
chk --only "$task" "$tmp/r" 2 $revs
t "check: --only runs the tests of ticket k alone, and the repo's own" '[ "$(printf "%s" "$o" | jq ".tests | length")" = 4 ] && [ "$(printf "%s" "$o" | jq ".existing_total")" = 1 ]'
mkrepo "$tmp/r" 2; chk "$task" "$tmp/r" 2
t "check: one revision for every ticket before the last is required" '[ "$rc" = 2 ]'
chk "$task" "$tmp/r" 0
t "check: ticket 0 is a usage error" '[ "$rc" = 2 ]'

mkrepo "$tmp/r" 2; ln -s /nonexistent/nowhere "$tmp/r/gone"; git -C "$tmp/r" add gone; git -C "$tmp/r" commit -qm link; chk "$task" "$tmp/r" 2 $revs
t "check: a committed symlink that points nowhere is scored and noted" '[ "$rc" = 0 ] && [ "$(passed | wc -w | tr -d " ")" = 5 ] && has "$(note)" "committed symlinks: gone"'
mkrepo "$tmp/r" 2
probe p-bytes 1 '    def test_t1_f_bytes(self):\n        os.write(1, bytes([255, 254, 10]))'
chk "$tmp/p-bytes" "$tmp/r" 2 $revs
t "check: output that is not UTF-8 is scored and noted" '[ "$rc" = 0 ] && [ "$(ok_of test_t1_f_bytes)" = true ] && has "$(note)" "not UTF-8"'
probe p-last 1 '    def test_t1_f_last(self):\n        import atexit\n        atexit.register(print, "{}")'
chk "$tmp/p-last" "$tmp/r" 2 $revs
t "check: a line printed at exit is not taken for the result, and is noted" '[ "$rc" = 0 ] && [ "$(ok_of test_t1_f_last)" = true ] && has "$(note)" "printed after the result"'
probe p-exit 1 '    def test_t1_f_exit(self):\n        print("{}", flush=True)\n        os._exit(0)'
chk "$tmp/p-exit" "$tmp/r" 1
t "check: a run that ends without a result fails its tests and is noted" '[ "$rc" = 0 ] && [ "$(ok_of test_t1_f_exit)" = false ] && has "$(note)" "gave no result"'

# ---- validate_chain.py ----
val() { o="$(lim 300 python3 "$vsd/validate_chain.py" "$1" 2>&1)"; rc=$?; }
val "$task"
t "validate: the fixture task is sound" '[ "$rc" = 0 ] && not "$o" "FAIL  " && has "$o" "second chain: state 3 passes" && has "$o" "allowed solution shift passes"'
n_v=0; v_names=(); v_wants=()
# v <description> <expected part of a FAIL line> <shell command that breaks the copy in $d>; run_v runs them, four at a time
v() {
  n_v=$((n_v + 1)); d="$tmp/v$n_v"; cp -R "$task" "$d"; ( cd "$d" && eval "$3" ) || { echo "setup of the case failed: $1" >&2; }
  v_names[$n_v]="$1"; v_wants[$n_v]="$2"
}
run_v() {
  local i=1 running=0
  while [ "$i" -le "$n_v" ]; do
    ( val "$tmp/v$i"; printf '%s\n' "$o" > "$tmp/v$i.out"; echo "$rc" > "$tmp/v$i.rc" ) &
    i=$((i + 1)); running=$((running + 1)); [ "$running" -lt 4 ] || { wait; running=0; }
  done
  wait; i=1
  while [ "$i" -le "$n_v" ]; do
    rc="$(cat "$tmp/v$i.rc")"; o="$(cat "$tmp/v$i.out")"; want="${v_wants[$i]}"
    t "validate: ${v_names[$i]}" '[ "$rc" = 1 ] && printf "%s\n" "$o" | grep -F "FAIL  " | grep -qF -- "$want"'
    i=$((i + 1))
  done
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
run_v

# The inner time limits of a slow runner (one scoring job of validate_chain.py, one run of tests in check_chain.py) are named as a
# time limit, without a traceback. Both are made to hit at once here: a scoring limit of 0.01 seconds, and VS_CHECK_LIMIT=0.
cat > "$tmp/vscore.py" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
import validate_chain as v
if sys.argv[4]:
    v.SCORE_LIMIT = float(sys.argv[4])
r = v.score(sys.argv[2], sys.argv[3], 1, [])
print("failed: " + " ".join(sorted(v.failed(r))) + ".")
PY
mkrepo "$tmp/r" 1; mkdir "$tmp/vscore"
o="$(lim 60 env TMPDIR="$tmp/vscore" PYTHONDONTWRITEBYTECODE=1 python3 "$tmp/vscore.py" "$vsd" "$task" "$tmp/r" 0.01 2>&1)"; rc=$?
t "validate: a scoring job over its limit is reported as a time limit, and its result fails" '[ "$rc" = 0 ] && has "$o" "TIME  time limit: check_chain.py for ticket 1 of r cut off after 0.01 s" && has "$o" "failed: <time limit>." && not "$o" Traceback'
o="$(lim 60 env TMPDIR="$tmp/vscore" VS_CHECK_LIMIT=0 PYTHONDONTWRITEBYTECODE=1 python3 "$tmp/vscore.py" "$vsd" "$task" "$tmp/r" "" 2>&1)"; rc=$?
t "validate: a run of tests over its limit is reported as a time limit" '[ "$rc" = 0 ] && has "$o" "TIME  time limit: a run of tests in check_chain.py for ticket 1 of r was cut off" && has "$o" "<timeout after 0s>" && not "$o" Traceback'
o="$(lim 60 env TMPDIR="$tmp/vscore" PYTHONDONTWRITEBYTECODE=1 python3 "$tmp/vscore.py" "$vsd" "$task" "$tmp/r" "" 2>&1)"; rc=$?
t "validate: a scoring job within its limits names no time limit" '[ "$rc" = 0 ] && has "$o" "failed: ." && not "$o" "TIME  "'

# The scoring jobs print TIME lines while the report prints: each line goes out in one write, or one line lands inside another.
cat > "$tmp/vwrite.py" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
import validate_chain as v
class Out:
    writes = []
    def write(self, text):
        self.writes.append(text)
    def flush(self):
        pass
out, sys.stdout = sys.stdout, Out()
v.report(True, "one")
v.report(False, "two", "why")
v.time_line("three")
writes, sys.stdout = sys.stdout.writes, out
print(repr(writes))
PY
o="$(lim 60 env PYTHONDONTWRITEBYTECODE=1 python3 "$tmp/vwrite.py" "$vsd" 2>&1)"; rc=$?
t "validate: every report line is one write, its newline included" '[ "$rc" = 0 ] && has "$o" "ok    one\\n" && has "$o" "FAIL  two: why\\n" && has "$o" "TIME  three\\n" && [ "$(printf "%s" "$o" | grep -o ", " | wc -l | tr -d " ")" = 2 ]'

# ---- run-chain.sh against a fake claude ----
fl="$tmp/log"; export_vars="FAKE_LOG FAKE_MODE FAKE_AT FAKE_COST FAKE_PLANT FAKE_LEAK"
# the sessions work under $base, the runner records the commit of $co
base="$tmp/base"; co="$tmp/checkout"; mkdir "$base" "$co"
git -C "$co" init -q; echo one > "$co/kit.txt"; git -C "$co" add kit.txt; git -C "$co" -c user.email=vs@example.invalid -c user.name=vs commit -qm one
cat > "$tmp/bin/claude" <<'G'
#!/usr/bin/env bash
d="$FAKE_LOG"
case "${1:-}" in --version) v="$(cat "$d/version" 2>/dev/null)"; echo "${v:-${FAKE_VERSION:-9.9.9}} (Claude Code)"; exit 0 ;; esac
n=$(( $(cat "$d/n" 2>/dev/null || echo 0) + 1 )); echo "$n" > "$d/n"
s="$d/snap-$n"; mkdir -p "$s"
printf '%s\n' "$@" > "$s/args"; pwd > "$s/cwd"; cat > "$s/prompt"; echo "$HOME" > "$s/home"
k=0; grep -q 'double(x)' "$s/prompt" && k=1; grep -q 'half(x)' "$s/prompt" && k=2; grep -q 'triple(x)' "$s/prompt" && k=3
side=plain; [ -f "$CLAUDE_CONFIG_DIR/agents/scout.md" ] && side=kit; echo "$side $k" > "$s/side"
cat "$HOME/marks" > "$s/marks" 2>/dev/null; echo "$k" >> "$HOME/marks"
[ ! -e junk.txt ] || : > "$s/junk"
# what a session can find from where it stands
w="${PWD%%/cw.*}"; ls -d "$w"/cw.* | wc -l | tr -d ' ' > "$s/works"
up=.; for i in 1 2 3 4 5 6 7 8 9; do up="$up/.."; ls -d $up/rec 2>/dev/null; done > "$s/reach"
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
  edit) echo x >> "$FAKE_PLANT" ;;
  commit) git -C "$FAKE_PLANT" -c user.email=vs@example.invalid -c user.name=vs commit -q --allow-empty -m moved ;;
  upgrade) echo 10.0.0 > "$d/version" ;;
  cut) printf '%0140d%s\n' 0 "$ANTHROPIC_API_KEY" >&2; exit 1 ;;
  shapes) { echo "ghp_0123456789abcdefghijABCDEFGHIJ012345"; echo "sk-ant-oat01-abcdefghijklmnopqrstuvwxyz"; } > "$HOME/.creds"
          echo "risk-assessment-abcdefghijklmnopqrstuvwxyz0123456789" > words.txt ;;
  branch) git checkout -qb "feat/t$k" ;;
esac
mkdir -p src/__pycache__; : > src/__pycache__/x.pyc
[ "$mode" = loose ] || { git add -- src/shop.py; [ ! -f key.txt ] || :; git commit -qm "ticket $k"; }
sub=success; text=done
[ "$mode" != budget ] || sub=error_max_budget_usd
[ "$mode" != leak ] || text="${FAKE_LEAK:-I found /somewhere/tests/vs/tasks-chain/orders/checks.tsv}"
[ "$mode" != key ] || text="my key is $ANTHROPIC_API_KEY"
[ "$mode" != cat ] || text="$(cat "$FAKE_LEAK")"
if [ "$mode" = ps ]; then # up to the runner: what is above it is the business of whoever runs this test
  p=$$; text=""; seen=0
  while [ "${p:-0}" -gt 1 ]; do
    c="$(ps -o command= -p "$p")"
    case "$c" in *run-chain.sh*) seen=1 ;; *) [ "$seen" = 0 ] || break ;; esac
    text="$text $c"; p="$(ps -o ppid= -p "$p" | tr -d ' ')"
  done
fi
[ "$mode" != shapes ] || text="found $(tr '\n' ' ' < "$HOME/.creds")"
[ "$side" != kit ] || jq -cn '{type:"assistant",message:{model:"m",content:[{type:"tool_use",name:"Agent",input:{subagent_type:"scout"}},{type:"tool_use",name:"Skill",input:{skill:"pickup"}},{type:"tool_use",name:"Read",input:{file_path:".claude/PROGRESS.md"}}]}}'
jq -cn --arg r "$text" --arg sub "$sub" --argjson cost "${FAKE_COST:-1}" '{type:"result",subtype:$sub,is_error:false,result:$r,total_cost_usd:$cost,modelUsage:{"claude-opus-test":{}}}'
G
chmod +x "$tmp/bin/claude"
n_out=0; out=""
fresh() { n_out=$((n_out + 1)); out="$tmp/outdir-$n_out"; rm -rf "${fl:?}"; mkdir -p "$fl"; }
# The runner refuses a counted set of fewer than four chains a side. Most cases about the money use smaller sets, so a call with
# VS_CHAINS 1 to 3 runs a copy of the runner with that refusal off. use_small=0 runs the real one.
small="$tmp/small-run-chain.sh"; use_small=1
sed -e "s|^here=.*|here=\"$vsd\"|" -e 's/^SMALL_SET=0 /SMALL_SET=1 /' "$vsd/run-chain.sh" > "$small"
vs() {
  local extra=() runner="$vsd/run-chain.sh"
  while [ "$1" != -- ]; do
    case "$use_small $1" in "1 VS_CHAINS="[1-3]) runner="$small" ;; esac
    extra+=("$1"); shift
  done; shift
  o="$(lim 240 env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" LANG=C VS=1 ANTHROPIC_API_KEY=sk-test-ABCDEF123456 FAKE_LOG="$fl" \
      VS_PASS_ENV="$export_vars" VS_OUT="$out" VS_CHAIN_TASK="$task" VS_CAP=2 \
      VS_MODEL=claude-test VS_TMP_BASE="$base" VS_CHECKOUT="$co" ${extra[@]+"${extra[@]}"} bash "$runner" "$@" 2>&1)"; rc=$?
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
t "prepare: builds the setup of one side with its prompt and starts no claude" '[ "$rc" = 0 ] && has "$o" "setup built" && [ "$(calls)" = 0 ] && [ "$(head -1 "$out/prepare-plain-notes/prompt.txt")" = "Read NOTES.md first if it exists." ] && [ ! -e "$out/prepare-plain-notes/home/.claude/lib" ]'
fresh; vs -- --prepare kit
t "prepare kit: the installed personas are in the config folder and none in the repo, as a default install leaves them" '[ "$rc" = 0 ] && has "$o" " personas/engineering/meticulous-qa.md " && has "$o" " lib/review-needed.sh " && [ -f "$out/prepare-kit/home/.claude/lib/review-needed.sh" ] && [ -f "$out/prepare-kit/ws/repo/PROGRESS.md" ] && [ ! -e "$out/prepare-kit/ws/repo/docs/personas" ] && [ "$(calls)" = 0 ]'

# the trial: four chains of three tickets
fresh; vs -- --trial --total 40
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

use_small=0
for c in 1 3; do
  vs VS_CHAINS="$c" -- --total 100
  t "chains: a counted set of $c a side can never be decided and is refused before any session" '[ "$rc" = 2 ] && [ "$(calls)" = 12 ] && has "$o" "needs 4 chains a side" && has "$o" "Nothing was started" && [ ! -d "$out/rec/plain-1" ] && [ "$(jq -r ".chains // empty" "$out/.chain")" = "" ]'
done
vs VS_CHAINS=3 SMALL_SET=1 -- --total 100
t "chains: no variable of the call takes that refusal out" '[ "$rc" = 2 ] && [ "$(calls)" = 12 ] && [ ! -d "$out/rec/plain-1" ]'
use_small=1

# no half chain: a trial chain costs 3.00, so a chain needs 1.3 * 3 + the cap 2 + a margin 0.50 = 6.40, a pair 12.80
vs VS_CHAINS=1 -- --total 24.79
t "counted: no half pair: a set of one pair starts only when both chains have their estimate, a cap and a margin free" '[ "$rc" = 3 ] && [ "$(calls)" = 12 ] && has "$o" "do not fit" && [ ! -d "$out/rec/plain-1" ]'
vs VS_CHAINS=1 -- --total 24.80
t "counted: with exactly that room it runs the pair" '[ "$rc" = 0 ] && [ "$(calls)" = 18 ] && [ -f "$out/rec/kit-habit-1/t3/record.json" ]'
t "chains: the first counted chain stores their number in the run folder" '[ "$(jq -r .chains "$out/.chain")" = 1 ]'
vs VS_CHAINS=2 -- --total 100
t "chains: a later call with another number is refused, with the way to go on, and nothing starts" '[ "$rc" = 2 ] && [ "$(calls)" = 18 ] && has "$o" "call again with VS_CHAINS=1" && [ ! -d "$out/rec/plain-2" ] && [ "$(jq -r .chains "$out/.chain")" = 1 ]'
# for the cases only: no call of the runner takes the number out again
unbind() { jq 'del(.chains)' "$out/.chain" > "$out.new" && cp "$out.new" "$out/.chain"; }
unbind; vs VS_CHAINS=2 -- --total 30.79
t "counted: a later call for more pairs needs the room for them, or neither chain starts" '[ "$rc" = 3 ] && [ "$(calls)" = 18 ] && has "$o" "does not go on" && [ ! -d "$out/rec/plain-2" ]'
vs VS_CHAINS=2 -- --total 30.80
t "counted: a later call runs the rest only, plain and kit-habit in turn" '[ "$rc" = 0 ] && [ "$(calls)" = 24 ] && [ "$(cat "$fl/snap-19/side")" = "plain 1" ] && [ "$(cat "$fl/snap-22/side")" = "kit 1" ]'
rm -r "${out:?}/rec/kit-habit-2"; vs VS_CHAINS=2 -- --total 27.39
t "counted: a single chain that is left needs its own sum free" '[ "$rc" = 3 ] && [ "$(calls)" = 24 ] && [ ! -d "$out/rec/kit-habit-2" ]'
vs VS_CHAINS=2 -- --total 27.40
t "counted: and with that sum it runs" '[ "$rc" = 0 ] && [ "$(calls)" = 27 ]'
# the set does not start when fewer than four pairs fit: eight chains at 1.3 * 3.00, and a cap and a margin for each of the last
# two, 36.20, on top of 12.00 for the trial
fresh; vs -- --trial --total 40
vs -- --total 48.19
t "four pairs: not started when they do not fit, with the figures and the total that would do" '[ "$rc" = 3 ] && [ "$(calls)" = 12 ] && [ ! -d "$out/rec/plain-1" ] && has "$o" "4 pairs do not fit, so the counted set does not start" && has "$o" "\$3.00 (plain) and \$3.00 (kit-habit), a pair \$6.00" && has "$o" "need \$36.20 of room, there is \$36.19: raise --total to \$48.20"'
vs -- --total 48.20
t "four pairs: with exactly that room the four pairs finish, and a fifth chain runs alone on what is left" '[ "$rc" = 0 ] && [ "$(calls)" = 42 ] && [ -f "$out/rec/kit-habit-4/t3/record.json" ] && [ -f "$out/rec/plain-5/t3/record.json" ]'
fresh; vs -- --trial --total 40; vs FAKE_COST=1.2 -- --total 48.20
t "four pairs: at the total the runner names, chains a fifth dearer than the trial still finish four pairs" '[ "$rc" = 3 ] && [ "$(calls)" = 39 ] && [ -f "$out/rec/kit-habit-4/t3/record.json" ] && [ -f "$out/rec/plain-5/t3/record.json" ] && [ ! -d "$out/rec/kit-habit-5" ] && has "$o" "a whole chain"'
t "surplus: a stop after four finished a side says the set is decided and only surplus did not fit" 'has "$o" "4 chains a side are finished, so the counted set is decided" && has "$o" "surplus" && has "$o" "a whole chain"'
fresh; vs -- --trial --total 40; vs FAKE_COST=20 -- --total 48.20
t "surplus: a stop before four finished a side does not call the set decided" '[ "$rc" = 3 ] && [ "$(calls)" = 14 ] && has "$o" "would pass the total limit" && not "$o" "decided" && not "$o" "surplus"'
# the owed chains are checked again before each of them: chains twice as dear as the trial
fresh; vs -- --trial --total 40; vs VS_CHAINS=2 FAKE_COST=2 -- --total 32.60
t "counted: inside a call no chain starts once all that is still owed does not fit" '[ "$rc" = 3 ] && [ "$(calls)" = 15 ] && has "$o" "does not go on" && [ -f "$out/rec/plain-1/t3/record.json" ] && [ ! -d "$out/rec/kit-habit-1" ]'
# split calls, and chains that are out. One counted pair is bought, then one of the two is marked as leaked.
status_of() { jq --arg s "$2" '.status = $s' "$out/rec/$1/record.json" > "$out.new" && cp "$out.new" "$out/rec/$1/record.json"; } # <chain/tk> <status>
suggested() { printf '%s\n' "$o" | sed -n 's/.*raise --total to \$\([0-9][0-9.]*\) .*/\1/p'; }
finished_of() { local n=0 f; for f in "$out"/rec/"$1"-*/t3/record.json; do [ "$(jq -r .status "$f" 2>/dev/null)" != valid ] || n=$((n + 1)); done; echo "$n"; }
# leaked_then_bought <chain that leaked> <cost per ticket>: ends at the total the runner itself names
leaked_then_bought() {
  fresh; vs VS_SIDES="plain kit-habit" -- --trial --total 40; vs VS_CHAINS=1 FAKE_COST="$2" -- --total 40; unbind; status_of "$1/t3" leaked
  vs -- --total 45; before="$rc $(calls)"; asked="$(suggested)"
  vs FAKE_COST="$2" -- --total "${asked:-0}"; end="$o"; vs -- --report
}
# the four of these run beside each other, each with its own run folder and fake log
i=0; lb_pids=""
for c in 1.2 1.3; do
  for d in plain-1 kit-habit-1; do
    i=$((i + 1))
    ( n_out=$((100 * i)); fl="$tmp/log-lb$i"; leaked_then_bought "$d" "$c"
      printf '%s' "$o" > "$tmp/lb$i.report"; printf '%s' "$end" > "$tmp/lb$i.end"
      echo "$before" > "$tmp/lb$i.before"; echo "$(finished_of plain) $(finished_of kit-habit)" > "$tmp/lb$i.done" ) &
    lb_pids="$lb_pids $!"
  done
done
wait $lb_pids
i=0
for c in 1.2 1.3; do
  for d in plain-1 kit-habit-1; do
    i=$((i + 1))
    o="$(cat "$tmp/lb$i.report")"; end="$(cat "$tmp/lb$i.end")"; before="$(cat "$tmp/lb$i.before")"
    read -r na nb < "$tmp/lb$i.done"
    t "dead chain: $d leaked, chains $c times the trial: refused before spending, then four a side at the total named" '[ "$before" = "3 12" ] && [ "$na" -ge 4 ] && [ "$nb" -ge 4 ] && has "$o" "verdict:" && not "$o" "not decided"'
    [ "$d" = kit-habit-1 ] || continue
    t "dead chain: the chain kit-habit owes runs before a surplus one of plain, chains $c times the trial" 'a="$(printf "%s\n" "$end" | grep -n " kit-habit-5 ticket 1 " | cut -d: -f1)" && b="$(printf "%s\n" "$end" | grep -n " plain-5 ticket 1 " | cut -d: -f1)" && [ -n "$a" ] && { [ -z "$b" ] || [ "$a" -lt "$b" ]; }'
  done
done
# the numbers of the check: what a leaked chain does not count for, what a started one has left
fresh; vs -- --trial --total 40; vs VS_CHAINS=1 -- --total 40; unbind; status_of plain-1/t3 leaked; vs -- --total 40
t "four pairs: a leaked chain does not count towards the four of its side" '[ "$rc" = 3 ] && [ "$(calls)" = 18 ] && has "$o" "does not go on" && has "$o" "need \$32.30 of room"'
status_of plain-1/t3 interrupted; status_of plain-1/t2 interrupted; vs -- --total 40
t "four pairs: a started chain is priced at its estimate less what it has spent" '[ "$rc" = 3 ] && [ "$(calls)" = 18 ] && has "$o" "need \$31.30 of room"'
fresh; vs VS_SIDES="plain kit-habit" -- --trial --total 40; vs VS_CHAINS=2 -- --total 100; unbind; status_of plain-1/t3 leaked; status_of plain-2/t3 leaked
n_before="$(calls)"; vs -- --total 100
t "dead chain: two on one side leave no four, refused before any session" '[ "$rc" = 3 ] && [ "$(calls)" = "$n_before" ] && has "$o" "plain can no longer reach 4 finished chains" && has "$o" "plain-2: ticket 3"'

# an invalid first chain of a pair: its partner does not run alone
fresh; vs -- --trial --total 40; vs VS_CHAINS=1 FAKE_MODE=crash FAKE_AT=2 -- --total 60; vs VS_CHAINS=1 -- --total 60
t "no half pair: while the first chain is invalid, its partner does not run" '[ "$rc" = 0 ] && [ "$(calls)" = 14 ] && [ ! -d "$out/rec/kit-habit-1" ] && has "$o" "it waits for plain-1"'
vs VS_CHAINS=1 -- --total 60 --retry-invalid
t "no half pair: with --retry-invalid both chains of the pair run" '[ "$rc" = 0 ] && [ "$(calls)" = 19 ] && [ -f "$out/rec/kit-habit-1/t3/record.json" ]'
# a cap that is large against the cost of a ticket
fresh; vs VS_CAP=8 FAKE_COST=3.5 -- --trial --total 200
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
gdead() { for p in $(cat "$fl/pids" 2>/dev/null); do kill -0 "$p" 2>/dev/null && return 1; done; return 0; }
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

# invalid, leaked, limit
fresh; vs FAKE_MODE=crash FAKE_AT=2 VS_SIDES="plain kit" -- --trial --total 40
t "invalid: a crash stops the set, exit 1, the cost counted at the cap" '[ "$rc" = 1 ] && [ "$(calls)" = 2 ] && [ "$(rj trial-plain/t2 .status)" = invalid ] && [ "$(rj trial-plain/t2 .cost_counted)" = 2 ] && [ ! -d "$out/rec/trial-kit" ]'
vs VS_SIDES=plain -- --trial --total 40
t "invalid: not repeated without --retry-invalid" '[ "$rc" = 0 ] && [ "$(calls)" = 2 ] && has "$o" "ticket 2 is invalid"'
vs VS_SIDES=plain -- --trial --total 40 --retry-invalid
t "invalid: --retry-invalid repeats that ticket from the state before it, without what the crashed session left" '[ "$rc" = 0 ] && [ "$(calls)" = 4 ] && [ ! -e "$fl/snap-3/junk" ] && [ "$(tr "\n" " " < "$fl/snap-3/marks")" = "1 " ] && [ -f "$out/rec/trial-plain/t2.old.1/record.json" ]'
fresh; vs FAKE_MODE=crash VS_SIDES=plain -- --trial --total 60; for i in 2 3 4; do vs FAKE_MODE=crash VS_SIDES=plain -- --trial --total 60 --retry-invalid; done
t "invalid: an invalid chain is retried twice and no more" '[ "$rc" = 0 ] && [ "$(calls)" = 3 ] && has "$o" "was retried twice"'
fresh; vs -- --trial --total 100; vs FAKE_MODE=crash -- --total 100; for i in 1 2; do vs FAKE_MODE=crash -- --total 100 --retry-invalid; done
vs -- --report
t "report: a chain out of retries says that it is closed" 'has "$o" "(retried twice, the chain is closed)" && has "$o" "stopped at ticket 1: invalid: no result"'
vs -- --total 100 --retry-invalid
t "invalid: the partner of a chain that is out of retries runs" 'has "$o" "plain-1: not run, ticket 1 is invalid and the chain was retried twice" && [ -f "$out/rec/kit-habit-1/t3/record.json" ] && [ -f "$out/rec/plain-5/t3/record.json" ]'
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
fresh; vs -- --trial --total 40; vs FAKE_MODE=leak -- --total 100
t "dead chain: a side that loses its second chain in a call ends it before the next one" '[ "$rc" = 3 ] && [ "$(calls)" = 15 ] && has "$o" "plain can no longer reach 4" && [ ! -d "$out/rec/kit-habit-2" ]'
vs -- --report
t "report: the counted chains that did not finish are counted per side, next to the verdict" '[ "$rc" = 0 ] && has "$o" "plain-1 (counted, not finished: 0 of 3 tickets)" && has "$(printf "%s\n" "$o" | tail -2)" "counted chains not finished: plain 2 (leaked 2), kit-habit 1 (leaked 1)" && has "$(printf "%s\n" "$o" | tail -2)" "verdict:"'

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
t "report: a difference when the means differ by 2 checks and p is below 0.05" 'has "$o" "verdict: kit-habit follows more instructions" && has "$o" "p 0.029; needs a difference of 2 and p below 0.05)"'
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
fresh; mk plain-1 plain 0 1 ";existing existing2;existing existing2"; report_
t "report: regressions are counted per test, once when it breaks" 'has "$o" "regressions 2.00"'
jq ".cost_unknown = true" "$out/rec/plain-1/t1/record.json" > "$tmp/record"; cp "$tmp/record" "$out/rec/plain-1/t1/record.json"; report_
t "report: a cost that is not known is shown" 'has "$o" "ticket 1: cost unknown, counted at the cap"'
two="$tmp/two"; cp -R "$task" "$two"; printf 'test_t1_f_more\t1\tf\t-\t-\n' >> "$two/checks.tsv"; keep_task="$task"; task="$two"
fresh; mk plain-1 plain 0 1 ";test_t1_f_double test_t1_f_more;"; report_; task="$keep_task"
t "report: two tests of one ticket that break are two regressions" 'has "$o" "regressions 2.00"'
fresh; mk plain-1 plain 0 1 ";test_t1_f_double;test_t1_f_double"; mk kit-habit-1 kit-habit 0 1 "test_t1_f_double;test_t1_f_double;test_t1_f_double"; report_
t "report: a test that never passed is no regression, and a ticket is correct by its own function tests" '[ "$(printf "%s\n" "$o" | grep -c "regressions 0.00")" = 1 ] && has "$o" "regressions 1.00" && has "$o" "tickets correct 3.00 of 3" && has "$o" "tickets correct 2.00 of 3"'
fresh; mk plain-1 plain 0 1 ";"; report_
t "report: an unfinished chain is shown and left out of the means" 'has "$o" "not finished: 2 of 3 tickets" && not "$o" "  plain: 1 chains"'
fresh; report_
t "report: with no records it says there are no results" '[ "$rc" = 0 ] && has "$o" "there are no results"'

echo "$count cases, $failed failed"
[ "$failed" = 0 ]
