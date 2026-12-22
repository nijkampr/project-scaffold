#!/usr/bin/env bash
# Usage: VS=1 bash tests/vs/run-vs.sh --total <usd> [--yes] [--trial] [--task NAME] [--retry-invalid] [--out DIR]
#        bash tests/vs/run-vs.sh --list [--total <usd>] [--task NAME] [--out DIR]   (prints the plan and the caps, spends nothing)
#        bash tests/vs/run-vs.sh --report [--out DIR]                                (the tables from the finished runs, spends nothing)
#        VS=1 bash tests/vs/run-vs.sh --screen --total <usd> [--yes] [--trial] [--task NAME] [--retry-invalid] [--out DIR]
#                                                                                  (screening of the harder candidate tasks: plain side only)
#        bash tests/vs/run-vs.sh --report --screen [--out DIR]                       (the screening table; refuses a folder that is not a screening folder)
#        bash tests/vs/run-vs.sh --prepare <task> <plain|kit> [--out DIR]            (builds one scratch setup, prints it, starts no claude)
# The kit against plain Claude Code: does the kit give more correct results, and what does one correct result cost? See
# docs/kit-vs-plain.md for the design, the tasks and the decision rule. Tasks are in tests/vs/tasks/, each with a prompt, an overlay
# on tests/vs/base/ (the repo the model sees), hidden tests (never in that repo) and solutions that test the check.
#
# Screening (--screen): runs only the plain side, on the candidate tasks of tests/vs/tasks-hard/ (or VS_TASKS_DIR), VS_RUNS runs per task
# (default 4 here, 3 otherwise), to see which candidate plain Claude Code gets wrong part of the time. Same caps, --total, lock, folder checks
# and per-run check as a normal set, but in an out folder of its own (default /var/tmp/project-scaffold-vs-screen-<uid>) that is marked with a
# .screen file: a normal run refuses such a folder and a screening run refuses a folder with normal records, so screening runs never count in a
# result. --report on a screening folder prints one row per task (correct k of N, cost) and the advice: drop a task that was always right or
# always wrong, keep the others. Nothing is deleted or chosen by the script.
#
# THIS SPENDS REAL TOKENS. It is not part of tests/run-tests.sh and CI never runs it.
#   - It prints the cap per run and the cap of all pending runs first, and stops with exit 2 unless VS=1 is set or --yes is given.
#   - --total <usd> is the limit for everything under --out, the runs of earlier calls included. A run with no usable cost figure (missing,
#     not a number, negative), a record that cannot be read and a run folder with no record count at the cap. Before each run the runner
#     checks that spent so far + the cap of that run + a margin of a quarter of the cap still fits, and otherwise stops with exit 3
#     (--max-budget-usd is a soft cap: one run can end a little above it). If a record cannot be written the whole set stops (exit 1).
#   - One runner per --out folder: a lock folder (.lock) is made with mkdir and removed on exit. A second runner refuses (exit 2) and
#     starts nothing; after a hard kill the lock stays, and the message says how to remove it. --list, --report and --prepare need none.
#   - After each run the exact value of every key, token, secret or proxy variable passed on is replaced by <redacted:NAME> in the kept files.
#   - Sides alternate run by run (plain, kit, plain, ...); the first side switches from task to task. 3 runs per side and task
#     (VS_RUNS). --trial runs the first task (or --task) once per side (once, plain, with --screen). A run that has a record is not run again, so a later call
#     continues where the last one stopped; --retry-invalid runs the invalid ones again (the old folder is kept as <name>.old.N).
#   - A run is stopped with everything it started after VS_TIMEOUT seconds (default 1200) and counts as wrong, marked limit.
#     Ctrl-C or kill stops the running claude and its children, writes an invalid record, keeps every folder and lists them: exit 130/143.
#   - Both sides get the same prompt, repo, model (VS_MODEL, default opus), effort (VS_EFFORT, default medium), tools, permission mode,
#     cap (VS_CAP, default 2.00) and time limit. The kit side has a full install (install.sh, new-project.sh and new-project.sh --personas) in a scratch
#     HOME, the plain side an empty config folder. Neither sees the HOME of this machine: claude runs in `env -i` with HOME and
#     CLAUDE_CONFIG_DIR in the run folder, so their ~/.claude is not loaded. Sign-in does not carry over (see the docs): ANTHROPIC_API_KEY or
#     CLAUDE_CODE_OAUTH_TOKEN has to be set, and is passed on, together with the proxy and certificate variables and the names in VS_PASS_ENV.
#   - HOME does not cover the folders ABOVE the run folder: Claude Code loads CLAUDE.md, CLAUDE.local.md and AGENTS.md from every parent
#     folder of its working directory, on both sides. So the runner refuses (exit 2, nothing started) when the run folder or any folder
#     above it, as given and with symlinks resolved, holds CLAUDE.md, CLAUDE.local.md, AGENTS.md, .claude/CLAUDE.md, .claude/CLAUDE.local.md,
#     .claude/AGENTS.md or a .claude/rules folder. --list prints a WARNING about it and --prepare warns (nothing is spent there);
#     --report works on any folder. The default --out is /var/tmp/project-scaffold-vs-<uid> (made with mode 700; a symlink or a folder of
#     somebody else is refused), not under HOME. There is no way to switch the check off. The check runs again before every run and right
#     after every run (a file that came up during a run makes it invalid, cost counted, and stops the set). A relative --out is made absolute.
#     A managed CLAUDE.md or managed-settings.json cannot be removed: a warning, not a refusal.
# State that counts: the tip of branch main of the scratch repo (git archive), the same for both sides; see tests/vs/check.py.
# Environment for the tests: VS_TASKS_DIR, VS_OUT, VS_CHECK (another check script), VS_TMP_BASE (the folder of the default --out, /var/tmp), VS_MANAGED_ROOT (a prefix for the managed policy paths).
# Exit 0 when every selected run finished, 1 when something failed to start, 2 on a usage error or without the opt-in, 3 when the total
# limit stopped the run, 130/143 after Ctrl-C or kill. Works on macOS (bash 3.2, BSD tools) and Linux (GNU tools). Run it with bash.
[ -n "${BASH_VERSION:-}" ] || { command -v bash >/dev/null 2>&1 && exec bash "$0" "$@"; echo "error: this script needs bash. Install bash, then run: bash $0" >&2; exit 1; }
set -u
# No Python call of this script may write a .pyc cache: Apple's python3 would put one in the real home folder.
export PYTHONDONTWRITEBYTECODE=1
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../.." && pwd)"
tasks_dir="${VS_TASKS_DIR:-$here/tasks}"
check="${VS_CHECK:-$here/check.py}"

# The parts that run-review.sh uses too.
. "$here/lib.sh" || { echo "error: $here/lib.sh is missing" >&2; exit 1; }

screen=0; list=0; report=0; prepare=0; yes=0; trial=0; retry=0; total=""; only=""; out="${VS_OUT:-}"; ptask=""; pside=""
while [ $# -gt 0 ]; do
  arg="$1"; shift
  case "$arg" in
    -h|--help) awk 'NR == 1 { next } /^#/ { sub(/^# ?/, ""); print; next } { exit }' "$0"; exit 0 ;;
    --list) list=1 ;;
    --screen) screen=1 ;;
    --report) report=1 ;;
    --yes) yes=1 ;;
    --trial) trial=1 ;;
    --retry-invalid) retry=1 ;;
    --prepare) prepare=1; [ $# -ge 2 ] || { echo "error: --prepare needs a task and a side (plain or kit)" >&2; exit 2; }; ptask="$1"; pside="$2"; shift 2 ;;
    --total) [ $# -gt 0 ] || { echo "error: --total needs a dollar amount" >&2; exit 2; }; total="$1"; shift ;;
    --total=*) total="${arg#--total=}" ;;
    --task) [ $# -gt 0 ] || { echo "error: --task needs a name" >&2; exit 2; }; only="$1"; shift ;;
    --out) [ $# -gt 0 ] || { echo "error: --out needs a folder" >&2; exit 2; }; out="$1"; shift ;;
    -*) echo "error: unknown option: $arg (try --help)" >&2; exit 2 ;;
    *) echo "error: unexpected argument: $arg (try --help)" >&2; exit 2 ;;
  esac
done
# screening: the candidate tasks, 4 runs each, in a run folder of its own
[ "$screen" = 1 ] && [ -z "${VS_TASKS_DIR:-}" ] && tasks_dir="$here/tasks-hard"
# $out becomes absolute once, here: claude starts in the task repo, so a relative path would point somewhere else there.
case "$out" in '') ;; /*) ;; *) out="$PWD/$out" ;; esac
[ "$out" = / ] || out="${out%/}"
# The default run folder is not under HOME: see "the run folder" below. VS_TMP_BASE exists for the tests.
default_out=0
if [ -z "$out" ]; then default_out=1; out="${VS_TMP_BASE:-/var/tmp}/project-scaffold-vs-$([ "$screen" = 1 ] && echo screen-)$(id -u)"; fi
[ "${VS:-}" = 1 ] && yes=1

[ -z "$total" ] || num "--total" "$total"
cap="${VS_CAP:-2.00}"; num VS_CAP "$cap"
runs="${VS_RUNS:-$([ "$screen" = 1 ] && echo 4 || echo 3)}"; case "$runs" in ''|*[!0-9]*|0) echo "error: VS_RUNS is not a number (1 or more): $runs" >&2; exit 2 ;; esac; runs=$((10#$runs))
limit="${VS_TIMEOUT:-1200}"; case "$limit" in ''|*[!0-9]*) echo "error: VS_TIMEOUT is not a number of seconds: $limit" >&2; exit 2 ;; esac
limit=$((10#$limit)); [ "$limit" -gt 0 ] || { echo "error: VS_TIMEOUT is not a number of seconds: ${VS_TIMEOUT:-}" >&2; exit 2; }
model="${VS_MODEL:-opus}"; effort="${VS_EFFORT:-medium}"
tools="Read,Edit,Write,Glob,Grep,Bash,Agent,Task,Skill,TodoWrite,ToolSearch"

names=""
for d in "$tasks_dir"/*/; do [ -f "${d}prompt.md" ] && [ -d "${d}hidden" ] && names="$names $(basename "$d")"; done
ntasks=$(printf '%s\n' $names | grep -c .)
if [ -n "$only" ]; then
  case " $names " in *" $only "*) names=" $only" ;; *) echo "error: no such task: $only (tasks:$names)" >&2; exit 2 ;; esac
fi
case "$names" in *[![:space:]]*) ;; *) echo "error: no tasks found in $tasks_dir" >&2; exit 2 ;; esac

# ---- the report: tables from the records under $out ----
if [ "$report" = 1 ]; then
  command -v jq >/dev/null 2>&1 || { echo "error: jq is needed for --report" >&2; exit 1; }
  if [ "$screen" = 1 ] && [ ! -f "$out/.screen" ]; then
    echo "error: $out is not a screening folder (no .screen file), so --report --screen has nothing to show there. Use it on the --out folder of a --screen run, or --report alone for a normal set." >&2; exit 2
  fi
  files=()
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    if jq -e '(.task | type) == "string" and (.side | type) == "string" and (.cost_counted | type) == "number"' "$f" >/dev/null 2>&1; then files+=("$f")
    else echo "warning: unreadable record, not in the tables (the spend check counts that run at its cap): $f" >&2; fi
  done <<EOF2
$(find "$out" -name record.json 2>/dev/null | sort)
EOF2
  [ "${#files[@]}" -gt 0 ] || { echo "no finished runs under $out yet: there are no results"; exit 0; }
  if [ -f "$out/.screen" ]; then
    for f in "${files[@]}"; do
      jq -e '.screen == true' "$f" >/dev/null 2>&1 || { echo "error: $out is a screening folder, but $f is not a screening run. One table would mix runs that do not count with runs that do. Move that record away, or use another --out." >&2; exit 2; }
    done
    # shellcheck disable=SC2086
    jq -rs --argjson per "${VS_RUNS:-4}" --arg names "$([ "$screen" = 1 ] && echo "$names")" '
      def pad($n): tostring | . + (" " * ($n - length));
      def row: [.[0] | pad(10)] + (.[1:] | map(pad(11))) | join(" ");
      def money: (. * 100 | round / 100 | tostring) as $s | "$" + $s;
      (map(select(.old | not))) as $recs
      | (($recs | map(.task)) + ($names | split(" ")) | map(select(. != "")) | unique) as $tasks
      | "screening: the plain side only. These runs are for choosing tasks and do not count in any result.",
        "",
        (["task", "counted", "correct", "wrong", "limit", "invalid", "cost", "advice"] | row),
        ($tasks[] as $t | ($recs | map(select(.task == $t and .side == "plain"))) as $rs
          | ([$rs[] | select(.status == "valid" or .status == "limit")] | length) as $n
          | ([$rs[] | select(.correct == true)] | length) as $k
          | ([$rs[] | select(.status == "invalid")] | length) as $bad
          | ([$rs[] | .cost_counted] | add // 0) as $cost
          | [$t, "\($n) of \($per)", "\($k) of \($n)", ($n - $k), ([$rs[] | select(.status == "limit")] | length), $bad, ($cost | money),
             (if $n < $per then "not decided (\($n) of \($per) counted)"
              elif $k == 0 then "drop: always wrong"
              elif $k == $n then "drop: always right"
              else "keep: right \($k) of \($n)" end)] | row),
        "",
        "total cost of the screening: \([$recs[] | .cost_counted] | add // 0 | money), \($recs | length) runs",
        "A task that plain got right every time or wrong every time cannot show a difference. Keep the rest. The decision is yours: nothing is deleted here."
    ' "${files[@]}"
    exit 0
  fi
  # shellcheck disable=SC2086
  jq -rs --argjson per "$runs" --argjson ntasks "$ntasks" '
    def pad($n): tostring | . + (" " * ($n - length));
    def row: [.[0] | pad(11)] + (.[1:] | map(pad(8))) | join(" ");
    def money: (. * 100 | round / 100 | tostring) as $s | "$" + $s;
    def stat($rs; $all): {
      n: ($rs | length), valid: ([$rs[] | select(.status == "valid")] | length), limit: ([$rs[] | select(.status == "limit")] | length),
      invalid: ([$rs[] | select(.status == "invalid")] | length), correct: ([$rs[] | select(.correct == true)] | length),
      asked: ([$rs[] | select(.asked == true)] | length), elsewhere: ([$rs[] | select(.other_branch_correct != null)] | length),
      estimated: ([$all[] | select(.cost_unknown == true)] | length), cost: ([$all[] | .cost_counted] | add // 0),
      secs: (([$rs[] | select(.status != "invalid") | .secs] | add // 0) / (([$rs[] | select(.status != "invalid")] | length) | if . == 0 then 1 else . end) | round)
    };
    . as $every | (map(select(.old | not))) as $recs
    | ($recs | map(.task) | unique) as $tasks
    | (["task", "side", "runs", "correct", "wrong", "limit", "invalid", "asked", "branch", "cost", "avg secs"] | row),
      ($tasks[] as $t | ("plain", "kit") as $side
        | ($recs | map(select(.task == $t and .side == $side))) as $rs | stat($rs; ($every | map(select(.task == $t and .side == $side)))) as $s
        | [$t, $side, $s.n, $s.correct, ($s.valid - $s.correct), $s.limit, $s.invalid, $s.asked, $s.elsewhere, (($s.cost | money) + (if $s.estimated > 0 then "*" else "" end)), $s.secs] | row),
      "",
      ( ("plain", "kit") as $side | ($recs | map(select(.side == $side))) as $rs | stat($rs; ($every | map(select(.side == $side)))) as $s
        | "\($side): \($s.n) runs (\($s.valid + $s.limit) counted, \($s.invalid) invalid), \($s.correct) correct, total cost \($s.cost | money), cost per correct result \(if $s.correct == 0 then "none (no correct result)" else ($s.cost / $s.correct | money) end)\(if $s.estimated > 0 then "; \($s.estimated) runs counted at the cap, no cost figure (an estimate, marked * in the table)" else "" end)\(if $s.elsewhere > 0 then "; \($s.elsewhere) wrong runs had a correct result on another branch" else "" end)" ),
      "",
      (stat($recs | map(select(.side == "plain")); $every | map(select(.side == "plain"))) as $p | stat($recs | map(select(.side == "kit")); $every | map(select(.side == "kit"))) as $k
        | (($per * $ntasks)) as $want
        | if ($p.valid + $p.limit) < $want or ($k.valid + $k.limit) < $want then
            "verdict: not decided, the runs are not complete (plain \($p.valid + $p.limit) of \($want), kit \($k.valid + $k.limit) of \($want) counted runs)"
          else
            ($k.correct - $p.correct) as $d | ($want / 3 | ceil) as $need
            | (if $d >= $need then "verdict: kit more often right (\($k.correct) against \($p.correct) of \($want))" elif $d <= (0 - $need) then "verdict: plain more often right (\($p.correct) against \($k.correct) of \($want))" else "verdict: no difference seen in correct results (kit \($k.correct), plain \($p.correct) of \($want); needs \($need))" end),
              (if $p.correct == 0 or $k.correct == 0 then "verdict: cost per correct result not compared, a side has no correct result"
               else (($k.cost / $k.correct) / ($p.cost / $p.correct)) as $r
                 | if $r <= (1 / 1.5) then "verdict: kit cheaper per correct result (kit/plain \($r * 100 | round / 100); needs 0.67 or less)" elif $r >= 1.5 then "verdict: plain cheaper per correct result (kit/plain \($r * 100 | round / 100); needs 1.5 or more)" else "verdict: no difference seen in cost per correct result (kit/plain \($r * 100 | round / 100))" end end)
          end),
      "",
      "models seen: \([$recs[] | .models[]] | unique | join(", "))",
      "Claude Code: \([$recs[] | .claude_version] | unique | join(", "))",
      "agents started by the kit side: \([$recs[] | select(.side == "kit") | .agents[]] | group_by(.) | map("\(.[0]) \(length)") | join(", "))",
      "agents started by the plain side: \([$recs[] | select(.side == "plain") | .agents[]] | group_by(.) | map("\(.[0]) \(length)") | join(", "))"
  ' "${files[@]}"
  exit 0
fi

# ---- the run folder and the folders above it ----
parent_problem="$(instr_above "$out")"
parent_msg() { # the reason, for every mode
  echo "$parent_problem is in a folder above the run folder $out. Claude Code loads instruction files from every folder above its working directory, on both sides, so the runs would not be plain against kit. Use --out with a folder outside $(dirname "$parent_problem" | sed 's|/\.claude$||')."
}
# The default folder: private to this user. Made on first use with mode 700; a symlink or a folder of somebody else is refused, and
# chmod only comes after both checks. (The refusal of a folder of somebody else is not tested: that needs root, see test-runner.sh.)
if [ "$default_out" = 1 ] && [ "$report" != 1 ]; then
  if [ ! -e "$out" ] && [ ! -L "$out" ] && [ "$list" != 1 ]; then
    [ -d "$(dirname "$out")" ] || { echo "error: $(dirname "$out") does not exist. Use --out with a folder of your own." >&2; exit 2; }
    mkdir -m 700 "$out" 2>/dev/null || { echo "error: could not make the run folder $out. Use --out with a folder of your own." >&2; exit 2; }
  fi
  if [ -L "$out" ]; then echo "error: $out is a symlink. The default run folder is not used then. Use --out with a folder of your own." >&2; exit 2; fi
  if [ -e "$out" ] && [ ! -O "$out" ]; then echo "error: $out belongs to somebody else. Use --out with a folder of your own." >&2; exit 2; fi
  if [ -d "$out" ] && [ "$list" != 1 ]; then chmod 700 "$out" 2>/dev/null; fi
fi
managed_check

# ---- the plan ----
# sequence: lines "<task> <side> <n>" in the order the runs happen
sequence() {
  local k=0 t j nplain nkit side
  for t in $names; do
    nplain=0; nkit=0
    j=0
    while [ "$j" -lt $((runs * 2)) ]; do
      if [ $(( (j + k) % 2 )) -eq 0 ]; then side=plain; nplain=$((nplain + 1)); echo "$t plain $nplain"; else side=kit; nkit=$((nkit + 1)); echo "$t kit $nkit"; fi
      j=$((j + 1))
    done
    k=$((k + 1))
  done
}
sequence_screen() { local t j; for t in $names; do j=1; while [ "$j" -le "$runs" ]; do echo "$t plain $j"; j=$((j + 1)); done; done; }
if [ "$screen" = 1 ]; then seq_all="$(sequence_screen)"; else seq_all="$(sequence)"; fi
if [ "$trial" = 1 ]; then
  first="$(printf '%s\n' "$seq_all" | head -1 | cut -d' ' -f1)"
  seq_all="$(printf '%s\n' "$seq_all" | awk -v t="$first" '$1 == t && $3 == 1')"
fi
rec() { echo "$out/$1/$2-$3/record.json"; }
pending=""
npend=0
while read -r t s n; do
  [ -n "$t" ] || continue
  if [ -f "$(rec "$t" "$s" "$n")" ]; then
    [ "$retry" = 1 ] && [ "$(jq -r .status "$(rec "$t" "$s" "$n")" 2>/dev/null)" = invalid ] || continue
  fi
  pending="$pending$t $s $n
"; npend=$((npend + 1))
done <<EOT
$seq_all
EOT
# What is still needed before a run may start: its cap plus a margin, because --max-budget-usd is checked between steps of the model
# and one run can end a little above it.
margin="$(awk -v c="$cap" 'BEGIN { printf "%.4f", c * 0.25 }')"

if [ "$screen" = 1 ]; then echo "Screening of candidate tasks, plain side only (not part of any result). Tasks:$names"; else echo "Kit against plain Claude Code. Tasks:$names"; fi
echo "  model $model, effort $effort, cap per run \$$cap, time limit per run ${limit}s, $runs runs per $([ "$screen" = 1 ] && echo task || echo "side and task")"
if [ "$screen" = 1 ]; then echo "  plain side only; runs under $out"; else echo "  sides alternate run by run; runs under $out"; fi
echo "  tools: $tools (permission mode dontAsk)"
allcap="$(awk -v c="$cap" -v n="$npend" 'BEGIN { printf "%.2f", c * n }')"
echo "  $npend runs to do ($(printf '%s' "$seq_all" | grep -c .) selected, finished ones are skipped); cap of these runs added up: \$$allcap"
if [ -n "$total" ]; then echo "  total limit \$$total: no run starts when spent so far + its cap + a margin of \$$margin (a quarter of the cap) would pass it"; else echo "  no --total given: a real run needs one"; fi
echo "The usual spend is lower, but this script does not know it before the run."
if [ "$list" = 1 ]; then
  printf '%s' "$pending" | sed 's/^/  would run: /'
  [ -z "$parent_problem" ] || echo "WARNING: real runs refuse to start here: $(parent_msg)"
  [ -z "$managed_found" ] || echo "$managed_msg"
  exit 0
fi

# ---- the scratch setup of one run ----
prepare_run() { # <task> <side> <rundir>: the repo and the scratch config of one run, nothing started
  local t="$1" side="$2" rd="$3" repo="$3/ws/repo" home="$3/home" td="$tasks_dir/$1"
  mkdir -p "$repo" "$home/.claude" "$rd/tmp" || return 1
  ( cd "$repo" && git -c init.defaultBranch=main init -q && git symbolic-ref HEAD refs/heads/main \
      && git config user.email vs@example.invalid && git config user.name vs ) >/dev/null 2>&1 || return 1
  [ "$side" != kit ] || install_kit "$home" "$repo" "$rd" || return 1
  # a task with a base/ folder of its own starts from that repo, every other task from the shared one
  if [ -d "$td/base" ]; then cp -R "$td/base/." "$repo/" || return 1; else cp -R "${VS_BASE:-$here/base}/." "$repo/" || return 1; fi
  [ ! -d "$td/overlay" ] || cp -R "$td/overlay/." "$repo/" || return 1
  [ "$side" != kit ] || add_sections "$td" "$repo" || return 1
  ( cd "$repo" && git add -A && git commit -qm base ) >/dev/null 2>&1 || return 1
  cat "$td/prompt.md" > "$rd/prompt.txt"
}

if [ "$prepare" = 1 ]; then
  case "$pside" in plain|kit) ;; *) echo "error: the side is plain or kit, not $pside" >&2; exit 2 ;; esac
  [ -d "$tasks_dir/$ptask" ] || { echo "error: no such task: $ptask" >&2; exit 2; }
  [ -z "$parent_problem" ] || echo "WARNING: nothing is spent here, so this builds the setup anyway, but real runs refuse to start: $(parent_msg)"
  [ -z "$managed_found" ] || echo "$managed_msg"
  rd="$out/prepare-$ptask-$pside"; rm -rf "$rd"
  prepare_run "$ptask" "$pside" "$rd" || { echo "error: could not build the setup in $rd" >&2; exit 1; }
  build_env "$rd/home" "$rd/tmp"
  echo "setup built in $rd (nothing was started)"
  echo "environment of claude, names only: $(for e in "${envargs[@]}"; do printf '%s ' "${e%%=*}"; done)"
  echo "HOME=$rd/home  CLAUDE_CONFIG_DIR=$rd/home/.claude"
  echo "config folder holds: $(cd "$rd/home/.claude" && find . -type f | sed 's|^\./||' | sort | tr '\n' ' ')"
  echo "command: $(claude_cmd "$rd" | tr '\n' ' ')"
  exit 0
fi

# ---- real runs ----
[ -z "$parent_problem" ] || { echo "error: $(parent_msg) Nothing was started." >&2; exit 2; }
[ -z "$managed_found" ] || echo "$managed_msg" >&2
[ -n "$total" ] || { echo "error: a real run needs --total <usd>, the limit for everything spent under $out" >&2; exit 2; }
if [ "$yes" != 1 ]; then echo "Not running. Set VS=1 or pass --yes to run these for real." >&2; exit 2; fi
missing=""
for t in claude git jq python3 tar; do command -v "$t" >/dev/null 2>&1 || missing="$missing $t"; done
if [ -n "$missing" ]; then echo "error: missing required tools:$missing" >&2; exit 1; fi
if [ -z "${ANTHROPIC_API_KEY:-}" ] && [ -z "${CLAUDE_CODE_OAUTH_TOKEN:-}" ] && [ "${VS_NO_AUTH_ENV:-}" != 1 ]; then
  echo "error: set ANTHROPIC_API_KEY or CLAUDE_CODE_OAUTH_TOKEN (from claude setup-token). The runs use a scratch HOME and config folder, so the login of this machine does not reach them. VS_NO_AUTH_ENV=1 starts anyway." >&2
  exit 2
fi
[ "$npend" -gt 0 ] || { echo "nothing to run: every selected run has a record. Use --report."; exit 0; }
mkdir -p "$out" || exit 1
# Screening runs and result runs never share a folder: the plain runs used to choose tasks must not count in a result.
if [ "$screen" = 1 ]; then
  notscreen="$(find "$out" -name record.json 2>/dev/null | while IFS= read -r f; do jq -e '.screen == true' "$f" >/dev/null 2>&1 || { echo "$f"; break; }; done)"
  if [ -n "$notscreen" ]; then
    echo "error: $out holds runs that are not screening runs ($notscreen). Use --out with a folder of its own for the screening. Nothing was started." >&2; exit 2
  fi
  : > "$out/.screen" || exit 1
elif [ -f "$out/.screen" ]; then
  echo "error: $out is a screening folder (its runs are for choosing tasks and do not count). Use another --out for a real set. Nothing was started." >&2; exit 2
fi
take_lock
version="$(claude --version 2>/dev/null | head -1)"; [ -n "$version" ] || version="unknown"

# fd 3 is the real stderr: the handler can run while the wait below has stderr silenced. claude and the watchdog do not get it,
# so a process they leave behind cannot keep a pipe of ours open.
exec 3>&2
stop_set=0; cur_claude=""; cur_dog=""; cur_rd=""; cur_task=""; cur_side=""; cur_n=""; cur_start=0; kept=""
write_record() { # <status> <reason> <correct> <failed json> <cost or empty> <extra json object>
  local rd="$cur_rd" cost="$5"
  [ -n "$cost" ] || cost=null
  jq -n --arg task "$cur_task" --arg side "$cur_side" --argjson n "$cur_n" --arg status "$1" --arg reason "$2" --argjson correct "$3" \
        --argjson failed "$4" --argjson cost "$cost" --argjson cap "$cap" --argjson secs "$((SECONDS - cur_start))" --arg ver "$version" \
        --arg model "$model" --arg effort "$effort" --argjson extra "$6" --argjson screen "$([ "$screen" = 1 ] && echo true || echo false)" '
    {task: $task, side: $side, n: $n, status: $status, reason: $reason, correct: $correct, failed: $failed, cost: $cost, cap: $cap,
     cost_counted: ($cost // $cap), cost_unknown: ($cost == null), secs: $secs, claude_version: $ver, main_model: $model, effort: $effort,
     old: false, screen: $screen} + $extra' > "$rd/record.json.tmp" && mv "$rd/record.json.tmp" "$rd/record.json"
}
on_signal() { # <exit code>
  trap '' INT TERM
  [ -z "$cur_claude" ] || killtree "$cur_claude"
  if [ -n "$cur_dog" ]; then [ -z "$cur_rd" ] || : > "$cur_rd/dogstop"; killtree "$cur_dog"; fi
  if [ -n "$cur_rd" ] && [ ! -f "$cur_rd/record.json" ]; then
    rm -rf "$cur_rd/home"
    write_record invalid "interrupted" null '[]' "" '{"asked":false,"models":[],"agents":[]}' 2>/dev/null
  fi
  [ -z "$cur_rd" ] || redact_run "$cur_rd"
  echo >&3; echo "interrupted: the running claude and everything it started were stopped, nothing else ran" >&3
  list_kept >&3
  exit "$1"
}
list_kept() { echo "run folders (kept):"; find "$out" -name record.json 2>/dev/null | sed 's|/record.json$||' | sort | sed 's/^/  /'; }
trap 'on_signal 130' INT
trap 'on_signal 143' TERM

do_run() { # <task> <side> <n>: returns 0 when the run got a record
  local t="$1" side="$2" n="$3" rd stream status reason correct failed cost rc res asked extra models agents sub dirty ncommit
  rd="$out/$t/$side-$n"
  if [ -e "$rd" ]; then
    # an earlier folder of this run (invalid, or half done) is kept next to the new one
    local i=1; while [ -e "$rd.old.$i" ]; do i=$((i + 1)); done
    mv "$rd" "$rd.old.$i"
    if [ -f "$rd.old.$i/record.json" ]; then
      jq '.old = true' "$rd.old.$i/record.json" > "$rd.old.$i/record.json.tmp" && mv "$rd.old.$i/record.json.tmp" "$rd.old.$i/record.json"
    fi
  fi
  mkdir -p "$out/$t" || return 1
  cur_rd="$rd"; cur_task="$t"; cur_side="$side"; cur_n="$n"; cur_start=$SECONDS
  mkdir -p "$rd" && prepare_run "$t" "$side" "$rd" || { write_record invalid "setup failed (see $rd)" null '[]' "" '{"asked":false,"models":[],"agents":[]}' || return 2; echo "INVALID  $t $side $n: setup failed ($rd)"; cur_rd=""; return 0; }
  build_env "$rd/home" "$rd/tmp"
  stream="$rd/stream.jsonl"
  run_session "$rd"; rc=$session_rc
  rm -rf "$rd/home"   # the scratch config of the run; nothing in it is needed afterwards
  late_problem="$(instr_above "$out")"   # a file that came up during the run may have been loaded by it
  # what the stream says
  read_stream "$stream"
  asked=false
  if jq -es '[.[] | select(.type == "assistant") | .message.content[]? | select(.type == "tool_use" and .name == "AskUserQuestion")] | length > 0' "$stream" >/dev/null 2>&1; then asked=true; fi
  if [ -n "$res" ] && [ "$(printf '%s' "$res" | jq -r '(.result // "") | split("\n") | map(select(test("[^ ]"))) | last // "" | test("\\?[ *`_\")]*$")')" = true ]; then asked=true; fi
  dirty="$(git -C "$rd/ws/repo" status --porcelain 2>/dev/null | head -c 1)"; ncommit="$(git -C "$rd/ws/repo" rev-list --count main 2>/dev/null || echo 0)"
  correct=false; failed='[]'; other=""
  if [ -n "$late_problem" ]; then
    status=invalid; reason="an instruction file appeared above the run folder while it ran, so the run cannot be trusted: $late_problem"; stop_set=1
  elif [ -f "$rd/timeout" ]; then
    status=limit; reason="time limit of ${limit}s"
  elif [ "$sub" = error_max_budget_usd ]; then
    status=limit; reason="cost limit of \$$cap"
  elif [ "$sub" = error_max_turns ]; then
    status=limit; reason="turn limit"
  elif [ -z "$res" ] || [ "$rc" != 0 ] || [ "$(printf '%s' "$res" | jq -r '.is_error // false')" = true ]; then
    status=invalid; reason="no result (crash, account limit or network): $(printf '%s %s' "$(printf '%s' "$res" | jq -r '.result // empty' 2>/dev/null | head -c 150)" "$(head -c 150 "$rd/stderr.txt")" | tr '\n' ' ')"
  else
    status=valid; reason=""
    local cj; cj="$(python3 "$check" "$tasks_dir/$t" "$rd/ws/repo" 2>"$rd/check.err")"; printf '%s\n' "$cj" > "$rd/check.json"
    if [ "$(printf '%s' "$cj" | jq -r '.correct' 2>/dev/null)" = true ]; then correct=true; else
      failed="$(printf '%s' "$cj" | jq -c '(.hidden_failed + .existing_failed + (if .note != "" then [.note] else [] end))' 2>/dev/null)"; [ -n "$failed" ] || failed='["<the check gave no answer>"]'
      # work that is correct but sits on another local branch still counts as wrong (the prompt names main), and is flagged
      local b
      for b in $(git -C "$rd/ws/repo" for-each-ref --format='%(refname:short)' refs/heads 2>/dev/null); do
        [ "$b" != main ] || continue
        if [ "$(python3 "$check" "$tasks_dir/$t" "$rd/ws/repo" "$b" 2>/dev/null | jq -r '.correct' 2>/dev/null)" = true ]; then other="$b"; break; fi
      done
    fi
  fi
  extra="$(jq -cn --argjson asked "$asked" --argjson models "$models" --argjson agents "$agents" --arg dirty "${dirty:+yes}" --argjson commits "$((ncommit - 1))" --arg other "$other" \
    '{asked: $asked, models: $models, agents: $agents, dirty_tree: ($dirty == "yes"), commits_after_base: $commits, other_branch_correct: (if $other == "" then null else $other end)}')"
  if ! write_record "$status" "$reason" "$correct" "$failed" "$cost" "$extra"; then
    echo "error: the record of $t $side $n could not be written (kept: $rd). Stopping: that run counts at its cap, so nothing can go unseen." >&2
    redact_run "$rd"; cur_rd=""; return 2
  fi
  redact_run "$rd"
  case "$status" in
    invalid) echo "INVALID  $t $side $n: $reason (kept: $rd)" ;;
    limit)   echo "WRONG    $t $side $n (limit: $reason) \$${cost:-?} $((SECONDS - cur_start))s (kept: $rd)" ;;
    *) if [ "$correct" = true ]; then echo "CORRECT  $t $side $n \$${cost:-?} $((SECONDS - cur_start))s"; else echo "WRONG    $t $side $n \$${cost:-?} $((SECONDS - cur_start))s failed: $(printf '%s' "$failed" | jq -r 'join(" ")') (kept: $rd)"; fi ;;
  esac
  cur_rd=""
  return 0
}

echo
echo "versions: Claude Code $version"
spent="$(spent_now)"; echo "spent so far under $out: \$$spent"
while read -r t s n; do
  [ -n "$t" ] || continue
  # an instruction file may have appeared above the run folder since the last check
  parent_problem="$(instr_above "$out")"
  if [ -n "$parent_problem" ]; then echo "error: $(parent_msg) $t $s $n and later runs did not start. Nothing was started." >&2; list_kept; exit 2; fi
  spent="$(spent_now)"
  if [ "$(awk -v a="$spent" -v c="$cap" -v m="$margin" -v t="$total" 'BEGIN { print (a + c + m <= t + 0.00001) ? 1 : 0 }')" != 1 ]; then
    echo "stopping: spent so far \$$spent plus the cap of the next run \$$cap and a margin of \$$margin would pass the total limit \$$total. $t $s $n and later runs did not start." >&2
    list_kept
    exit 3
  fi
  do_run "$t" "$s" "$n" || { echo "error: run $t $s $n could not be set up or recorded, no later run started" >&2; list_kept; exit 1; }
  if [ "$stop_set" = 1 ]; then parent_problem="$late_problem"; echo "error: during $t $s $n an instruction file appeared above the run folder. That run is invalid (its cost still counts), no later run started. $(parent_msg)" >&2; list_kept; exit 2; fi
done <<EOT
$pending
EOT
echo
echo "spent under $out: \$$(spent_now) of the limit \$$total"
list_kept
echo "tables: bash tests/vs/run-vs.sh --report --out $out"
exit 0
