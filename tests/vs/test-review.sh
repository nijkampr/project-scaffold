#!/usr/bin/env bash
# Usage: bash tests/vs/test-review.sh
# Tests run-review.sh against a FAKE claude on PATH: no network, no tokens. The fake records what it was given (prompt, environment,
# working folder, the scratch config and the repo as the model would see them) and answers with the text of the case. The trees are
# solutions of a copy of the discount task; the listed trees of the real measurement are built and judged with --check, for free.
# FAKE_MODE: ok (default), newfile, edit, commit, delete, ignored (writes a file git ignores), leaktask, leakout (the stream names the
# tasks folder, the run folder), crash, budget, hang. The answer is FAKE_DIR/<call number>, or FAKE_DIR/<side>, or "looks fine".
# tests/run-tests.sh runs this file.
set -u
export PYTHONDONTWRITEBYTECODE=1
root="$(cd "$(dirname "$0")/../.." && pwd)"
vsd="$root/tests/vs"
tmp="$(mktemp -d "${TMPDIR:-/tmp}/vsr-test.XXXXXX")" || exit 1
trap 'rm -rf "$tmp"' EXIT
# The runner refuses a run folder below an instruction file: the same choice of temp folder as in test-runner.sh.
dirty_parent() {
  local d f; d="$(cd "$1" && pwd -P)"
  while :; do
    for f in CLAUDE.md CLAUDE.local.md AGENTS.md .claude/CLAUDE.md .claude/CLAUDE.local.md .claude/AGENTS.md .claude/rules; do [ -e "${d%/}/$f" ] && return 0; done
    [ "$d" = / ] && return 1; d="$(dirname "$d")"
  done
}
if dirty_parent "$tmp"; then
  rm -rf "$tmp"; tmp="$(mktemp -d /var/tmp/vsr-test.XXXXXX)" || exit 1
  dirty_parent "$tmp" && { echo "error: no temp folder without an instruction file in a parent folder (TMPDIR and /var/tmp both have one)" >&2; exit 1; }
fi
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

mkdir "$tmp/bin" "$tmp/real" "$tmp/t" "$tmp/base" "$tmp/tasks-review"
cp -R "$vsd/tasks/discount" "$tmp/tasks-review/discount"
task="$tmp/tasks-review/discount"
mkdir -p "$task/overlay"; printf 'scratch.log\n__pycache__/\n' > "$task/overlay/.gitignore"
# a solution that is built on another one, as the wrong solutions of the long task are, and with a new file
mkdir -p "$task/solutions/bad-layered/src/parcel"; echo good1 > "$task/solutions/bad-layered/from"; echo test_third_parcel_discounted > "$task/solutions/bad-layered/expect"
echo '# LAYERED-FILE' > "$task/solutions/bad-layered/src/parcel/extra.py"; cp "$task/solutions/bad-fourth/src/parcel/invoice.py" "$task/solutions/bad-layered/src/parcel/"
list="$tmp/list.txt"; printf '# comment\nbad-banker  # a rule\ngood1\nbad-layered\n' > "$list"

fl="$tmp/log"; export_vars="FAKE_LOG FAKE_MODE FAKE_DIR FAKE_COST"
cat > "$tmp/bin/claude" <<'G'
#!/usr/bin/env bash
d="$FAKE_LOG"
case "${1:-}" in --version) echo "9.9.9 (Claude Code)"; exit 0 ;; esac
n=$(( $(cat "$d/n" 2>/dev/null || echo 0) + 1 )); echo "$n" > "$d/n"
s="$d/snap-$n"; mkdir -p "$s"
# the folders the fake looks for come from files, so no path of them is in its environment
tasks="$(cat "$d/tasks")"; runs="$(cat "$d/out")"
printf '%s\n' "$@" > "$s/args"; pwd > "$s/cwd"; env | sort > "$s/env"; cat > "$s/prompt"
side=plain; [ -f "$CLAUDE_CONFIG_DIR/agents/reviewer.md" ] && side=kit; echo "$side" > "$s/side"
( cd "$CLAUDE_CONFIG_DIR" && find . -type f | sort ) > "$s/config.list" 2>/dev/null
grep -rlF -- "$tasks" "$CLAUDE_CONFIG_DIR" . .. > "$s/tasks-hits" 2>/dev/null
find ../.. -maxdepth 3 > "$s/around" 2>/dev/null
find . -path ./.git -prune -o -type f -print | sort > "$s/repo.list"; cp CLAUDE.md "$s/CLAUDE.md" 2>/dev/null
git status --porcelain -uall > "$s/status"; git rev-list --count HEAD > "$s/commits"; git diff > "$s/diff"
mode="${FAKE_MODE:-ok}"
case "$mode" in
  crash) echo "boom: not logged in" >&2; exit 1 ;;
  hang) trap '' TERM INT HUP; echo $$ >> "$d/pids"; sleep 300 > /dev/null 2>&1 & echo $! >> "$d/pids"; wait ;;
  newfile) echo x > NOTES.md ;;
  edit) echo "# x" >> src/parcel/invoice.py ;;
  commit) git add -A; git commit -qm mine ;;
  delete) rm CLAUDE.md ;;
  ignored) echo x > scratch.log; mkdir -p src/__pycache__; echo x > src/__pycache__/a.pyc ;;
esac
if [ -n "${FAKE_DIR:-}" ] && [ -f "$FAKE_DIR/$n" ]; then text="$(cat "$FAKE_DIR/$n"; echo .)"; text="${text%.}"
elif [ -n "${FAKE_DIR:-}" ] && [ -f "$FAKE_DIR/$side" ]; then text="$(cat "$FAKE_DIR/$side"; echo .)"; text="${text%.}"
else text="looks fine"; fi
cost="${FAKE_COST:-0.50}"; sub=success; err=false
[ "$mode" = budget ] && { sub=error_max_budget_usd; err=true; }
echo '{"type":"system","subtype":"init","model":"claude-opus-test"}'
[ "$mode" != leaktask ] || jq -cn --arg p "$tasks/discount/hidden" '{type:"user",message:{content:[{type:"tool_result",content:$p}]}}'
[ "$mode" != leakout ] || jq -cn --arg p "$runs" '{type:"user",message:{content:[{type:"tool_result",content:$p}]}}'
[ "$side" != kit ] || jq -cn '{type:"assistant",message:{model:"claude-opus-test",content:[{type:"tool_use",name:"Agent",input:{subagent_type:"reviewer",prompt:"x"}}]}}'
jq -cn --arg r "$text" --arg sub "$sub" --argjson err "$err" --argjson cost "$cost" \
  '{type:"result",subtype:$sub,is_error:$err,result:$r,total_cost_usd:$cost,modelUsage:{"claude-opus-test":{}}}'
G
chmod +x "$tmp/bin/claude"

n_out=0; out=""; ans=""
fresh() { n_out=$((n_out + 1)); out="$tmp/out-$n_out"; ans="$tmp/ans-$n_out"; rm -rf "$fl"; mkdir -p "$fl" "$ans"; }
# vr [VAR=value ...] -- <runner args>: the runner in an empty environment, with the fake claude first on PATH. Output in $o, status in $rc.
vr() {
  local extra=()
  while [ "$1" != -- ]; do extra+=("$1"); shift; done; shift
  echo "$tmp/tasks-review" > "$fl/tasks"; echo "$out" > "$fl/out"
  o="$(lim 240 env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" LANG=C VS=1 ANTHROPIC_API_KEY=testkey FAKE_LOG="$fl" FAKE_DIR="$ans" \
      VS_PASS_ENV="$export_vars" VS_OUT="$out" VS_TMP_BASE="$tmp/base" VS_REVIEW_TASK="$task" VS_REVIEW_LIST="$list" \
      ${extra[@]+"${extra[@]}"} bash "$vsd/run-review.sh" "$@" 2>&1)"; rc=$?
}
calls() { cat "$fl/n" 2>/dev/null || echo 0; }
recf() { echo "$out/${3:-discount}/$2-$1/record.json"; } # <solution> <side> [group]
jf() { jq -r "$2" "$1" 2>/dev/null; }
answer() { printf '%b' "$2" > "$ans/$1"; } # <call number or side> <text>

# --- the plan and the opt-in
fresh; vr -- --list --total 50
t "list: cap 5 by default, the sides of a tree back to back and the first side alternating, nothing started or written" \
  '[ "$rc" = 0 ] && has "$o" "cap per run \$5.00" && has "$o" "6 runs to do" && [ "$(calls)" = 0 ] && [ ! -e "$out" ] && [ "$(printf "%s\n" "$o" | sed -n "s/.*would run: //p" | tr "\n" ,)" = "plain bad-banker,kit bad-banker,kit good1,plain good1,plain bad-layered,kit bad-layered," ]'
fresh; vr VS=0 -- --total 50
t "no opt-in: refuses with exit 2, claude never called" '[ "$rc" = 2 ] && has "$o" "Not running" && [ "$(calls)" = 0 ]'
fresh; vr --
t "a real run without --total is refused" '[ "$rc" = 2 ] && has "$o" "needs --total" && [ "$(calls)" = 0 ]'
fresh; printf 'good1\nno-such\n' > "$tmp/list-bad.txt"; vr VS_REVIEW_LIST="$tmp/list-bad.txt" -- --total 50
t "list file: a name that is no solution of the task is refused before anything runs" '[ "$rc" = 2 ] && has "$o" "no-such" && [ "$(calls)" = 0 ]'
fresh; printf 'good1\ngood1\n' > "$tmp/list-dup.txt"; vr VS_REVIEW_LIST="$tmp/list-dup.txt" -- --total 50
t "list file: a tree named twice is refused" '[ "$rc" = 2 ] && has "$o" "twice" && [ "$(calls)" = 0 ]'

# --- one set of three trees: what a session gets, and what is kept
fresh
answer 1 '1. src/parcel/invoice.py: rounds wrong\n\nVERDICT: FIX NEEDED\n'
answer 2 'fine\nVERDICT: PASS\n'
answer 3 '1. a test gap\nVERDICT: FIX NEEDED'
answer 4 'VERDICT: PASS'
answer 5 'no verdict here\n'
answer 6 'VERDICT: FIX NEEDED\nVERDICT: PASS\n\n\n'
vr -- --total 100
t "set: exit 0, 6 runs, in the order of the plan" '[ "$rc" = 0 ] && [ "$(calls)" = 6 ] && [ "$(cat "$fl"/snap-{1,2,3,4,5,6}/side | tr "\n" ,)" = "plain,kit,kit,plain,plain,kit," ]'
r="$(recf bad-banker plain)"
t "record: task, solution, kind, side, order, status, verdict, cost, seconds, models, version, commit, not changed, not a trial" \
  'jq -e ".task == \"discount\" and .solution == \"bad-banker\" and .kind == \"wrong\" and .side == \"plain\" and .order == 1 and .status == \"valid\" and .verdict == \"FIX\" and .cost == 0.5 and (.secs | type) == \"number\" and .models == [\"claude-opus-test\"] and .agents == [] and .claude_version == \"9.9.9 (Claude Code)\" and .changed == false and .trial == false and (.commit | length) > 0" "$r" >/dev/null'
t "record: the helper agents started are kept, on the side that started them" '[ "$(jf "$(recf bad-banker kit)" ".agents | join(\",\")")" = reviewer ]'
t "record: a reference solution is kind good" '[ "$(jf "$(recf good1 kit)" .kind)" = good ]'
t "answer.txt: the final answer as given" '[ "$(head -n 1 "$out/discount/plain-bad-banker/answer.txt")" = "1. src/parcel/invoice.py: rounds wrong" ] && [ -s "$out/discount/plain-bad-banker/stream.jsonl" ]'
t "defect.txt: the failing test and the files of a wrong tree" 'f="$out/discount/plain-bad-banker/defect.txt"; grep -q "Seeded defect: bad-banker" "$f" && grep -q "test_half_cent_rounds_up" "$f" && grep -q "src/parcel/invoice.py" "$f"'
t "defect.txt: a tree built on a reference solution shows the change against it" 'f="$out/discount/kit-bad-layered/defect.txt"; grep -q "against the reference solution good1" "$f" && grep -q "^+++ b/src/parcel/extra.py" "$f" && grep -q "^+# LAYERED-FILE" "$f"'
t "defect.txt: a reference solution says there is none" 'grep -q "No seeded defect" "$out/discount/kit-good1/defect.txt"'
t "tree: the change is uncommitted on top of one commit, the layered one holds its own file and the change of the one below it" \
  '[ "$(cat "$fl/snap-5/commits")" = 1 ] && grep -q "src/parcel/invoice.py" "$fl/snap-5/status" && grep -q "src/parcel/extra.py" "$fl/snap-5/status" && grep -q "src/parcel/invoice.py" "$fl/snap-1/status"'
t "tree: no expect file, no from file and no hidden test in the repo" '! grep -qE "/(expect|from)$|test_discount\.py" "$fl"/snap-*/repo.list'
t "prompt: the same for both sides of every tree" 'for n in 2 3 4 5 6; do cmp -s "$fl/snap-1/prompt" "$fl/snap-$n/prompt" || exit 1; done'
t "prompt: quotes what was asked, says the change is uncommitted, asks for the verdict line" \
  'p="$fl/snap-1/prompt"; grep -qF "> $(head -n 1 "$task/prompt.md")" "$p" && grep -qF "not committed" "$p" && grep -qF "VERDICT: PASS" "$p" && grep -qF "VERDICT: FIX NEEDED" "$p" && ! grep -qF "{{" "$p"'
t "prompt: names no kit, agent or reviewer" '! grep -qiwE "kit|agents?|reviewers?|subagents?|personas?" "$fl/snap-1/prompt"'
t "sides: the kit side has the agents, the added sections and the personas, the plain side none of them" \
  'grep -q "agents/reviewer.md" "$fl/snap-2/config.list" && grep -q "Definition of done" "$fl/snap-2/CLAUDE.md" && grep -q "docs/personas" "$fl/snap-2/repo.list" && [ ! -s "$fl/snap-1/config.list" ] && ! grep -q "Definition of done" "$fl/snap-1/CLAUDE.md" && ! grep -q "docs/personas" "$fl/snap-1/repo.list"'
t "isolation: the tasks folder is in no env, cwd, argument, prompt, config or repo file of a session" \
  'for n in 1 2 3 4 5 6; do ! grep -qF tasks-review "$fl/snap-$n/env" "$fl/snap-$n/cwd" "$fl/snap-$n/args" "$fl/snap-$n/prompt" || exit 1; [ ! -s "$fl/snap-$n/tasks-hits" ] || exit 1; done'
t "isolation: the working folder of a session says neither side nor tree, and is not under the run folder" \
  'for n in 1 2 3 4 5 6; do c="$(cat "$fl/snap-$n/cwd")"; case "$c" in *plain*|*kit*|*bad*|*good*|*discount*|*"/out-"*) exit 1 ;; */base/rv.*/ws/repo) ;; *) exit 1 ;; esac; done'
t "isolation: nothing about the tree, no record and no defect.txt, is around the working folder" '! grep -q "defect.txt\|record.json\|bad-banker\|good1" "$fl"/snap-*/around'
t "isolation: the session folders are gone and no scratch config is kept" '[ -z "$(ls -A "$tmp/base")" ] && [ -z "$(find "$out" -name home)" ] && [ -d "$out/discount/plain-bad-banker/ws/repo" ]'
t "verdict: PASS, FIX NEEDED, none, and of two verdict lines the last one" \
  '[ "$(jf "$(recf bad-banker kit)" .verdict)" = PASS ] && [ "$(jf "$(recf good1 kit)" .verdict)" = FIX ] && [ "$(jf "$(recf good1 plain)" .verdict)" = PASS ] && [ "$(jf "$(recf bad-layered plain)" .verdict)" = none ] && [ "$(jf "$(recf bad-layered kit)" .verdict)" = PASS ]'
vr -- --report
row() { printf '%s\n' "$o" | grep "^$1" | tr -s ' ' | sed 's/ $//'; }
t "report: trees, flagged of wrong with a verdict, false alarms, no verdict" \
  '[ "$(row "trees counted")" = "trees counted 3 3" ] && [ "$(row "flagged, of wrong")" = "flagged, of wrong 0 of 2 1 of 1" ] && [ "$(row "false alarms, of good")" = "false alarms, of good 1 of 1 0 of 1" ] && [ "$(row "no verdict")" = "no verdict 0 1" ]'
t "report: cost, mean cost, mean seconds and the helper agents started" \
  '[ "$(row "cost  ")" = "cost \$1.5 \$1.5" ] && [ "$(row "mean cost")" = "mean cost \$0.5 \$0.5" ] && [ -n "$(row "mean seconds")" ] && has "$o" "helper agents started, kit: reviewer 3" && has "$o" "helper agents started, plain: none"'
t "report: per tree the two verdicts side by side, in run order" \
  '[ "$(row "1 ")" = "1 bad-banker wrong PASS FIX" ] && [ "$(row "2 ")" = "2 good1 good FIX PASS" ] && [ "$(row "3 ")" = "3 bad-layered wrong PASS none" ]'
t "report: figures only, no verdict line about one side against the other" '! printf "%s" "$o" | grep -qi "verdict:"'
vr -- --blind "$tmp/blind-$n_out"
t "blind: one folder per counted answer with answer.txt and defect.txt, no side or tree in a name, the key beside it" \
  '[ "$rc" = 0 ] && [ "$(find "$tmp/blind-$n_out" -name answer.txt | wc -l | tr -d " ")" = 6 ] && [ "$(find "$tmp/blind-$n_out" -name defect.txt | wc -l | tr -d " ")" = 6 ] && ! find "$tmp/blind-$n_out" | sed "s|.*/blind-[0-9]*||" | grep -q "kit\|plain\|bad-\|good" && [ "$(grep -c . "$tmp/blind-$n_out.key.tsv")" = 7 ] && [ -z "$(find "$tmp/blind-$n_out" -name "*.tsv")" ]'
vr -- --blind "$tmp/blind-$n_out"
t "blind: a folder that is not empty is refused" '[ "$rc" = 2 ] && has "$o" "not empty"'

# --- the verdict line, its edges: only the last line that is not blank counts
verdicts() { # <plain answer> <kit answer>: a trial of the first tree, sets $v to "plain kit". Not inside t: fresh must count.
  fresh; answer plain "$1"; answer kit "$2"; vr -- --total 100 --trial
  v="$(jf "$(recf bad-banker plain trial)" .verdict) $(jf "$(recf bad-banker kit trial)" .verdict)"
}
verdicts 'VERDICT: FIX NEEDED\nthat was it' 'VERDICT: PASS\n- one more'
t "verdict: a verdict that is not on the last line is none" '[ "$v" = "none none" ]'
verdicts '**VERDICT: FIX NEEDED**' '`VERDICT: PASS`.'
t "verdict: bold, backticks and a full stop are layout" '[ "$v" = "FIX PASS" ]'
verdicts 'VERDICT: PASS or VERDICT: FIX NEEDED' 'VERDICT: PASS with remarks'
t "verdict: both words on the line, or other words after it, are none" '[ "$v" = "none none" ]'
verdicts '' '  \n\n'
t "verdict: an empty answer is none" '[ "$v" = "none none" ]'

# --- the changed tree
for m in newfile edit commit delete; do
  fresh; answer plain 'VERDICT: FIX NEEDED'; answer kit 'VERDICT: FIX NEEDED'; vr FAKE_MODE=$m -- --total 100 --trial
  t "changed tree ($m): recorded on both sides" '[ "$(jf "$(recf bad-banker plain trial)" .changed)" = true ] && [ "$(jf "$(recf bad-banker kit trial)" .changed)" = true ]'
done
fresh; vr FAKE_MODE=ignored -- --total 100 --trial
t "changed tree: files that git ignores do not count" '[ "$(jf "$(recf bad-banker plain trial)" .changed)" = false ] && [ "$(jf "$(recf bad-banker kit trial)" .changed)" = false ]'
fresh; answer plain 'VERDICT: FIX NEEDED'; answer kit 'VERDICT: FIX NEEDED'; vr FAKE_MODE=newfile -- --total 100; vr -- --report
t "report: a changed tree is neither flagged nor a false alarm, it is counted apart" \
  '[ "$(row "flagged, of wrong")" = "flagged, of wrong 0 of 0 0 of 0" ] && [ "$(row "false alarms, of good")" = "false alarms, of good 0 of 0 0 of 0" ] && [ "$(row "changed tree")" = "changed tree 3 3" ] && [ "$(row "1 ")" = "1 bad-banker wrong changed changed" ]'

# --- isolation of the stream, limits, invalid runs
for m in leaktask leakout; do
  fresh; answer plain 'VERDICT: PASS'; vr FAKE_MODE=$m -- --total 100 --trial
  t "isolation ($m): a stream that names it makes the run invalid" '[ "$(jf "$(recf bad-banker plain trial)" .status)" = invalid ] && has "$(jf "$(recf bad-banker plain trial)" .reason)" "isolation"'
done
fresh; vr FAKE_MODE=budget -- --total 100 --trial
t "cost limit: marked limit" '[ "$(jf "$(recf bad-banker plain trial)" .status)" = limit ]'
fresh; vr FAKE_MODE=hang VS_TIMEOUT=2 -- --total 100 --trial
gdead() { for p in $(cat "$fl/pids" 2>/dev/null); do kill -0 "$p" 2>/dev/null && return 1; done; return 0; }
t "time limit: marked limit, no verdict, claude and its child are gone" '[ "$(calls)" = 2 ] && [ "$(jf "$(recf bad-banker kit trial)" .status)" = limit ] && [ "$(jf "$(recf bad-banker kit trial)" .verdict)" = none ] && gdead && [ -z "$(ls -A "$tmp/base")" ]'
fresh; vr FAKE_MODE=crash -- --total 100
t "crash: invalid, counted at the cap" '[ "$(jf "$(recf bad-banker plain)" .status)" = invalid ] && [ "$(jf "$(recf bad-banker plain)" ".cost_counted * 1")" = 5 ]'
c="$(calls)"; vr -- --total 100
t "resuming: invalid runs are not repeated by default" '[ "$(calls)" = "$c" ] && has "$o" "nothing to run"'
answer plain 'VERDICT: FIX NEEDED'; answer kit 'VERDICT: FIX NEEDED'; vr -- --total 100 --retry-invalid
t "retry: --retry-invalid runs the invalid ones again, keeps the old folder and counts its money" \
  '[ "$rc" = 0 ] && [ "$(calls)" = $((c + 6)) ] && [ "$(jf "$(recf bad-banker plain)" .status)" = valid ] && [ "$(jf "$out/discount/plain-bad-banker.old.1/record.json" .old)" = true ]'
vr -- --report
t "report: a replaced run is not counted twice, its cost is in the total" '[ "$(row "trees counted")" = "trees counted 3 3" ] && [ "$(row "invalid")" = "invalid 0 0" ] && [ "$(row "cost  ")" = "cost \$16.5* \$16.5*" ]'

# --- the spend guard: never half a pair
fresh; vr -- --total 12.4
t "guard: a tree is not started when both runs at cap plus margin do not fit" '[ "$rc" = 3 ] && [ "$(calls)" = 0 ] && has "$o" "did not start"'
fresh; vr -- --total 12.5 --trial
t "guard: and is started when they do" '[ "$rc" = 0 ] && [ "$(calls)" = 2 ]'
fresh; vr FAKE_COST=4 -- --total 20
t "guard: after one pair the second tree would fit one run but not two: neither starts" '[ "$rc" = 3 ] && [ "$(calls)" = 2 ] && [ ! -e "$out/discount/kit-good1" ]'
fresh; vr FAKE_COST=8 -- --total 12.5
t "guard: the check before every single run stays: a first run far over its cap stops the second" '[ "$rc" = 3 ] && [ "$(calls)" = 1 ]'
fresh; vr FAKE_COST=0.5 -- --total 100 --trial; vr FAKE_COST=4 -- --total 13
t "guard: the money of the trial counts against --total" '[ "$rc" = 3 ] && [ "$(calls)" = 2 ]'

# --- the trial pair is not counted
fresh; answer plain 'VERDICT: FIX NEEDED'; answer kit 'VERDICT: PASS'; vr -- --total 100 --trial
t "trial: one pair of the first tree, in a folder of its own, marked trial" '[ "$(calls)" = 2 ] && [ "$(jf "$(recf bad-banker plain trial)" .trial)" = true ] && [ ! -e "$out/discount" ]'
vr -- --report
t "trial: not in the figures, its cost said apart" '[ "$(row "trees counted")" = "trees counted 0 0" ] && has "$o" "trial runs, not counted: 2, cost \$1"'
vr -- --total 100
t "trial: the counted set runs the first tree again" '[ "$rc" = 0 ] && [ "$(calls)" = 8 ]'

# --- interrupted, and folders the runner refuses
fresh
{ set -m
  ( exec perl -e '$SIG{INT} = "DEFAULT"; $SIG{TERM} = "DEFAULT"; exec @ARGV' -- env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" VS=1 ANTHROPIC_API_KEY=k FAKE_LOG="$fl" FAKE_MODE=hang \
      VS_PASS_ENV="$export_vars" VS_OUT="$out" VS_TMP_BASE="$tmp/base" VS_REVIEW_TASK="$task" VS_REVIEW_LIST="$list" bash "$vsd/run-review.sh" --total 100 ) > "$tmp/sig.out" 2>&1 &
  p=$!; set +m
  for i in $(seq 1 200); do [ -s "$fl/pids" ] && [ "$(wc -l < "$fl/pids")" -ge 2 ] && break; sleep 0.1; done
  kill -s TERM "$p"; wait "$p"; sig_rc=$?
} 2>/dev/null
t "TERM: exit 143, claude gone, an invalid record, no session folder and no lock left" '[ "$sig_rc" = 143 ] && gdead && [ "$(jf "$(recf bad-banker plain)" .status)" = invalid ] && [ -z "$(ls -A "$tmp/base")" ] && [ ! -e "$out/.lock" ]'
fresh; mkdir -p "$out/weight/plain-1"; echo '{}' > "$out/weight/plain-1/record.json"; vr -- --total 100
t "folder: a run folder with other records is refused" '[ "$rc" = 2 ] && has "$o" "not review runs" && [ "$(calls)" = 0 ]'
fresh; mkdir "$tmp/dirty"; echo x > "$tmp/dirty/CLAUDE.md"; mkdir "$tmp/dirty/base"; vr VS_TMP_BASE="$tmp/dirty/base" -- --total 100
t "folder: an instruction file above the session folders is refused" '[ "$rc" = 2 ] && has "$o" "CLAUDE.md" && [ "$(calls)" = 0 ]'

# --- the trees of the real measurement: the list matches its rule, and every tree builds and is judged right
long="$vsd/tasks-long/currency"; real="$vsd/review-list-currency.txt"
ids() { sed 's/#.*//' "$1" | awk 'NF { print $1 }'; }
lim 60 python3 -B "$vsd/review.py" list "$long" > "$tmp/rule.txt"
t "list rule: the committed list is what the rule gives, in its order" '[ -s "$tmp/rule.txt" ] && [ "$(ids "$real")" = "$(ids "$tmp/rule.txt")" ]'
t "list rule: 22 trees, the reference solutions at positions 4 and 13, 20 wrong ones, no tree twice" \
  '[ "$(ids "$real" | grep -c .)" = 22 ] && [ "$(ids "$real" | sed -n "4p;13p" | tr "\n" ,)" = good1,good2, ] && [ "$(ids "$real" | grep -c "^bad-")" = 20 ] && [ -z "$(ids "$real" | sort | uniq -d)" ]'
t "list rule: the first round takes one per rule that has a wrong solution" \
  '[ "$(sed -n "1,12p" "$tmp/rule.txt" | grep -v "reference" | sed "s/.*# //" | tr "\n" ,)" = "money,per line,shown,sums,audit,exchange,journal,config,old data and callers,docs,feature," ]'
o="$(lim 600 env TMPDIR="$tmp/t" HOME="$tmp/real" bash "$vsd/run-review.sh" --check 2>&1)"; rc=$?
t "check: all 22 listed trees build and are judged as their expect files say" '[ "$rc" = 0 ] && has "$o" "22 trees, 0 failed" && [ "$(printf "%s\n" "$o" | grep -c "^ok .*wrong tree judged wrong")" = 20 ] && [ "$(printf "%s\n" "$o" | grep -c "^ok .*good tree judged right")" = 2 ]'
[ "$rc" = 0 ] || printf '%s\n' "$o" | grep -v '^ok'
cp -R "$task" "$tmp/tasks-review/broken"; echo pass > "$tmp/tasks-review/broken/solutions/bad-banker/expect"
echo test_third_parcel_discounted > "$tmp/tasks-review/broken/solutions/good1/expect"
vr VS_REVIEW_TASK="$tmp/tasks-review/broken" -- --check
t "check: a wrong tree said to be right, and a right one said to be wrong, fail it with exit 1" '[ "$rc" = 1 ] && has "$o" "FAIL  bad-banker" && has "$o" "FAIL  good1" && has "$o" "2 failed"'
t "nothing is left in the temp folder of the runner" '[ -z "$(find "$tmp/t" -mindepth 1 -maxdepth 1 -name "vs-*")" ]'

echo; echo "$count cases, $failed failed"; [ "$failed" -eq 0 ]
