#!/usr/bin/env bash
# Usage: GOLDEN=1 .claude/golden/run.sh [--yes] [--list] [--keep] [case ...]
# Runs the golden cases of this repo: does Claude still behave as this repo needs? Each case in .claude/golden/cases/<name>/
# runs in a throwaway git worktree of HEAD (committed files only, your working tree is not touched) with a real headless
# `claude -p`. Then check.sh runs in that worktree. Exit 0 from check.sh = pass. The worktree is removed afterwards.
# Case files: prompt.md and check.sh (required), setup.sh (runs in the worktree before the prompt), budget (dollars, default
# $GOLDEN_BUDGET or 1.00), model (default $GOLDEN_MODEL, else Claude's own default), tools (comma separated, default
# Read,Grep,Glob). See .claude/golden/README.md.
#
# THIS SPENDS REAL TOKENS. It prints the cost cap and stops with exit 2 unless GOLDEN=1 is set or --yes is given.
#   --list    print the cases and the cap, run nothing (no opt-in needed)
#   --keep    keep the artifacts folder of every case (one that failed is always kept, its path is printed)
# check.sh gets GOLDEN_REPO (the repo), GOLDEN_WORKTREE (its cwd), GOLDEN_RESULT (the final answer, text) and GOLDEN_JSON.
# Per case: claude -p (prompt on stdin) [--model] --max-budget-usd --output-format json --permission-mode dontAsk
#   --allowedTools <tools> --no-session-persistence. Your own settings, agents and CLAUDE.md load as in a normal session.
# Exit 0 when every selected case passed, 1 when one failed, 2 on a usage error or without the opt-in.
# Works on macOS (bash 3.2, BSD tools) and Linux (GNU tools). Run it with bash.
[ -n "${BASH_VERSION:-}" ] || { command -v bash >/dev/null 2>&1 && exec bash "$0" "$@"; echo "error: this script needs bash. Install bash, then run: bash $0" >&2; exit 1; }
set -u
here="$(cd "$(dirname "$0")" && pwd)"
cases_dir="$here/cases"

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
case "$names" in *[![:space:]]*) ;; *) echo "error: no cases found in $cases_dir (each needs prompt.md and check.sh)" >&2; exit 2 ;; esac

total=0
for c in $names; do
  b="$(rd "$cases_dir/$c/budget" "${GOLDEN_BUDGET:-1.00}")"
  case "$b" in ''|*[!0-9.]*) echo "error: case $c: budget is not a number: $b" >&2; exit 2 ;; esac
  total="$(awk -v a="$total" -v b="$b" 'BEGIN { printf "%.2f", a + b }')"
  printf '  %-34s model %-8s cap $%s\n' "$c" "${GOLDEN_MODEL:-$(rd "$cases_dir/$c/model" default)}" "$b"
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
top="$(git -C "$here" rev-parse --show-toplevel 2>/dev/null)" || { echo "error: $here is not inside a git repo" >&2; exit 1; }
git -C "$top" rev-parse --verify -q HEAD >/dev/null || { echo "error: the repo has no commit yet, so there is nothing to check out" >&2; exit 1; }

passed=0; failed=0; spent=0
run_case() { # <case>
  local name=$1 cd="$cases_dir/$1" w wt model budget tools prompt rc cost out crc
  local margs=()
  w="$(mktemp -d "${TMPDIR:-/tmp}/golden.XXXXXX")" || { echo "FAIL  $name: no temp folder"; return 1; }
  wt="$w/wt"
  if ! git -C "$top" worktree add -q --detach "$wt" HEAD >/dev/null 2>&1; then
    echo "FAIL  $name: could not make a worktree of HEAD"; rm -rf "$w"; return 1
  fi
  if [ -f "$cd/setup.sh" ] && ! ( cd "$wt" && GOLDEN_REPO="$top" GOLDEN_WORKTREE="$wt" bash "$cd/setup.sh" ) >"$w/setup.txt" 2>&1; then
    echo "FAIL  $name: setup.sh failed (artifacts kept: $w)"; git -C "$top" worktree remove --force "$wt" >/dev/null 2>&1; return 1
  fi
  model="${GOLDEN_MODEL:-$(rd "$cd/model" "")}"; [ -z "$model" ] || margs=(--model "$model")
  budget="$(rd "$cd/budget" "${GOLDEN_BUDGET:-1.00}")"; tools="$(rd "$cd/tools" Read,Grep,Glob)"
  prompt="$(cat "$cd/prompt.md")"
  printf '%s' "$prompt" | ( cd "$wt" && claude -p ${margs[@]+"${margs[@]}"} --max-budget-usd "$budget" --output-format json \
      --permission-mode dontAsk --allowedTools "$tools" --no-session-persistence ) > "$w/out.json" 2> "$w/stderr.txt"
  rc=$?
  jq -r 'if type == "array" then ([.[] | select(.type == "result")] | last) else . end | .result // empty' "$w/out.json" > "$w/result.txt" 2>/dev/null || : > "$w/result.txt"
  cost="$(jq -r 'if type == "array" then ([.[] | select(.type == "result")] | last) else . end | .total_cost_usd // 0' "$w/out.json" 2>/dev/null)"; [ -n "$cost" ] || cost=0
  spent="$(awk -v a="$spent" -v b="$cost" 'BEGIN { printf "%.4f", a + b }')"
  if [ "$rc" != 0 ] || [ -z "$(tr -d '[:space:]' < "$w/result.txt")" ]; then
    echo "FAIL  $name: claude exited $rc with no answer: $(head -c 300 "$w/stderr.txt" | tr '\n' ' ') (artifacts kept: $w)"
    git -C "$top" worktree remove --force "$wt" >/dev/null 2>&1 || true
    return 1
  fi
  out="$( cd "$wt" && GOLDEN_REPO="$top" GOLDEN_WORKTREE="$wt" GOLDEN_RESULT="$w/result.txt" GOLDEN_JSON="$w/out.json" bash "$cd/check.sh" 2>&1 )"; crc=$?
  git -C "$top" worktree remove --force "$wt" >/dev/null 2>&1 || true
  if [ "$crc" = 0 ]; then
    echo "PASS  $name (\$$cost)"
    if [ "$keep" = 1 ]; then echo "      kept: $w"; else rm -rf "$w"; fi
    return 0
  fi
  echo "FAIL  $name (\$$cost)"
  printf '%s\n' "$out" | head -8 | sed 's/^/      /'
  echo "      kept: $w (result.txt, out.json; rm -rf it when done)"
  return 1
}

echo
for c in $names; do
  if run_case "$c"; then passed=$((passed + 1)); else failed=$((failed + 1)); fi
done
git -C "$top" worktree prune >/dev/null 2>&1 || true
echo
echo "$passed passed, $failed failed, spent about \$$spent"
[ "$failed" -eq 0 ]
