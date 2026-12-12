#!/usr/bin/env bash
# Usage: .claude/ci-green.sh <pr-number>   (run from the repo; gh must be logged in: gh auth login)
# In the background:  .claude/ci-green.sh 12 > ci-12.log 2>&1 &
# COORDINATOR ONLY, started once per PR in the background. Builders and reviewers never poll CI:
# every poll re-reads their whole context.
# Polls the check rollup (no gh --watch: it can hang in non-interactive shells) until every check on the head SHA is
# finished. Prints one line: RESULT <pr> <head8> <mergeState> GREEN|RED|HEAD_MOVED|TIMEOUT [failing]
set -u
pr=${1:-}
[ -n "$pr" ] || { echo "usage: .claude/ci-green.sh <pr-number>   (background: .claude/ci-green.sh 12 > ci-12.log 2>&1 &)" >&2; exit 2; }
for t in gh jq; do command -v "$t" >/dev/null 2>&1 || { echo "error: $t is not installed (macOS: brew install $t, Debian/Ubuntu: apt-get install $t)" >&2; exit 2; }; done
want=$(gh pr view "$pr" --json headRefOid -q .headRefOid) || { echo "error: gh could not read PR $pr. Run it from the repo and make sure gh is logged in (gh auth status)." >&2; exit 2; }
tries=0
while [ "$tries" -lt 120 ]; do
  tries=$((tries + 1))
  j=$(gh pr view "$pr" --json headRefOid,mergeStateStatus,statusCheckRollup 2>/dev/null) || { sleep 30; continue; }
  head=$(jq -r .headRefOid <<<"$j")
  [ "$head" = "$want" ] || { echo "RESULT $pr ${head:0:8} - HEAD_MOVED"; exit 1; }
  total=$(jq '.statusCheckRollup | length' <<<"$j")
  pending=$(jq '[.statusCheckRollup[] | select((.status // "COMPLETED") != "COMPLETED" or (.state // "") == "PENDING")] | length' <<<"$j")
  if [ "$total" -gt 0 ] && [ "$pending" -eq 0 ]; then
    bad=$(jq -r '[.statusCheckRollup[] | select(((.conclusion // .state) | test("^(SUCCESS|SKIPPED|NEUTRAL)$")) | not) | (.name // .context)] | join("; ")' <<<"$j")
    ms=$(jq -r .mergeStateStatus <<<"$j")
    if [ -z "$bad" ]; then echo "RESULT $pr ${head:0:8} $ms GREEN"; exit 0; fi
    echo "RESULT $pr ${head:0:8} $ms RED $bad"; exit 1
  fi
  sleep 30
done
echo "RESULT $pr ${want:0:8} - TIMEOUT"; exit 1
