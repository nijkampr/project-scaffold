#!/usr/bin/env bash
# Usage: .claude/gate.sh <pr>   (run from the repo)
# Final gate before the one review: head SHA, merge state, every check that is not green.
# Optional SonarCloud: export SONAR_PROJECT=<org_repo> and SONAR_TOKEN=<token>.
set -u
pr=${1:-}
[ -n "$pr" ] || { echo "usage: .claude/gate.sh <pr-number>" >&2; exit 2; }
for t in gh jq; do command -v "$t" >/dev/null 2>&1 || { echo "error: $t is not installed (macOS: brew install $t, Debian/Ubuntu: apt-get install $t)" >&2; exit 2; }; done
gh pr view "$pr" --json headRefOid,mergeStateStatus,statusCheckRollup --jq '{head:.headRefOid[:8], merge:.mergeStateStatus, not_green:[.statusCheckRollup[] | select((.conclusion // .state) as $c | ($c != "SUCCESS" and $c != "SKIPPED" and $c != "NEUTRAL")) | {name:(.name // .context), state:(.conclusion // .state)}]}'
if [ -n "${SONAR_PROJECT:-}" ] && [ -n "${SONAR_TOKEN:-}" ]; then
  echo "sonar: $(curl -s -u "${SONAR_TOKEN}:" "https://sonarcloud.io/api/qualitygates/project_status?projectKey=$SONAR_PROJECT&pullRequest=$pr" | jq -r .projectStatus.status)"
fi
