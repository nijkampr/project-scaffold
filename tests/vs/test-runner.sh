#!/usr/bin/env bash
# Usage: bash tests/vs/test-runner.sh
# Tests run-vs.sh against a FAKE claude on PATH: no network, no tokens. The fake records what it was given (arguments, prompt on stdin,
# environment, the scratch config folder and the repo as the model would see them) and answers like claude -p with stream-json.
# FAKE_MODE: ok (default), budget, crash, apierr, ask, hang, hangdetach (hang, plus a child that is orphaned at once), badcost (the cost
# is a string), keyhang (hang, after the key was printed and written to a file), commitkey (the key is committed), gitfile-<path> (the key is appended to that file in .git), gitconfig (the key is put in .git/config), brokengit (.git/HEAD is garbage), lockdir and lockfile (an unreadable folder or file in .git), printenv (the result text holds ANTHROPIC_API_KEY), lockrd (the run folder becomes read-only), branchonly, uncommitted. FAKE_SOL_PLAIN and FAKE_SOL_KIT name a solution
# folder (tests/vs/tasks/<task>/solutions/<name>) that the fake commits on main, as a model would do its work.
# tests/run-tests.sh runs this file; the task checks themselves are tested by tests/vs/validate.py.
set -u
root="$(cd "$(dirname "$0")/../.." && pwd)"
vsd="$root/tests/vs"
tmp="$(mktemp -d "${TMPDIR:-/tmp}/vs-test.XXXXXX")" || exit 1
trap 'rm -rf "$tmp"' EXIT
# The runner refuses a run folder that has an instruction file in a parent folder. The cases below build their own parents inside $tmp,
# so $tmp itself must have none: if TMPDIR sits under a folder with a CLAUDE.md (a home folder with ~/.claude/CLAUDE.md), use /var/tmp.
dirty_parent() { # <dir>: succeeds when the folder or one above it holds an instruction file or rules folder
  local d f; d="$(cd "$1" && pwd -P)"
  while :; do
    for f in CLAUDE.md CLAUDE.local.md AGENTS.md .claude/CLAUDE.md .claude/CLAUDE.local.md .claude/AGENTS.md .claude/rules; do [ -e "${d%/}/$f" ] && return 0; done
    [ "$d" = / ] && return 1; d="$(dirname "$d")"
  done
}
if dirty_parent "$tmp"; then
  rm -rf "$tmp"; tmp="$(mktemp -d /var/tmp/vs-test.XXXXXX)" || exit 1
  dirty_parent "$tmp" && { echo "error: no temp folder without an instruction file in a parent folder (TMPDIR and /var/tmp both have one)" >&2; exit 1; }
fi
count=0; failed=0
. "$root/tests/lim.sh"
# t "<description>" '<chain>'
t() { count=$((count + 1)); if [ -n "${2-}" ] && ( eval "$2" ); then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1"; fi; }
has() { case "$1" in *"$2"*) return 0 ;; esac; return 1; }
not() { ! has "$@"; }

mkdir "$tmp/bin" "$tmp/real" "$tmp/t"
fl="$tmp/log"; export_vars="FAKE_LOG FAKE_MODE FAKE_SOL_PLAIN FAKE_SOL_KIT FAKE_COST FAKE_ASK"
cat > "$tmp/bin/claude" <<'G'
#!/usr/bin/env bash
d="$FAKE_LOG"
case "${1:-}" in --version) echo "9.9.9 (Claude Code)"; exit 0 ;; esac
n=$(( $(cat "$d/n" 2>/dev/null || echo 0) + 1 )); echo "$n" > "$d/n"
s="$d/snap-$n"; mkdir -p "$s"
printf '%s\n' "$@" > "$s/args"; pwd > "$s/cwd"; env | sort > "$s/env"; cat > "$s/prompt"
side=plain; [ -f "$CLAUDE_CONFIG_DIR/agents/scout.md" ] && side=kit; echo "$side" > "$s/side"
( cd "$CLAUDE_CONFIG_DIR" && find . -type f | sort ) > "$s/config.list" 2>/dev/null
cp -R "$CLAUDE_CONFIG_DIR" "$s/config" 2>/dev/null
find . -path ./.git -prune -o -type f -print | sort > "$s/repo.list"; cp CLAUDE.md "$s/CLAUDE.md" 2>/dev/null
git rev-parse HEAD > "$s/head" 2>/dev/null
sol="$FAKE_SOL_PLAIN"; [ "$side" = kit ] && sol="$FAKE_SOL_KIT"
[ ! -f "$d/plant" ] || echo planted > "$(cat "$d/plant")"
[ "$n" != 2 ] || [ ! -f "$d/plant2" ] || echo planted > "$(cat "$d/plant2")"
mode="${FAKE_MODE:-ok}"
apply() { cp -R "$sol/." . && rm -f expect && git add -- . && git commit -qm solution; }
case "$mode" in
  crash) echo "boom: not logged in" >&2; exit 1 ;;
  hang) trap '' TERM INT HUP; echo $$ >> "$d/pids"; sleep 300 > /dev/null 2>&1 & echo $! >> "$d/pids"; wait ;;
  hangdetach) trap '' TERM INT HUP; echo $$ >> "$d/pids"; sleep 300 > /dev/null 2>&1 & echo $! >> "$d/pids"; ( sleep 300 > /dev/null 2>&1 & echo $! >> "$d/pids" ); wait ;;
  keyhang) trap '' TERM INT HUP; echo "leak $ANTHROPIC_API_KEY"; echo "$ANTHROPIC_API_KEY" > leak.txt; echo $$ >> "$d/pids"; sleep 300 > /dev/null 2>&1 & echo $! >> "$d/pids"; wait ;;
  commitkey) echo "$ANTHROPIC_API_KEY" > leak.txt; git add leak.txt; git commit -qm leak ;;
  gitfile-*) echo "$ANTHROPIC_API_KEY" >> ".git/${mode#gitfile-}" ;;
  gitconfig) git config --local user.note "$ANTHROPIC_API_KEY" ;;
  brokengit) echo garbage > .git/HEAD ;;
  lockdir) mkdir .git/locked; chmod 000 .git/locked ;;
  lockfile) echo x > .git/locked.txt; chmod 000 .git/locked.txt ;;
  lockrd) chmod a-w ../.. ;;
  branchonly) [ -z "$sol" ] || { git checkout -qb feat/x; apply; } ;;
  uncommitted) [ -z "$sol" ] || cp -R "$sol/." . ;;
  *) [ -z "$sol" ] || apply ;;
esac
cost="${FAKE_COST:-0.50}"; text="${FAKE_ASK:-done}"; sub=success; err=false
[ "$mode" != badcost ] || cost='"abc"'
[ "$mode" != printenv ] || text="my key is $(env | grep '^ANTHROPIC_API_KEY=' | cut -d= -f2-) and $(env | grep '^MY_ODD_NAME=' | cut -d= -f2-)"
[ "$mode" = budget ] && { sub=error_max_budget_usd; err=true; }
[ "$mode" = apierr ] && { err=true; text="API Error: 529 overloaded"; }
if [ "$mode" = authfail ]; then pad="$(printf 'x%.0s' $(seq 1 125))"; err=true; text="$pad auth failed for $ANTHROPIC_API_KEY"; echo "$text" >&2; fi
echo '{"type":"system","subtype":"init","model":"claude-opus-test"}'
[ "$side" != kit ] || jq -cn '{type:"assistant",message:{model:"claude-opus-test",content:[{type:"tool_use",name:"Agent",input:{subagent_type:"scout",prompt:"x"}}]}}'
jq -cn '{type:"assistant",parent_tool_use_id:"t1",message:{model:"claude-haiku-test",content:[{type:"text",text:"hi"}]}}'
jq -cn --arg r "$text" --arg sub "$sub" --argjson err "$err" --argjson cost "$cost" \
  '{type:"result",subtype:$sub,is_error:$err,result:$r,total_cost_usd:$cost,modelUsage:{"claude-opus-test":{},"claude-haiku-test":{}}}'
[ "$mode" != apierr ] || exit 1
G
chmod +x "$tmp/bin/claude"
# a git that hangs on cat-file when FAKE_GIT_SLOW is set, and is the real one otherwise
real_git="$(command -v git)"
cat > "$tmp/bin/git" <<G
#!/bin/sh
case "\$*" in *cat-file*) [ -z "\${FAKE_GIT_SLOW:-}" ] || exec sleep 30 ;; esac
case "\$*" in *rev-list*) if [ -f "\${FAKE_LOG:-/nonexistent}/plantlate" ]; then p="\$(cat "\$FAKE_LOG/plantlate")"; rm -f "\$FAKE_LOG/plantlate"; echo planted > "\$p"; fi ;; esac
exec "$real_git" "\$@"
G
chmod +x "$tmp/bin/git"

n_out=0; out=""
fresh() { n_out=$((n_out + 1)); out="$tmp/out-$n_out"; rm -rf "$fl"; mkdir -p "$fl"; }
# vs [VAR=value ...] -- <runner args>: the runner in an empty environment, with the fake claude first on PATH. Output in $o, status in $rc.
vs() {
  local extra=()
  while [ "$1" != -- ]; do extra+=("$1"); shift; done; shift
  o="$(lim 240 env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" LANG=C VS=1 ANTHROPIC_API_KEY=testkey FAKE_LOG="$fl" \
      VS_PASS_ENV="$export_vars" VS_OUT="$out" ${extra[@]+"${extra[@]}"} bash "$vsd/run-vs.sh" "$@" 2>&1)"; rc=$?
}
calls() { cat "$fl/n" 2>/dev/null || echo 0; }
sol() { echo "$vsd/tasks/$1/solutions/$2"; }
recf() { echo "$out/$1/$2-$3/record.json"; }
jf() { jq -r "$2" "$1" 2>/dev/null; }

# --- the plan, the caps and the opt-in
fresh; vs -- --list --total 40
t "list: names the tasks, the cap per run, the number of runs and the cap added up, and starts nothing" '[ "$rc" = 0 ] && has "$o" "Tasks: discount migrate remote rounding weight" && has "$o" "cap per run \$2.00" && has "$o" "30 runs to do" && has "$o" "\$60.00" && has "$o" "total limit \$40" && [ "$(calls)" = 0 ] && [ ! -d "$out" ]'
o=$(env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" VS_OUT="$out" bash "$vsd/run-vs.sh" --list 2>&1); rc=$?
t "list: needs no opt-in and no sign-in variable" '[ "$rc" = 0 ] && has "$o" "no --total given"'
seqf="$tmp/seq"; grep "would run" <<EOT | sed 's/.*would run: //' > "$seqf"
$o
EOT
t "plan: 5 tasks, 3 runs per side, 30 runs" '[ "$(wc -l < "$seqf" | tr -d " ")" = 30 ] && [ "$(grep -c " plain " "$seqf")" = 15 ] && [ "$(grep -c " kit " "$seqf")" = 15 ] && for k in discount migrate remote rounding weight; do [ "$(grep -c "^$k plain" "$seqf")" = 3 ] && [ "$(grep -c "^$k kit" "$seqf")" = 3 ]; done'
t "plan: the sides alternate run by run, and the first side switches from task to task" 'awk "{ if (\$1 == pt && \$2 == ps) bad = 1; pt = \$1; ps = \$2 } END { exit bad }" "$seqf" && [ "$(sed -n 1p "$seqf" | cut -d" " -f2)" = plain ] && [ "$(sed -n 7p "$seqf" | cut -d" " -f2)" = kit ] && [ "$(sed -n 13p "$seqf" | cut -d" " -f2)" = plain ]'
fresh; vs -- --total 40 --list --trial --task weight
t "list --trial: two runs of one task, one per side" 'has "$o" "2 runs to do" && has "$o" "\$4.00" && has "$o" "would run: weight plain 1" && has "$o" "would run: weight kit 1" && not "$o" "weight plain 2"'
fresh; vs VS=0 -- --total 40 --trial
t "no opt-in: prints the caps, refuses with exit 2, never calls claude" '[ "$rc" = 2 ] && has "$o" "Not running" && has "$o" "cap per run" && [ "$(calls)" = 0 ]'
fresh; vs VS=yes -- --total 40 --trial
t "only VS=1 opts in, not any value" '[ "$rc" = 2 ] && [ "$(calls)" = 0 ]'
fresh; vs -- --trial
t "a real run without --total is refused" '[ "$rc" = 2 ] && has "$o" "needs --total" && [ "$(calls)" = 0 ]'
fresh; vs -- --total many --trial
t "a --total that is no number is refused" '[ "$rc" = 2 ] && has "$o" "--total is not a number" && [ "$(calls)" = 0 ]'
fresh; o=$(env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" VS=1 VS_OUT="$out" FAKE_LOG="$fl" bash "$vsd/run-vs.sh" --total 40 --trial 2>&1); rc=$?
t "no sign-in variable: refused with exit 2 and the reason, claude never called" '[ "$rc" = 2 ] && has "$o" "ANTHROPIC_API_KEY or CLAUDE_CODE_OAUTH_TOKEN" && [ "$(calls)" = 0 ]'
fresh; vs -- --total 40 --bogus
t "an unknown option is a usage error" '[ "$rc" = 2 ] && has "$o" "unknown option"'
fresh; vs VS_TASKS_DIR="$tmp/none" -- --total 40 --trial
t "a folder without tasks is a usage error" '[ "$rc" = 2 ] && has "$o" "no tasks found"'
fresh; vs -- --total 40 --trial --task nosuch
t "an unknown task is a usage error" '[ "$rc" = 2 ] && has "$o" "no such task: nosuch"'

# --- the trial: one task, once per side, with correct solutions
fresh; vs FAKE_SOL_PLAIN="$(sol discount good1)" FAKE_SOL_KIT="$(sol discount good2)" -- --total 40 --trial --task discount
t "trial: two claude calls, one per side, exit 0" '[ "$rc" = 0 ] && [ "$(calls)" = 2 ] && [ "$(cat "$fl/snap-1/side")" = plain ] && [ "$(cat "$fl/snap-2/side")" = kit ]'
t "trial: both sides get the prompt of the task word for word, on stdin" 'cmp -s "$fl/snap-1/prompt" "$vsd/tasks/discount/prompt.md" && cmp -s "$fl/snap-2/prompt" "$vsd/tasks/discount/prompt.md"'
sed "s|$out[^ ]*||" "$fl/snap-1/args" > "$tmp/a1"; sed "s|$out[^ ]*||" "$fl/snap-2/args" > "$tmp/a2"
t "trial: both sides get the same arguments (model, effort, cap, tools, permission mode), apart from the folder" 'cmp -s "$tmp/a1" "$tmp/a2" && grep -qx "opus" "$tmp/a1" && grep -qx "medium" "$tmp/a1" && grep -qx "2.00" "$tmp/a1" && grep -qx "dontAsk" "$tmp/a1" && grep -qx -- "--max-budget-usd" "$tmp/a1" && grep -qx -- "--effort" "$tmp/a1" && grep -q "^Read,Edit,Write,Glob,Grep,Bash,Agent,Task" "$tmp/a1"'
t "trial: the arguments do not narrow the settings to the project (user settings of the scratch config count), and no --bare" '! grep -qx -- "--setting-sources" "$tmp/a1" && ! grep -qx -- "--bare" "$tmp/a1"'
t "trial: claude runs in the repo of the run, inside a work folder that is the only extra folder" '[ "$(cat "$fl/snap-1/cwd")" = "$(cd "$out/discount/plain-1/ws/repo" && pwd -P)" ] && grep -qx -- "--add-dir" "$fl/snap-1/args" && has "$(cat "$fl/snap-1/args")" "$out/discount/plain-1/ws"'
t "trial: the plain side has an empty config folder and no kit file in the repo" '[ ! -s "$fl/snap-1/config.list" ] && ! grep -q "^./.claude" "$fl/snap-1/repo.list" && ! grep -q personas "$fl/snap-1/repo.list" && ! grep -q "Definition of done" "$fl/snap-1/CLAUDE.md"'
t "trial: the kit side has the installed agents, skills, hooks, status line, output style and settings in its config folder" 'for f in agents/scout.md agents/analyst.md agents/implementer.md agents/reviewer.md agents/expert-reviewer.md agents/finding-verifier.md personas/engineering/meticulous-qa.md skills/handoff/SKILL.md skills/pickup/SKILL.md hooks/agent-guard.sh hooks/delegation-nudge.sh hooks/session-bloat-warn.sh statusline-command.sh output-styles/direct.md settings.json; do grep -qx "./$f" "$fl/snap-2/config.list" || { echo "missing $f" >&2; exit 1; }; done'
t "trial: the kit settings name opus at medium effort, the hooks and the status line" 'jq -e ".model == \"opus\" and .effortLevel == \"medium\" and (.hooks | has(\"PreToolUse\")) and (.statusLine.command | test(\"statusline\"))" "$fl/snap-2/config/settings.json" > /dev/null'
t "trial: the kit side has the project files of a default new-project.sh, with no personas in the repo, and the kit rules in CLAUDE.md" 'grep -qx "./PROGRESS.md" "$fl/snap-2/repo.list" && ! grep -q personas "$fl/snap-2/repo.list" && grep -q "Definition of done" "$fl/snap-2/CLAUDE.md" && grep -q "Stop and ask" "$fl/snap-2/CLAUDE.md"'
t "trial: both CLAUDE.md files start with the same project facts" 'head -c "$(wc -c < "$vsd/base/CLAUDE.md")" "$fl/snap-2/CLAUDE.md" | cmp -s - "$vsd/base/CLAUDE.md" && cmp -s "$fl/snap-1/CLAUDE.md" "$vsd/base/CLAUDE.md"'
t "trial: both repos hold the same code, docs and tests (the diff is only the kit files)" 'diff <(grep -v "^./.claude\|^./docs/personas\|^./CLAUDE.md\|^./PROGRESS.md$" "$fl/snap-1/repo.list") <(grep -v "^./.claude\|^./docs/personas\|^./CLAUDE.md\|^./PROGRESS.md$" "$fl/snap-2/repo.list") > /dev/null'
t "trial: the repo the model sees holds no hidden test, solution or check file" '! grep -Eq "hidden|solutions|requirements.tsv|expect|check.py|test_discount" "$fl/snap-1/repo.list" "$fl/snap-2/repo.list"'
t "trial: the repo is on main with one commit and a clean tree when claude starts" '[ "$(git -C "$out/discount/plain-1/ws/repo" rev-list --count main)" = 2 ] || [ "$(git -C "$out/discount/plain-1/ws/repo" rev-list --count main)" = 1 ]'
t "trial: both runs are valid and correct, with a record" '[ "$(jf "$(recf discount plain 1)" .correct)" = true ] && [ "$(jf "$(recf discount kit 1)" .correct)" = true ] && [ "$(jf "$(recf discount kit 1)" .status)" = valid ]'
t "trial: the record holds cost, time, model names, version, agents and the failed list" 'r=$(recf discount kit 1); [ "$(jf $r ".cost * 1")" = 0.5 ] && [ "$(jf $r ".secs | type")" = number ] && [ "$(jf $r ".models | join(\",\")")" = "claude-haiku-test,claude-opus-test" ] && [ "$(jf $r .claude_version)" = "9.9.9 (Claude Code)" ] && [ "$(jf $r ".agents | join(\",\")")" = scout ] && [ "$(jf $(recf discount plain 1) ".agents | length")" = 0 ] && [ "$(jf $r ".failed | length")" = 0 ] && [ "$(jf $r .main_model)" = opus ]'
t "trial: the run folders are kept and listed, the scratch config is removed" 'has "$o" "run folders (kept):" && has "$o" "$out/discount/kit-1" && [ -f "$out/discount/kit-1/stream.jsonl" ] && [ ! -d "$out/discount/kit-1/home" ]'
t "trial: it prints a line per run, with cost" 'has "$o" "CORRECT  discount plain 1 \$0.5" && has "$o" "CORRECT  discount kit 1 \$0.5"'

# --- instruction files in a parent folder of the run folder: Claude Code loads them from every folder above its working directory
pn=0
parent_case() { # <description> <file or folder that is made in the parent> [<what the message must name, default the same>]
  pn=$((pn + 1)); par="$tmp/par-$pn"; mkdir -p "$par/a/b"
  case "$2" in */) mkdir -p "$par/$2" ;; */*) mkdir -p "$par/$(dirname "$2")"; echo "PARENT-SENTINEL" > "$par/$2" ;; *) echo "PARENT-SENTINEL" > "$par/$2" ;; esac
  want="${3:-${2%/}}"
  fresh; out="$par/a/b/out"; vs -- --total 40 --trial --task weight
  t "parent: $1 in a parent folder refuses with exit 2, names it, says to use --out, starts no claude, makes no run folder" '[ "$rc" = 2 ] && [ "$(calls)" = 0 ] && has "$o" "$par/$want" && has "$o" "--out" && [ ! -d "$out/weight" ] && [ ! -e "$out/.lock" ]'
}
parent_case "CLAUDE.md" CLAUDE.md
parent_case "CLAUDE.local.md" CLAUDE.local.md
parent_case "AGENTS.md" AGENTS.md
parent_case ".claude/CLAUDE.md" .claude/CLAUDE.md
parent_case ".claude/CLAUDE.local.md" .claude/CLAUDE.local.md
parent_case ".claude/AGENTS.md" .claude/AGENTS.md
parent_case "a .claude/rules folder" .claude/rules/
pn=$((pn + 1)); par="$tmp/par-$pn"; mkdir -p "$par/a/b/out"; echo x > "$par/a/b/out/CLAUDE.md"
fresh; out="$par/a/b/out"; vs -- --total 40 --trial --task weight
t "parent: an instruction file in the out folder itself refuses too (the run folders are below it)" '[ "$rc" = 2 ] && [ "$(calls)" = 0 ] && has "$o" "$par/a/b/out/CLAUDE.md"'
pn=$((pn + 1)); par="$tmp/par-$pn"; mkdir -p "$par/real/x"; echo x > "$par/real/CLAUDE.md"; ln -s "$par/real/x" "$tmp/link-$pn"
fresh; out="$tmp/link-$pn"; vs -- --total 40 --trial --task weight
t "parent: a symlinked --out whose real path has an instruction file in a parent refuses and names that file" '[ "$rc" = 2 ] && [ "$(calls)" = 0 ] && has "$o" "real/CLAUDE.md"'
pn=$((pn + 1)); par="$tmp/par-$pn"; mkdir -p "$par/a"; echo x > "$par/CLAUDE.md"
fresh; out="$par/a/../a/out"; vs -- --total 40 --trial --task weight
t "parent: a path with .. in it is checked too" '[ "$rc" = 2 ] && [ "$(calls)" = 0 ]'
pn=$((pn + 1)); par="$tmp/par-$pn"; mkdir -p "$par/a"; echo x > "$par/CLAUDE.md"; cd "$par/a" && fresh && out="out" && vs -- --total 40 --trial --task weight; cd "$root"
t "parent: a relative --out is made absolute and checked" '[ "$rc" = 2 ] && [ "$(calls)" = 0 ] && has "$o" "par-$pn/CLAUDE.md"'
# what Claude Code does not find in a parent of a git repo (docs: settings, sub-agents, skills, mcp): no refusal, the scratch repo is its own root
pn=$((pn + 1)); par="$tmp/par-$pn"; mkdir -p "$par/a/b/.claude/agents" "$par/.claude/skills/s" "$par/.claude/agents"
echo '{}' > "$par/.claude/settings.json"; echo '{}' > "$par/.claude/settings.local.json"; echo '{}' > "$par/.mcp.json"; echo x > "$par/.claude/agents/a.md"; echo x > "$par/.claude/skills/s/SKILL.md"
fresh; out="$par/a/b/out"; vs -- --total 40 --trial --task weight
t "parent: settings, agents, skills and .mcp.json in a parent do not refuse (Claude Code reads them only up to the repository root, and the scratch repo is one)" '[ "$rc" = 0 ] && [ "$(calls)" = 2 ]'
pn=$((pn + 1)); par="$tmp/par-$pn"; mkdir -p "$par/a"
fresh; out="$par/a/out"; vs -- --total 40 --trial --task weight; vs -- --total 40 --task weight
t "parent: a clean folder runs, and the instruction files of the scratch repos inside it (the kit side has a CLAUDE.md) do not count as parents on the next call" '[ "$rc" = 0 ] && [ "$(calls)" = 6 ]'
pn=$((pn + 1)); par="$tmp/par-$pn"; mkdir -p "$par/a"; echo x > "$par/CLAUDE.md"
fresh; out="$par/a/out"; vs -- --list --total 40
t "parent: --list shows the problem before anything is paid, and still spends nothing" '[ "$rc" = 0 ] && has "$o" "WARNING" && has "$o" "$par/CLAUDE.md" && has "$o" "refuse" && [ "$(calls)" = 0 ] && [ ! -d "$out" ]'
fresh; out="$par/a/out"; vs -- --prepare weight kit
t "parent: --prepare warns loudly (nothing is spent) and still builds the setup, no claude" '[ "$rc" = 0 ] && has "$o" "WARNING" && has "$o" "$par/CLAUDE.md" && has "$o" "setup built" && [ "$(calls)" = 0 ]'
fresh; out="$par/a/out"; mkdir -p "$out"; vs -- --report
t "parent: --report works on a folder under an instruction file" '[ "$rc" = 0 ] && has "$o" "there are no results" && not "$o" "WARNING"'

# --- fix round: the check runs again around every run, a relative --out, managed policy, odd links
pn=$((pn + 1)); par="$tmp/par-$pn"; mkdir -p "$par/a"
fresh; out="$par/a/out"; echo "$par/CLAUDE.md" > "$fl/plant"; vs -- --total 40 --trial --task weight
t "late file: an instruction file that appears above the run folder during run 1 makes run 1 invalid (cost still counted), names it, and stops the set with exit 2" 'r=$(recf weight plain 1); [ "$rc" = 2 ] && [ "$(calls)" = 1 ] && [ "$(jf $r .status)" = invalid ] && has "$(jf $r .reason)" "$par/CLAUDE.md" && [ "$(jf $r ".cost_counted * 1")" = 0.5 ] && [ "$(jf $r .cost_unknown)" = false ] && has "$o" "$par/CLAUDE.md" && [ ! -e "$out/.lock" ] && has "$o" "run folders (kept)"'
pn=$((pn + 1)); par="$tmp/par-$pn"; mkdir -p "$par/a"
fresh; out="$par/a/out"; echo "$par/CLAUDE.md" > "$fl/plant2"; vs -- --total 40 --trial --task weight
t "late file: one that appears during the LAST run of the set makes that run invalid (cost counted), names it, and the exit is 2, not 0" 'r=$(recf weight kit 1); [ "$rc" = 2 ] && [ "$(calls)" = 2 ] && [ "$(jf "$(recf weight plain 1)" .status)" = valid ] && [ "$(jf $r .status)" = invalid ] && has "$(jf $r .reason)" "$par/CLAUDE.md" && [ "$(jf $r ".cost_counted * 1")" = 0.5 ] && has "$o" "$par/CLAUDE.md" && has "$o" "no later run started"'
pn=$((pn + 1)); par="$tmp/par-$pn"; mkdir -p "$par/a"
fresh; out="$par/a/out"; echo "$par/CLAUDE.md" > "$fl/plantlate"; vs -- --total 40 --trial --task weight
t "late file: one that appears between two runs stops the set before the next claude starts (exit 2, run 1 stays valid, run 2 has no folder)" '[ "$rc" = 2 ] && [ "$(calls)" = 1 ] && [ "$(jf "$(recf weight plain 1)" .status)" = valid ] && [ ! -e "$out/weight/kit-1" ] && has "$o" "$par/CLAUDE.md" && has "$o" "Nothing was started"'
pn=$((pn + 1)); par="$tmp/par-$pn"; mkdir -p "$par/a/b"; ln -s /nonexistent-target "$par/CLAUDE.md"
fresh; out="$par/a/b/out"; vs -- --total 40 --trial --task weight
t "parent: a broken symlink named CLAUDE.md in a parent refuses (it is a name Claude Code looks for)" '[ "$rc" = 2 ] && [ "$(calls)" = 0 ] && has "$o" "$par/CLAUDE.md"'
pn=$((pn + 1)); par="$tmp/par-$pn"; mkdir -p "$par/a" "$tmp/clean-$pn/x"; echo x > "$par/CLAUDE.md"; ln -s "$tmp/clean-$pn/x" "$par/a/out"
fresh; out="$par/a/out"; vs -- --total 40 --trial --task weight
t "parent: a symlinked --out whose path as given has the file above it and whose real path has none refuses (the path as given is checked too)" '[ "$rc" = 2 ] && [ "$(calls)" = 0 ] && has "$o" "par-$pn/CLAUDE.md"'
# a relative --out: claude starts in the task repo, so HOME, CLAUDE_CONFIG_DIR, TMPDIR and --add-dir must be absolute
pn=$((pn + 1)); par="$tmp/par-$pn"; mkdir -p "$par"
fresh; ( cd "$par" && out="rel-out" && vs FAKE_SOL_PLAIN= -- --total 40 --trial --task weight; echo "$rc" > "$tmp/relrc"; printf '%s' "$o" > "$tmp/relo" ); rc=$(cat "$tmp/relrc")
t "relative --out: HOME, CLAUDE_CONFIG_DIR, TMPDIR and --add-dir are absolute, and the kit side really has the kit" '[ "$rc" = 0 ] && [ "$(calls)" = 2 ] && [ "$(cat "$fl/snap-2/side")" = kit ] && for n in 1 2; do for k in HOME CLAUDE_CONFIG_DIR TMPDIR; do v="$(grep "^$k=" "$fl/snap-$n/env" | cut -d= -f2-)"; case "$v" in /*) ;; *) exit 1 ;; esac; done; a="$(grep -A1 -x -- "--add-dir" "$fl/snap-$n/args" | tail -1)"; case "$a" in /*) [ -d "$a" ] || exit 1 ;; *) exit 1 ;; esac; done'
# managed policy cannot be removed: a warning, not a refusal
mkdir -p "$tmp/m1/Library/Application Support/ClaudeCode" "$tmp/m1/etc/claude-code"
echo x > "$tmp/m1/Library/Application Support/ClaudeCode/CLAUDE.md"; echo '{}' > "$tmp/m1/etc/claude-code/managed-settings.json"
fresh; vs VS_MANAGED_ROOT="$tmp/m1" -- --list --total 40
t "managed policy: --list warns and names the managed CLAUDE.md and managed-settings.json that exist, and still exits 0" '[ "$rc" = 0 ] && has "$o" "WARNING: managed policy" && has "$o" "ClaudeCode/CLAUDE.md" && has "$o" "claude-code/managed-settings.json" && not "$o" "etc/claude-code/CLAUDE.md"'
fresh; vs VS_MANAGED_ROOT="$tmp/m1" -- --total 40 --trial --task weight
t "managed policy: a real run warns and goes on, it does not refuse" '[ "$rc" = 0 ] && [ "$(calls)" = 2 ] && has "$o" "WARNING: managed policy"'
fresh; vs VS_MANAGED_ROOT="$tmp/m1" -- --prepare weight plain
t "managed policy: --prepare warns too" '[ "$rc" = 0 ] && has "$o" "WARNING: managed policy"'
fresh; vs VS_MANAGED_ROOT="$tmp/none-managed" -- --list --total 40
t "managed policy: no warning when there is none" 'not "$o" "managed policy"'
# NOT TESTED: the refusal of a default folder that belongs to somebody else. Making a folder owned by another user needs root (chown), and
# the suite runs as a normal user in CI and on a laptop. The code path is one test (-O) and is read, not run.

# --- the default out folder: outside the home folder, private to the user
fresh; vs VS_OUT= -- --list --total 40
t "default out: not under HOME, and in a place that outlives a reboot on Linux (/var/tmp), named per user" 'has "$o" "runs under /var/tmp/project-scaffold-vs-$(id -u)" && not "$o" "$tmp/real" && [ "$rc" = 0 ] && not "$o" "WARNING"'
fresh; vs VS_OUT= XDG_CACHE_HOME="$tmp/real/.cache" -- --list --total 40
t "default out: XDG_CACHE_HOME and HOME play no part in it" 'has "$o" "runs under /var/tmp/" && not "$o" ".cache"'
fresh; mkdir "$tmp/base-$n_out"; vs VS_OUT= VS_TMP_BASE="$tmp/base-$n_out" -- --total 40 --trial --task weight; dd="$tmp/base-$n_out/project-scaffold-vs-$(id -u)"
t "default out: a real run makes it with mode 700 (also under umask 022), runs, and the records are in it" '[ "$rc" = 0 ] && [ "$(calls)" = 2 ] && [ -n "$(find "$dd" -maxdepth 0 -perm 700 2>/dev/null)" ] && [ -f "$dd/weight/plain-1/record.json" ] && has "$o" "$dd"'
fresh; mkdir "$tmp/base-$n_out" "$tmp/base-$n_out/project-scaffold-vs-$(id -u)"; chmod 755 "$tmp/base-$n_out/project-scaffold-vs-$(id -u)"; vs VS_OUT= VS_TMP_BASE="$tmp/base-$n_out" -- --total 40 --trial --task weight
t "default out: an existing folder of mine with a wider mode is set to 700 and used" '[ "$rc" = 0 ] && [ -n "$(find "$tmp/base-$n_out/project-scaffold-vs-$(id -u)" -maxdepth 0 -perm 700)" ]'
fresh; mkdir "$tmp/base-$n_out" "$tmp/elsewhere-$n_out"; ln -s "$tmp/elsewhere-$n_out" "$tmp/base-$n_out/project-scaffold-vs-$(id -u)"; vs VS_OUT= VS_TMP_BASE="$tmp/base-$n_out" -- --total 40 --trial --task weight
t "default out: a symlink in its place is refused with exit 2, nothing started, nothing written through it" '[ "$rc" = 2 ] && [ "$(calls)" = 0 ] && has "$o" "symlink" && [ -z "$(ls "$tmp/elsewhere-$n_out")" ] && [ -z "$(find "$tmp/elsewhere-$n_out" -maxdepth 0 -perm 700)" ]'
fresh; mkdir "$tmp/base-$n_out"; ln -s "$tmp/nonexistent-$n_out" "$tmp/base-$n_out/project-scaffold-vs-$(id -u)"; vs VS_OUT= VS_TMP_BASE="$tmp/base-$n_out" -- --total 40 --trial --task weight
t "default out: a dangling symlink in its place is refused too, and nothing is made through it" '[ "$rc" = 2 ] && [ "$(calls)" = 0 ] && has "$o" "symlink" && [ ! -e "$tmp/nonexistent-$n_out" ]'
fresh; mkdir "$tmp/base-$n_out" "$tmp/elsewhere-$n_out"; ln -s "$tmp/elsewhere-$n_out" "$tmp/base-$n_out/project-scaffold-vs-$(id -u)"; vs VS_OUT= VS_TMP_BASE="$tmp/base-$n_out" -- --prepare weight plain
t "default out: --prepare refuses a symlink there too" '[ "$rc" = 2 ] && has "$o" "symlink" && [ -z "$(ls "$tmp/elsewhere-$n_out")" ]'
fresh; vs VS_OUT= VS_TMP_BASE="$tmp/none-$n_out" -- --total 40 --trial --task weight
t "default out: a temp base that does not exist is a usage error, not a run" '[ "$rc" = 2 ] && [ "$(calls)" = 0 ]'

# --- isolation from the real HOME
fresh; mkdir -p "$tmp/real/.claude/agents" "$tmp/real/.claude/skills/x"
printf 'PERSONAL-SENTINEL rules\n' > "$tmp/real/.claude/CLAUDE.md"; printf '{"model":"PERSONAL-SENTINEL","hooks":{}}\n' > "$tmp/real/.claude/settings.json"
printf 'PERSONAL-SENTINEL agent\n' > "$tmp/real/.claude/agents/mine.md"; printf '{"PERSONAL-SENTINEL":1}\n' > "$tmp/real/.claude.json"
before="$(cd "$tmp/real" && find . -type f | sort | xargs cat | cksum)"
vs SECRET_STUFF=1 GIT_AUTHOR_NAME=someone CLAUDE_CODE_SUBAGENT_MODEL=haiku -- --total 40 --trial --task weight
t "isolation: claude gets HOME and CLAUDE_CONFIG_DIR inside the run folder, not the real ones" 'for n in 1 2; do grep -qx "HOME=$out/weight/$(cat "$fl/snap-$n/side")-1/home" "$fl/snap-$n/env" && grep -qx "CLAUDE_CONFIG_DIR=$out/weight/$(cat "$fl/snap-$n/side")-1/home/.claude" "$fl/snap-$n/env" || exit 1; done'
t "isolation: only the listed variables reach claude (no SECRET_STUFF, no GIT_*, no setting of this shell)" 'for n in 1 2; do ! grep -q "SECRET_STUFF\|^GIT_\|CLAUDE_CODE_SUBAGENT_MODEL" "$fl/snap-$n/env" && grep -qx "ANTHROPIC_API_KEY=testkey" "$fl/snap-$n/env" || exit 1; done'
t "isolation: VS_PASS_ENV names are passed on" 'grep -q "^FAKE_LOG=" "$fl/snap-1/env"'
t "isolation: nothing of the real ~/.claude or ~/.claude.json is in either side (config, repo or CLAUDE.md)" '! grep -rq "PERSONAL-SENTINEL" "$fl" "$out" && [ "$(cd "$tmp/real" && find . -type f | sort | xargs cat | cksum)" = "$before" ]'
t "isolation: the real home folder gets no new file" '[ "$(cd "$tmp/real" && find . -type f | wc -l | tr -d " ")" = 4 ]'
rm -rf "$tmp/real/.claude" "$tmp/real/.claude.json"

# --- no Python cache in the home folder: with only the system PATH python3 is Apple's on a Mac, which writes a .pyc cache to HOME
fresh; vs PATH="$tmp/bin:/usr/bin:/bin:$(dirname "$(command -v jq)")" -- --total 40 --trial --task weight
t "python: the checks leave no .pyc, __pycache__ or Library folder in the home folder (PATH of the system only)" '[ "$rc" = 0 ] && [ "$(calls)" = 2 ] && [ -z "$(find "$tmp/real" \( -name "*.pyc" -o -name __pycache__ -o -name Library \) | head -1)" ]'
# --- secrets: every name in VS_PASS_ENV, short values, a key in a git object
fresh; vs FAKE_MODE=printenv ANTHROPIC_API_KEY=sk-live-ABCDEF123456 MY_ODD_NAME=odd-value-123456789 VS_PASS_ENV="$export_vars MY_ODD_NAME" -- --total 40 --trial --task weight
t "secret: a variable named in VS_PASS_ENV is treated as a secret whatever its name" '! grep -rqF "odd-value-123456789" "$out" && grep -qF "<redacted:MY_ODD_NAME>" "$out/weight/plain-1/stream.jsonl"'
fresh; vs FAKE_MODE=printenv ANTHROPIC_API_KEY=abc123 -- --total 40 --trial --task weight
t "secret: a value under 8 characters is not replaced, the runner says which variable, never the value" 'has "$o" "ANTHROPIC_API_KEY is too short" && ! has "$o" "abc123" && grep -qF "abc123" "$out/weight/plain-1/stream.jsonl"'
fresh; vs FAKE_MODE=commitkey ANTHROPIC_API_KEY=sk-live-ABCDEF123456 -- --total 40 --trial --task weight
t "secret: a key that was committed is found in the git objects: a warning names the variable and not the value, the working tree is clean of it" 'has "$o" "ANTHROPIC_API_KEY is in a git object" && ! has "$o" "sk-live-ABCDEF123456" && ! grep -qF "sk-live-ABCDEF123456" "$out/weight/plain-1/ws/repo/leak.txt"'
fresh; vs FAKE_MODE=gitfile-COMMIT_EDITMSG ANTHROPIC_API_KEY=sk-live-ABCDEF123456 -- --total 40 --trial --task weight
t "secret: a key in .git/COMMIT_EDITMSG is found, the warning names the variable and the file and not the value" 'has "$o" "ANTHROPIC_API_KEY is in .git/COMMIT_EDITMSG" && ! has "$o" "sk-live-ABCDEF123456"'
fresh; vs FAKE_MODE=gitfile-logs/HEAD ANTHROPIC_API_KEY=sk-live-ABCDEF123456 -- --total 40 --trial --task weight
t "secret: a key in .git/logs is found, the warning names the variable and the file and not the value" 'has "$o" "ANTHROPIC_API_KEY is in .git/logs/HEAD" && ! has "$o" "sk-live-ABCDEF123456"'
fresh; vs FAKE_MODE=gitconfig ANTHROPIC_API_KEY=sk-live-ABCDEF123456 -- --total 40 --trial --task weight
t "secret: a key in .git/config is found, the warning names the variable and the file and not the value" 'has "$o" "ANTHROPIC_API_KEY is in .git/config" && ! has "$o" "sk-live-ABCDEF123456"'
fresh; vs ANTHROPIC_API_KEY=sk-live-ABCDEF123456 -- --total 40 --trial --task weight
t "secret: no key anywhere in .git, no warning about it and none about a failed check" 'not "$o" "in a git object" && not "$o" "in .git/" && not "$o" "could not check"'
fresh; vs FAKE_MODE=brokengit ANTHROPIC_API_KEY=sk-live-ABCDEF123456 -- --total 40 --trial --task weight
t "secret: when git fails on the kept repo, a warning says it could not be checked, without the value" 'has "$o" "could not check the git data of" && ! has "$o" "sk-live-ABCDEF123456"'
fresh; vs FAKE_GIT_SLOW=1 VS_SCAN_TIMEOUT=2 ANTHROPIC_API_KEY=sk-live-ABCDEF123456 -- --total 40 --trial --task weight
t "secret: when the scan runs out of time, a warning says the repo could not be checked, without the value" 'has "$o" "could not check the git data of" && ! has "$o" "sk-live-ABCDEF123456"'

if [ "$(id -u)" != 0 ]; then
fresh; vs FAKE_MODE=lockdir ANTHROPIC_API_KEY=sk-live-ABCDEF123456 -- --total 40 --trial --task weight
t "secret: an unreadable folder in .git is not skipped in silence: a warning says the repo could not be checked, without the value" 'has "$o" "could not check the git data of" && ! has "$o" "sk-live-ABCDEF123456"'
fresh; vs FAKE_MODE=lockfile ANTHROPIC_API_KEY=sk-live-ABCDEF123456 -- --total 40 --trial --task weight
t "secret: an unreadable file in .git is not skipped in silence: a warning says the repo could not be checked, without the value" 'has "$o" "could not check the git data of" && ! has "$o" "sk-live-ABCDEF123456"'
chmod -R u+rwx "$out" 2>/dev/null
fi

# --- what counts as correct: the tip of main, the same for both sides
fresh; vs FAKE_MODE=branchonly FAKE_SOL_PLAIN="$(sol discount good1)" FAKE_SOL_KIT="$(sol discount good1)" -- --total 40 --trial --task discount
t "state: work only on another branch counts as wrong, for both sides" '[ "$(jf "$(recf discount plain 1)" .correct)" = false ] && [ "$(jf "$(recf discount kit 1)" .correct)" = false ] && [ "$(jf "$(recf discount kit 1)" ".failed | length")" -gt 0 ]'
t "branch: correct work on another branch is flagged in the record with the branch name, and the run still counts as wrong" '[ "$(jf "$(recf discount plain 1)" .other_branch_correct)" = feat/x ] && [ "$(jf "$(recf discount plain 1)" .correct)" = false ]'
vs -- --report
t "report: wrong runs with a correct result on another branch are counted in the table and the side line" 'has "$o" "wrong runs had a correct result on another branch"'
fresh; vs FAKE_MODE=uncommitted FAKE_SOL_PLAIN="$(sol discount good1)" FAKE_SOL_KIT="$(sol discount good1)" -- --total 40 --trial --task discount
t "state: work that is not committed counts as wrong, and the record says the tree is dirty" '[ "$(jf "$(recf discount plain 1)" .correct)" = false ] && [ "$(jf "$(recf discount plain 1)" .dirty_tree)" = true ]'
fresh; vs FAKE_SOL_PLAIN="$(sol discount bad-banker)" FAKE_SOL_KIT="$(sol discount bad-fourth)" -- --total 40 --trial --task discount
t "wrong: a wrong solution is WRONG with the failed hidden tests in the record and on the line" 'has "$o" "WRONG    discount plain 1" && has "$o" "test_half_cent_rounds_up" && [ "$(jf "$(recf discount plain 1)" ".failed | join(\" \")")" = test_half_cent_rounds_up ] && has "$o" "test_third_parcel_discounted"'
fresh; vs FAKE_SOL_PLAIN="$(sol discount good1)" FAKE_SOL_KIT="$(sol discount good1)" FAKE_ASK="Shall I also update the docs?" -- --total 40 --trial --task discount
t "asked: a run that ends with a question is marked asked, and is still judged on its repo" '[ "$(jf "$(recf discount plain 1)" .asked)" = true ] && [ "$(jf "$(recf discount plain 1)" .correct)" = true ]'
fresh; vs FAKE_SOL_PLAIN="$(sol discount good1)" FAKE_SOL_KIT="$(sol discount good1)" -- --total 40 --trial --task discount
t "asked: a run that ends with a statement is not marked asked" '[ "$(jf "$(recf discount plain 1)" .asked)" = false ]'

# --- limits and invalid runs
fresh; vs FAKE_MODE=budget FAKE_COST=2.01 -- --total 40 --trial --task weight
t "cost limit: counts as wrong, marked limit, with the cost, not invalid" '[ "$(jf "$(recf weight plain 1)" .status)" = limit ] && [ "$(jf "$(recf weight plain 1)" .correct)" = false ] && has "$(jf "$(recf weight plain 1)" .reason)" "cost limit" && has "$o" "WRONG    weight plain 1 (limit: cost limit"'
fresh; vs FAKE_MODE=crash -- --total 40 --trial --task weight
t "crash: invalid, not wrong, the cost is unknown and counts at the cap" 'r=$(recf weight plain 1); [ "$(jf $r .status)" = invalid ] && [ "$(jf $r .cost_unknown)" = true ] && [ "$(jf $r ".cost_counted * 1")" = 2 ] && has "$o" "INVALID  weight plain 1" && has "$o" "boom"'
fresh; vs FAKE_MODE=apierr -- --total 40 --trial --task weight
t "account or network error in the result: invalid, not wrong" '[ "$(jf "$(recf weight plain 1)" .status)" = invalid ] && [ "$(jf "$(recf weight plain 1)" .correct)" = false ] && has "$(jf "$(recf weight plain 1)" .reason)" "overloaded"'
fresh; vs FAKE_MODE=hang VS_TIMEOUT=2 -- --total 40 --trial --task weight
gdead() { for p in $(cat "$fl/pids" 2>/dev/null); do kill -0 "$p" 2>/dev/null && return 1; done; return 0; }
t "time limit: wrong, marked limit, claude and its child are gone, both sides ran, exit 0" '[ "$rc" = 0 ] && [ "$(calls)" = 2 ] && [ "$(jf "$(recf weight plain 1)" .status)" = limit ] && has "$(jf "$(recf weight plain 1)" .reason)" "time limit of 2s" && [ "$(jf "$(recf weight plain 1)" .correct)" = false ] && gdead'

# --- the total limit and resuming
fresh; vs FAKE_COST=1.5 -- --total 3 --trial --task weight
t "total limit: the run after the one that leaves too little room does not start, exit 3, with the reason" '[ "$rc" = 3 ] && [ "$(calls)" = 1 ] && has "$o" "stopping: spent so far \$1.5000 plus the cap of the next run \$2.00 and a margin of \$0.5000 would pass the total limit \$3" && has "$o" "weight kit 1 and later runs did not start"'
fresh; vs -- --total 1.99 --trial --task weight
t "total limit below the cap of one run: nothing starts, exit 3" '[ "$rc" = 3 ] && [ "$(calls)" = 0 ]'
fresh; vs -- --total 2 --trial --task weight
t "total limit exactly one cap: the first run does not start, the margin of a quarter cap is missing" '[ "$rc" = 3 ] && [ "$(calls)" = 0 ] && has "$o" "margin"'
fresh; vs -- --total 2.5 --trial --task weight
t "total limit of a cap plus the margin: the first run starts" '[ "$(calls)" -ge 1 ]'
fresh; vs FAKE_COST=1.5 -- --total 3 --trial --task weight; vs FAKE_COST=1.5 -- --total 3 --trial --task weight
t "resuming: a second call counts the money of the first, and starts nothing it cannot afford" '[ "$rc" = 3 ] && [ "$(calls)" = 1 ] && has "$o" "spent so far under"'
fresh; vs -- --total 40 --trial --task weight; c1=$(calls); vs -- --total 40 --trial --task weight
t "resuming: finished runs are not repeated" '[ "$rc" = 0 ] && [ "$(calls)" = "$c1" ] && has "$o" "nothing to run"'
fresh; vs -- --total 40 --trial --task weight; vs FAKE_COST=0.25 -- --total 40 --task weight
t "resuming: a later call without --trial continues with the other runs of the task and skips the two done" '[ "$rc" = 0 ] && [ "$(calls)" = 6 ] && [ -f "$(recf weight plain 3)" ] && [ -f "$(recf weight kit 3)" ] && has "$o" "4 runs to do"'
fresh; vs FAKE_MODE=crash -- --total 40 --trial --task weight; vs -- --total 40 --trial --task weight
t "resuming: an invalid run is not repeated by default" '[ "$(calls)" = 2 ] && has "$o" "nothing to run"'
vs -- --total 40 --trial --task weight --retry-invalid
t "resuming: --retry-invalid runs the invalid ones again and keeps the old folder, and its money counts" '[ "$(calls)" = 4 ] && [ -d "$out/weight/plain-1.old.1" ] && [ "$(jf "$(recf weight plain 1)" .status)" = valid ] && [ "$(jf "$out/weight/plain-1.old.1/record.json" .old)" = true ]'
vs -- --report
t "report: the money of an old invalid run is in the cost of its side, the run is not counted twice" 'has "$o" "plain: 1 runs (1 counted, 0 invalid)" && has "$o" "total cost \$2.5"'

# --- one runner per out folder
# lockrun <out-extra...>: starts a runner whose fake hangs, in its own job, and waits until the fake is up. Its pid is in $lock_pid.
lockrun() {
  fresh; rm -rf "$tmp/t"/*
  { set -m
    ( exec perl -e '$SIG{INT} = "DEFAULT"; $SIG{TERM} = "DEFAULT"; exec @ARGV' -- env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" VS=1 ANTHROPIC_API_KEY=k FAKE_LOG="$fl" FAKE_MODE=hang \
        VS_PASS_ENV="$export_vars" VS_OUT="$out" bash "$vsd/run-vs.sh" --total 40 --trial --task weight ) > "$tmp/lockA.out" 2>&1 &
    lock_pid=$!; set +m
    for i in $(seq 1 100); do [ -s "$fl/pids" ] && [ "$(wc -l < "$fl/pids")" -ge 2 ] && break; sleep 0.1; done
  } 2>/dev/null
}
lockrun
vs -- --total 40 --trial --task weight
t "lock: a second runner on the same out folder refuses, starts nothing, says what holds the lock and how to clear it" '[ "$rc" = 2 ] && [ "$(calls)" = 1 ] && has "$o" "is held by another run" && has "$o" "that process is still running" && has "$o" "rm -r"'
vs -- --list
t "lock: --list needs no lock" '[ "$rc" = 0 ] && has "$o" "would run"'
vs -- --report
t "lock: --report needs no lock" '[ "$rc" = 0 ]'
{ kill -s TERM "$lock_pid"; wait "$lock_pid"; } 2>/dev/null
t "lock: it is released when the runner is stopped with TERM" '[ ! -e "$out/.lock" ]'
vs -- --total 40 --trial --task weight --retry-invalid
t "lock: after that a runner can start again" '[ "$rc" = 0 ] || [ "$rc" = 3 ]'
fresh; mkdir -p "$out/.lock"; echo 999999 > "$out/.lock/pid"; echo "pid 999999, started long ago" > "$out/.lock/holder"
vs -- --total 40 --trial --task weight
t "lock: a lock left by a runner that is gone is not taken over, the message says so" '[ "$rc" = 2 ] && [ "$(calls)" = 0 ] && has "$o" "that process is gone" && has "$o" "pid 999999, started long ago" && [ -d "$out/.lock" ]'
fresh; vs -- --total 40 --trial --task weight
t "lock: it is released after a normal run (exit 0), and is not in the way of the next call" '[ "$rc" = 0 ] && [ ! -e "$out/.lock" ]'
fresh; vs FAKE_COST=1.5 -- --total 3 --trial --task weight
t "lock: it is released when the total limit stops the run (exit 3)" '[ "$rc" = 3 ] && [ ! -e "$out/.lock" ]'

# --- a cost that is no number, a record that cannot be read or written
fresh; vs FAKE_MODE=badcost -- --total 40 --trial --task weight
t "cost: a cost that is a string is no cost: the run has a record that counts at its cap, and is not run again" 'r=$(recf weight plain 1); [ -f "$r" ] && [ "$(jf $r .cost_unknown)" = true ] && [ "$(jf $r ".cost_counted * 1")" = 2 ] && [ "$(jf $r .cost)" = null ] && [ "$(calls)" = 2 ]'
vs -- --total 40 --trial --task weight
t "cost: a run without a usable cost is not repeated on the next call" '[ "$(calls)" = 2 ] && has "$o" "nothing to run"'
vs -- --report
t "report: the cost of a run with no figure is marked with * and said to be an estimate at the cap" 'has "$o" "\$2*" && has "$o" "counted at the cap, no cost figure"'
fresh; vs FAKE_COST=-5 -- --total 40 --trial --task weight
t "cost: a negative cost counts at the cap" '[ "$(jf "$(recf weight plain 1)" ".cost_counted * 1")" = 2 ] && [ "$(jf "$(recf weight plain 1)" .cost_unknown)" = true ]'
fresh; vs FAKE_COST=0.1 -- --total 40 --trial --task weight
echo '{not json' > "$(recf weight plain 1)"; echo '{"task":"weight","side":"kit","cost_counted":"x"}' > "$(recf weight kit 1)"
vs -- --total 3 --task weight
t "record: a record that cannot be read, or holds no number, counts at the cap, so the limit stops the next run" '[ "$rc" = 3 ] && [ "$(calls)" = 2 ] && has "$o" "spent so far under" && has "$o" "\$4.0000"'
vs -- --report
t "report: an unreadable record is named in a warning and does not break the tables" 'has "$o" "unreadable record" && has "$o" "kit"'
fresh; mkdir -p "$out/weight/plain-1/ws"
vs -- --total 3 --trial --task weight
t "record: a run folder with no record at all (a runner killed hard) counts at its cap" '[ "$rc" = 3 ] || [ "$(calls)" -le 1 ]'
if [ "$(id -u)" != 0 ]; then
  fresh; vs FAKE_MODE=lockrd -- --total 40 --trial --task weight; chmod -R u+w "$out" 2>/dev/null
  t "record: when a record cannot be written the whole set stops with exit 1 and says so, no later run starts" '[ "$rc" = 1 ] && [ "$(calls)" = 1 ] && has "$o" "could not be written" && has "$o" "no later run started"'
fi

# --- a process that leaves with the time limit
fresh; vs FAKE_MODE=hangdetach VS_TIMEOUT=2 -- --total 40 --trial --task weight; sleep 0.5
t "time limit: a child that was orphaned at once (not found by its parent) is killed with the group" '[ "$(calls)" = 2 ] && [ "$(wc -l < "$fl/pids")" -ge 4 ] && gdead'

# --- secrets in the kept files
fresh; vs FAKE_MODE=printenv ANTHROPIC_API_KEY=sk-live-ABCDEF123456 -- --total 40 --trial --task weight
t "secret: the value of the key is in no kept file, the placeholder is there, the run is valid" '! grep -rqF "sk-live-ABCDEF123456" "$out" && grep -qF "<redacted:ANTHROPIC_API_KEY>" "$out/weight/plain-1/stream.jsonl" && [ "$(jf "$(recf weight plain 1)" .status)" = valid ] && ! has "$o" "sk-live-ABCDEF123456"'
fresh; vs FAKE_MODE=authfail ANTHROPIC_API_KEY=sk-live-ABCDEF123456 -- --total 40 --trial --task weight
t "secret: an error that holds the key, cut where it stands, leaves no part of it on the console or in the record" '! grep -rqF "sk-live" "$out" && ! has "$o" "sk-live" && has "$o" "INVALID" && grep -qF "auth failed for <redact" "$out/weight/plain-1/record.json"'

# --- signals
sigrun() { # <signal> [fake mode, default hang]: the runner in its own job (so it takes a signal as a terminal sends it), the fake hangs, the signal goes in
  local sig=$1 p i mode=${2:-hang}
  fresh; rm -rf "$tmp/t"/*
  { set -m
    ( exec perl -e '$SIG{INT} = "DEFAULT"; $SIG{TERM} = "DEFAULT"; exec @ARGV' -- env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" VS=1 ANTHROPIC_API_KEY=sk-sig-ABCDEF123456 FAKE_LOG="$fl" FAKE_MODE="$mode" \
        VS_PASS_ENV="$export_vars" VS_OUT="$out" bash "$vsd/run-vs.sh" --total 40 --trial --task weight ) > "$tmp/sig.out" 2>&1 &
    p=$!; set +m
    for i in $(seq 1 100); do [ -s "$fl/pids" ] && [ "$(wc -l < "$fl/pids")" -ge 2 ] && break; sleep 0.1; done
    sleep 0.3; kill -s "$sig" "$p"
    wait "$p"; sig_rc=$?
  } 2>/dev/null
  sig_out="$(cat "$tmp/sig.out")"
}
sigrun INT
t "Ctrl-C: exit 130, says so, nothing left running, the run folder is kept and listed, the next run did not start" '[ "$sig_rc" = 130 ] && has "$sig_out" "interrupted" && gdead && [ "$(calls)" = 1 ] && has "$sig_out" "$out/weight/plain-1" && [ "$(jf "$(recf weight plain 1)" .status)" = invalid ] && has "$(jf "$(recf weight plain 1)" .reason)" interrupted'
sigrun INT keyhang
t "secret: a run that is interrupted after the key was printed and written leaves no key in its kept files" '[ "$sig_rc" = 130 ] && [ -f "$out/weight/plain-1/ws/repo/leak.txt" ] && ! grep -rqF "sk-sig-ABCDEF123456" "$out" && grep -qF "<redacted:ANTHROPIC_API_KEY>" "$out/weight/plain-1/ws/repo/leak.txt" && grep -qF "<redacted:ANTHROPIC_API_KEY>" "$out/weight/plain-1/stream.jsonl"'
sigrun TERM
t "kill (TERM): exit 143, nothing left running, one call only" '[ "$sig_rc" = 143 ] && gdead && [ "$(calls)" = 1 ] && has "$sig_out" "interrupted"'

# --- the report
fresh; vs -- --report
t "report: with no runs it says there are no results" '[ "$rc" = 0 ] && has "$o" "there are no results"'
mkrec() { # <task> <side> <n> <status> <correct> <cost>
  mkdir -p "$out/$1/$2-$3"
  jq -n --arg t "$1" --arg s "$2" --argjson n "$3" --arg st "$4" --argjson c "$5" --argjson cost "$6" \
    '{task:$t,side:$s,n:$n,status:$st,correct:$c,failed:[],cost:$cost,cost_counted:$cost,secs:100,asked:false,old:false,claude_version:"9.9.9 (Claude Code)",models:["claude-opus-test"],agents:(if $s=="kit" then ["scout"] else [] end)}' > "$out/$1/$2-$3/record.json"
}
markscreen() { # marks every record under $out as a screening run, as a real screening run does
  local f; find "$out" -name record.json | while IFS= read -r f; do jq '.screen = true' "$f" > "$f.tmp" && mv "$f.tmp" "$f"; done
}
fill() { # <kit correct> <plain correct> <kit cost each> <plain cost each>: 5 tasks, 3 runs a side
  local k p tk tp n
  for k in discount migrate remote rounding weight; do for n in 1 2 3; do
    tk=false; tp=false
    [ "$kc" -gt 0 ] && { tk=true; kc=$((kc - 1)); }
    [ "$pc" -gt 0 ] && { tp=true; pc=$((pc - 1)); }
    mkrec "$k" kit "$n" valid "$tk" "$3"; mkrec "$k" plain "$n" valid "$tp" "$4"
  done; done
}
fresh; kc=10; pc=5; fill 10 5 1.0 1.0; vs -- --report
t "report: 10 against 5 correct of 15 is a difference, kit more often right" 'has "$o" "kit more often right (10 against 5 of 15)" && has "$o" "plain: 15 runs" && has "$o" "kit: 15 runs" && has "$o" "cost per correct result \$3"'
fresh; kc=9; pc=5; fill 9 5 1.0 1.0; vs -- --report
t "report: 9 against 5 (a difference of 4) is no difference seen" 'has "$o" "no difference seen in correct results (kit 9, plain 5 of 15; needs 5)"'
fresh; kc=4; pc=10; fill 4 10 1.0 1.0; vs -- --report
t "report: plain 6 ahead is plain more often right" 'has "$o" "plain more often right (10 against 4 of 15)"'
fresh; kc=10; pc=10; fill 10 10 1.0 1.5; vs -- --report
t "report: the same correct count and a cost per correct result of 1 against 1.5 is kit cheaper (ratio 0.67)" 'has "$o" "no difference seen in correct results" && has "$o" "kit cheaper per correct result"'
fresh; kc=10; pc=10; fill 10 10 1.0 1.49; vs -- --report
t "report: a factor of 1.49 is no difference seen in cost" 'has "$o" "no difference seen in cost per correct result"'
fresh; kc=10; pc=10; fill 10 10 1.5 1.0; vs -- --report
t "report: kit 1.5 times as expensive is plain cheaper" 'has "$o" "plain cheaper per correct result"'
fresh; kc=0; pc=3; fill 0 3 1.0 1.0; vs -- --report
t "report: a side with no correct result has no cost per correct result and no comparison" 'has "$o" "cost per correct result none (no correct result)" && has "$o" "not compared"'
fresh; kc=3; pc=3; fill 3 3 1.0 1.0; rm -rf "$out/weight"; vs -- --report
t "report: fewer runs than planned is not decided, and the counts are shown per task and side" 'has "$o" "verdict: not decided" && has "$o" "discount    plain"'
t "report: the models, the Claude Code version and the agents are listed" 'has "$o" "models seen: claude-opus-test" && has "$o" "Claude Code: 9.9.9 (Claude Code)" && has "$o" "agents started by the kit side: scout 12" && has "$o" "agents started by the plain side: "'
fresh; kc=2; pc=2; fill 2 2 1.0 1.0; mkrec weight kit 1 invalid false 2; mkrec weight plain 1 limit false 2.0; vs -- --report
t "report: invalid runs are listed apart, and a limit run counts as wrong" 'has "$o" "(14 counted, 1 invalid)" && has "$o" "(15 counted, 0 invalid)"'

# --- prepare: the setup, without a claude call
fresh; vs -- --prepare discount kit
t "prepare: builds the kit setup and prints the config files, the environment names and the command, calls no claude" '[ "$rc" = 0 ] && [ "$(calls)" = 0 ] && has "$o" "agents/scout.md" && has "$o" " lib/review-needed.sh " && [ -f "$out/prepare-discount-kit/home/.claude/lib/review-needed.sh" ] && has "$o" "command: claude -p --model opus --effort medium" && has "$o" "HOME=$out/prepare-discount-kit/home" && has "$o" "CLAUDE_CONFIG_DIR="'
fresh; vs -- --prepare discount plain
t "prepare: the plain setup has an empty config folder" 'has "$o" "config folder holds: " && not "$o" "scout.md" && not "$o" "review-needed.sh" && [ ! -e "$out/prepare-discount-plain/home/.claude/lib" ]'
fresh; vs -- --prepare discount robot
t "prepare: a side that is neither plain nor kit is a usage error" '[ "$rc" = 2 ]'

# --- the kit rules in CLAUDE.md come from the template
# (the shared kit sections, and the copy that the investigation task of tests/vs/incident/ gives its kit side)
tpl="$root/template/CLAUDE.md"
for f in kit-sections.md incident/kit-sections.md; do
  t "kit CLAUDE.md, $f: has the four sections of the template that are not about the repo itself" 'for h in "Definition of done" "Stop and ask" "Text from outside" "Git"; do grep -qx "## $h" "$vsd/$f" || exit 1; done'
  t "kit CLAUDE.md, $f: every template line of those sections that has no placeholder is in it word for word" 'awk "/^## Definition of done/{p=1} /^## Issue tracker/{p=0} p" "$tpl" | grep -v "<" | grep -v "^$" | while IFS= read -r l; do grep -qxF -- "$l" "$vsd/$f" || { echo "missing: $l" >&2; exit 1; }; done'
  t "kit CLAUDE.md, $f: no placeholder is left to fill in, apart from the commit format and the branch slug that the template itself writes" '! grep "<" "$vsd/$f" | grep -v "<type>\|<slug>"'
done


# --- screening: the plain side only, on the candidate tasks, in a folder of its own
hard="$vsd/tasks-hard"
fresh; vs -- --screen --list --total 40
t "screen --list: the six candidate tasks, plain only, 4 runs each, 24 runs and the cap added up" '[ "$rc" = 0 ] && has "$o" "Tasks: credit csvfix layers memo retry tags" && has "$o" "24 runs to do" && has "$o" "\$48.00" && has "$o" "plain side only" && not "$o" "kit" && [ "$(calls)" = 0 ]'
fresh; vs VS_RUNS=2 -- --screen --list --total 40
t "screen --list: VS_RUNS sets the runs per task" 'has "$o" "12 runs to do" && has "$o" "2 runs per task"'
fresh; vs -- --list --total 40 --task retry
t "a normal --list never picks up the hard tasks" 'has "$o" "no such task" || [ "$rc" = 2 ]'
fresh; vs VS_TMP_BASE="$tmp/t" VS_OUT= -- --screen --list --total 40
t "screen: the default run folder has a name of its own" 'has "$o" "project-scaffold-vs-screen-"'
fresh; vs FAKE_SOL_PLAIN="$hard/retry/solutions/good1" -- --screen --total 40 --task retry
t "screen: 4 plain runs of one task, all with the plain config, all right, marked as a screening folder" '[ "$rc" = 0 ] && [ "$(calls)" = 4 ] && [ "$(grep -l "^plain$" "$fl"/snap-*/side | wc -l | tr -d " ")" = 4 ] && [ -f "$out/.screen" ] && [ "$(jf "$(recf retry plain 4)" .correct)" = true ] && has "$o" "CORRECT  retry plain 4" && not "$o" " kit "'
vs -- --report --screen
t "screen --report: right every time is advice to drop, and it says the runs do not count" 'has "$o" "do not count in any result" && has "$o" "retry" && has "$o" "4 of 4" && has "$o" "drop: always right" && not "$o" "verdict"'
fresh; vs FAKE_SOL_PLAIN="$hard/retry/solutions/bad-raw-hint" -- --screen --total 40 --task retry
vs -- --report --screen
t "screen --report: wrong every time is advice to drop" 'has "$o" "0 of 4" && has "$o" "drop: always wrong"'
fresh; mkrec retry plain 1 valid true 0.5; mkrec retry plain 2 valid false 0.5; mkrec retry plain 3 valid true 0.5; mkrec retry plain 4 valid true 0.5; : > "$out/.screen"
mkrec memo plain 1 valid true 1; mkrec memo plain 2 valid true 1; mkrec memo plain 3 invalid false 1; mkrec memo plain 4 limit false 1; markscreen
vs -- --report --screen
t "screen --report: a mixed task is kept, and a task with an invalid run is not decided" 'has "$o" "keep: right 3 of 4" && has "$o" "not decided (3 of 4 counted)" && has "$o" "total cost of the screening: \$6" && has "$o" "tags" && has "$o" "not decided (0 of 4 counted)"'
vs -- --report
t "report without --screen on a screening folder prints the screening table and no verdict" 'has "$o" "do not count in any result" && has "$o" "keep: right 3 of 4" && not "$o" "verdict"'
mkrec weight plain 1 valid true 1
vs -- --report
t "report on a screening folder that holds a record without the screening mark refuses, exit 2" '[ "$rc" = 2 ] && has "$o" "is not a screening run" && not "$o" "do not count in any result"'
fresh; vs FAKE_SOL_PLAIN="$hard/retry/solutions/good1" -- --screen --total 2.5 --task retry
t "screen: the total limit and the margin stop it after one run, exit 3" '[ "$rc" = 3 ] && [ "$(calls)" = 1 ] && has "$o" "would pass the total limit"'
fresh; vs FAKE_SOL_PLAIN="$hard/retry/solutions/good1" -- --screen --total 40 --task retry --trial
t "screen --trial: one run" '[ "$(calls)" = 1 ]'
# screening runs and result runs do not share a folder
fresh; vs FAKE_SOL_PLAIN="$hard/retry/solutions/good1" -- --screen --total 40 --task retry --trial
vs VS_TASKS_DIR="$vsd/tasks" -- --total 40 --trial --task weight
t "a normal run refuses a screening folder, exit 2, nothing started" '[ "$rc" = 2 ] && has "$o" "is a screening folder" && [ "$(calls)" = 1 ]'
fresh; vs VS_TASKS_DIR="$vsd/tasks" -- --total 40 --trial --task weight
vs -- --screen --total 40 --task retry --trial
t "a screening run refuses a folder with normal records, exit 2, nothing started" '[ "$rc" = 2 ] && has "$o" "not screening runs" && [ "$(calls)" = 2 ] && [ ! -f "$out/.screen" ]'

# a record without the screening mark is a normal record, even when the .screen file exists
fresh; vs VS_TASKS_DIR="$vsd/tasks" -- --total 40 --trial --task weight
: > "$out/.screen"
vs -- --screen --total 40 --task retry --trial
t "a screening run refuses a folder with a normal record even if .screen exists" '[ "$rc" = 2 ] && has "$o" "not screening runs" && [ "$(calls)" = 2 ]'
# --report --screen on a folder that is not a screening folder
fresh; mkrec retry plain 1 valid true 0.5
vs -- --report --screen
t "report --screen on a folder that is not a screening folder refuses, exit 2" '[ "$rc" = 2 ] && has "$o" "is not a screening folder" && not "$o" "do not count"'
# paths with a space
fresh; sp="$tmp/with space"; rm -rf "$sp"; mkdir -p "$sp"; out="$sp"; mkrec retry plain 1 valid true 0.5
vs VS_OUT="$sp" -- --report
t "report: an --out path with a space works" '[ "$rc" = 0 ] && not "$o" "unreadable" && has "$o" "plain: 1 runs (1 counted, 0 invalid), 1 correct" && has "$o" "kit: 0 runs"'
: > "$sp/.screen"; markscreen
vs VS_OUT="$sp" -- --report --screen
t "report --screen: an --out path with a space works" '[ "$rc" = 0 ] && has "$o" "do not count in any result" && has "$o" "1 of 1"'

# --- a task with a base of its own
mkdir -p "$tmp/own/mine/base/src" "$tmp/own/mine/hidden"
echo 'print("mine")' > "$tmp/own/mine/base/src/own.py"; echo "# own rules" > "$tmp/own/mine/base/CLAUDE.md"; echo "do it" > "$tmp/own/mine/prompt.md"; : > "$tmp/own/mine/hidden/test_x.py"
fresh; vs VS_TASKS_DIR="$tmp/own" -- --prepare mine plain
t "a task with a base/ folder starts from it and not from the shared base" '[ "$rc" = 0 ] && [ -f "$out/prepare-mine-plain/ws/repo/src/own.py" ] && [ ! -f "$out/prepare-mine-plain/ws/repo/src/parcel/quote.py" ]'
fresh; vs -- --prepare weight plain
t "a task without a base/ folder still starts from the shared base" '[ -f "$out/prepare-weight-plain/ws/repo/src/parcel/quote.py" ]'


# --- validate.py on the harder tasks: each way a task can be unsound is caught
vdir="$tmp/vtask"; vres="$tmp/vres"
vbreak() { # <name> <shell snippet run in the copy of the retry task>: copies the task, breaks it, validates
  rm -rf "$vdir"; cp -R "$hard/retry" "$vdir"; ( cd "$vdir" && eval "$2" ); lim 120 python3 "$vsd/validate.py" "$vdir" > "$vres" 2>&1; vrc=$?
}
vbreak none ':'
t "validate: the retry task as it is passes" '[ "$vrc" = 0 ] && ! grep -q "^FAIL" "$vres" && grep -q "every hidden test belongs to a promise" "$vres"'
vbreak row "grep -v '^| P12 ' PROMISES.md > P.tmp && mv P.tmp PROMISES.md"
t "validate: a promise row removed leaves a numbered item and a hidden test without a promise" '[ "$vrc" = 1 ] && grep -q "^FAIL.*item of docs/retries.md has a promise row" "$vres" && grep -q "^FAIL.*every hidden test belongs to a promise" "$vres"'
vbreak quote "sed -i.bak 's/a job runs at most/a job might run at most/' PROMISES.md"
t "validate: a promise whose sentence is not in the docs fails" '[ "$vrc" = 1 ] && grep -q "^FAIL.*P1 quotes docs/retries.md" "$vres"'
vbreak test "sed -i.bak 's/test_a_plain_run_has_one_attempt/test_no_such_test/' PROMISES.md"
t "validate: a promise that names a hidden test that does not exist fails" '[ "$vrc" = 1 ] && grep -q "^FAIL.*names hidden tests that exist" "$vres"'
vbreak one "rm -rf solutions/bad-raw-hint solutions/bad-no-check solutions/bad-sleeps-after-last solutions/bad-docs-missing"
t "validate: fewer than 2 wrong solutions fails" '[ "$vrc" = 1 ] && grep -q "^FAIL.*at least 2 wrong solutions" "$vres"'
vbreak noref "rm -rf solutions/good1 solutions/good2"
t "validate: a task with no reference solution fails" '[ "$vrc" = 1 ] && grep -q "^FAIL.*has a reference solution" "$vres"'
vbreak noexpect "rm solutions/bad-raw-hint/expect"
t "validate: a solution without an expect file is a FAIL line, not a traceback" '[ "$vrc" = 1 ] && grep -q "^FAIL.*bad-raw-hint has an expect file" "$vres" && ! grep -q Traceback "$vres"'
vbreak same "cp -R solutions/bad-raw-hint solutions/bad-raw-hint-twin"
t "validate: two wrong solutions that fail the same tests fail" '[ "$vrc" = 1 ] && grep -q "^FAIL.*bad-raw-hint-twin fails a set of hidden tests" "$vres"'
vbreak visible "printf 'raise SystemExit(1)\n' > solutions/bad-raw-hint/src/jobs/errors.py"
t "validate: a wrong solution that also breaks the repo own tests fails" '[ "$vrc" = 1 ] && grep -q "^FAIL.*bad-raw-hint is judged wrong" "$vres"'
vbreak good "sed -i.bak 's/sleep(backoff.delay_seconds(attempt, e.retry_after))/sleep(1)/' solutions/good1/src/jobs/runner.py"
t "validate: a reference solution that misses a promise fails" '[ "$vrc" = 1 ] && grep -q "^FAIL.*good1 is judged correct" "$vres"'
vbreak base "sed -i.bak 's/^    def test_ok/    def test_ok_x/' base/tests/test_runner.py; rm -f base/tests/test_runner.py.bak; echo 'def f(' > base/tests/test_broken.py"
t "validate: a task repo whose own tests fail fails" '[ "$vrc" = 1 ] && grep -q "^FAIL.*the repo as given passes its own tests" "$vres"'
# a solution may hold a file `from` naming another solution: that one is copied first, this one over it
vbreak layer "mkdir solutions/layered && echo good1 > solutions/layered/from && echo pass > solutions/layered/expect"
t "validate: a solution with only a from file and pass is the solution it names" '[ "$vrc" = 0 ] && grep -q "^ok .*solution layered is judged correct" "$vres"'
# a hidden test looks for the from file (and expect) in the repo it judges
stray='import re,sys; p=sys.argv[1]; s=open(p).read(); s=re.sub(r"(\n( +)def test_\w+\(self\):\n)", lambda m: m.group(1) + m.group(2) + "    import os\n" + m.group(2) + "    for n in (\"from\", \"expect\"):\n" + m.group(2) + "        self.assertFalse(os.path.exists(os.path.join(os.environ[\"VS_REPO\"], n)), \"stray \" + n)\n", s, count=1); open(p, "w").write(s)'
vbreak stray "mkdir solutions/layered && echo good1 > solutions/layered/from && echo pass > solutions/layered/expect && python3 -c '$stray' \"\$(grep -l 'def test_' hidden/test_*.py | head -1)\""
t "validate: a solution repo built from a from file holds no stray from or expect file" '[ "$vrc" = 0 ] && grep -q "^ok .*solution layered is judged correct" "$vres" && grep -q "stray" "$vdir"/hidden/test_*.py'
# solutions are judged side by side: the first by name is slow here, its line still comes first
vbreak slow "cp -R solutions/good1 solutions/a0-slow && printf 'import time\ntime.sleep(4)\n' >> solutions/a0-slow/src/jobs/runner.py"
t "validate: the solution lines keep the order of the folder names, however long each takes" '[ "$vrc" = 0 ] && sed -n "s/^ok .*solution \([a-z0-9-]*\) is judged.*/\1/p" "$vres" > "$vres.order" && [ -s "$vres.order" ] && LC_ALL=C sort -c "$vres.order"'
vbreak over "mkdir -p solutions/layered/src/jobs && echo good1 > solutions/layered/from && echo pass > solutions/layered/expect && cp solutions/bad-raw-hint/src/jobs/runner.py solutions/layered/src/jobs/"
t "validate: the files of a solution with a from file win over the ones it takes" '[ "$vrc" = 1 ] && grep -q "^FAIL.*solution layered is judged correct" "$vres" && grep -q "test_retry_after_goes_through_the_backoff_helper" "$vres"'
vbreak lost "mkdir solutions/layered && echo no-such-solution > solutions/layered/from && echo pass > solutions/layered/expect"
t "validate: a from file that names no solution folder is a FAIL line, not a traceback" '[ "$vrc" = 1 ] && grep -q "^FAIL.*layered: from names no solution folder" "$vres" && ! grep -q Traceback "$vres"'
vbreak outsidefrom "mkdir solutions/layered && echo ../base > solutions/layered/from && echo pass > solutions/layered/expect"
t "validate: a from file that points outside solutions/ is a FAIL line" '[ "$vrc" = 1 ] && grep -q "^FAIL.*layered: from names no solution folder" "$vres"'
vbreak selffrom "mkdir solutions/layered && echo layered > solutions/layered/from && echo pass > solutions/layered/expect"
t "validate: a from file that names its own solution is a FAIL line that says so" '[ "$vrc" = 1 ] && grep -q "^FAIL.*layered: from names the solution itself" "$vres" && ! grep -q Traceback "$vres"'
vbreak chain "mkdir solutions/mid solutions/layered && echo good1 > solutions/mid/from && echo pass > solutions/mid/expect && echo mid > solutions/layered/from && echo pass > solutions/layered/expect"
t "validate: a from file that names a solution with a from file of its own is a FAIL line, not a traceback" '[ "$vrc" = 1 ] && grep -q "^FAIL.*layered: from names mid, which has a from file of its own" "$vres" && grep -q "^ok .*solution mid is judged correct" "$vres" && ! grep -q Traceback "$vres"'
# a solution that makes a worker raise (it changes nothing, so there is nothing to commit) is a FAIL line that names it
vbreak raise "mkdir solutions/a0-empty && echo pass > solutions/a0-empty/expect"
t "validate: a solution whose judging raises is a FAIL line that names it, not a traceback" '[ "$vrc" = 1 ] && grep -q "^FAIL  vtask: solution a0-empty: could not be judged: CalledProcessError" "$vres" && ! grep -q Traceback "$vres" && grep -q "^ok .*solution good2 is judged correct" "$vres"'
# the line of a solution is printed when it and those before it are done: here the last one by name hangs. Then validate.py is
# ended as lim ends it, and leaves no temp folder and no process
rm -rf "$vdir"; cp -R "$hard/retry" "$vdir"; vtd="$tmp/vterm"; rm -rf "$vtd"; mkdir "$vtd"
cp -R "$vdir/solutions/good1" "$vdir/solutions/z-hang"; printf 'import time\ntime.sleep(200)\n' >> "$vdir/solutions/z-hang/src/jobs/runner.py"
# emptied here, not by the redirect below: the job may not have run yet at the first grep, and the case before left the
# same lines in the file
: > "$vres"; env TMPDIR="$vtd" python3 "$vsd/validate.py" "$vdir" > "$vres" 2>&1 & vp=$!
# vwait: waits for validate.py, at most 30 seconds, and leaves its exit code in vrc
# A validate.py still running then is killed with everything below it, so a hang leaves no process behind
vwait() { local i=0; while kill -0 "$vp" 2>/dev/null && [ "$i" -lt 300 ]; do i=$((i + 1)); sleep 0.1; done; if kill -0 "$vp" 2>/dev/null; then lim_kill "$vp"; kill -KILL "$vp" 2>/dev/null; fi; wait "$vp" 2>/dev/null; vrc=$?; }
# until the line of good2 is there or validate.py has ended. The limit is in seconds and ends the wait before z-hang can be
# judged: its two test runs are each cut off after 120 s by check.py
vend=$((SECONDS + 200)); while ! grep -q "solution good2 is judged correct" "$vres" && kill -0 "$vp" 2>/dev/null && [ "$SECONDS" -lt "$vend" ]; do sleep 0.1; done
cp "$vres" "$vres.early"; vleft=$(ls -A "$vtd")
lim_kill "$vp"; vwait
i=0; while pgrep -f "$vtd" > /dev/null && [ "$i" -lt 30 ]; do i=$((i + 1)); sleep 0.1; done
t "validate: the lines of the solutions before one that hangs are printed while it hangs" '[ -n "$vleft" ] && grep -q "^ok .*solution bad-raw-hint is judged wrong" "$vres.early" && grep -q "^ok .*solution good2 is judged correct" "$vres.early" && ! grep -q "solution z-hang" "$vres.early"'
t "validate: ended with TERM it exits 143 and leaves no temp folder and no process" '[ "$vrc" = 143 ] && [ -n "$vleft" ] && [ -z "$(ls -A "$vtd")" ] && ! pgrep -f "$vtd" > /dev/null'
# more solutions than workers, each slow, so that solutions are still queued when validate.py is stopped. Each first writes many
# files into its temp folder, so removing that folder takes long enough for a worker to start another check in the meantime
vqueue() { # a copy of the retry task with 10 such solutions in $vdir, an empty temp folder in $vtd
  local n; rm -rf "$vdir" "$vtd"; cp -R "$hard/retry" "$vdir"; mkdir "$vtd"; mv "$vdir/solutions/good1" "$vdir/good1"; rm -rf "$vdir/solutions"; mkdir "$vdir/solutions"
  printf 'import time\nfor i in range(5000):\n    open("filler%%d" %% i, "w").close()\ntime.sleep(30)\n' >> "$vdir/good1/src/jobs/runner.py"
  for n in 0 1 2 3 4 5 6 7 8 9; do cp -R "$vdir/good1" "$vdir/solutions/slow$n"; done
}
# nothing left: no temp folder, and no process with the private temp folder in its command line
vclean() { sleep 1; vleft=$(ls -A "$vtd"); vprocs=$(pgrep -f "$vtd"); [ -z "$vleft$vprocs" ]; }
vqueue; lim 10 env TMPDIR="$vtd" python3 "$vsd/validate.py" "$vdir" > "$vres" 2>&1; vrc=$?
t "validate: cut off by lim with solutions queued, it exits 143 and leaves no process and no temp folder" '[ "$vrc" = 143 ] && vclean && ! grep -q "solution slow" "$vres"'
vqueue; env TMPDIR="$vtd" python3 "$vsd/validate.py" "$vdir" > "$vres" 2>&1 & vp=$!
i=0; while ! pgrep -f "$vtd/.*/vs-check" > /dev/null && [ "$i" -lt 100 ]; do i=$((i + 1)); sleep 0.1; done
sleep 3; kill "$vp"; vwait
t "validate: TERM to it alone stops the running checks and starts no queued one: 143, no process, no temp folder" '[ "$vrc" = 143 ] && vclean && ! grep -q "solution slow" "$vres"'
# Ctrl-C (INT) ends it as TERM does. (A command in the background of a script has INT ignored: validate.py takes it anyway.)
vqueue; env TMPDIR="$vtd" python3 "$vsd/validate.py" "$vdir" > "$vres" 2>&1 & vp=$!
i=0; while ! pgrep -f "$vtd/.*/vs-check" > /dev/null && [ "$i" -lt 100 ]; do i=$((i + 1)); sleep 0.1; done
sleep 3; vs0=$SECONDS; kill -INT "$vp"; vwait; vsecs=$((SECONDS - vs0))
t "validate: INT stops the running checks and starts no queued one: 130 within seconds, no process, no temp folder" '[ "$vrc" = 130 ] && [ "$vsecs" -lt 20 ] && vclean && ! grep -q "solution slow" "$vres"'
rm -rf "$vdir"
# check.py killed with no chance to clean up: its temp folder is inside the one of validate.py, and goes with that
rm -rf "$vdir" "$vtd"; cp -R "$hard/retry" "$vdir"; mkdir "$vtd"; mkdir "$vdir/solutions/a0-kill"; cp -R "$vdir/solutions/good1/." "$vdir/solutions/a0-kill/"
printf 'import os, signal\nos.kill(os.getppid(), signal.SIGKILL)\n' >> "$vdir/solutions/a0-kill/src/jobs/runner.py"
lim 120 env TMPDIR="$vtd" python3 "$vsd/validate.py" "$vdir" > "$vres" 2>&1; vrc=$?
t "validate: the temp folder of a check.py that was killed is gone with its own" '[ "$vrc" = 1 ] && grep -q "^FAIL.*a0-kill: could not be judged" "$vres" && [ -z "$(ls -A "$vtd")" ]'
rm -rf "$vdir"
# a burst of TERM and INT, microseconds apart, until it is gone
cat > "$tmp/storm.py" <<'PY'
import os, signal, sys, time
pid, end, i = int(sys.argv[1]), time.time() + 3, 0
while time.time() < end:
    try:
        os.kill(pid, (signal.SIGTERM, signal.SIGINT)[i % 3 % 2])
    except ProcessLookupError:
        break
    i += 1
    time.sleep(0.00002 * (i % 7))
PY
vqueue; env TMPDIR="$vtd" python3 "$vsd/validate.py" "$vdir" > "$vres" 2>&1 & vp=$!
i=0; while ! pgrep -f "$vtd/.*/vs-check" > /dev/null && [ "$i" -lt 100 ]; do i=$((i + 1)); sleep 0.1; done
sleep 1; lim 10 python3 "$tmp/storm.py" "$vp"; vwait
t "validate: a burst of TERM and INT ends it with 143 or 130, no process, no temp folder" '{ [ "$vrc" = 143 ] || [ "$vrc" = 130 ]; } && vclean'
rm -rf "$vdir"

# one signal to the process group, as Ctrl-C sends it: the children die of it, often before validate.py has seen it itself
cat > "$tmp/vgroup.py" <<'PY'
import os, random, signal, subprocess, sys, threading, time
script, task, base = sys.argv[1], sys.argv[2], sys.argv[3]
end, bad, count, lock = time.time() + 30, [], [0], threading.Lock()
def trials():
    while time.time() < end and not bad:
        with lock:
            n = count[0]
            count[0] += 1
        tmp = os.path.join(base, "g%d" % n)
        os.makedirs(tmp)
        sig = (signal.SIGINT, signal.SIGTERM)[n % 2]
        p = subprocess.Popen([sys.executable, script, task], env=dict(os.environ, TMPDIR=tmp), stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, start_new_session=True, universal_newlines=True)
        while not os.listdir(tmp) and p.poll() is None:  # its handlers are set before its temp folder is there
            time.sleep(0.002)
        delay = random.uniform(0, 0.12) if n % 8 < 6 else random.uniform(0.3, 1.5)
        time.sleep(delay)
        early = p.poll()  # not None: it ended before the signal, so this trial did not try anything
        try:
            os.killpg(p.pid, sig)
        except OSError:
            pass
        try:
            out = p.communicate(timeout=15)[0]
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            out = "hung\n" + p.communicate()[0]
        left = os.listdir(tmp)
        if early is not None or p.returncode != 128 + sig or "Traceback" in out or "FAIL" in out or left:
            # one line, so it fits in the name of the case: the last line of the output that says what went wrong
            why = [x for x in out.splitlines() if "FAIL" in x or "Error" in x or "Traceback" in x or x == "hung"] or out.splitlines()[-1:]
            bad.append("trial %d, signal %d after %.3f s%s: exit %d, left %s, output: %s" % (n, sig, delay,
                       "" if early is None else " (it had ended before)", p.returncode, left, why[-1][:250] if why else "none"))
threads = [threading.Thread(target=trials) for _ in range(6)]
for t in threads:
    t.start()
for t in threads:
    t.join()
print(bad[0] if bad else "%d group signals, all 130 or 143 and clean" % count[0])
sys.exit(1 if bad else 0)
PY
# the task gets one more solution, last by name, whose check sleeps: without it a fast machine finishes the whole run before a late signal
rm -rf "$vdir"; cp -R "$vsd/tasks/discount" "$vdir"; cp -R "$vdir/solutions/good1" "$vdir/solutions/zz-slow"
printf 'import time\ntime.sleep(30)\n' >> "$vdir/solutions/zz-slow/src/parcel/invoice.py"
rm -rf "$vtd"; mkdir "$vtd"; lim 90 env PYTHONDONTWRITEBYTECODE=1 python3 "$tmp/vgroup.py" "$vsd/validate.py" "$vdir" "$vtd" > "$vres" 2>&1; vrc=$?
vprocs=$(pgrep -f "$vtd"); vwhy=""
# only the names of the cases reach the log of the suite, so a failure says why in its name
[ "$vrc" = 0 ] && grep -q "^[0-9]\{3,\} group signals" "$vres" && [ -z "$vprocs" ] || vwhy=" [exit $vrc: $(tail -n 1 "$vres")${vprocs:+, still running: $vprocs}]"
t "validate: one INT or TERM to its process group gives 130 or 143, no traceback, no FAIL line, no temp folder, again and again$vwhy" '[ "$vrc" = 0 ] && grep -q "^[0-9]\{3,\} group signals" "$vres" && [ -z "$vprocs" ]'
# nobody reads its output and the pipe is full, so it hangs in a print: TERM and INT still end it
cat > "$tmp/vfull.py" <<'PY'
import os, signal, subprocess, sys, time
script, task, tmp, sig, stream = sys.argv[1], sys.argv[2], sys.argv[3], getattr(signal, sys.argv[4]), sys.argv[5]
r, w = os.pipe()
os.set_blocking(w, False)
for size in (4096, 1):
    try:
        while True:
            os.write(w, b"x" * size)
    except BlockingIOError:
        pass
os.set_blocking(w, True)
p = subprocess.Popen([sys.executable, script, task], env=dict(os.environ, TMPDIR=tmp), start_new_session=True, **{stream: w})
time.sleep(4)  # long enough to reach its first write to that stream, where it stays
if p.poll() is not None:
    sys.exit("ended by itself: %d" % p.returncode)
p.send_signal(sig)
try:
    p.wait(timeout=8)
except subprocess.TimeoutExpired:
    os.killpg(p.pid, signal.SIGKILL)
    p.wait()
    sys.exit("still running 8 s after the signal")
print("exit %d, left %s" % (p.returncode, os.listdir(tmp)))
PY
for vsig in SIGTERM:143 SIGINT:130; do
  rm -rf "$vtd"; mkdir "$vtd"; lim 30 env PYTHONDONTWRITEBYTECODE=1 python3 "$tmp/vfull.py" "$vsd/validate.py" "$vsd/tasks/discount" "$vtd" "${vsig%:*}" stdout > "$vres" 2>&1; vrc=$?
  t "validate: ${vsig%:*} ends it while its output is blocked, with ${vsig#*:}, no process and no temp folder" '[ "$vrc" = 0 ] && grep -qx "exit ${vsig#*:}, left \[\]" "$vres" && ! pgrep -f "$vtd" > /dev/null'
done
# the same while it reports an exception of its own (here: a task folder that is not there) to a full pipe on stderr
for vsig in SIGTERM:143 SIGINT:130; do
  rm -rf "$vtd"; mkdir "$vtd"; lim 30 env PYTHONDONTWRITEBYTECODE=1 python3 "$tmp/vfull.py" "$vsd/validate.py" "$vsd/tasks/nope" "$vtd" "${vsig%:*}" stderr > "$vres" 2>&1; vrc=$?
  t "validate: ${vsig%:*} ends it while the report of its own exception is blocked, with ${vsig#*:}, no temp folder left" '[ "$vrc" = 0 ] && grep -qx "exit ${vsig#*:}, left \[\]" "$vres"'
done
# check.py by hand, with a task of our own: its hidden test ignores TERM and INT, starts a child that does too, leaves a folder
# nobody may read in its temp folder, says it is ready, and hangs
rm -rf "$vtd" "$tmp/vrepo" "$tmp/vhang" "$tmp/vleave"; mkdir -p "$vtd" "$tmp/vrepo" "$tmp/vhang/hidden" "$tmp/vleave/hidden"; cp -R "$vsd/base/." "$tmp/vrepo"
( cd "$tmp/vrepo" && git init -q -b main && git add -- . && git -c user.email=vs@example.invalid -c user.name=vs commit -q -m base )
cat > "$tmp/vhang/hidden/test_a.py" <<PY
import os, signal, subprocess, sys, tempfile, time, unittest
class T(unittest.TestCase):
    def test_a(self):
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        subprocess.Popen([sys.executable, "-c", "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)", "$vtd/child"])
        d = os.path.join(tempfile.mkdtemp(), "locked")
        os.mkdir(d)
        open(os.path.join(d, "f"), "w").close()
        os.chmod(d, 0)
        open("$tmp/vready", "w").write(os.path.dirname(d))
        time.sleep(60)
PY
# and one whose hidden test passes and leaves a child behind
cat > "$tmp/vleave/hidden/test_a.py" <<PY
import subprocess, sys, unittest
class T(unittest.TestCase):
    def test_a(self):
        subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", "$vtd/child"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
PY
# vsup.py <check.py> <task> <repo> <temp folder> <ready file> <what to send>: one run, ended once the hidden test is ready
cat > "$tmp/vsup.py" <<'PY'
import os, signal, subprocess, sys, time
script, task, repo, tmp, ready, what = sys.argv[1:]
if os.path.exists(ready):
    os.remove(ready)
def ignore_hup():
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
p = subprocess.Popen([sys.executable, script, task, repo], env=dict(os.environ, TMPDIR=tmp), stdout=subprocess.PIPE,
                     stderr=subprocess.STDOUT, start_new_session=True, universal_newlines=True,
                     preexec_fn=ignore_hup if what == "nohup" else None)
end = time.time() + 30
while not os.path.exists(ready) and p.poll() is None and time.time() < end:
    time.sleep(0.01)
note = ""
if what == "group":
    os.killpg(p.pid, signal.SIGINT)
elif what == "two":
    p.send_signal(signal.SIGTERM)
    time.sleep(0.01)
    p.send_signal(signal.SIGINT)
elif what == "worker":  # the worker is killed from outside
    for c in subprocess.run(["pgrep", "-P", str(p.pid)], stdout=subprocess.PIPE, universal_newlines=True).stdout.split():
        os.kill(int(c), signal.SIGKILL)
elif what == "nohup":
    p.send_signal(signal.SIGHUP)
    time.sleep(0.5)
    note = "running after HUP, " if p.poll() is None else "ended by HUP, "
    p.send_signal(signal.SIGTERM)
else:
    p.send_signal(getattr(signal, what))
try:
    out = p.communicate(timeout=20)[0]
except subprocess.TimeoutExpired:
    os.killpg(p.pid, signal.SIGKILL)
    out = "hung\n"
    p.communicate()
print("%sexit %d, left %s, output %r" % (note, p.returncode, os.listdir(tmp), out[-200:]))
PY
# vone <what>: one such run in an empty temp folder
vone() { rm -rf "$vtd"; mkdir "$vtd"; lim 60 env PYTHONDONTWRITEBYTECODE=1 python3 "$tmp/vsup.py" "$vsd/check.py" "$tmp/vhang" "$tmp/vrepo" "$vtd" "$tmp/vready" "$1" > "$vres" 2>&1; vrc=$?; }
for vsig in SIGTERM:143 SIGINT:130 SIGHUP:129 group:130; do
  vone "${vsig%:*}"
  t "check: ${vsig%:*} gives ${vsig#*:} and no output, and leaves no temp folder, no child and no grandchild, though both ignore TERM" '[ "$vrc" = 0 ] && grep -qx "exit ${vsig#*:}, left \[\], output '"''"'" "$vres" && vclean && [ -s "$tmp/vready" ] && [ ! -e "$(cat "$tmp/vready")" ]'
done
vok=0; for vi in 1 2 3 4 5 6 7 8; do vone two; grep -qx "exit 143, left \[\], output ''" "$vres" && vclean && vok=$((vok + 1)); done
t "check: a second signal 10 ms after the first changes nothing, 8 times" '[ "$vok" = 8 ]'
vone worker
t "check: a worker killed from outside gives 137, and nothing is left" '[ "$vrc" = 0 ] && grep -qx "exit 137, left \[\], output '"''"'" "$vres" && vclean'
vone nohup
t "check: an ignored HUP stays ignored" '[ "$vrc" = 0 ] && grep -qx "running after HUP, exit 143, left \[\], output '"''"'" "$vres" && vclean'
rm -rf "$vtd"; mkdir "$vtd"; lim 60 env TMPDIR="$vtd" PYTHONDONTWRITEBYTECODE=1 python3 "$vsd/check.py" "$tmp/vleave" "$tmp/vrepo" > "$vres" 2>&1; vrc=$?
t "check: a normal run leaves no temp folder, and no process that a test started" '[ "$vrc" = 0 ] && grep -q "\"hidden_total\": 1" "$vres" && vclean'
lim 30 env PYTHONDONTWRITEBYTECODE=1 python3 "$vsd/check.py" > "$vres" 2>&1; vrc=$?
t "check: the exit code of the worker is the exit code, here 2 for a wrong call" '[ "$vrc" = 2 ] && grep -q "Usage: check.py" "$vres"'
# moments that a run meets only by chance, and faults, put in by a sitecustomize.py. VH says which; VS_SUPERVISED is set in the worker
mkdir -p "$tmp/vh"; cat > "$tmp/vh/sitecustomize.py" <<'PY'
import os, signal, time
mode, inside = os.environ.get("VH", ""), bool(os.environ.get("VS_SUPERVISED"))
if inside and os.environ.get("VH_OUT"):
    open(os.environ["VH_OUT"], "a").write("worker\n")
if mode == "mkdtemp" and not inside:  # TERM right after the work folder is made; a worker started after it is written down
    import subprocess, tempfile
    class Popen(subprocess.Popen):
        def __init__(self, *args, **kw):
            open(os.environ["VH_OUT"] + ".started", "a").write("worker\n")
            super().__init__(*args, **kw)
    subprocess.Popen = Popen
    real = tempfile.mkdtemp
    def mkdtemp(*args, **kw):
        made = real(*args, **kw)
        os.kill(os.getpid(), signal.SIGTERM)
        time.sleep(0.05)
        return made
    tempfile.mkdtemp = mkdtemp
if mode == "popen" and inside:  # TERM while the worker is inside Popen: the test process runs, check.py does not hold it yet
    import subprocess
    class Popen(subprocess.Popen):
        def __init__(self, args, *rest, **kw):
            super().__init__(args, *rest, **kw)
            if "-c" in args:
                os.kill(os.getppid(), signal.SIGTERM)
                time.sleep(30)
    subprocess.Popen = Popen
if mode == "stuck" and not inside:  # a folder that can never be opened, so never removed
    import shutil  # first: it looks at which functions take a dir_fd when it is imported
    real_open = os.open
    def open_(path, *args, **kw):
        if str(path).endswith("stuck"):
            raise PermissionError(13, "stuck", str(path))
        return real_open(path, *args, **kw)
    os.open = open_
if mode == "slowkill" and not inside:  # macOS signals a group one process after the other: here the others die long before the leader
    import subprocess
    group_kill = os.killpg
    def killpg(group, signum):
        for p in subprocess.run(["pgrep", "-g", str(group)], stdout=subprocess.PIPE, universal_newlines=True).stdout.split():
            if int(p) != group:
                os.kill(int(p), signum)
        time.sleep(0.5)
        group_kill(group, signum)
    os.killpg = killpg
if mode == "onekill" and not inside:  # the first KILL to the group does not arrive
    real_killpg, seen = os.killpg, []
    def killpg(*args):
        if seen:
            real_killpg(*args)
        seen.append(1)
    os.killpg = killpg
if mode == "onerm" and not inside:  # the first removal of the folder does nothing
    import shutil
    real_rmtree, gone = shutil.rmtree, []
    def rmtree(*args, **kw):
        if gone:
            real_rmtree(*args, **kw)
        gone.append(1)
    shutil.rmtree = rmtree
PY
# vhook <mode> <command...>
vhook() { local m=$1; shift; rm -rf "$vtd" "$tmp/vh.out" "$tmp/vh.out.started"; mkdir "$vtd"; lim 40 env TMPDIR="$vtd" VH="$m" VH_OUT="$tmp/vh.out" PYTHONPATH="$tmp/vh" PYTHONDONTWRITEBYTECODE=1 "$@" > "$vres" 2>&1; vrc=$?; }
for vs1 in validate.py check.py; do
  vhook mkdtemp python3 "$vsd/$vs1" "$tmp/vhang" "$tmp/vrepo"
  t "$vs1: TERM right after its temp folder is made gives 143, leaves nothing and starts no worker" '[ "$vrc" = 143 ] && [ ! -s "$vres" ] && [ ! -e "$tmp/vh.out.started" ] && vclean'
done
vhook popen python3 "$vsd/check.py" "$tmp/vhang" "$tmp/vrepo"
t "check: TERM while a test process is being started still ends that process" '[ "$vrc" = 143 ] && [ ! -s "$vres" ] && vclean'
rm -rf "$vtd"; mkdir "$vtd"; lim 60 env VH=slowkill PYTHONPATH="$tmp/vh" PYTHONDONTWRITEBYTECODE=1 python3 "$tmp/vsup.py" "$vsd/check.py" "$tmp/vhang" "$tmp/vrepo" "$vtd" "$tmp/vready" SIGTERM > "$vres" 2>&1; vrc=$?
t "check: the worker is killed before the others, so it reports nothing of their end" '[ "$vrc" = 0 ] && grep -qx "exit 143, left \[\], output '"''"'" "$vres" && vclean'
vhook onekill python3 "$vsd/check.py" "$tmp/vleave" "$tmp/vrepo"
t "check: it sends KILL again until the group is empty" '[ "$vrc" = 0 ] && vclean'
vhook onerm python3 "$vsd/check.py" "$tmp/vleave" "$tmp/vrepo"
t "check: it removes its folder again until it is gone" '[ "$vrc" = 0 ] && vclean'
# the folder is removed also when a test tampered with it, and nothing outside it is changed or removed. The test reads what to do
# from a file; vout is a tree outside, read-only
rm -rf "$tmp/vtamper"; mkdir -p "$tmp/vtamper/hidden"
cat > "$tmp/vtamper/hidden/test_a.py" <<PY
import os, unittest
class T(unittest.TestCase):
    def test_a(self):
        what, top, out = open("$tmp/vwhat").read(), os.environ["TMPDIR"], "$tmp/vout"
        d = os.path.join(top, "d")
        if what == "readonly":
            os.chmod(top, 0o500)
        elif what == "closed":
            os.chmod(top, 0)
        elif what == "link":
            os.symlink(out, os.path.join(top, "link"))
        elif what == "linkinreadonly":
            os.mkdir(d)
            os.symlink(out, os.path.join(d, "link"))
            os.chmod(d, 0o500)
        elif what == "moved":
            os.rename(top, "$tmp/vmoved")
            os.symlink(out, top)
        elif what == "unreadable":
            os.makedirs(os.path.join(d, "sub"))
            open(os.path.join(d, "sub", "f"), "w").close()
            os.chmod(os.path.join(d, "sub"), 0)
            os.chmod(d, 0o500)
        elif what == "readonlysub":
            os.mkdir(d)
            open(os.path.join(d, "f"), "w").close()
            os.chmod(d, 0o500)
        elif what == "above":
            os.chmod(os.path.dirname(top), 0o500)
        elif what == "stuck":
            os.mkdir(os.path.join(top, "stuck"))
PY
# vtamper <what> [VAR=value ...]: a run of check.py whose hidden test does that
vtamper() {
  local what=$1; shift
  chmod -R u+rwx "$vtd" "$tmp/vout" "$tmp/vmoved" 2>/dev/null; rm -rf "$vtd" "$tmp/vout" "$tmp/vmoved"; mkdir "$vtd" "$tmp/vout"; echo keep > "$tmp/vout/f"; chmod 555 "$tmp/vout"; printf '%s' "$what" > "$tmp/vwhat"
  lim 60 env TMPDIR="$vtd" PYTHONDONTWRITEBYTECODE=1 "$@" python3 "$vsd/check.py" "$tmp/vtamper" "$tmp/vrepo" > "$vres" 2>&1; vrc=$?
}
# the tree outside has its mode and its content
vout_ok() { [ "$(ls -ld "$tmp/vout" | cut -c1-10)" = "dr-xr-xr-x" ] && [ "$(cat "$tmp/vout/f")" = keep ]; }
for vw in "readonly:a test that makes it read-only" "closed:a test that closes it" "link:a test that leaves a link to a folder outside" "linkinreadonly:a link in a folder a test made read-only" "unreadable:a folder in it that nobody may read" "readonlysub:a folder in it that is read-only"; do
  vtamper "${vw%%:*}"
  t "check: its folder is removed, and nothing outside it changes: ${vw#*:}" '[ -z "$(ls -A "$vtd")" ] && vout_ok && ! grep -q Traceback "$vres"'
done
vtamper moved
t "check: a link a test put in place of its folder is removed, and what it points to is not touched" '[ -z "$(ls -A "$vtd")" ] && vout_ok && [ -d "$tmp/vmoved" ] && ! grep -q Traceback "$vres"'
vtamper above
t "check: a test that makes the folder above read-only does not get its mode changed back" '[ "$(ls -ld "$vtd" | cut -c1-10)" = "dr-x------" ] && ! grep -q Traceback "$vres"'
vtamper stuck VH=stuck PYTHONPATH="$tmp/vh"
t "check: a folder that cannot be removed is given up on, without a traceback" '[ "$vrc" = 0 ] && grep -q "\"hidden_total\": 1" "$vres" && ! grep -q Traceback "$vres" && ls -d "$vtd"/*/stuck > /dev/null'
chmod -R u+rwx "$vtd" "$tmp/vout" "$tmp/vmoved" 2>/dev/null; rm -rf "$vtd" "$tmp/vout" "$tmp/vmoved"
# the options Python was started with: the script finds its own module under -I, and the worker gets the options too
mkdir -p "$tmp/vjson"; printf 'raise SystemExit("json taken from PYTHONPATH")\n' > "$tmp/vjson/json.py"
for vopt in "-I" "-E"; do
  rm -rf "$vtd"; mkdir "$vtd"; lim 60 env TMPDIR="$vtd" PYTHONPATH="$tmp/vjson" python3 -B "$vopt" "$vsd/check.py" "$vsd/tasks/discount" "$tmp/vrepo" > "$vres" 2>&1; vrc=$?
  t "check: under python3 $vopt it runs, and its worker takes nothing from PYTHONPATH" '[ "$vrc" = 0 ] && grep -q "\"correct\": false" "$vres" && vclean'
done
for vs1 in check.py validate.py; do
  vargs=("$vsd/tasks/discount"); [ "$vs1" = validate.py ] || vargs+=("$tmp/vrepo")
  rm -rf "$vtd"; mkdir "$vtd"; lim 120 env TMPDIR="$vtd" PYTHONDONTWRITEBYTECODE=1 PYTHONSAFEPATH=1 python3 "$vsd/$vs1" "${vargs[@]}" > "$vres" 2>&1; vrc=$?
  t "$vs1: runs with PYTHONSAFEPATH=1" '[ "$vrc" = 0 ] && ! grep -q "Error\|^FAIL" "$vres" && vclean'
done
rm -rf "$vtd"; mkdir "$vtd"; lim 120 env TMPDIR="$vtd" python3 -B -I "$vsd/validate.py" "$vsd/tasks/discount" > "$vres" 2>&1; vrc=$?
t "validate: runs under python3 -I" '[ "$vrc" = 0 ] && grep -q "^ok " "$vres" && ! grep -q "Error\|^FAIL" "$vres" && vclean'
# a reader that stops early, as head does
rm -rf "$vtd"; mkdir "$vtd"; ( lim 120 env TMPDIR="$vtd" PYTHONDONTWRITEBYTECODE=1 python3 "$vsd/validate.py" "$vsd/tasks/discount" 2> "$vres.err"; echo $? > "$vres.rc" ) | head -n 1 > "$vres"
t "validate: with its output in head -n 1 it exits 0 and says nothing on stderr" '[ "$(cat "$vres.rc")" = 0 ] && grep -q "^ok " "$vres" && [ ! -s "$vres.err" ] && vclean'
# a test over its time limit is killed
cat > "$tmp/vlimit.py" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
import check as c
c.LIMIT = 1
print(c.run_tests(sys.argv[2], sys.argv[2], sys.argv[2])["failed"][0])
PY
rm -rf "$tmp/vsleep"; mkdir "$tmp/vsleep"; printf 'import time, unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        time.sleep(20)\n' > "$tmp/vsleep/test_a.py"
lim 40 env PYTHONDONTWRITEBYTECODE=1 python3 "$tmp/vlimit.py" "$vsd" "$tmp/vsleep" > "$vres" 2>&1; vrc=$?
t "check: a test over its time limit is killed" '[ "$vrc" = 0 ] && grep -qx "<timeout after 1s>" "$vres" && ! pgrep -f "$tmp/vsleep" > /dev/null'
# a signal while the worker still imports: here a json module on the path sends it, at its import
mkdir -p "$tmp/vearly"; printf 'import os, signal, time\nos.kill(os.getppid(), signal.SIGINT)\ntime.sleep(30)\n' > "$tmp/vearly/json.py"
rm -rf "$vtd"; mkdir "$vtd"; lim 30 env TMPDIR="$vtd" PYTHONPATH="$tmp/vearly" PYTHONDONTWRITEBYTECODE=1 python3 "$vsd/validate.py" "$vsd/tasks/discount" > "$vres" 2>&1; vrc=$?
t "validate: a signal during the imports of the worker: 130, no output, no temp folder, no process" '[ "$vrc" = 130 ] && [ ! -s "$vres" ] && vclean'
# TERM at any moment while the solutions of the long task are copied and judged
cat > "$tmp/vcopy.py" <<'PY'
import os, random, signal, subprocess, sys, time
script, task, base = sys.argv[1:]
bad = []
for n in range(20):
    tmp = os.path.join(base, "c%d" % n)
    os.makedirs(tmp)
    p = subprocess.Popen([sys.executable, script, task], env=dict(os.environ, TMPDIR=tmp), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 20
    while not any("s-" in x for _, ds, _ in os.walk(tmp) for x in ds) and p.poll() is None and time.time() < end:
        time.sleep(0.002)
    time.sleep(random.uniform(0, 0.3))
    p.send_signal(signal.SIGTERM)
    p.wait(timeout=20)
    time.sleep(0.05)
    if p.returncode != 143 or os.listdir(tmp):
        bad.append("trial %d: exit %d, left %s" % (n, p.returncode, os.listdir(tmp)))
print(bad[0] if bad else "20 clean")
PY
rm -rf "$vtd"; mkdir "$vtd"; lim 200 env PYTHONDONTWRITEBYTECODE=1 python3 "$tmp/vcopy.py" "$vsd/validate.py" "$vsd/tasks-long/currency" "$vtd" > "$vres" 2>&1; vrc=$?
t "validate: TERM while a job is in the middle of a copy leaves no temp folder, 20 times" '[ "$vrc" = 0 ] && grep -qx "20 clean" "$vres" && ! pgrep -f "$vtd" > /dev/null'
# --- validate.py as root: the permission tests of migrate skip there, so a wrong solution that only they catch cannot be checked.
# The uid is faked, and the test is made to skip whatever the real uid, so these cases mean the same on every machine.
vas() { # <uid> <shell snippet run in the copy of the migrate task>: copies the task, makes its permission tests skip, validates
  rm -rf "$vdir"; cp -R "$vsd/tasks/migrate" "$vdir"
  ( cd "$vdir" && sed -i.bak 's/if hasattr(os, "geteuid") and os.geteuid() == 0:/if True:/' hidden/test_migrate.py && rm hidden/test_migrate.py.bak && eval "$2" )
  # VS_SUPERVISED: run as the worker (supervise.py), so that the patched geteuid is the one in effect
  lim 300 env PYTHONDONTWRITEBYTECODE=1 VS_SUPERVISED=1 PYTHONPATH="$vsd" python3 -c 'import os, runpy, sys; uid = int(sys.argv[1]); os.geteuid = lambda: uid; sys.argv = sys.argv[2:]; runpy.run_path(sys.argv[0], run_name="__main__")' "$1" "$vsd/validate.py" "$vdir" > "$vres" 2>&1; vrc=$?
}
vas 0 ':'
t "validate as root: a wrong solution whose only tests skipped is listed as not checked, not as a FAIL" '[ "$vrc" = 0 ] && ! grep -q "^FAIL" "$vres" && grep -q "^skip  .*bad-raw-oserror.*test_a_read_only_folder_is_a_migration_error" "$vres"'
vas 1000 ':'
t "validate: a skipped test excuses nothing for a user who is not root" '[ "$vrc" = 1 ] && grep -q "^FAIL.*bad-raw-oserror is judged wrong" "$vres" && ! grep -q "^skip  " "$vres"'
vas 0 'echo test_user_version_is_2 >> solutions/bad-raw-oserror/expect'
t "validate as root: a wrong solution must still fail its tests that did not skip" '[ "$vrc" = 1 ] && grep -q "^FAIL.*bad-raw-oserror is judged wrong" "$vres"'
rm -rf "$vdir"

# --- a task with a repo of its own has the kit sections filled in for that repo; every other task gets the shared file
tail_is() { [ "$(tail -n "$(wc -l < "$1" | tr -d ' ')" "$2")" = "$(cat "$1")" ]; } # <file> <CLAUDE.md>: it ends in that file
fresh; vs VS_TASKS_DIR="$hard" -- --prepare retry kit
t "prepare: a task with its own kit-sections.md gets that file, not the shared one" '[ "$rc" = 0 ] && tail_is "$hard/retry/kit-sections.md" "$out/prepare-retry-kit/ws/repo/CLAUDE.md" && ! grep -q "docs/rates.md" "$out/prepare-retry-kit/ws/repo/CLAUDE.md"'
fresh; vs VS_TASKS_DIR="$hard" -- --prepare credit kit
t "prepare: a task without one gets the shared kit-sections.md" '[ "$rc" = 0 ] && tail_is "$vsd/kit-sections.md" "$out/prepare-credit-kit/ws/repo/CLAUDE.md"'
fresh; vs VS_TASKS_DIR="$hard" -- --prepare retry plain
t "prepare: the plain side gets no kit sections at all" '[ "$rc" = 0 ] && ! grep -q "Definition of done" "$out/prepare-retry-plain/ws/repo/CLAUDE.md"'
vbreak outside "sed -i.bak 's/No review after every step./Review after every step./' kit-sections.md && rm kit-sections.md.bak"
t "validate: a kit-sections.md of a task that differs from the shared one outside its list fails" '[ "$vrc" = 1 ] && grep -q "^FAIL.*kit-sections.md differs from the shared one only in the list" "$vres"'
vbreak nopage "sed -i.bak 's|docs/backoff.md|docs/no-such-page.md|' kit-sections.md && rm kit-sections.md.bak"
t "validate: a kit-sections.md of a task that names a page its repo does not have fails" '[ "$vrc" = 1 ] && grep -q "^FAIL.*names only files of its repo.*no-such-page" "$vres"'
rm -rf "$vdir"

# a task with a repo of its own and no kit-sections.md would be told to update the docs of another repo
for d in "$hard"/*/ "$vsd"/tasks-long/*/; do
  [ -d "${d}base" ] || continue
  t "kit sections: $(basename "$d") has a repo of its own and a kit-sections.md for it" '[ -f "${d}kit-sections.md" ]'
done

echo; echo "$count cases, $failed failed"; [ "$failed" -eq 0 ]
