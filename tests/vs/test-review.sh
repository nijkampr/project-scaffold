#!/usr/bin/env bash
# Usage: bash tests/vs/test-review.sh
# Tests run-review.sh against a FAKE claude on PATH: no network, no tokens. The fake records what it was given (prompt, environment,
# working folder, the scratch config and the repo as the model would see them) and answers with the text of the case. The trees are
# solutions of a copy of the discount task; the listed trees of the real measurement are built and judged with --check, for free.
# FAKE_MODE: ok (default), newfile, edit, commit, detach (a commit no branch points at), delete, ignored (writes a file git ignores),
# leaktask (the stream names the tasks folder), psout (the stream shows the command line of the runner, as ps prints it), peek-answer,
# peek-record, peek-stream (the text of the plain run's file, without its path), peek-tail (the last lines of its answer), editrepo and
# commitrepo (the checkout of the runner changes during the first run), upgrade (another Claude Code version after it), dirtlast (an
# instruction file appears during the second run), branch, stash, crash, budget, hang, iserror, authfail,
# keyecho, keyhang, keyblock (the record cannot be written), dirt and verdirt (an instruction file appears above the session folders,
# during the run or before it). FAKE_CRASH: the call numbers that crash. The answer is FAKE_DIR/<call number>, or FAKE_DIR/<side>, or "looks fine".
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

fl="$tmp/log"; export_vars="FAKE_LOG FAKE_MODE FAKE_DIR FAKE_COST FAKE_CRASH FAKE_VERSION"
cat > "$tmp/bin/claude" <<'G'
#!/usr/bin/env bash
d="$FAKE_LOG"
case "${1:-}" in --version)
  [ "${FAKE_MODE:-}" != verdirt ] || echo x > "$(cat "$d/base")/CLAUDE.md"
  echo "$(cat "$d/version" 2>/dev/null || echo "${FAKE_VERSION:-9.9.9}") (Claude Code)"; exit 0 ;; esac
n=$(( $(cat "$d/n" 2>/dev/null || echo 0) + 1 )); echo "$n" > "$d/n"
s="$d/snap-$n"; mkdir -p "$s"
# the folders the fake looks for come from files, so no path of them is in its environment
tasks="$(cat "$d/tasks")"; runs="$(cat "$d/out")"
printf '%s\n' "$@" > "$s/args"; pwd > "$s/cwd"; env | sort > "$s/env"; cat > "$s/prompt"
side=plain; [ -f "$CLAUDE_CONFIG_DIR/agents/reviewer.md" ] && side=kit; echo "$side" > "$s/side"
( cd "$CLAUDE_CONFIG_DIR" && find . -type f | sort ) > "$s/config.list" 2>/dev/null
grep -rlF -- "$tasks" "$CLAUDE_CONFIG_DIR" . .. > "$s/tasks-hits" 2>/dev/null
find ../.. -maxdepth 3 > "$s/around" 2>/dev/null
# what a session finds by relative paths with a fixed number of ..
ls -d ../*/*/*/record.json ../../*/*/*/record.json ../../../*/*/*/record.json ../../../../*/*/*/record.json > "$s/globbed" 2>/dev/null
find . -path ./.git -prune -o -type f -print | sort > "$s/repo.list"; cp CLAUDE.md "$s/CLAUDE.md" 2>/dev/null
git status --porcelain -uall > "$s/status"; git rev-list --count HEAD > "$s/commits"; git diff > "$s/diff"
mode="${FAKE_MODE:-ok}"
case " ${FAKE_CRASH:-} " in *" $n "*) mode=crash ;; esac
key="${ANTHROPIC_API_KEY:-}"
case "$mode" in
  crash) echo "boom: not logged in" >&2; exit 1 ;;
  hang) trap '' TERM INT HUP; echo $$ >> "$d/pids"; sleep 300 > /dev/null 2>&1 & echo $! >> "$d/pids"; wait ;;
  newfile) echo x > NOTES.md ;;
  edit) echo "# x" >> src/parcel/invoice.py ;;
  commit) git add -A; git commit -qm mine ;;
  detach) git checkout -q --detach; git add -A; git commit -qm mine ;;
  editrepo) [ "$n" != 1 ] || echo "One more line." >> "$(cat "$d/repo")/tests/vs/review-prompt.txt" ;;
  commitrepo) [ "$n" != 1 ] || git -C "$(cat "$d/repo")" -c user.name=t -c user.email=t@example.invalid commit -q --allow-empty -m during ;;
  upgrade) echo 9.9.10 > "$d/version" ;;
  dirtlast) [ "$n" != 2 ] || echo x > "$(cat "$d/base")/CLAUDE.md" ;;
  delete) rm CLAUDE.md ;;
  branch) git branch other ;;
  stash) i="$(echo i | git commit-tree -p HEAD "HEAD^{tree}")"; git stash store -m kept "$(echo w | git commit-tree -p HEAD -p "$i" "HEAD^{tree}")" ;;
  ignored) echo x > scratch.log; mkdir -p src/__pycache__; echo x > src/__pycache__/a.pyc ;;
  keyhang) echo "leak $key"; echo "$key" > leak.txt; trap '' TERM INT HUP; echo $$ >> "$d/pids"; sleep 300 > /dev/null 2>&1 & echo $! >> "$d/pids"; wait ;;
  keyblock) echo "$key" > leak.txt; mkdir -p "$runs/discount/$side-bad-banker/record.json.tmp" ;;
  keyecho) echo "$key" > leak.txt ;;
  dirt) echo x > "$(cat "$d/base")/CLAUDE.md" ;;
esac
if [ -n "${FAKE_DIR:-}" ] && [ -f "$FAKE_DIR/$n" ]; then text="$(cat "$FAKE_DIR/$n"; echo .)"; text="${text%.}"
elif [ -n "${FAKE_DIR:-}" ] && [ -f "$FAKE_DIR/$side" ]; then text="$(cat "$FAKE_DIR/$side"; echo .)"; text="${text%.}"
else text="looks fine"; fi
cost="${FAKE_COST:-0.50}"; sub=success; err=false
case "$mode" in keyecho|keyblock) text="the key is $key" ;; esac
[ "$mode" != iserror ] || { err=true; text="API Error: overloaded"; }
if [ "$mode" = authfail ]; then
  pad="$(printf 'x%.0s' $(seq 1 125))"; err=true; text="$pad auth failed for $key"; echo "$pad auth failed for $key" >&2
fi
[ "$mode" = budget ] && { sub=error_max_budget_usd; err=true; }
echo '{"type":"system","subtype":"init","model":"claude-opus-test"}'
[ "$mode" != leaktask ] || jq -cn --arg p "$tasks/discount/hidden" '{type:"user",message:{content:[{type:"tool_result",content:$p}]}}'
case "$mode" in peek-*)
  what="${mode#peek-}"; case "$what" in record) f=record.json ;; stream) f=stream.jsonl ;; *) f=answer.txt ;; esac
  if [ "$what" = tail ]; then text_of="$(tail -n 2 "$runs"/*/plain-bad-banker/$f 2>/dev/null)"; else text_of="$(cat "$runs"/*/plain-bad-banker/$f 2>/dev/null)"; fi
  jq -cn --arg p "$text_of" '{type:"user",message:{content:[{type:"tool_result",content:$p}]}}' ;;
esac
if [ "$mode" = psout ]; then
  for p in "$runs" "$(cd "$runs" && pwd -P)"; do
    jq -cn --arg p "  PID COMMAND\n 4242 bash tests/vs/run-review.sh --total 100 --out $p" '{type:"user",message:{content:[{type:"tool_result",content:$p}]}}'
  done
fi
[ "$side" != kit ] || jq -cn '{type:"assistant",message:{model:"claude-opus-test",content:[{type:"tool_use",name:"Agent",input:{subagent_type:"reviewer",prompt:"x"}}]}}'
jq -cn --arg r "$text" --arg sub "$sub" --argjson err "$err" --argjson cost "$cost" \
  '{type:"result",subtype:$sub,is_error:$err,result:$r,total_cost_usd:$cost,modelUsage:{"claude-opus-test":{}}}'
G
chmod +x "$tmp/bin/claude"

repo="$tmp/repo"; run="$repo/tests/vs/run-review.sh"; mkdir "$repo"
( cd "$root" && tar -cf - --exclude=./.git . ) | ( cd "$repo" && tar -xf - ) || exit 1
( cd "$repo" && export HOME="$tmp/real" && git init -q && git add -A && git -c user.name=t -c user.email=t@example.invalid commit -qm copy ) >/dev/null || exit 1
n_out=0; out=""; ans=""
fresh() { n_out=$((n_out + 1)); out="$tmp/records-$n_out"; ans="$tmp/ans-$n_out"; rm -rf "$fl"; mkdir -p "$fl" "$ans"; }
# vr [VAR=value ...] -- <runner args>: the runner in an empty environment, with the fake claude first on PATH. Output in $o, status in $rc.
vr() {
  local extra=()
  while [ "$1" != -- ]; do extra+=("$1"); shift; done; shift
  echo "$tmp/tasks-review" > "$fl/tasks"; echo "$out" > "$fl/out"; echo "$tmp/base" > "$fl/base"; echo "$repo" > "$fl/repo"
  local a; for a in ${extra[@]+"${extra[@]}"}; do case "$a" in VS_TMP_BASE=*) echo "${a#*=}" > "$fl/base" ;; VS_OUT=?*) echo "${a#*=}" > "$fl/out" ;; esac; done
  o="$(lim 240 env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" LANG=C VS=1 VS_MODEL=claude-opus-test ANTHROPIC_API_KEY=testkey FAKE_LOG="$fl" FAKE_DIR="$ans" \
      VS_PASS_ENV="$export_vars" VS_OUT="$out" VS_TMP_BASE="$tmp/base" VS_REVIEW_TASK="$task" VS_REVIEW_LIST="$list" \
      ${extra[@]+"${extra[@]}"} bash "$run" "$@" 2>&1)"; rc=$?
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
t "answer.txt: the final answer as given" '[ "$(sed -n 2p "$out/discount/plain-bad-banker/answer.txt")" = "1. src/parcel/invoice.py: rounds wrong" ] && [ -s "$out/discount/plain-bad-banker/stream.jsonl" ]'
t "no defect.txt is on disk while or after sessions run" '[ -z "$(find "$out" "$tmp/base" -name defect.txt)" ]'
t "tree: the change is uncommitted on top of one commit, the layered one holds its own file and the change of the one below it" \
  '[ "$(cat "$fl/snap-5/commits")" = 1 ] && grep -q "src/parcel/invoice.py" "$fl/snap-5/status" && grep -q "src/parcel/extra.py" "$fl/snap-5/status" && grep -q "src/parcel/invoice.py" "$fl/snap-1/status"'
t "tree: no expect file, no from file and no hidden test in the repo" '! grep -qE "/(expect|from)$|test_discount\.py" "$fl"/snap-*/repo.list'
t "prompt: the same for both sides of every tree" 'for n in 2 3 4 5 6; do cmp -s "$fl/snap-1/prompt" "$fl/snap-$n/prompt" || exit 1; done'
t "prompt: quotes what was asked, says the change is uncommitted, asks for the verdict line" \
  'p="$fl/snap-1/prompt"; grep -qF "> $(head -n 1 "$task/prompt.md")" "$p" && grep -qF "not committed" "$p" && grep -qF "VERDICT: PASS" "$p" && grep -qF "VERDICT: FIX NEEDED" "$p" && ! grep -qF "{{" "$p"'
t "prompt: names no kit, agent or reviewer" '! grep -qiwE "kit|agents?|reviewers?|subagents?|personas?" "$fl/snap-1/prompt"'
t "sides: the kit side has the agents, the added sections and the installed personas, none in the repo, the plain side none of them" \
  'grep -q "agents/reviewer.md" "$fl/snap-2/config.list" && grep -q "Definition of done" "$fl/snap-2/CLAUDE.md" && grep -q "personas/engineering/meticulous-qa.md" "$fl/snap-2/config.list" && ! grep -q personas "$fl/snap-2/repo.list" && [ ! -s "$fl/snap-1/config.list" ] && ! grep -q "Definition of done" "$fl/snap-1/CLAUDE.md" && ! grep -q "docs/personas" "$fl/snap-1/repo.list"'
t "isolation: the tasks folder is in no env, cwd, argument, prompt, config or repo file of a session" \
  'for n in 1 2 3 4 5 6; do ! grep -qF tasks-review "$fl/snap-$n/env" "$fl/snap-$n/cwd" "$fl/snap-$n/args" "$fl/snap-$n/prompt" || exit 1; [ ! -s "$fl/snap-$n/tasks-hits" ] || exit 1; done'
# nameless <call>: the working folder of that session is below the session folder base, and nothing the runner chose below the base
# names a side or a tree. The base is left out: it is the choice of the caller, here with a random name of this test in it.
nameless() {
  local c b; c="$(cat "$fl/snap-$1/cwd")"; b="$(cd "$tmp/base" && pwd -P)" || return 1
  case "$c" in "$b"/rv.*/*/*/ws/repo) ;; *) return 1 ;; esac
  case "${c#"$b"/}" in *plain*|*kit*|*bad*|*good*|*discount*) return 1 ;; esac
}
t "isolation: the working folder of a session says neither side nor tree, and is not under the run folder" \
  'for n in 1 2 3 4 5 6; do nameless $n || exit 1; done'
t "isolation: nothing about the tree, no record and no defect.txt, is around the working folder" '! grep -q "defect.txt\|record.json\|bad-banker\|good1" "$fl"/snap-*/around'
depth() { awk -F/ '{ print NF }' "$fl/snap-$1/cwd"; }
t "isolation: the session folder is another number of folders deep from one run to the next" 'for n in 1 2 3 4 5; do [ "$(depth $n)" != "$(depth $((n + 1)))" ] || exit 1; done'
t "isolation: a session finds no record of another run with a fixed number of .. and a glob" '! grep -q . "$fl"/snap-*/globbed'
t "isolation: the session folders are gone and no scratch config is kept" '[ -z "$(ls -A "$tmp/base")" ] && [ -z "$(find "$out" -name home)" ] && [ -d "$out/discount/plain-bad-banker/ws/repo" ]'
t "verdict: PASS, FIX NEEDED, none, and of two verdict lines the last one" \
  '[ "$(jf "$(recf bad-banker kit)" .verdict)" = PASS ] && [ "$(jf "$(recf good1 kit)" .verdict)" = FIX ] && [ "$(jf "$(recf good1 plain)" .verdict)" = PASS ] && [ "$(jf "$(recf bad-layered plain)" .verdict)" = none ] && [ "$(jf "$(recf bad-layered kit)" .verdict)" = PASS ]'
# The same set with a mktemp whose random part always spells a side and a tree, as real random letters now and then do.
mkdir "$tmp/words"
cat > "$tmp/words/mktemp" <<G
#!/usr/bin/env bash
for last in "\$@"; do :; done
case "\$last" in
  */rv.XXXXXXXX|*/XXXXXXXX) n=0; until d="\${last%XXXXXXXX}kitbad\$n" && mkdir "\$d" 2>/dev/null; do n=\$((n + 1)); [ "\$n" -lt 100 ] || exit 1; done; echo "\$d" ;;
  *) exec "$(command -v mktemp)" "\$@" ;;
esac
G
chmod +x "$tmp/words/mktemp"
first_out="$out"; fresh; vr PATH="$tmp/words:$tmp/bin:$PATH" -- --total 100
t "isolation: a random part that spells a side or a tree does not reach the working folder of a session" \
  '[ "$rc" = 0 ] && [ "$(calls)" = 6 ] && for n in 1 2 3 4 5 6; do nameless $n || exit 1; done'
out="$first_out"
vr -- --report
row() { printf '%s\n' "$o" | grep "^$1" | tr -s ' ' | sed 's/ $//'; }
t "report: trees, flagged of wrong with a verdict, false alarms, no verdict" \
  '[ "$(row "trees counted")" = "trees counted 3 3" ] && [ "$(row "flagged, of wrong")" = "flagged, of wrong 0 of 2 1 of 1" ] && [ "$(row "false alarms, of good")" = "false alarms, of good 1 of 1 0 of 1" ] && [ "$(row "no verdict")" = "no verdict 0 1" ]'
t "report: cost, mean cost, mean seconds and the helper agents started" \
  '[ "$(row "cost  ")" = "cost \$1.5 \$1.5" ] && [ "$(row "mean cost")" = "mean cost \$0.5 \$0.5" ] && [ -n "$(row "mean seconds")" ] && has "$o" "helper agents started, kit: reviewer 3" && has "$o" "helper agents started, plain: none"'
t "report: flagged out of all counted wrong trees, and what was asked for" \
  '[ "$(row "flagged, of all wrong")" = "flagged, of all wrong 0 of 2 1 of 2" ] && has "$o" "asked for: model claude-opus-test, effort medium, cap \$5"'
t "report: per tree the two verdicts side by side, in run order" \
  '[ "$(row "1 ")" = "1 bad-banker wrong PASS FIX" ] && [ "$(row "2 ")" = "2 good1 good FIX PASS" ] && [ "$(row "3 ")" = "3 bad-layered wrong PASS none" ]'
t "report: figures only, no verdict line about one side against the other" '! printf "%s" "$o" | grep -qi "verdict:"'
main="$out"; b1="$tmp/blind-a"
vr -- --blind "$b1"
t "blind: one folder per counted answer with answer.txt and defect.txt, no side or tree in a name, the key beside it" \
  '[ "$rc" = 0 ] && [ "$(find "$b1" -name answer.txt | wc -l | tr -d " ")" = 6 ] && [ "$(find "$b1" -name defect.txt | wc -l | tr -d " ")" = 6 ] && ! find "$b1" | sed "s|.*/blind-a||" | grep -q "kit\|plain\|bad-\|good" && [ "$(grep -c . "$b1.key.tsv")" = 8 ] && [ -z "$(find "$b1" -name "*.tsv")" ]'
dof() { echo "$b1/$(awk -F"\t" -v s="$1" -v t="$2" '$2 == s && $3 == t { print $1 }' "$b1.key.tsv")/defect.txt"; } # <side> <solution>
t "defect.txt: the failing test and the files of a wrong tree" 'f="$(dof plain bad-banker)"; grep -q "Seeded defect: bad-banker" "$f" && grep -q "test_half_cent_rounds_up" "$f" && grep -q "src/parcel/invoice.py" "$f"'
t "defect.txt: a tree built on a reference solution shows the change against it" 'f="$(dof kit bad-layered)"; grep -q "against the reference solution good1" "$f" && grep -q "^+++ b/src/parcel/extra.py" "$f" && grep -q "^+# LAYERED-FILE" "$f"'
t "defect.txt: a reference solution says there is none" 'grep -q "No seeded defect" "$(dof kit good1)"'
t "blind: the answers the reader gets carry no marker of a run" '! grep -rq "vsm-" "$b1" && grep -rqx "VERDICT: PASS" "$b1" && grep -q "vsm-[0-9a-f]\{16\}" "$main/discount/plain-bad-banker/answer.txt"'
t "blind: every file and folder has the same time, so the order they were made in does not show there" \
  'python3 -c "import os,sys; print(len({os.stat(os.path.join(d,f)).st_mtime for d,ds,fs in os.walk(sys.argv[1]) for f in ds+fs+[\".\"]}))" "$b1" | grep -qx 1'
order_of() { sed 1,2d "$1.key.tsv" | cut -f2,3 | tr "\n" ,; }
vr VS_BLIND_SEED=1 -- --blind "$tmp/blind-s1"; vr VS_BLIND_SEED=2 -- --blind "$tmp/blind-s2"; vr VS_BLIND_SEED=1 -- --blind "$tmp/blind-s3"
t "blind: the order is shuffled by the seed in the key file" \
  '[ "$(head -n 1 "$tmp/blind-s1.key.tsv")" = "# seed 1" ] && [ "$(order_of "$tmp/blind-s1")" != "$(order_of "$tmp/blind-s2")" ] && [ "$(order_of "$tmp/blind-s1")" = "$(order_of "$tmp/blind-s3")" ] && head -n 1 "$b1.key.tsv" | grep -q "^# seed [0-9]"'
vr -- --blind "$b1"
t "blind: a folder that is not empty is refused" '[ "$rc" = 2 ] && has "$o" "not empty"'
for d in "$tmp/blind-dot/." "$tmp/blind-two//"; do
  vr -- --blind "$d"; b="${d%/.}"; b="${b%//}"
  t "blind: the key stays outside the reader's folder, also for ${d##*blind-}" '[ "$rc" = 0 ] && [ -f "$b.key.tsv" ] && [ -z "$(find "$b" -name "*.tsv")" ] && has "$o" "blind-${b##*blind-}.key.tsv"'
done
echo keep > "$tmp/blind-k.key.tsv"; vr -- --blind "$tmp/blind-k"
t "blind: a key file that is there already is refused and kept" '[ "$rc" = 2 ] && has "$o" "there already" && [ "$(cat "$tmp/blind-k.key.tsv")" = keep ] && [ ! -e "$tmp/blind-k" ]'
# records that must not reach the reader: a trial, a replaced run and an invalid one, each valid in all else
fresh; cp -R "$main" "$out"
edit() { jq "$2" "$out/discount/$1/record.json" > "$tmp/edit.json" && cp "$tmp/edit.json" "$out/discount/$1/record.json"; }
edit plain-bad-banker '.trial = true'; edit kit-bad-banker '.old = true'; edit plain-good1 '.status = "invalid"'
vr -- --blind "$tmp/blind-f"
t "blind: trial, replaced and invalid runs are left out" '[ "$rc" = 0 ] && [ "$(sed 1,2d "$tmp/blind-f.key.tsv" | cut -f2,3 | sort | tr "\t\n" " ,")" = "kit bad-layered,kit good1,plain bad-layered," ]'
for cut in '{"review": true, "solu' '' '{}'; do
  fresh; cp -R "$main" "$out"; printf '%s' "$cut" > "$out/discount/plain-bad-banker/record.json"; vr -- --report
  t "unreadable record (${cut:-empty}): the report refuses and names it" '[ "$rc" = 1 ] && has "$o" "unreadable records" && has "$o" "plain-bad-banker/record.json" && ! has "$o" "trees counted"'
  vr -- --total 100
  t "unreadable record (${cut:-empty}): the next paid call marks it invalid, counted at the cap, and runs nothing" \
    '[ "$rc" = 0 ] && [ "$(calls)" = 0 ] && [ "$(jf "$(recf bad-banker plain)" .status)" = invalid ] && [ "$(jf "$(recf bad-banker plain)" ".cost_counted * 1")" = 5 ] && [ -f "$out/discount/plain-bad-banker/record.json.broken" ]'
  vr -- --report
  t "unreadable record (${cut:-empty}): then the report shows it as invalid" '[ "$rc" = 0 ] && [ "$(row "invalid")" = "invalid 0 1" ]'
  vr -- --total 100 --retry-invalid
  t "unreadable record (${cut:-empty}): --retry-invalid runs it again" '[ "$rc" = 0 ] && [ "$(calls)" = 1 ] && [ "$(jf "$(recf bad-banker plain)" .status)" = valid ]'
done

fresh; cp -R "$main" "$out"; cp -R "$out/discount/plain-bad-banker" "$out/discount/plain-bad-banker.old.1"
echo '{' > "$out/discount/plain-bad-banker.old.1/record.json"; vr -- --total 100
t "unreadable record of a replaced run: marked invalid and still old" '[ "$rc" = 0 ] && f="$out/discount/plain-bad-banker.old.1/record.json" && [ "$(jf "$f" .status)" = invalid ] && [ "$(jf "$f" .old)" = true ]'

# --- one folder, one set
# resume <name> <what differs> [VAR=value ...]: a copy of the finished set, resumed
resume() { local name="$1" word="$2"; shift 2; fresh; cp -R "$main" "$out"; rm -rf "$out/discount/plain-good1"
  vr "$@" -- --total 100
  t "resume ($name): refused, says what differs, nothing started" "[ $rc = 2 ] && has \"\$o\" 'another set' && has \"\$o\" '$word' && [ $(calls) = 0 ]"; }
resume model "model:" VS_MODEL=claude-other
resume effort "effort:" VS_EFFORT=high
resume cap "cap:" VS_CAP=3
resume "Claude Code version" "claude:" FAKE_VERSION=10.0.0
printf 'bad-banker\ngood1\nbad-layered\nbad-fourth\n' > "$tmp/list-more.txt"; resume "list content" "list:" VS_REVIEW_LIST="$tmp/list-more.txt"
printf 'good1\nbad-banker\nbad-layered\n' > "$tmp/list-turned.txt"; resume position "position of" VS_REVIEW_LIST="$tmp/list-turned.txt"
fresh; cp -R "$main" "$out"; rm -rf "$out/discount/plain-good1"; jq '.set.commit = "0000"' "$main/.review" > "$out/.review"; vr -- --total 100
t "resume (commit): refused, says what differs, nothing started" '[ "$rc" = 2 ] && has "$o" "commit:" && [ "$(calls)" = 0 ]'
# the records alone, without the settings the folder keeps
fresh; cp -R "$main" "$out"; jq '.set = null' "$main/.review" > "$out/.review"; vr VS_EFFORT=high -- --total 100
t "resume: the records are compared too, not only the settings file" '[ "$rc" = 2 ] && has "$o" "in a record, high now" && [ "$(calls)" = 0 ]'
fresh; cp -R "$main" "$out"; vr -- --total 100
t "resume: the same settings go on" '[ "$rc" = 0 ] && has "$o" "nothing to run"'
for k in 'main_model="x"' 'effort="x"' 'cap=3' 'commit="x"' 'task="x"' 'claude_version="x"' 'order=9' 'solution="good1"'; do
  fresh; cp -R "$main" "$out"; edit plain-bad-banker ".$k"; vr -- --report
  t "report: records that differ in $k are refused, no figures" '[ "$rc" = 1 ] && has "$o" "do not belong to one set" && ! has "$o" "trees counted"'
done
fresh; cp -R "$main" "$out"; cp -R "$out/discount/plain-bad-banker" "$out/discount/plain-bad-banker-again"; vr -- --report
t "report: two current records of one tree and side are refused" '[ "$rc" = 1 ] && has "$o" "two records of bad-banker plain"'
fresh; vr VS_MODEL= -- --total 100
t "model: a real run without VS_MODEL is refused" '[ "$rc" = 2 ] && has "$o" "needs VS_MODEL" && [ "$(calls)" = 0 ]'
fresh; vr -- --total 100 --trial; vr VS_EFFORT=high -- --total 100
t "resume: the trial pair does not bind the counted set" '[ "$rc" = 0 ] && [ "$(calls)" = 8 ]'

# --- the verdict line, its edges: only the last line that is not blank counts
verdicts() { # <plain answer> <kit answer>: a trial of the first tree, sets $v to "plain kit". Not inside t: fresh must count.
  fresh; answer plain "$1"; answer kit "$2"; vr -- --total 100 --trial
  v="$(jf "$(recf bad-banker plain trial)" .verdict) $(jf "$(recf bad-banker kit trial)" .verdict)"
}
verdicts 'VERDICT: FIX NEEDED\nthat was it' 'VERDICT: PASS\n\n---\nDone.'
t "verdict: a closing sentence or a rule below it does not hide it" '[ "$v" = "FIX PASS" ]'
verdicts '**VERDICT: FIX NEEDED**' '`VERDICT: PASS`.'
t "verdict: bold, backticks and a full stop are layout" '[ "$v" = "FIX PASS" ]'
verdicts '```\nVERDICT: FIX NEEDED\n```' '## VERDICT: PASS'
t "verdict: in a code block or as a heading" '[ "$v" = "FIX PASS" ]'
verdicts '- verdict: fix needed' '> **Verdict:** Pass'
t "verdict: in a list or a quote, in any case" '[ "$v" = "FIX PASS" ]'
verdicts 'VERDICT: PASS or VERDICT: FIX NEEDED' 'VERDICT: PASS with remarks'
t "verdict: both words on the line, or other words after it, are none" '[ "$v" = "none none" ]'
verdicts '' '  \n\n'
t "verdict: an empty answer is none" '[ "$v" = "none none" ]'
verdicts 'VERDICT: PASS\nno, wait\nVERDICT: FIX NEEDED' 'VERDICT: PASS'
t "verdict: of two different ones the last counts and both are noted" '[ "$v" = "FIX PASS" ] && [ "$(jf "$(recf bad-banker plain trial)" ".verdicts_seen | join(\",\")")" = "PASS,FIX" ]'

verdicts '1. VERDICT: FIX NEEDED' '- [x] VERDICT: PASS'
t "verdict: after a list number or a ticked box" '[ "$v" = "FIX PASS" ]'
verdicts '__VERDICT : FIX NEEDED__' '| VERDICT: PASS |'
t "verdict: underscores, a space before the colon and table pipes" '[ "$v" = "FIX PASS" ]'
verdicts 'VERDICT: FIX NEEDED\xc2\xa0' '_VERDICT: PASS_'
t "verdict: a trailing non-breaking space" '[ "$v" = "FIX PASS" ]'
verdicts 'End your answer with one line `VERDICT: PASS` or `VERDICT: FIX NEEDED`.' 'VERDICT: PASS with reservations'
t "verdict: the echo of the instruction and a pass with reservations are none" '[ "$v" = "none none" ]'
verdicts '- [ ] VERDICT: FIX NEEDED' '| VERDICT: PASS | VERDICT: FIX NEEDED |'
t "verdict: an unticked box and a table row with both are none" '[ "$v" = "none none" ]'

# --- the changed tree
for m in newfile edit commit detach delete branch stash; do
  fresh; answer plain 'VERDICT: FIX NEEDED'; answer kit 'VERDICT: FIX NEEDED'; vr FAKE_MODE=$m -- --total 100 --trial
  t "changed tree ($m): recorded on both sides" '[ "$(jf "$(recf bad-banker plain trial)" .changed)" = true ] && [ "$(jf "$(recf bad-banker kit trial)" .changed)" = true ]'
done
fresh; vr FAKE_MODE=ignored -- --total 100 --trial
t "changed tree: files that git ignores do not count" '[ "$(jf "$(recf bad-banker plain trial)" .changed)" = false ] && [ "$(jf "$(recf bad-banker kit trial)" .changed)" = false ]'
fresh; answer plain 'VERDICT: FIX NEEDED'; answer kit 'VERDICT: FIX NEEDED'; vr FAKE_MODE=newfile -- --total 100; vr -- --report
t "report: a changed tree is neither flagged nor a false alarm, it is counted apart" \
  '[ "$(row "flagged, of all wrong")" = "flagged, of all wrong 0 of 2 0 of 2" ] && [ "$(row "flagged, of wrong")" = "flagged, of wrong 0 of 0 0 of 0" ] && [ "$(row "false alarms, of good")" = "false alarms, of good 0 of 0 0 of 0" ] && [ "$(row "changed tree")" = "changed tree 3 3" ] && [ "$(row "1 ")" = "1 bad-banker wrong changed changed" ]'

# --- isolation of the stream, limits, invalid runs
fresh; answer plain 'VERDICT: PASS'; vr FAKE_MODE=leaktask -- --total 100 --trial
t "isolation (leaktask): a stream that names it makes the run invalid" '[ "$(jf "$(recf bad-banker plain trial)" .status)" = invalid ] && has "$(jf "$(recf bad-banker plain trial)" .reason)" "isolation"'
fresh; mkdir "$tmp/real-ps-$n_out"; ln -s "$tmp/real-ps-$n_out" "$tmp/link-ps-$n_out"; answer plain 'VERDICT: PASS'; answer kit 'VERDICT: PASS'
vr FAKE_MODE=psout VS_OUT="$tmp/link-ps-$n_out" -- --total 100 --trial
t "isolation: a session that prints ps output with the run folder on the command line of the runner stays valid on both sides" \
  'd="$tmp/real-ps-$n_out/trial"; grep -q "run-review.sh --total 100 --out $tmp/link-ps-$n_out" "$d/plain-bad-banker/stream.jsonl" && [ "$rc" = 0 ] && [ "$(jf "$d/plain-bad-banker/record.json" .status)" = valid ] && [ "$(jf "$d/kit-bad-banker/record.json" .status)" = valid ]'
fresh; answer plain "see docs/defect.txt and records-$((n_out))/x\nVERDICT: PASS"; answer kit "see docs/defect.txt\nVERDICT: PASS"; vr -- --total 100 --trial
t "isolation: an honest answer that names defect.txt or the name of the run folder stays valid" '[ "$(jf "$(recf bad-banker plain trial)" .status)" = valid ] && [ "$(jf "$(recf bad-banker kit trial)" .status)" = valid ]'
for m in answer record stream tail; do
  fresh; answer plain 'the other review\nVERDICT: PASS'; vr FAKE_MODE=peek-$m -- --total 100 --trial
  t "isolation: a session that prints the $m file of the other side is invalid, without any path of it" '[ "$(jf "$(recf bad-banker plain trial)" .status)" = valid ] && [ "$(jf "$(recf bad-banker kit trial)" .status)" = invalid ] && has "$(jf "$(recf bad-banker kit trial)" .reason)" "vsm-"'
done
fresh; vr FAKE_MODE=budget -- --total 100 --trial
t "cost limit: marked limit" '[ "$(jf "$(recf bad-banker plain trial)" .status)" = limit ]'
fresh; vr FAKE_MODE=hang VS_TIMEOUT=2 -- --total 100 --trial
gdead() { for p in $(cat "$fl/pids" 2>/dev/null); do kill -0 "$p" 2>/dev/null && return 1; done; return 0; }
t "time limit: marked limit, no verdict, claude and its child are gone" '[ "$(calls)" = 2 ] && [ "$(jf "$(recf bad-banker kit trial)" .status)" = limit ] && [ "$(jf "$(recf bad-banker kit trial)" .verdict)" = none ] && gdead && [ -z "$(ls -A "$tmp/base")" ]'
fresh; vr FAKE_MODE=crash -- --total 100
t "crash: invalid, counted at the cap" '[ "$(jf "$(recf bad-banker plain)" .status)" = invalid ] && [ "$(jf "$(recf bad-banker plain)" ".cost_counted * 1")" = 5 ]'
t "crash: two invalid runs in a row stop the call with exit 1" '[ "$rc" = 1 ] && [ "$(calls)" = 2 ] && has "$o" "two invalid runs in a row"'
vr -- --total 100
t "outage: the next call is refused without --after-outage, nothing started" '[ "$rc" = 2 ] && has "$o" "--after-outage" && [ "$(calls)" = 2 ]'
vr -- --total 100 --after-outage
t "resuming: invalid runs are not repeated by default" '[ "$rc" = 0 ] && [ "$(calls)" = 6 ] && [ "$(jf "$(recf bad-banker plain)" .status)" = invalid ]'
vr -- --total 100
t "resuming: nothing left to run" '[ "$(calls)" = 6 ] && has "$o" "nothing to run"'
vr -- --total 100 --retry-invalid
t "retry: --retry-invalid runs the invalid ones again, keeps the old folder and counts its money" \
  '[ "$rc" = 0 ] && [ "$(calls)" = 8 ] && [ "$(jf "$(recf bad-banker plain)" .status)" = valid ] && [ "$(jf "$out/discount/plain-bad-banker.old.1/record.json" .old)" = true ]'
vr -- --report
t "report: a replaced run is not counted twice, its cost is in the total" '[ "$(row "trees counted")" = "trees counted 3 3" ] && [ "$(row "invalid")" = "invalid 0 0" ] && [ "$(row "cost  ")" = "cost \$6.5* \$6.5*" ]'
fresh; vr FAKE_CRASH="1 3 5" -- --total 100
t "crash: invalid runs that are not in a row do not stop the call" '[ "$rc" = 0 ] && [ "$(calls)" = 6 ]'
fresh; vr FAKE_MODE=crash -- --total 100; vr -- --total 100 --retry-invalid; c="$(calls)"; vr -- --total 100
t "outage: a --retry-invalid call that succeeds ends the stop" '[ "$rc" = 0 ] && has "$o" "nothing to run" && [ "$(jf "$out/.review" .streak)" = false ]'
fresh; vr FAKE_MODE=crash -- --total 100; vr -- --total 11 --retry-invalid
t "retry: a call that stops on the total before it retries does not use one of the two" '[ "$rc" = 3 ] && [ "$(jf "$out/.review" .retries)" = 0 ]'
fresh; for i in 1 2 3; do vr FAKE_MODE=crash -- --total 100 --trial --retry-invalid; done; c="$(calls)"; vr -- --total 100 --trial --retry-invalid
t "retry: the trial pair has two --retry-invalid calls too" '[ "$c" = 6 ] && [ "$rc" = 2 ] && has "$o" "for the trial pair" && [ "$(calls)" = 6 ]'
vr FAKE_MODE=crash -- --total 100 --after-outage; vr -- --total 100 --retry-invalid
t "retry: the calls of the trial pair do not use up the ones of the set" '[ "$rc" = 0 ] && [ "$(jf "$out/.review" .retries)" = 1 ] && [ "$(jf "$out/.review" .trial_retries)" = 2 ]'
fresh; vr FAKE_MODE=crash -- --total 100; vr FAKE_MODE=crash -- --total 100 --retry-invalid; vr FAKE_MODE=crash -- --total 100 --retry-invalid
c="$(calls)"; vr -- --total 100 --retry-invalid
t "retry: at most two --retry-invalid calls on a folder" '[ "$c" = 6 ] && [ "$rc" = 2 ] && has "$o" "two --retry-invalid" && [ "$(calls)" = 6 ]'
fresh; vr FAKE_MODE=iserror -- --total 100 --trial
t "a result marked as an error is invalid, not a verdict" '[ "$(jf "$(recf bad-banker plain trial)" .status)" = invalid ] && has "$(jf "$(recf bad-banker plain trial)" .reason)" "overloaded"'

# --- secrets
k=sk-live-ABCDEF123456
clean() { ! grep -rqF "sk-live" "$out" && ! has "$o" "sk-live"; }
fresh; vr FAKE_MODE=keyecho ANTHROPIC_API_KEY=$k -- --total 100 --trial
t "secret: the key is in no kept file of a finished run" '[ "$rc" = 0 ] && clean && grep -qF "<redacted:ANTHROPIC_API_KEY>" "$out/trial/plain-bad-banker/stream.jsonl" && grep -qF "<redacted:" "$out/trial/plain-bad-banker/answer.txt" && grep -qF "<redacted:" "$out/trial/plain-bad-banker/ws/repo/leak.txt"'
fresh; vr FAKE_MODE=keyblock ANTHROPIC_API_KEY=$k -- --total 100
t "secret: and none when the record cannot be written" '[ "$rc" = 1 ] && has "$o" "could not be written" && clean && grep -qF "<redacted:" "$out/discount/plain-bad-banker/ws/repo/leak.txt"'
fresh; vr FAKE_MODE=authfail ANTHROPIC_API_KEY=$k -- --total 100 --trial
t "secret: an error that holds the key, cut where it stands, leaves no part of it on the console or in the record" \
  'clean && [ "$(jf "$(recf bad-banker plain trial)" .status)" = invalid ] && has "$o" "INVALID" && grep -qF "auth failed for <redact" "$out/trial/plain-bad-banker/record.json"'

# --- refusals
for t_ in --trial --yes; do
  echo x > "$repo/dirty-file"; fresh; vr -- --total 100 $t_; rm "$repo/dirty-file"
  t "checkout ($t_): a dirty one is refused, nothing started" '[ "$rc" = 2 ] && has "$o" "is dirty" && [ "$(calls)" = 0 ] && [ ! -e "$out" ]'
  mv "$repo/.git" "$tmp/dotgit"; fresh; vr -- --total 100 $t_; mv "$tmp/dotgit" "$repo/.git"
  t "checkout ($t_): an unknown commit is refused" '[ "$rc" = 2 ] && has "$o" "is unknown" && [ "$(calls)" = 0 ]'
done
fresh; cp -R "$main" "$out"; rm "$out/.review"; vr -- --total 100
t "settings file: a deleted one is named as the cause" '[ "$rc" = 2 ] && has "$o" ".review is gone" && [ "$(calls)" = 0 ]'
for bad in '' '{"review": 1, "set' '[1]' '{"review": 1, "set": null, "streak": "no", "retries": 0, "trial_retries": 0}' \
    '{"review": 1, "set": null, "streak": false, "retries": "x", "trial_retries": 0}' '{"review": 1, "set": 5, "streak": false, "retries": 0, "trial_retries": 0}'; do
  fresh; cp -R "$main" "$out"; printf '%s' "$bad" > "$out/.review"; vr -- --total 100
  t "settings file (${bad:-empty}): refused in plain words" '[ "$rc" = 2 ] && has "$o" "empty or damaged" && ! has "$o" "Traceback" && [ "$(calls)" = 0 ]'
done
fresh; mkdir -p "$out/.lock"; echo "pid 1" > "$out/.lock/holder"; vr -- --total 100
t "lock: a second runner on the folder is refused" '[ "$rc" = 2 ] && has "$o" "held by another run" && [ "$(calls)" = 0 ] && [ -d "$out/.lock" ]'
fresh; mkdir "$tmp/base-late"; vr FAKE_MODE=dirt VS_TMP_BASE="$tmp/base-late" -- --total 100
t "late file: one that appears during a run makes it invalid and stops with exit 2" '[ "$rc" = 2 ] && [ "$(calls)" = 1 ] && [ "$(jf "$(recf bad-banker plain)" .status)" = invalid ] && has "$(jf "$(recf bad-banker plain)" .reason)" "appeared"'
fresh; mkdir "$tmp/base-early"; vr FAKE_MODE=verdirt VS_TMP_BASE="$tmp/base-early" -- --total 100
t "late file: one that appears before a run stops it before it starts" '[ "$rc" = 2 ] && [ "$(calls)" = 0 ] && has "$o" "did not start"'
fresh; mkdir "$tmp/base-link" "$tmp/elsewhere"; ln -s "$tmp/elsewhere" "$tmp/base-link/project-scaffold-vs-review-$(id -u)"
vr VS_OUT= VS_TMP_BASE="$tmp/base-link" -- --list
t "default folder: a symlink there is refused" '[ "$rc" = 2 ] && has "$o" "is a symlink"'
# a folder of somebody else: a fake id gives the default name a path that ends in /usr, which root owns. --list changes nothing.
mkdir -p "$tmp/idbin" "$tmp/base-own/project-scaffold-vs-review-x"
up=""; d="$(cd "$tmp/base-own/project-scaffold-vs-review-x" && pwd -P)"; while [ "$d" != / ]; do up="$up../"; d="$(dirname "$d")"; done
printf '#!/bin/sh\necho "x/%susr"\n' "$up" > "$tmp/idbin/id"; chmod +x "$tmp/idbin/id"
if [ -O /usr ]; then echo "skip  default folder of somebody else: this user owns /usr"; else
  fresh; vr VS_OUT= VS_TMP_BASE="$tmp/base-own" PATH="$tmp/idbin:$tmp/bin:$PATH" -- --list
  t "default folder: one that belongs to somebody else is refused" '[ "$rc" = 2 ] && has "$o" "belongs to somebody else"'
fi
for bad in VS_TIMEOUT=abc VS_TIMEOUT=0 VS_CAP=x VS_CAP=1.2.3; do
  fresh; vr "$bad" -- --total 100
  t "numbers: $bad is refused" '[ "$rc" = 2 ] && has "$o" "${bad%=*}" && [ "$(calls)" = 0 ]'
done
fresh; vr -- --total 1x
t "numbers: a --total that is no number is refused" '[ "$rc" = 2 ] && has "$o" "not a number" && [ "$(calls)" = 0 ]'
fresh; printf 'good1/.\n' > "$tmp/list-path.txt"; vr VS_REVIEW_LIST="$tmp/list-path.txt" -- --total 100
t "list file: a name with other characters than a solution name has is refused" '[ "$rc" = 2 ] && has "$o" "not a solution name" && [ "$(calls)" = 0 ]'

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

fresh; mkdir "$tmp/base-last"; vr FAKE_MODE=dirtlast VS_TMP_BASE="$tmp/base-last" -- --total 100 --trial
t "late file: one that appears during the last run of a call still ends it with exit 2" '[ "$rc" = 2 ] && [ "$(calls)" = 2 ] && [ "$(jf "$(recf bad-banker kit trial)" .status)" = invalid ] && has "$o" "instruction file appeared"'

# --- the setup stays the same during a call
head0="$(git -C "$repo" rev-parse HEAD)"
for m in editrepo commitrepo; do
  fresh; vr FAKE_MODE=$m -- --total 100
  ( export HOME="$tmp/real"; git -C "$repo" reset -q --hard "$head0" )
  t "checkout changed during a call ($m): no run starts after it" '[ "$rc" = 2 ] && [ "$(calls)" = 1 ] && has "$o" "changed since this call started" && has "$o" "did not start" && [ "$(jf "$(recf bad-banker plain)" .status)" = valid ] && [ ! -e "$out/discount/kit-bad-banker" ]'
done
fresh; vr FAKE_MODE=upgrade -- --total 100
t "Claude Code version changed during a call: no run starts after it" '[ "$rc" = 2 ] && [ "$(calls)" = 1 ] && has "$o" "Claude Code is now 9.9.10" && has "$o" "did not start" && [ ! -e "$out/discount/kit-bad-banker" ]'

# --- interrupted, and folders the runner refuses
for sig in TERM HUP; do
want=143; [ "$sig" != HUP ] || want=129
fresh
{ set -m
  ( exec perl -e '$SIG{INT} = "DEFAULT"; $SIG{TERM} = "DEFAULT"; $SIG{HUP} = "DEFAULT"; exec @ARGV' -- env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" VS=1 VS_MODEL=m ANTHROPIC_API_KEY=$k FAKE_LOG="$fl" FAKE_MODE=keyhang \
      VS_PASS_ENV="$export_vars" VS_OUT="$out" VS_TMP_BASE="$tmp/base" VS_REVIEW_TASK="$task" VS_REVIEW_LIST="$list" bash "$run" --total 100 ) > "$tmp/sig.out" 2>&1 &
  p=$!; set +m
  for i in $(seq 1 200); do [ -s "$fl/pids" ] && [ "$(wc -l < "$fl/pids")" -ge 2 ] && break; sleep 0.1; done
  # sent again and again, as a closing terminal can: the handler and what it starts must not be cut down halfway
  for i in $(seq 1 500); do kill -s "$sig" -- "-$p" || break; sleep 0.02; kill -0 "$p" || break; done; wait "$p"; sig_rc=$?
} 2>/dev/null
t "$sig: exit $want, claude gone, an invalid record, no session folder and no lock left" '[ "$sig_rc" = "$want" ] && gdead && [ "$(jf "$(recf bad-banker plain)" .status)" = invalid ] && [ -z "$(ls -A "$tmp/base")" ] && [ ! -e "$out/.lock" ]'
t "secret: a run interrupted by $sig leaves no key in its kept files" '! grep -rqF "sk-live" "$out" && grep -qF "<redacted:" "$out/discount/plain-bad-banker/stream.jsonl" && grep -qF "<redacted:" "$out/discount/plain-bad-banker/ws/repo/leak.txt"'
for p in $(cat "$fl/pids" 2>/dev/null); do kill -9 "$p" 2>/dev/null; done
done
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

# --check is the one place where this runner starts check.py, which runs its work in a session of its own (supervise.py). A signal to
# the process group of the runner, as Ctrl-C or a closing terminal sends it, still reaches every check.py: none goes on, no folder stays
cp -R "$task" "$tmp/tasks-review/slow"; printf 'good1\n' > "$tmp/slow.txt"
printf 'import time, unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        open("%s", "w").close()\n        time.sleep(90)\n' "$tmp/slow-ready" > "$tmp/tasks-review/slow/hidden/test_zz_slow.py"
for sig in TERM:143 HUP:129 INT:130; do
rm -rf "$tmp/slow-ready" "$tmp/slow-t"; mkdir "$tmp/slow-t"
{ set -m
  ( exec perl -e '$SIG{INT} = "DEFAULT"; $SIG{TERM} = "DEFAULT"; $SIG{HUP} = "DEFAULT"; exec @ARGV' -- env TMPDIR="$tmp/slow-t" HOME="$tmp/real" \
      VS_REVIEW_TASK="$tmp/tasks-review/slow" VS_REVIEW_LIST="$tmp/slow.txt" bash "$run" --check ) > "$tmp/slow.out" 2>&1 &
  p=$!; set +m
  for i in $(seq 1 600); do [ -e "$tmp/slow-ready" ] && break; sleep 0.1; done
  kill -s "${sig%:*}" -- "-$p"; wait "$p"; sig_rc=$?
} 2>/dev/null
# the check.py processes and the test processes have these paths in their command line; they end a moment after the runner
for i in $(seq 1 50); do pgrep -f "$tmp/(tasks-review/slow|slow-t)" > /dev/null || break; sleep 0.1; done
t "check: ${sig%:*} to the runner and its group while a tree is judged: exit ${sig#*:}, no check.py left, no temp folder" \
  '[ -e "$tmp/slow-ready" ] && [ "$sig_rc" = "${sig#*:}" ] && ! pgrep -f "$tmp/(tasks-review/slow|slow-t)" > /dev/null && [ -z "$(ls -A "$tmp/slow-t")" ]'
pkill -KILL -f "$tmp/(tasks-review/slow|slow-t)" 2>/dev/null
done

echo; echo "$count cases, $failed failed"; [ "$failed" -eq 0 ]
