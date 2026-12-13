#!/usr/bin/env bash
# Usage: .claude/gate.sh <pr-number> [expected-head-sha]   (run from the repo)
# One look at a PR: is CI green on its head? Use it before the review and again before the merge. Pass the SHA the
# reviewer saw, and it fails when the PR has moved since.
#
# CI_CHECK: the name of the check that decides, for example  export CI_CHECK=all-checks
#   Set it when the repo has one required summary check. Then only that check counts, and it has to be SUCCESS.
#   Without it every check counts: SKIPPED and NEUTRAL are fine, but at least one has to be SUCCESS. A workflow that
#   has not registered its checks yet is invisible then, so a summary check is the safer choice.
#
# It looks at CI only. The merge state (DIRTY, BEHIND, BLOCKED) is printed, not judged, and a PR can add a job with the
# name in CI_CHECK itself, so review workflow changes.
#
# Merge with  gh pr merge <pr> --match-head-commit <sha>  (the head from this output), so the merge itself refuses
# a head that moved after the gate.
#
# Prints one line of JSON, and a second line "sonar: <status>" when SONAR_PROJECT and SONAR_TOKEN are set (see below).
# Exit codes: 0 green, 1 red, closed or other head, 2 usage, tool or gh error, 3 pending.
# Optional quality gate line from SonarCloud, for information only (it never changes the verdict or the exit code):
# export SONAR_PROJECT=<org_repo> and SONAR_TOKEN=<token>. It prints "sonar: <status>", or "sonar: unknown" when the
# answer could not be read. It also prints "sonar: unknown", without calling curl, when the token contains a double
# quote, backslash or newline (it goes into a curl config line), when SONAR_PROJECT has anything but letters, digits,
# dot, underscore, colon and hyphen, or when the PR argument is not a number (both go into the URL).
set -u
pr=${1:-}; expect=${2:-}
[ -n "$pr" ] || { echo "usage: .claude/gate.sh <pr-number> [expected-head-sha]" >&2; exit 2; }
# An empty second argument is usually an unset variable: refuse it, or the head check would be skipped silently.
if [ $# -ge 2 ] && [ "${#expect}" -lt 7 ]; then echo "error: give at least 7 characters of the expected head sha" >&2; exit 2; fi
for t in gh jq; do command -v "$t" >/dev/null 2>&1 || { echo "error: $t is not installed (macOS: brew install $t, Debian/Ubuntu: apt-get install $t)" >&2; exit 2; }; done

# gh can print hints on stderr, so stderr is dropped and the output is checked instead.
j=$(gh pr view "$pr" --json state,headRefOid,mergeStateStatus,statusCheckRollup 2>/dev/null) || j=""
out=$(jq -ce --arg check "${CI_CHECK:-}" --arg expect "$expect" '
  # A check run has status and conclusion, an old style commit status has only state.
  def result:
    if has("state") and (has("status") | not)
    then (.state // "" | if . == "" then "UNKNOWN" elif . == "EXPECTED" then "PENDING" else . end)
    elif .status != "COMPLETED" then "PENDING"
    else (.conclusion // "" | if . == "" then "UNKNOWN" else . end) end;
  def fine: . == "SUCCESS" or ($check == "" and (. == "SKIPPED" or . == "NEUTRAL"));
  if (.headRefOid | type) != "string" or (.state | type) != "string" then error("not a PR") else . end
  | [(.statusCheckRollup // [])[] | {name: (.name // .context // "?"), state: result}] as $all
  | [$all[] | select($check == "" or .name == $check)] as $deciding
  | (if .state != "OPEN" then .state
     elif (.headRefOid | startswith($expect) | not) then "HEAD_MOVED"
     elif any($deciding[]; .state != "PENDING" and (.state | fine | not)) then "RED"
     elif any($deciding[]; .state == "PENDING") then "PENDING"
     elif any($deciding[]; .state == "SUCCESS") then "GREEN"
     else "NO_CHECKS" end) as $verdict
  | {verdict: $verdict, head: .headRefOid, merge: .mergeStateStatus,
     not_green: [$all[] | select(.state | . != "SUCCESS" and . != "SKIPPED" and . != "NEUTRAL")]}
' <<<"$j" 2>/dev/null) || { echo "error: gh could not read PR $pr. Run this from the repo and check: gh auth status" >&2; exit 2; }
echo "$out"
if [ -n "${SONAR_PROJECT:-}" ] && [ -n "${SONAR_TOKEN:-}" ]; then
  # The token goes in through stdin, so it does not show up in the process list.
  sonar=""
  nl=$'\n'
  case "$SONAR_TOKEN" in *'"'*|*'\'*|*"$nl"*) safe=0 ;; *) safe=1 ;; esac
  case "$SONAR_PROJECT" in *[!A-Za-z0-9._:-]*) safe=0 ;; esac
  case "$pr" in *[!0-9]*) safe=0 ;; esac
  if [ "$safe" = 1 ] && command -v curl >/dev/null 2>&1; then
    sonar=$(printf 'user = "%s:"\n' "$SONAR_TOKEN" | curl -s --max-time 20 -K - "https://sonarcloud.io/api/qualitygates/project_status?projectKey=$SONAR_PROJECT&pullRequest=$pr" | jq -r '.projectStatus.status // empty' 2>/dev/null)
  fi
  echo "sonar: ${sonar:-unknown}"
fi
case "$(jq -r .verdict <<<"$out")" in GREEN) exit 0 ;; PENDING|NO_CHECKS) exit 3 ;; *) exit 1 ;; esac
