#!/usr/bin/env bash
# Usage: .claude/ci-green.sh <pr-number>   (run from the repo; gh must be logged in: gh auth login)
# In the background:  .claude/ci-green.sh 12 > ci-12.log 2>&1 &
# For the coordinator, started once per PR in the background. Builders and reviewers don't poll CI: every poll
# re-reads their whole context.
# Asks gate.sh every 30 seconds, for 2 hours at most, until CI is finished on the head SHA it started with.
# gate.sh decides what green means; see CI_CHECK there. (No gh --watch: it can hang in non-interactive shells.)
# Prints:  RESULT <pr> <verdict> <gate.sh output>   (only RESULT <pr> GH_FAILED when gh keeps failing)
# Exit codes: 0 green, 1 red, closed or head moved, 2 usage, tool or gh error, 3 still not finished after the limit.
# CI_GREEN_INTERVAL (seconds) and CI_GREEN_MAX_TRIES override the defaults.
set -u
pr=${1:-}
[ -n "$pr" ] || { echo "usage: .claude/ci-green.sh <pr-number>" >&2; exit 2; }
gate="$(cd "$(dirname "$0")" && pwd)/gate.sh"
# Sonar is gate.sh's extra line for people, not for this loop. The approval label is not for waiting on CI either.
unset SONAR_PROJECT SONAR_TOKEN CI_APPROVAL_LABEL
head=""; out=""; tries=0; fails=0
while [ "$tries" -lt "${CI_GREEN_MAX_TRIES:-240}" ]; do
  tries=$((tries + 1))
  new=$(bash "$gate" "$pr" $head); rc=$?
  case "$rc" in
    0|1) echo "RESULT $pr $(jq -r .verdict <<<"$new") $new"; exit "$rc" ;;
    3) fails=0; out=$new; head=$(jq -r .head <<<"$new") ;;
    *) fails=$((fails + 1))
       # A wrong PR number or a missing login fails at once; a network hiccup later on gets five tries.
       if [ -z "$head" ] || [ "$fails" -ge 5 ]; then echo "RESULT $pr GH_FAILED"; exit 2; fi ;;
  esac
  sleep "${CI_GREEN_INTERVAL:-30}"
done
echo "RESULT $pr TIMEOUT $out"; exit 3
