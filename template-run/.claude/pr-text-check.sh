#!/usr/bin/env bash
# Usage: .claude/pr-text-check.sh <pr-number>                 (run from the repo; gh must be logged in)
#        .claude/pr-text-check.sh --file <path|-> [--title <text>]   (the text from a file or stdin, no gh, no network)
# For the coordinator, once per PR, before the merge. It reads the title and the description of a PR and fails on:
#   - a line that starts with "hint:" (gh prints these after gh pr create and gh pr view) or "remote:" (git push): pasted tool output;
#   - a Claude sign-off: a Co-Authored-By trailer naming Claude, "Generated with ... Claude Code", a Claude-Session line, or a
#     claude.ai session link. The plain words "claude.ai connector" are fine;
#   - an empty description.
# gate.sh does not call it: the gate answers one question (is CI green on this head) and its verdict and exit codes stay as they
# are. Run it next to the gate:  .claude/gate.sh <pr> <sha> && .claude/pr-text-check.sh <pr> && gh pr merge <pr> --match-head-commit <sha>
# In PR mode gh writes its answer to a file and its stderr to another, and the JSON is read from the first "{" on. A hint on
# stderr never reaches the JSON that way, and a wrapper that merges stderr into stdout can put one in front of it (a hint line
# once broke a JSON parse in another project). --file does the same checks on a text you hand it, which is how the tests run.
# Exit codes: 0 clean, 1 a problem was found (each one is printed), 2 usage, tool or gh error.
set -u
usage() { echo "usage: .claude/pr-text-check.sh <pr-number> | --file <path|-> [--title <text>]" >&2; exit 2; }
pr=""; file=""; title=""; have_file=0; have_title=0
while [ $# -gt 0 ]; do
  case "$1" in
    --file)  [ $# -ge 2 ] && [ "$have_file" = 0 ] || usage; file=$2; have_file=1; shift 2 ;;
    --title) [ $# -ge 2 ] && [ "$have_title" = 0 ] || usage; title=$2; have_title=1; shift 2 ;;
    -*) usage ;;
    *)  [ -z "$pr" ] || usage; pr=$1; shift ;;
  esac
done
# The PR is a number: anything else (a flag, a typo, a URL) is refused here, before gh sees it.
if [ -n "$pr" ]; then
  case "$pr" in *[!0-9]*) usage ;; esac
  [ "$have_file" = 0 ] && [ "$have_title" = 0 ] || usage
else
  [ "$have_file" = 1 ] || usage
fi
td=$(mktemp -d "${TMPDIR:-/tmp}/pr-text.XXXXXX" 2>/dev/null) || { echo "error: cannot make a temporary folder" >&2; exit 2; }
trap 'rm -rf "$td"' EXIT
if [ -n "$pr" ]; then
  for t in gh jq; do command -v "$t" >/dev/null 2>&1 || { echo "error: $t is not installed (macOS: brew install $t, Debian/Ubuntu: apt-get install $t)" >&2; exit 2; }; done
  bad="error: gh could not read PR $pr. Run this from the repo and check: gh auth status"
  gh pr view "$pr" --json title,body > "$td/raw" 2> "$td/err" || { echo "$bad" >&2; exit 2; }
  raw=$(cat "$td/raw")
  case "$raw" in *'{'*) ;; *) echo "$bad" >&2; exit 2 ;; esac
  json="{${raw#*\{}"
  # Title and body must both be text (or a body that is null). Anything else is no PR answer.
  jq -e 'type == "object" and (.title | type) == "string" and ((.body | type) == "string" or .body == null)' <<<"$json" >/dev/null 2>&1 || { echo "$bad" >&2; exit 2; }
  title=$(jq -r '.title' <<<"$json")
  jq -r '.body // ""' <<<"$json" > "$td/body"
else
  if [ "$file" = - ]; then cat > "$td/body"
  else [ -f "$file" ] && [ -r "$file" ] || { echo "error: $file is not a readable file" >&2; exit 2; }; cat "$file" > "$td/body"; fi
fi
printf '%s\n' "$title" > "$td/title"
problems=0
# scan <label> <file>: every rule against every line. (A CRLF text works as it is: no rule looks at the end of a line.)
scan() {
  local label=$1 f=$2 rule re hits n
  while IFS='|' read -r rule re; do
    hits=$(grep -inE -e "$re" "$f" | cut -c1-140)
    [ -n "$hits" ] || continue
    n=$(printf '%s\n' "$hits" | wc -l)
    problems=$((problems + n))
    echo "FAIL $rule in the $label:"
    printf '%s\n' "$hits" | sed 's/^\([0-9]*\):/  line \1: /'
  done <<'RULES'
pasted command output (hint:)|^[[:space:]]*hint:
pasted command output (remote:)|^[[:space:]]*remote:
Claude sign-off (Co-Authored-By)|^[[:space:]]*co-authored-by:.*(claude|noreply@anthropic\.com)
Claude sign-off (Generated with Claude Code)|generated with.*claude code
Claude sign-off (Claude-Session)|^[[:space:]]*claude-session:
Claude sign-off (claude.ai session link)|claude\.ai/[^[:space:])>]*session
RULES
}
scan title "$td/title"
scan description "$td/body"
if [ -z "$(tr -d '[:space:]' < "$td/body")" ]; then problems=$((problems + 1)); echo "FAIL empty body: the PR description has no text"; fi
if [ "$problems" -gt 0 ]; then echo "pr-text-check: $problems problem(s). Fix the PR text (gh pr edit <pr> --body-file <file>) and run this again."; exit 1; fi
echo "ok: the PR text has no pasted tool output, no Claude sign-off and a description"
exit 0
