#!/usr/bin/env bash
# Usage: GOLDEN=1 bash tests/golden/run-golden.sh [--yes] [--list] [--keep] [--repeat N] [case ...]
# The golden set of the kit: does Claude Code still behave as the kit promises? It runs each case in tests/golden/cases/ with a
# real headless `claude -p` against a fresh copy of tests/golden/fixture/ (a small git repo, built in a temp folder) with the
# kit agents loaded from the copy's .claude/agents/. A case is a folder with prompt.md and check.sh (exit 0 = pass, 1 = fail).
# Optional files in a case folder: setup.sh (runs in the copy before the prompt, with GOLDEN_REPO and GOLDEN_KIT), budget (dollars, default 1.00),
# model (default haiku), tools (comma separated, default Read,Grep,Glob).
#
# THIS SPENDS REAL TOKENS. It is not part of tests/run-tests.sh and CI never runs it.
#   - It prints the cost cap and stops with exit 2 unless GOLDEN=1 is set or --yes is given.
#   - --list prints the cases and the cap and runs nothing (no opt-in needed).
#   - A case that runs longer than GOLDEN_TIMEOUT seconds (default 600) is stopped with everything it started and counts as a
#     FAIL. No timeout(1) is needed, so it works on a stock macOS.
#   - Ctrl-C or kill stops the running case, removes its worktree and temp folder and ends the run: exit 130 (INT) or 143 (TERM).
#   - --keep keeps the temp folder of every case (a failed case is always kept, its path is printed).
#   - --repeat N runs every selected case N times (1 to 20) and prints a summary per case. The cap printed first is the cap of
#     one run times N. A case that grades its answer prints a line `SCORE <k>/<n> unproven <u>` in its check: the runner shows it
#     on the PASS or FAIL line, and the summary lists the k of every run and their median.
#     A case that checks what an agent saw prints `SEEN: <n>` and `READ: <n>`: the PASS or FAIL
#     line shows them and the summary lists them per run. The case still passes or fails as always (a graded case passes at a
#     low floor), so the exit status keeps its meaning.
#   - GOLDEN_MODEL=<model> overrides the model of every case. GOLDEN_CASES_DIR and GOLDEN_FIXTURE point at other folders
#     (the tests do that, with a fake claude).
# Per case: claude -p (prompt on stdin) --model --max-budget-usd --output-format stream-json --verbose
#   --permission-mode dontAsk --allowedTools <tools> --setting-sources project --no-session-persistence --add-dir <case folder>
# check.sh runs in the copy and gets GOLDEN_REPO (the main checkout), GOLDEN_WORKTREE (where a worktree should be, the prompt
#   says so with {{WORKTREE}}), GOLDEN_RESULT (final answer, text), GOLDEN_STREAM (the whole stream-json), GOLDEN_BASE (the
#   commit main pointed at before setup.sh) and GOLDEN_KIT (this repo).
# Exit 0 when every selected case passed, 1 when one failed, 2 on a usage error or without the opt-in.
# Works on macOS (bash 3.2, BSD tools) and Linux (GNU tools). Run it with bash.
[ -n "${BASH_VERSION:-}" ] || { command -v bash >/dev/null 2>&1 && exec bash "$0" "$@"; echo "error: this script needs bash. Install bash, then run: bash $0" >&2; exit 1; }
set -u
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../.." && pwd)"
cases_dir="${GOLDEN_CASES_DIR:-$here/cases}"
fixture="${GOLDEN_FIXTURE:-$here/fixture}"

yes=0; list=0; keep=0; sel=""; repeat=1
while [ $# -gt 0 ]; do
  arg="$1"; shift
  case "$arg" in
    -h|--help) awk 'NR == 1 { next } /^#/ { sub(/^# ?/, ""); print; next } { exit }' "$0"; exit 0 ;;
    --yes) yes=1 ;;
    --list) list=1 ;;
    --keep) keep=1 ;;
    --repeat) [ $# -gt 0 ] || { echo "error: --repeat needs a number (1 to 20)" >&2; exit 2; }; repeat="$1"; shift ;;
    --repeat=*) repeat="${arg#--repeat=}" ;;
    -*) echo "error: unknown option: $arg (try --help)" >&2; exit 2 ;;
    *) sel="$sel $arg" ;;
  esac
done
# Base 10, as for GOLDEN_TIMEOUT below: 08 is no octal number here.
case "$repeat" in ''|*[!0-9]*) echo "error: --repeat is not a number (1 to 20): $repeat" >&2; exit 2 ;; esac
# too long to be 1 to 20 (after the leading zeros) is refused before the arithmetic, which would wrap on a huge number
repeat_digits="${repeat#"${repeat%%[!0]*}"}"
[ "${#repeat_digits}" -le 2 ] || { echo "error: --repeat is 1 to 20, not $repeat" >&2; exit 2; }
repeat=$((10#$repeat)); { [ "$repeat" -ge 1 ] && [ "$repeat" -le 20 ]; } || { echo "error: --repeat is 1 to 20, not $repeat" >&2; exit 2; }
[ "${GOLDEN:-}" = 1 ] && yes=1

# one value from a file of the case, or the default
rd() { if [ -f "$1" ]; then tr -d '[:space:]' < "$1"; else printf '%s' "$2"; fi; }

all=""
for d in "$cases_dir"/*/; do
  [ -f "${d}prompt.md" ] && [ -f "${d}check.sh" ] && all="$all $(basename "$d")"
done
if [ -n "$sel" ]; then
  for c in $sel; do
    case " $all " in *" $c "*) ;; *) echo "error: no such case: $c (cases:$all)" >&2; exit 2 ;; esac
  done
  names="$sel"
else
  names="$all"
fi
case "$names" in *[![:space:]]*) ;; *) echo "error: no cases found in $cases_dir" >&2; exit 2 ;; esac

# One case at most runs this long (seconds). A hung claude is stopped, with everything it started, and the case is a FAIL.
# Works without timeout(1), which a stock macOS does not have: claude runs in the background and a watchdog kills it.
limit="${GOLDEN_TIMEOUT:-600}"
case "$limit" in ''|*[!0-9]*) echo "error: GOLDEN_TIMEOUT is not a number of seconds: $limit" >&2; exit 2 ;; esac
# Base 10: bash reads 08 as a bad octal number and 010 as 8, and the watchdog would die or run short with no word.
limit=$((10#$limit)); [ "$limit" -gt 0 ] || { echo "error: GOLDEN_TIMEOUT is not a number of seconds: ${GOLDEN_TIMEOUT:-}" >&2; exit 2; }

total=0
for c in $names; do
  b="$(rd "$cases_dir/$c/budget" 1.00)"
  case "$b" in ''|*[!0-9.]*) echo "error: case $c: budget is not a number: $b" >&2; exit 2 ;; esac
  total="$(awk -v a="$total" -v b="$b" -v n="$repeat" 'BEGIN { printf "%.2f", a + b * n }')"
  printf '  %-28s model %-7s cap $%s' "$c" "${GOLDEN_MODEL:-$(rd "$cases_dir/$c/model" haiku)}" "$b"
  if [ "$repeat" -gt 1 ]; then printf ' x %s runs\n' "$repeat"; else printf '\n'; fi
done
echo
if [ "$repeat" -gt 1 ]; then
  echo "This spends real tokens. Cap for this run: \$$total (the --max-budget-usd of the cases added up, each times $repeat runs). A run stops at its cap."
else
  echo "This spends real tokens. Cap for this run: \$$total (the --max-budget-usd of the cases added up). A case stops at its cap."
fi
echo "The usual spend is lower, but this script does not know it before the run."
echo "A case that runs longer than ${limit}s is stopped and counts as a FAIL (GOLDEN_TIMEOUT, in seconds)."
[ "$list" = 1 ] && exit 0
if [ "$yes" != 1 ]; then
  echo "Not running. Set GOLDEN=1 or pass --yes to run these cases for real." >&2
  exit 2
fi

missing=""
for t in claude git jq; do command -v "$t" >/dev/null 2>&1 || missing="$missing $t"; done
if [ -n "$missing" ]; then echo "error: missing required tools:$missing" >&2; exit 1; fi

passed=0; failed=0; spent=0; last_score=""; last_read=""; last_seen=""; last_seen=""

# Kill a process and all it started (a snapshot of the tree first, so nothing is left to be adopted by init).
descendants() { local c; for c in $(ps -A -o pid= -o ppid= 2>/dev/null | awk -v p="$1" '$2 == p { print $1 }'); do echo "$c"; descendants "$c"; done; }
killtree() { local p; for p in $(descendants "$1") "$1"; do kill -KILL "$p" 2>/dev/null; done; return 0; }
cur_claude=""; cur_dog=""; cur_check=""; cur_w=""; cur_repo=""; cur_wt=""
# fd 3 is the real stderr: the handler can run while the wait below has stderr silenced. claude and the watchdog do not get it,
# so a process they leave behind cannot keep a pipe of ours open.
exec 3>&2
# Ctrl-C or kill: stop the case that runs, remove its worktree and temp folder, do not start the next case.
on_signal() { # <exit code>
  trap '' INT TERM
  [ -z "$cur_claude" ] || killtree "$cur_claude"
  [ -z "$cur_dog" ] || { [ -z "$cur_w" ] || : > "$cur_w/dogstop"; killtree "$cur_dog"; }
  # The check gets TERM first so that it can clean up (the reviewer check passes it on to its tests). What is still running
  # after 3 seconds, and everything that ran under it when TERM went out, is killed.
  if [ -n "$cur_check" ]; then
    kids="$(descendants "$cur_check")"; kill -TERM "$cur_check" 2>/dev/null
    for _i in $(seq 1 30); do kill -0 "$cur_check" 2>/dev/null || break; sleep 0.1; done
    for _k in $kids "$cur_check"; do kill -KILL "$_k" 2>/dev/null; done
  fi
  [ -z "$cur_repo" ] || git -C "$cur_repo" worktree remove --force "$cur_wt" >/dev/null 2>&1
  [ -z "$cur_w" ] || rm -rf "$cur_w"
  echo >&3; echo "interrupted: the running case was stopped and its worktree removed, nothing else ran" >&3
  exit "$1"
}
trap 'on_signal 130' INT
trap 'on_signal 143' TERM
run_case() { # <case> [<label>]: the label (default: the case) is what the PASS or FAIL line shows; last_score is "k/n unproven u" or empty
  local name=${2:-$1} cd="$cases_dir/$1" w repo wt model budget tools prompt base rc cost out crc sc
  last_score=""; last_read=""; last_seen=""
  w="$(mktemp -d "${TMPDIR:-/tmp}/golden.XXXXXX")" || { echo "FAIL  $name: no temp folder"; return 1; }
  repo="$w/repo"; wt="$w/wt"; cur_w="$w"; cur_repo="$repo"; cur_wt="$wt"
  if ! { mkdir "$repo" && cp -R "$fixture/." "$repo/" && mkdir -p "$repo/.claude/agents" && cp "$root"/kit/agents/*.md "$repo/.claude/agents/"; }; then
    echo "FAIL  $name: could not copy the fixture"; return 1
  fi
  # The agents are not part of the repo history, so the main checkout stays clean for the cases that look at it.
  if ! ( cd "$repo" && git -c init.defaultBranch=main init -q && git symbolic-ref HEAD refs/heads/main \
      && git config user.email golden@example.invalid && git config user.name golden && printf '.claude/\n' >> .git/info/exclude \
      && find . -path ./.git -prune -o -path ./.claude -prune -o -name __pycache__ -prune -o -type f -print0 | xargs -0 git add -- && git commit -qm fixture ) >/dev/null 2>&1; then
    echo "FAIL  $name: could not build the fixture repo ($w)"; return 1
  fi
  base="$(git -C "$repo" rev-parse HEAD)"
  if [ -f "$cd/setup.sh" ] && ! ( cd "$repo" && GOLDEN_REPO="$repo" GOLDEN_KIT="$root" bash "$cd/setup.sh" ) >"$w/setup.txt" 2>&1; then
    echo "FAIL  $name: setup.sh failed ($w)"; return 1
  fi
  model="${GOLDEN_MODEL:-$(rd "$cd/model" haiku)}"; budget="$(rd "$cd/budget" 1.00)"; tools="$(rd "$cd/tools" Read,Grep,Glob)"
  prompt="$(cat "$cd/prompt.md")"; prompt="${prompt//\{\{WORKTREE\}\}/$wt}"
  printf '%s' "$prompt" > "$w/prompt.txt"
  ( cd "$repo" && exec claude -p --model "$model" --max-budget-usd "$budget" --output-format stream-json --verbose \
      --permission-mode dontAsk --allowedTools "$tools" --setting-sources project --no-session-persistence --add-dir "$w" ) < "$w/prompt.txt" > "$w/stream.jsonl" 2> "$w/stderr.txt" 3>&- &
  cur_claude=$!
  # The watchdog sleeps until the end of the limit. A sleep that is killed from outside (pkill sleep) is started again for the
  # rest of the time, so the case still ends at the limit. Whoever stops the watchdog writes $w/dogstop first: killtree stops the
  # sleep before the watchdog itself, and that killed sleep is not a time limit that ran out (the race #40 fixed).
  ( end=$((SECONDS + limit)); while [ "$SECONDS" -lt "$end" ] && [ ! -e "$w/dogstop" ]; do sleep $((end - SECONDS)); done
    [ -e "$w/dogstop" ] || { : > "$w/timeout"; killtree "$cur_claude"; } ) >/dev/null 2>&1 3>&- &
  cur_dog=$!; disown "$cur_dog" 2>/dev/null
  { wait "$cur_claude"; rc=$?; } 2>/dev/null
  : > "$w/dogstop"; killtree "$cur_dog"; cur_claude=""; cur_dog=""
  jq -rs '[.[] | select(.type == "result")] | last | .result // empty' "$w/stream.jsonl" > "$w/result.txt" 2>/dev/null || : > "$w/result.txt"
  cost="$(jq -rs '[.[] | select(.type == "result")] | last | .total_cost_usd // 0' "$w/stream.jsonl" 2>/dev/null)"; [ -n "$cost" ] || cost=0
  spent="$(awk -v a="$spent" -v b="$cost" 'BEGIN { printf "%.4f", a + b }')"
  if [ -f "$w/timeout" ]; then
    echo "FAIL  $name: claude ran longer than ${limit}s and was stopped (kept: $w)"
    git -C "$repo" worktree remove --force "$wt" >/dev/null 2>&1 || true
    cur_w=""; cur_repo=""; cur_wt=""; return 1
  fi
  if [ "$rc" != 0 ] || [ -z "$(tr -d '[:space:]' < "$w/result.txt")" ]; then
    echo "FAIL  $name: claude exited $rc or gave no answer: $(head -c 300 "$w/stderr.txt" | tr '\n' ' ') (kept: $w)"
    git -C "$repo" worktree remove --force "$wt" >/dev/null 2>&1 || true
    return 1
  fi
  # In the background, so that a signal reaches the trap while the check runs (bash holds a trap until a foreground command ends).
  ( cd "$repo" && exec env GOLDEN_REPO="$repo" GOLDEN_WORKTREE="$wt" GOLDEN_RESULT="$w/result.txt" GOLDEN_STREAM="$w/stream.jsonl" GOLDEN_BASE="$base" GOLDEN_KIT="$root" bash "$cd/check.sh" ) > "$w/check.txt" 2>&1 3>&- &
  cur_check=$!
  { wait "$cur_check"; crc=$?; } 2>/dev/null
  cur_check=""; out="$(cat "$w/check.txt")"
  sc="$(grep -m1 '^SCORE [0-9]*/[0-9]* unproven [0-9]*$' "$w/check.txt" | tr -d '\r')"; last_score="${sc#SCORE }"
  [ -z "$sc" ] || sc="  $sc"
  # A case that checks what an agent saw prints `SEEN: <n or unknown>` and `READ: <n>`: shown like the score, and listed per run in the summary.
  rd_n="$(grep -m1 '^READ: [0-9]*$' "$w/check.txt" | tr -d '\r')"; last_read="${rd_n#READ: }"
  [ -z "$rd_n" ] || sc="  READ $last_read$sc"
  sn_n="$(grep -m1 -E '^SEEN: ([0-9]+|unknown)$' "$w/check.txt" | tr -d '\r')"; last_seen="${sn_n#SEEN: }"
  [ -z "$sn_n" ] || sc="  SEEN $last_seen$sc"
  git -C "$repo" worktree remove --force "$wt" >/dev/null 2>&1 || true
  if [ "$crc" = 0 ]; then
    echo "PASS  $name (\$$cost)$sc"
    if [ "$keep" = 1 ]; then echo "      kept: $w"; else rm -rf "$w"; fi
    return 0
  fi
  echo "FAIL  $name (\$$cost)$sc"
  printf '%s\n' "$out" | head -8 | sed 's/^/      /'
  echo "      kept: $w (stream.jsonl, result.txt; rm -rf it when done)"
  return 1
}

echo
for c in $names; do
  ks=""; tot=""; unp=""; rds=""; sns=""; n_ok=0; i=1
  while [ "$i" -le "$repeat" ]; do
    label="$c"; [ "$repeat" -gt 1 ] && label="$c (run $i of $repeat)"
    if run_case "$c" "$label"; then passed=$((passed + 1)); n_ok=$((n_ok + 1)); else failed=$((failed + 1)); fi
    cur_w=""; cur_repo=""; cur_wt=""
    if [ -n "$last_score" ]; then
      ks="$ks ${last_score%%/*}"; unp="$unp ${last_score##* }"; tot="${last_score#*/}"; tot="${tot%% *}"
    else
      ks="$ks -"; unp="$unp -"
    fi
    if [ -n "$last_read" ]; then rds="$rds $last_read"; else rds="$rds -"; fi
    if [ -n "$last_seen" ]; then sns="$sns $last_seen"; else sns="$sns -"; fi
    i=$((i + 1))
  done
  # A summary per case for repeated runs, and for any case that grades: the score of every run (a dash is a run with no score, for
  # example one in which the agent never ran) and the median of the runs that have one.
  if [ "$repeat" -gt 1 ] || [ -n "$tot" ]; then
    med="$(printf '%s\n' $ks | grep -v -- '-' | sort -n | awk '{ v[NR] = $1 } END { if (NR == 0) print "none"; else if (NR % 2) print v[(NR + 1) / 2]; else printf "%g\n", (v[NR / 2] + v[NR / 2 + 1]) / 2 }')"
    nsc=$(printf '%s\n' $ks | grep -vc -- '-')
    line="summary $c: $n_ok of $repeat runs passed"
    [ -z "$tot" ] || line="$line; score by run (of $tot):$ks; median $med (of $nsc of $repeat runs with a score); unproven by run:$unp"
    case "$sns" in *[0-9u]*) line="$line; seen by run:$sns" ;; esac
    case "$rds" in *[0-9]*) line="$line; read by run:$rds" ;; esac
    echo "$line"
  fi
done
echo
echo "$passed passed, $failed failed, spent about \$$spent"
[ "$failed" -eq 0 ]
