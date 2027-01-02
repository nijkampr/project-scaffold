#!/usr/bin/env bash
# Usage: .claude/gate.sh [--ci-only] <pr-number> [expected-head-sha]   (run from the repo)
# One look at a PR: is CI green on its head? It is required before the merge, and before the review too when the project
# chose "review after CI is green". Pass the SHA the reviewer saw (no reviewer due: the head the check ran on), and it fails when the PR has moved since.
#
# CI_CHECK: the name of the check that decides, for example  export CI_CHECK=all-checks
#   Set it when the repo has one required summary check. Then only that check counts, and it has to be SUCCESS.
#   Without it every check counts: SKIPPED and NEUTRAL are fine, but at least one has to be SUCCESS. A workflow that
#   has not registered its checks yet is invisible then, so a summary check is the safer choice.
#   Without CI_CHECK a skipped check also counts as fine, and a check that the PR removed is not there to fail. A
#   builder that disables the failing job, or deletes it from the workflow, gets GREEN. Set CI_CHECK for every run in
#   which agents open the PRs, and review changes to the workflows.
#   A run without CI_CHECK (environment and gate.conf) says so in one line on stderr. Without a gate.conf that line also names the
#   missing file, and ci-green.sh prints it once per wait. The verdict, the exit code and the JSON on stdout do not change.
#
# The JSON names the repository it judged ("repo": owner/name, from the url of the PR). With GH_REPO set, gh reads the PR with that
#   number in that repository, whatever the checkout is: check the field before you merge, a note on stderr says GH_REPO is set.
#
# Where the facts come from: one paged GraphQL query on the PR (gh api graphql), nothing else. It gives the state, the head, the
#   merge state, the labels and, per check, its type (check run or commit status), name, status, result, start and end time, the app,
#   and the workflow run (id, event, workflow id). The host, owner and repo come from the PR's own url (gh pr view --json url), and
#   every gh api call gets --hostname, so a login for another host never sees the question. Every page has to be for the same head.
#   A failed call, an answer with errors or one that is not the answer to this question is exit 2, never GREEN. Nothing is read
#   from the url of a check.
#
# A check that ran more than once shows up more than once. An older entry is dropped only when a newer one is the same thing and the
#   older one was over before the newer one started. The same thing: the same type, name, app, workflow (its id, not its name) and
#   event. A check run without a workflow run is the same thing only as another one without a workflow run from the same app, a
#   commit status only as another status of that name. A workflow that runs for two events (on: [push, pull_request]) is two
#   runs on one head, they test different trees, and both count. A newer entry that is SKIPPED replaces nothing: a label event can
#   skip a workflow that failed before. NEUTRAL replaces nothing either (without CI_CHECK it counts as fine, and it must not
#   hide an older failure).
#   Two entries of one workflow run (the same run id) are never dropped for each other: GitHub gives only the newest attempt of a
#   job in this answer (checked on public pull requests: a re-run job shows once, not once per attempt), so a second entry
#   with that name in the same run is a second job that has the same name, for example in a reusable workflow. Both count and the
#   worst result wins. Names do not have to be unique for that. An entry without usable times is never dropped, and when it is unclear whether two entries
#   are the same thing, both stay and the worst result wins, so a failure stays visible. A re-run that has not started yet counts as
#   the newest. Results: SUCCESS is green, SKIPPED and NEUTRAL are fine without CI_CHECK, everything else finished (also CANCELLED,
#   TIMED_OUT and no result at all) is red. This is stricter than gh pr checks, which lets a cancelled check pass.
#
# CI_APPROVAL_LABEL: the name of a label that stands for an approval (the owner sets it, or the coordinator sets it after the review passed on the current head or when no reviewer is due for it, as the project decides), for example  export CI_APPROVAL_LABEL=approved
#   Set it, and a PR whose CI is green still gets the verdict NOT_APPROVED (exit 1) unless the label is on the PR and was
#   added after the current head was pushed. Only a green PR is looked at, with two more gh calls: the label events of the
#   PR give when the label was last added, the push feed of the repository (the same server clock) gives when this head
#   was pushed. The label must be strictly later. The JSON gets an "approval" object: label, state (approved, missing,
#   stale or unknown), labeled_at and pushed_at. When it cannot tell (a gh call fails, a fork head, no push of this head
#   in the newest 100 pushes of the branch, a time that does not parse) the state is unknown and the gate fails closed.
#   A variable that is set but empty (export CI_APPROVAL_LABEL="$TYPO") is a usage error, exit 2, so a typo cannot switch
#   the gate off silently. Unset it to run without the gate. ci-green.sh ignores the variable, it only waits for CI. Anyone who may label a PR can add the label: GitHub's
#   permissions decide who that is, not this script, unless CI_APPROVAL_ACTORS is set (next paragraph).
#
# CI_APPROVAL_ACTORS: optional, needs CI_APPROVAL_LABEL. GitHub logins separated by commas (letters, digits, - _ . and [bot]), for example
#   export CI_APPROVAL_ACTORS=owner,coordinator. The label event of the PR carries the login that added the label (the JSON says
#   it in approval.labeled_by). When the list is set, the newest labeled event has to come from a login on it (compared in lower
#   case), or the state is unknown and the verdict NOT_APPROVED. What it cannot know: a login is not a person. When the owner and the
#   builders use the same gh login, a label from a builder looks the same as the owner's. Without the list, a bot, a workflow,
#   gh pr create --label and anyone who may label pass. Set but empty, a bad login, or logins without CI_APPROVAL_LABEL is exit 2.
#
# --ci-only (first argument, internal, for ci-green.sh): the gate skips the approval label (also one from gate.conf) and answers
#   "is CI green", never "may this merge". The merge call is gate.sh without it. When it skips a label that was set, on a GREEN
#   PR, the gate prints one line on stderr and the JSON verdict line carries "approval":"skipped", so a merge script can tell.
#   Nothing in the environment can switch the label off: a variable such as GATE_NO_APPROVAL has no effect.
#
# Defaults per repo: .claude/gate.conf, next to this script. Lines of the form CI_CHECK=name, CI_APPROVAL_LABEL=name and CI_APPROVAL_ACTORS=login,login, blank
#   lines and lines that start with #. It is read as text, never run. A variable that is set in the environment wins over the file,
#   an empty one too (CI_APPROVAL_LABEL set but empty still fails with exit 2). An unknown key, a line that does not parse or a
#   key given twice is an error: exit 2 and a message, so a typo cannot switch a rule off. The file is read from the checkout the
#   script runs in. Run ci-green.sh and gate.sh from a detached worktree of the default branch. Waiting with ci-green.sh from the
#   PR's worktree is fine for convenience, but the gate call that decides the merge runs from the default branch's copy, or a PR
#   that changes gate.sh or gate.conf would be judged by its own version. The recipe (also for a repo's first PR, and what gh
#   needs inside the worktree) is in docs/run-kit.md, section "The gate worktree", in the folder you cloned the scaffold to (~/project-scaffold in its docs).
#   ci-green.sh reads it through this script (CI_CHECK only: it never applies the approval label).
#   The folder is the one the script really lives in (a symlink to it is followed, CDPATH and the folder you stand in change nothing).
#   The JSON line names the file in "gate_conf", or null when there is none, and then one line on stderr says so. A gate.conf that exists
#   but cannot be read is an error, exit 2, never a skip.
#   A CI_CHECK that is set but empty is an error too, exit 2, like an empty CI_APPROVAL_LABEL: it would make every check count.
#
# It looks at CI and the label only. The merge state (DIRTY, BEHIND, BLOCKED) is printed, not judged, and a PR can add a
# job with the name in CI_CHECK itself, so review workflow changes.
#
# Merge with  gh pr merge <pr> --match-head-commit <sha>  (the head from this output), so the merge itself refuses
# a head that moved after the gate.
#
# Prints one line of JSON, and a second line "sonar: <status>" when SONAR_PROJECT and SONAR_TOKEN are set (see below).
# Exit codes: 0 green, 1 red, closed, other head or not approved, 2 usage, tool, gh or gate.conf error, 3 pending.
# Verdict CHECK_NOT_FOUND (exit 3): CI_CHECK is set, the head has checks, and none has that name. The JSON lists them under
# "checks_found". The check can register late, so ci-green.sh waits a short while before it gives up on it.
# Optional quality gate line from SonarCloud, for information only (it never changes the verdict or the exit code):
# export SONAR_PROJECT=<org_repo> and SONAR_TOKEN=<token>. It prints "sonar: <status>", or "sonar: unknown" when the
# answer could not be read. It also prints "sonar: unknown", without calling curl, when the token contains a double
# quote, backslash or newline (it goes into a curl config line), when SONAR_PROJECT has anything but letters, digits,
# dot, underscore, colon and hyphen (it goes into the URL; the PR argument is always a number, see above).
set -u
# The folder this script really lives in. A symlink to the script is followed one hop at a time (readlink -f does not exist on
# a stock macOS), and pwd -P gives the physical path. CDPATH is dropped first: an exported one makes cd print the folder.
# No dirname here: the script has to name a missing gh or jq even when PATH holds hardly anything.
unset CDPATH
src=${BASH_SOURCE[0]:-$0}; hops=0; hd=()
while [ -L "$src" ]; do
  hops=$((hops + 1)); [ "$hops" -le 30 ] || { echo "error: too many symlinks from $0, cannot find the folder it lives in" >&2; exit 2; }
  case "$src" in */*) sd=${src%/*}; sd=${sd:-/} ;; *) sd=. ;; esac
  d=$(cd -P -- "$sd" >/dev/null 2>&1 && pwd -P) || d=""
  link=$(readlink "$src") || link=""
  [ -n "$d" ] && [ -n "$link" ] || { echo "error: cannot follow the symlink $src to the folder the script lives in" >&2; exit 2; }
  hd[$hops]=$d
  case "$link" in /*) src=$link ;; *) src="$d/$link" ;; esac
done
case "$src" in */*) sd=${src%/*}; sd=${sd:-/} ;; *) sd=. ;; esac
dir=$(cd -P -- "$sd" >/dev/null 2>&1 && pwd -P) || dir=""
[ -n "$dir" ] && [ -f "$dir/gate.sh" ] || { echo "error: cannot find the folder this script lives in (it has to run as a file: bash .claude/gate.sh, not from standard input)" >&2; exit 2; }
# A gate.conf next to a symlink, when the script itself lives somewhere else: the one next to the link is not the one that is read, and
# the rules in it would be dropped without a word. Stop and say which one wins.
i=1
while [ "$i" -le "$hops" ]; do
  d=${hd[$i]}; i=$((i + 1))
  if [ "$d" != "$dir" ] && { [ -e "$d/gate.conf" ] || [ -L "$d/gate.conf" ]; } && ! [ "$d/gate.conf" -ef "$dir/gate.conf" ]; then
    echo "error: $d/gate.conf is next to a symlink to this script, but the script lives in $dir, so $dir/gate.conf is read and yours is not. Copy gate.sh and gate.conf into $d instead of linking it, or remove one of the two gate.conf files." >&2; exit 2
  fi
done
ci_only=0
if [ "${1:-}" = --ci-only ]; then ci_only=1; shift; fi
pr=${1:-}; expect=${2:-}
# The PR is a number: anything else (a flag, a typo, a URL) is refused here, before gh sees it.
case "$pr" in -h|--help) echo "usage: .claude/gate.sh [--ci-only] <pr-number> [expected-head-sha]"; exit 0 ;; esac
case "$pr" in ''|*[!0-9]*) echo "usage: .claude/gate.sh [--ci-only] <pr-number> [expected-head-sha]" >&2; exit 2 ;; esac
# An empty second argument is usually an unset variable: refuse it, or the head check would be skipped silently.
if [ $# -ge 2 ] && [ "${#expect}" -lt 7 ]; then echo "error: give at least 7 characters of the expected head sha" >&2; exit 2; fi
# A set but empty label is usually a misspelled variable: refuse it, or the approval gate would be skipped silently.
if [ "${CI_APPROVAL_LABEL+set}" = set ] && [ -z "$CI_APPROVAL_LABEL" ]; then echo "error: CI_APPROVAL_LABEL is set but empty: give the label name, or unset it to run without the approval gate" >&2; exit 2; fi
# The same for CI_APPROVAL_ACTORS: set but empty would switch the check of who added the label off.
if [ "${CI_APPROVAL_ACTORS+set}" = set ] && [ -z "$CI_APPROVAL_ACTORS" ]; then echo "error: CI_APPROVAL_ACTORS is set but empty: give the logins (login,login), or unset it to accept the label from anyone" >&2; exit 2; fi
# The same for a set but empty CI_CHECK: it would beat gate.conf and make every check count.
if [ "${CI_CHECK+set}" = set ] && [ -z "$CI_CHECK" ]; then echo "error: CI_CHECK is set but empty: give the check name, or unset it so gate.conf or 'every check counts' applies" >&2; exit 2; fi
# gate.conf: parsed line by line, never sourced. A variable set in the environment (even empty) is left alone.
conf="$dir/gate.conf"; conf_read=""; noconf=0
if [ -e "$conf" ] || [ -L "$conf" ]; then
  [ -f "$conf" ] && [ -r "$conf" ] || { echo "error: $conf is not a readable file" >&2; exit 2; }
  exec 3< "$conf" || { echo "error: could not open $conf" >&2; exit 2; }
  conf_read=$conf
  n=0; seen_check=0; seen_label=0; seen_actors=0
  while IFS= read -r line || [ -n "$line" ]; do
    n=$((n + 1)); line=${line%$'\r'}
    line=${line#"${line%%[![:space:]]*}"}; line=${line%"${line##*[![:space:]]}"}
    case "$line" in *$'\r'*) echo "error: $conf line $n has a carriage return inside it (a file with old Mac line endings?). Save it with Unix line endings." >&2; exit 2 ;; esac
    case "$line" in ''|'#'*) continue ;; esac
    case "$line" in
      CI_CHECK=?*) [ "$seen_check" = 0 ] || { echo "error: $conf line $n: CI_CHECK is given twice" >&2; exit 2; }
                   seen_check=1; [ "${CI_CHECK+set}" = set ] || CI_CHECK=${line#CI_CHECK=} ;;
      CI_APPROVAL_LABEL=?*) [ "$seen_label" = 0 ] || { echo "error: $conf line $n: CI_APPROVAL_LABEL is given twice" >&2; exit 2; }
                   seen_label=1; [ "${CI_APPROVAL_LABEL+set}" = set ] || CI_APPROVAL_LABEL=${line#CI_APPROVAL_LABEL=} ;;
      CI_APPROVAL_ACTORS=?*) [ "$seen_actors" = 0 ] || { echo "error: $conf line $n: CI_APPROVAL_ACTORS is given twice" >&2; exit 2; }
                   seen_actors=1; [ "${CI_APPROVAL_ACTORS+set}" = set ] || CI_APPROVAL_ACTORS=${line#CI_APPROVAL_ACTORS=} ;;
      *) echo "error: $conf line $n is not CI_CHECK=name, CI_APPROVAL_LABEL=name, CI_APPROVAL_ACTORS=login,login, a # comment or blank: $line" >&2; exit 2 ;;
    esac
  done <&3
  exec 3<&-
else
  noconf=1
fi
# One line on stderr for a run that has no CI_CHECK (environment or gate.conf): every check counts and a removed job goes unseen. Without a
# gate.conf the same line says so, so there is never a second note about it. ci-green.sh sets GATE_NOTE_DONE after its first poll, and the
# gate honours it only with --ci-only, so ci-green prints the note once per wait while a direct run (the one that decides a merge) always
# prints it. Only this note is muted: GH_REPO and the others come with every poll.
if [ -z "${CI_CHECK:-}" ]; then
  if ! { [ "$ci_only" = 1 ] && [ "${GATE_NOTE_DONE:-}" = 1 ]; }; then
    if [ "$noconf" = 1 ]; then echo "note: CI_CHECK is not set and there is no $conf, so every check counts and a removed job goes unseen. Create that file with the line CI_CHECK=ci-ok (the job that needs all the others)" >&2
    else echo "note: CI_CHECK is not set, so every check counts and a removed job goes unseen. Set it in .claude/gate.conf to the job that needs all the others, for example CI_CHECK=ci-ok" >&2; fi
  fi
elif [ "$noconf" = 1 ]; then
  echo "note: no gate.conf at $conf, so CI_CHECK and CI_APPROVAL_LABEL come from the environment only" >&2
fi
# The logins that may add the label: GitHub logins (letters, digits, - _ . and [bot]), separated by commas, no empty one.
if [ -n "${CI_APPROVAL_ACTORS:-}" ]; then
  case "$CI_APPROVAL_ACTORS" in
    *[!]A-Za-z0-9_.,[-]*|,*|*,|*,,*) echo "error: CI_APPROVAL_ACTORS has to be logins separated by commas (letters, digits, - _ . and [bot]), not: $CI_APPROVAL_ACTORS" >&2; exit 2 ;;
  esac
  # Without the label there is no check to restrict: a misspelled CI_APPROVAL_LABEL would leave the gate open.
  [ -n "${CI_APPROVAL_LABEL:-}" ] || { echo "error: CI_APPROVAL_ACTORS is set but there is no CI_APPROVAL_LABEL: set the label, or unset the logins" >&2; exit 2; }
fi
# ci-green.sh only waits for CI: it asks for no approval label, whether it comes from the environment or from gate.conf.
# The skip is announced when it applies (a label was set and the PR is green), so a stray export cannot hide it.
skipped_label=""
if [ "$ci_only" = 1 ]; then skipped_label=${CI_APPROVAL_LABEL:-}; CI_APPROVAL_LABEL=""; fi
for t in gh jq; do command -v "$t" >/dev/null 2>&1 || { echo "error: $t is not installed (macOS: brew install $t, Debian/Ubuntu: apt-get install $t)" >&2; exit 2; }; done

# gh can print hints on stderr, so stderr is dropped and the output is checked instead.
# jq 1.6 exits 0 for empty input even with -e (1.7 exits 4), so the answers are also checked for being empty below.
td=$(mktemp -d "${TMPDIR:-/tmp}/gate.XXXXXX" 2>/dev/null) || { echo "error: could not make a temporary folder" >&2; exit 2; }
trap 'rm -rf "$td"' EXIT
# The PR's own url says which host, owner and repo it lives on: the answers below come from there, not from a login or a remote.
u=$(gh pr view "$pr" --json url 2>/dev/null) || u=""
url=$(jq -r '.url | strings' <<<"$u" 2>/dev/null) || url=""
re='^https://([A-Za-z0-9.:-]+)/([A-Za-z0-9._-]+)/([A-Za-z0-9._-]+)/pull/([0-9]+)$'
{ [[ "$url" =~ $re ]] && [ "${BASH_REMATCH[4]}" = "$pr" ]; } || { echo "error: gh did not give the url of PR $pr. Run this from the repo and check: gh auth status" >&2; exit 2; }
host=${BASH_REMATCH[1]}; owner=${BASH_REMATCH[2]}; repo=${BASH_REMATCH[3]}
# GH_REPO (and gh's own repo choice) can point at another repository than the checkout. The verdict is for the PR with that number
# there, so the JSON names the repo, and a set GH_REPO is said on stderr.
[ -z "${GH_REPO:-}" ] || echo "note: GH_REPO is set ($GH_REPO), so PR $pr is read from $owner/$repo on $host, not from the checkout" >&2
query='query($owner: String!, $repo: String!, $number: Int!, $after: String) { repository(owner: $owner, name: $repo) { pullRequest(number: $number) {
  state headRefOid headRefName isCrossRepository mergeStateStatus labels(first: 100) { totalCount nodes { name } }
  commits(last: 1) { nodes { commit { oid statusCheckRollup { contexts(first: 100, after: $after) { pageInfo { hasNextPage endCursor } nodes { __typename
    ... on CheckRun { name status conclusion startedAt completedAt checkSuite { app { slug } workflowRun { databaseId event workflow { databaseId } } } }
    ... on StatusContext { context state createdAt } } } } } } } } } }'
# One page per call: the PR fields again, the commit, and the checks. A page that is not the answer to this question is an error, not an empty answer.
# A commit without a rollup has no checks yet: that is an empty list, not an error.
pagejq='if .errors != null then error("errors") else . end
  | .data.repository.pullRequest as $p | $p.commits.nodes[0].commit as $c | $c.statusCheckRollup.contexts as $x
  | if ($p.headRefOid | type) != "string" or ($p.state | type) != "string" or ($c.oid | type) != "string" then error("not a PR")
    elif $c.statusCheckRollup != null and (($x.nodes | type) != "array" or ($x.pageInfo.hasNextPage | type) != "boolean") then error("no contexts") else . end
  | {pr: ($p | del(.commits)), oid: $c.oid, more: ($x.pageInfo.hasNextPage // false), cursor: ($x.pageInfo.endCursor // ""), nodes: ($x.nodes // [])}'
after=""; pages=0
while :; do
  pages=$((pages + 1)); [ "$pages" -le 50 ] || { echo "error: PR $pr has more than 5000 checks, the gate does not read that many" >&2; exit 2; }
  aargs=(); [ -z "$after" ] || aargs=(-f "after=$after")
  { gh api graphql --hostname "$host" -f owner="$owner" -f repo="$repo" -F number="$pr" ${aargs[@]+"${aargs[@]}"} -f query="$query" >"$td/raw" 2>/dev/null \
      && jq -ce "$pagejq" "$td/raw" >"$td/page.$pages" 2>/dev/null && [ -s "$td/page.$pages" ]; } \
    || { echo "error: gh could not read the checks of PR $pr (GraphQL on $host). Check: gh auth status" >&2; exit 2; }
  [ "$(jq -r .more "$td/page.$pages")" = true ] || break
  after=$(jq -r .cursor "$td/page.$pages"); [ -n "$after" ] || { echo "error: GraphQL promised more checks for PR $pr but gave no cursor" >&2; exit 2; }
done
# Every page has to be for the head the PR shows now; the PR fields of the first page are the ones used.
jq -cs 'if (map(.pr.headRefOid) | unique | length) != 1 or any(.[]; .oid != .pr.headRefOid) then error("head moved") else . end
  | .[0].pr + {entries: [.[].nodes[]]}' "$td"/page.* >"$td/pr" 2>/dev/null && [ -s "$td/pr" ] || { echo "error: the head of PR $pr moved while its checks were read, run the gate again" >&2; exit 2; }
out=$(jq -ce --arg check "${CI_CHECK:-}" --arg expect "$expect" --arg conf "$conf_read" --arg repo "$owner/$repo" --arg rlabel "${CI_APPROVAL_LABEL:-}" '
  # A check run has status and conclusion, a commit status has only state.
  def result:
    if .__typename == "CheckRun" then (if .status != "COMPLETED" then "PENDING" else (.conclusion // "" | if . == "" then "UNKNOWN" else . end) end)
    elif .__typename == "StatusContext" then (.state // "" | if . == "" then "UNKNOWN" elif . == "EXPECTED" then "PENDING" else . end)
    else "UNKNOWN" end;
  def fine: . == "SUCCESS" or ($check == "" and (. == "SKIPPED" or . == "NEUTRAL"));
  def gname: (.name // .context) | if type == "string" then . else "?" end;
  # A time counts only in the form GitHub gives it, and not the year 0001 it gives to what never started.
  def ts: if type == "string" and test("^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$") and (startswith("0001") | not) then . else null end;
  # The same thing: type, name, app, workflow id and event. Without a workflow run the last two are null.
  def key: [.__typename, gname, (.checkSuite.app.slug? // null), (.checkSuite.workflowRun.workflow.databaseId? // null), (.checkSuite.workflowRun.event? // null)];
  def run: .checkSuite.workflowRun.databaseId? // null;
  def began: if .__typename == "StatusContext" then (.createdAt | ts)
             else (.startedAt | ts) // (if .status != "COMPLETED" then "9999" else null end) end;
  def ended: if .__typename == "StatusContext" then (.createdAt | ts)
             elif .status == "COMPLETED" then (.completedAt | ts) else null end;
  if (.headRefOid | type) != "string" or (.state | type) != "string" then error("not a PR") else . end
  | [.entries | to_entries[] | .key as $i | .value | {i: $i, name: gname, state: result, key: key, run: run, b: began, e: ended}] as $raw
  # An entry goes only when a newer entry of the same thing, not SKIPPED or NEUTRAL, of another workflow run, started after it was over.
  # Two entries of one run are twins (GitHub lists only the newest attempt of a job): both stay.
  | ([$raw | group_by(.key)[] | . as $g | $g[] | . as $x
     | select(([$g[] | select(.state != "SKIPPED" and .state != "NEUTRAL" and ($x.run == null or .run == null or $x.run != .run) and .b != null and $x.b != null and $x.e != null and $x.b < .b and $x.e < .b)] | length) == 0)
     ] | sort_by(.i) | map({name, state})) as $all
  | [$all[] | select($check == "" or .name == $check)] as $deciding
  | (if .state != "OPEN" then .state
     elif (.headRefOid | ascii_downcase | startswith($expect | ascii_downcase) | not) then "HEAD_MOVED"
     elif any($deciding[]; .state != "PENDING" and (.state | fine | not)) then "RED"
     elif any($deciding[]; .state == "PENDING") then "PENDING"
     elif any($deciding[]; .state == "SUCCESS") then "GREEN"
     elif $check != "" and ($all | length) > 0 and ($deciding | length) == 0 then "CHECK_NOT_FOUND"
     else "NO_CHECKS" end) as $verdict
  | {verdict: $verdict, head: .headRefOid, repo: $repo, merge: .mergeStateStatus,
     not_green: [$all[] | select(.state | . != "SUCCESS" and . != "SKIPPED" and . != "NEUTRAL")],
     gate_conf: (if $conf == "" then null else $conf end),
     ci_check: (if $check == "" then null else $check end), ci_approval_label: (if $rlabel == "" then null else $rlabel end)}
    + (if $verdict == "CHECK_NOT_FOUND" then {checks_found: ([$all[].name] | unique)} else {} end)
' "$td/pr" 2>/dev/null) && [ -n "$out" ] || { echo "error: gh could not read PR $pr. Run this from the repo and check: gh auth status" >&2; exit 2; }

# The approval label, for a green PR only. Prints one JSON object: label, state, labeled_at, pushed_at.
approval() {
  local label=$1 ev="" ac="" evs="" br
  # The label is looked for in the first 100 labels of the PR. Not there and more than 100 on it: it cannot be told.
  case "$(jq -r --arg l "$label" 'if ([.labels.nodes[]?.name] | index($l)) != null then "yes" elif (.labels.totalCount // 0) > (.labels.nodes | length) then "unknown" else "no" end' "$td/pr" 2>/dev/null)" in
    yes) ;;
    no) jq -nc --arg l "$label" '{label: $l, state: "missing"}'; return 0 ;;
    *) jq -nc --arg l "$label" '{label: $l, state: "unknown"}'; return 0 ;;
  esac
  br=$(jq -r '.headRefName // empty' "$td/pr")
  ev=$(gh api --hostname "$host" -X GET "repos/$owner/$repo/issues/$pr/events" -F per_page=100 --paginate 2>/dev/null) || ev=""
  ac=$(gh api --hostname "$host" -X GET "repos/$owner/$repo/activity" -f ref="refs/heads/$br" -F per_page=100 2>/dev/null) || ac=""
  evs=$(jq -sc 'add' <<<"$ev" 2>/dev/null) || evs=""
  # The feeds go to jq through files: one command line argument is capped at 128 KB on Linux, and a busy PR is bigger.
  printf '%s' "${evs:-null}" > "$td/ev"; printf '%s' "${ac:-null}" > "$td/ac"
  # A time is only believed when it parses. Anything unclear ends in "unknown".
  jq -nc --arg l "$label" --arg actors "${CI_APPROVAL_ACTORS:-}" --slurpfile prf "$td/pr" --slurpfile evf "$td/ev" --slurpfile acf "$td/ac" '
    $prf[0] as $pr | $evf[0] as $ev | $acf[0] as $ac
    | def secs: try fromdateiso8601 catch null;
    def arr: if type == "array" then [.[] | objects] else [] end;
    ([$ev | arr[] | select(.event == "labeled" and .label.name == $l)
        | {t: (.created_at | strings | secs | numbers), by: ((.actor | objects | .login | strings) // null)}]) as $labs
    | ($labs | map(.t) | max) as $lab
    # Who added the label the last time (all events of that second). With a list of logins, every one of them has to be on it.
    | ([$labs[] | select(.t == $lab) | .by]) as $by
    | ($actors | ascii_downcase | split(",") | map(select(length > 0))) as $allowed
    | ($by | map(select(. != null)) | unique) as $who
    | (if ($allowed | length) == 0 then true
       else ($by | length) > 0 and all($by[]; . != null and (ascii_downcase | IN($allowed[]))) end) as $byok
    | ([$ac | arr[] | select(.after == $pr.headRefOid and .ref == ("refs/heads/" + $pr.headRefName)) | .timestamp | strings | secs | numbers] | max) as $push
    | {label: $l, state: (if $pr.isCrossRepository != false or $lab == null or $push == null or ($byok | not) then "unknown"
                          elif $lab > $push then "approved" else "stale" end),
       labeled_at: ($lab | if . then todate else null end), pushed_at: ($push | if . then todate else null end),
       labeled_by: (if ($who | length) > 0 then ($who | join(",")) else null end)}
  ' 2>/dev/null || jq -nc --arg l "$label" '{label: $l, state: "unknown"}'
}
if [ -n "${CI_APPROVAL_LABEL:-}" ] && [ "$(jq -r .verdict <<<"$out")" = GREEN ]; then
  ap=$(approval "$CI_APPROVAL_LABEL")
  out=$(jq -c --argjson a "$ap" '. + {approval: $a} | if $a.state == "approved" then . else .verdict = "NOT_APPROVED" end' <<<"$out") || { echo "error: could not read the approval state of PR $pr" >&2; exit 2; }
fi
if [ -n "$skipped_label" ] && [ "$(jq -r .verdict <<<"$out")" = GREEN ]; then
  echo "warning: approval label \"$skipped_label\" skipped because of --ci-only. That answers 'is CI green', not 'may this merge': merge through gate.sh without it." >&2
  out=$(jq -c '. + {approval: "skipped"}' <<<"$out") || { echo "error: could not mark the skipped approval label" >&2; exit 2; }
fi
printf '%s\n' "$out"
if [ -n "${SONAR_PROJECT:-}" ] && [ -n "${SONAR_TOKEN:-}" ]; then
  # The token goes in through stdin, so it does not show up in the process list.
  sonar=""
  nl=$'\n'
  case "$SONAR_TOKEN" in *'"'*|*'\'*|*"$nl"*) safe=0 ;; *) safe=1 ;; esac
  case "$SONAR_PROJECT" in *[!A-Za-z0-9._:-]*) safe=0 ;; esac
  if [ "$safe" = 1 ] && command -v curl >/dev/null 2>&1; then
    sonar=$(printf 'user = "%s:"\n' "$SONAR_TOKEN" | curl -s --max-time 20 -K - "https://sonarcloud.io/api/qualitygates/project_status?projectKey=$SONAR_PROJECT&pullRequest=$pr" | jq -r '.projectStatus.status // empty' 2>/dev/null)
  fi
  echo "sonar: ${sonar:-unknown}"
fi
case "$(jq -r .verdict <<<"$out")" in GREEN) exit 0 ;; PENDING|NO_CHECKS|CHECK_NOT_FOUND) exit 3 ;; *) exit 1 ;; esac
