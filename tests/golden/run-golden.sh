#!/usr/bin/env bash
# Usage: GOLDEN=1 bash tests/golden/run-golden.sh [--yes] [--list] [--keep] [case ...]
# The golden set of the kit: does Claude Code still behave as the kit promises? It runs each case in tests/golden/cases/ with a
# real headless `claude -p` against a fresh copy of tests/golden/fixture/ (a small git repo, built in a temp folder) with the
# kit agents loaded from the copy's .claude/agents/. A case is a folder with prompt.md and check.sh (exit 0 = pass, 1 = fail).
# Optional files in a case folder: setup.sh (runs in the copy before the prompt), budget (dollars, default 1.00),
# model (default haiku), tools (comma separated, default Read,Grep,Glob).
#
# THIS SPENDS REAL TOKENS. It is not part of tests/run-tests.sh and CI never runs it.
#   - It prints the cost cap and stops with exit 2 unless GOLDEN=1 is set or --yes is given.
#   - --list prints the cases and the cap and runs nothing (no opt-in needed).
#   - --keep keeps the temp folder of every case (a failed case is always kept, its path is printed).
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

yes=0; list=0; keep=0; sel=""
for arg in "$@"; do
  case "$arg" in
    -h|--help) awk 'NR == 1 { next } /^#/ { sub(/^# ?/, ""); print; next } { exit }' "$0"; exit 0 ;;
    --yes) yes=1 ;;
    --list) list=1 ;;
    --keep) keep=1 ;;
    -*) echo "error: unknown option: $arg (try --help)" >&2; exit 2 ;;
    *) sel="$sel $arg" ;;
  esac
done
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

total=0
for c in $names; do
  b="$(rd "$cases_dir/$c/budget" 1.00)"
  case "$b" in ''|*[!0-9.]*) echo "error: case $c: budget is not a number: $b" >&2; exit 2 ;; esac
  total="$(awk -v a="$total" -v b="$b" 'BEGIN { printf "%.2f", a + b }')"
  printf '  %-28s model %-7s cap $%s\n' "$c" "${GOLDEN_MODEL:-$(rd "$cases_dir/$c/model" haiku)}" "$b"
done
echo
echo "This spends real tokens. Cap for this run: \$$total (the --max-budget-usd of the cases added up). A case stops at its cap."
echo "The usual spend is lower, but this script does not know it before the run."
[ "$list" = 1 ] && exit 0
if [ "$yes" != 1 ]; then
  echo "Not running. Set GOLDEN=1 or pass --yes to run these cases for real." >&2
  exit 2
fi

missing=""
for t in claude git jq; do command -v "$t" >/dev/null 2>&1 || missing="$missing $t"; done
if [ -n "$missing" ]; then echo "error: missing required tools:$missing" >&2; exit 1; fi

passed=0; failed=0; spent=0
run_case() { # <case>
  local name=$1 cd="$cases_dir/$1" w repo wt model budget tools prompt base rc cost out crc
  w="$(mktemp -d "${TMPDIR:-/tmp}/golden.XXXXXX")" || { echo "FAIL  $name: no temp folder"; return 1; }
  repo="$w/repo"; wt="$w/wt"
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
  if [ -f "$cd/setup.sh" ] && ! ( cd "$repo" && GOLDEN_REPO="$repo" bash "$cd/setup.sh" ) >"$w/setup.txt" 2>&1; then
    echo "FAIL  $name: setup.sh failed ($w)"; return 1
  fi
  model="${GOLDEN_MODEL:-$(rd "$cd/model" haiku)}"; budget="$(rd "$cd/budget" 1.00)"; tools="$(rd "$cd/tools" Read,Grep,Glob)"
  prompt="$(cat "$cd/prompt.md")"; prompt="${prompt//\{\{WORKTREE\}\}/$wt}"
  printf '%s' "$prompt" | ( cd "$repo" && claude -p --model "$model" --max-budget-usd "$budget" --output-format stream-json --verbose \
      --permission-mode dontAsk --allowedTools "$tools" --setting-sources project --no-session-persistence --add-dir "$w" ) \
      > "$w/stream.jsonl" 2> "$w/stderr.txt"
  rc=$?
  jq -rs '[.[] | select(.type == "result")] | last | .result // empty' "$w/stream.jsonl" > "$w/result.txt" 2>/dev/null || : > "$w/result.txt"
  cost="$(jq -rs '[.[] | select(.type == "result")] | last | .total_cost_usd // 0' "$w/stream.jsonl" 2>/dev/null)"; [ -n "$cost" ] || cost=0
  spent="$(awk -v a="$spent" -v b="$cost" 'BEGIN { printf "%.4f", a + b }')"
  if [ "$rc" != 0 ] || [ -z "$(tr -d '[:space:]' < "$w/result.txt")" ]; then
    echo "FAIL  $name: claude exited $rc with no answer: $(head -c 300 "$w/stderr.txt" | tr '\n' ' ') (kept: $w)"
    git -C "$repo" worktree remove --force "$wt" >/dev/null 2>&1 || true
    return 1
  fi
  out="$( cd "$repo" && GOLDEN_REPO="$repo" GOLDEN_WORKTREE="$wt" GOLDEN_RESULT="$w/result.txt" GOLDEN_STREAM="$w/stream.jsonl" \
      GOLDEN_BASE="$base" GOLDEN_KIT="$root" bash "$cd/check.sh" 2>&1 )"; crc=$?
  git -C "$repo" worktree remove --force "$wt" >/dev/null 2>&1 || true
  if [ "$crc" = 0 ]; then
    echo "PASS  $name (\$$cost)"
    if [ "$keep" = 1 ]; then echo "      kept: $w"; else rm -rf "$w"; fi
    return 0
  fi
  echo "FAIL  $name (\$$cost)"
  printf '%s\n' "$out" | head -8 | sed 's/^/      /'
  echo "      kept: $w (stream.jsonl, result.txt; rm -rf it when done)"
  return 1
}

echo
for c in $names; do
  if run_case "$c"; then passed=$((passed + 1)); else failed=$((failed + 1)); fi
done
echo
echo "$passed passed, $failed failed, spent about \$$spent"
[ "$failed" -eq 0 ]
