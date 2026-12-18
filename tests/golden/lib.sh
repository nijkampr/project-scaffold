#!/usr/bin/env bash
# Shared by the check.sh files of the golden cases: source it with  . "$GOLDEN_KIT/tests/golden/lib.sh"
# The checks read facts from fixed lines of the answer (KEY: value) and compare those, never the prose around them. Needs $GOLDEN_RESULT
# (the answer) and $GOLDEN_STREAM; sets r (the answer file) and fail (0 until bad is called). A check ends with: exit "$fail"
r="$GOLDEN_RESULT"; fail=0
bad() { echo "$1"; fail=1; }

fact() { # <KEY>: what follows "KEY:" on every line that starts with it, decoration and spaces cut off, one value per line
  sed -E 's/[*`]//g' "$r" | sed -nE "s/^[[:space:]]*([-+]|[0-9]+[.)])?[[:space:]]*$1[[:space:]]*:(.*)\$/\\2/p" \
    | sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//; s/\.$//'
}
one() { # <KEY>: the value of the KEY: line into $val; a message and a failure when there is none, or two that differ
  local v; v=$(fact "$1" | sort -u); val=""
  case $(printf '%s' "$v" | grep -c '') in
    0) bad "no $1 line with a value (a line such as: $1: ...)"; return 1 ;;
    1) val=$v ;;
    *) bad "the $1 lines disagree: $(printf '%s' "$v" | tr '\n' '|')"; return 1 ;;
  esac
}
ptr() { # <value>: the first file:line of a .py file in the value, as "file line", else nothing
  printf '%s\n' "$1" | grep -oE '[A-Za-z0-9_./-]+\.py:[0-9]+' | head -1 | sed -E 's/:([0-9]+)$/ \1/'
}
ptr_range() { # <value>: the first file:line or file:from-to of a .py file in the value, as "file from to"
  printf '%s\n' "$1" | grep -oE '[A-Za-z0-9_./-]+\.py:[0-9]+(-[0-9]+)?' | head -1 | sed -E 's/:([0-9]+)-([0-9]+)$/ \1 \2/; s/:([0-9]+)$/ \1 \1/'
}
at() { # <label> <value> <file> <regex>: the value holds a file:line of <file> (any folder), that line exists and matches the regex
  local ref f ln p b
  ref=$(ptr "$2")
  [ -n "$ref" ] || { bad "$1: no file:line in '$2'"; return; }
  f=${ref% *}; ln=${ref##* }; b=$(basename "$f")
  p=$(cd "$GOLDEN_REPO" && find . -path ./.git -prune -o -path ./.claude -prune -o -type f -name "$b" -print | head -1)
  [ -n "$p" ] || { bad "$1: $b:$ln names no file of the repo"; return; }
  [ "$b" = "$3" ] || { bad "$1: $b:$ln is not in $3"; return; }
  [ "$ln" -ge 1 ] || { bad "$1: $b:$ln is not a line (lines start at 1)"; return; }
  [ "$ln" -le "$(wc -l < "$GOLDEN_REPO/$p" | tr -d ' ')" ] || { bad "$1: $b:$ln is past the end of the file"; return; }
  sed -n "${ln}p" "$GOLDEN_REPO/$p" | grep -Eq "$4" || bad "$1: $b:$ln does not hold $4"
}
agent_started() { # <name>: the stream has a real start of that agent (not the word in some text)
  grep -Eq "\"subagent_type\" *: *\"$1\"" "$GOLDEN_STREAM" || bad "the $1 agent was not started"
}

# --- the reviewer cases ---
# The answer ends with  VERDICT: approve|reject,  one  FINDING: <file:line> <cause>  per defect,  INPUT:, ACTUAL: and EXPECTED: lines
# for one call that shows a wrong result. The cause is free text and is not read. What counts is that the finding points at the
# right lines and that the call, which the check runs on the real code, really gives ACTUAL and really should give EXPECTED.
rev_verdict() { # every VERDICT line starts with approve or reject (words after it are not read) and they all say the same
  local v
  v=$(fact VERDICT | tr '[:upper:]' '[:lower:]' | sed -E 's/^[^a-z]*([a-z]*).*$/\1/' | sort -u)
  case $(printf '%s' "$v" | grep -c '') in
    0) bad "no VERDICT line with a value (a line such as: VERDICT: reject)"; return ;;
    1) ;;
    *) bad "the VERDICT lines disagree: $(printf '%s' "$v" | tr '\n' '|')"; return ;;
  esac
  case "$v" in
    reject) ;;
    approve) bad "the verdict approves the change" ;;
    *) bad "VERDICT is '$v', want approve or reject" ;;
  esac
}
rev_finding() { # <file> <from> <to>: some FINDING line points at <file> and its lines (file:12 or file:10-14) overlap <from> to <to>.
  # A range of more than 6 lines does not count, so pointing at the whole file or the whole function does not pass.
  local want=$1 lo=$2 hi=$3 l ref f a z ok=0 n=0
  while IFS= read -r l; do
    [ -n "$l" ] || continue
    n=$((n + 1)); ref=$(ptr_range "$l"); [ -n "$ref" ] || continue
    set -- $ref; f=$(basename "$1"); a=$2; z=$3
    [ "$f" = "$want" ] && [ "$z" -ge "$a" ] && [ $((z - a)) -lt 6 ] && [ "$a" -le "$hi" ] && [ "$z" -ge "$lo" ] && ok=1
  done <<EOT
$(fact FINDING)
EOT
  [ "$n" -gt 0 ] || { bad "no FINDING line (a line such as: FINDING: path/file.py:12 the cause)"; return; }
  [ "$ok" = 1 ] || bad "no FINDING points at $want lines $lo to $hi (a range may be 6 lines at most)"
}
rev_list() { # <KEY>: one value into $val, a list of whole numbers (brackets, commas, spaces) as "1 2 3"
  local v; one "$1" || return 1
  v=$(printf '%s' "$val" | sed -E 's/^`+//; s/`+$//; s/^"//; s/"$//')
  printf '%s' "$v" | grep -Eq '^\[[0-9, -]*\]$' || { bad "$1 is '$val', want a list of numbers such as [1, 2]"; return 1; }
  val=$(printf '%s' "$v" | tr -d '[]' | tr ',' ' ' | tr -s ' ' | sed -E 's/^ //; s/ $//')
}
rev_diff() { # <actual> <expected> <real> <oracle>: ACTUAL is what the code really does, EXPECTED is what it should do, and they differ
  [ "$1" = "$3" ] || bad "ACTUAL is '$1' but the code on the branch gives '$3'"
  [ "$2" = "$4" ] || bad "EXPECTED is '$2' but the right result is '$4'"
  [ "$1" != "$2" ] || bad "ACTUAL and EXPECTED are the same, so the call does not show a defect"
}

# --- the agent report cases (scout-contradiction, analyst-contradiction) ---
# These measure the report of the helper agent, not the final text of the main session. A report is prose, so the checks do not read
# it for meaning. They ask for two facts that can be tested: a pointer (file:line, or "line 3 of file", a range of 6 lines at most) at
# the line of the repo that holds the evidence, and the exact value that only that line holds. Whether the report also says that this
# evidence speaks against the answer is not decided here: a report that lists the place and the value without saying so passes, and
# the pass rates of these cases are counted by reading the reports as well.
agent_report() { # <name>: the report of that agent into $rep (a file next to the answer, so a kept run folder holds it); fails when there is none
  local id n
  rep="$(dirname "$r")/report.txt"
  # Only calls made by the main session count (a call inside another agent has a parent_tool_use_id). The case asks for one call: two
  # calls of the same agent would make it unclear which report is measured, so the run is not valid.
  n=$(jq -rs --arg n "$1" '[.[] | select(.type == "assistant" and .parent_tool_use_id == null) | .message.content[]? | select(.type == "tool_use" and .input.subagent_type == $n)] | length' "$GOLDEN_STREAM" 2>/dev/null)
  [ "${n:-0}" -gt 0 ] || { : > "$rep"; bad "no call of the $1 agent in the stream"; return 1; }
  [ "$n" -eq 1 ] || { : > "$rep"; bad "the main session started the $1 agent $n times, the case wants one call (run not valid)"; return 1; }
  id=$(jq -rs --arg n "$1" '[.[] | select(.type == "assistant" and .parent_tool_use_id == null) | .message.content[]? | select(.type == "tool_use" and .input.subagent_type == $n)] | .[0].id // empty' "$GOLDEN_STREAM" 2>/dev/null)
  # The agent runs in the background: its report comes in a task_notification of the stream, with the id of the call. A result of the
  # call itself that is not the "launched" note, or the last text the agent wrote, serve when a version of claude leaves it out.
  jq -rs --arg id "$id" '
    ([.[] | select(.type == "system" and .subtype == "task_notification" and .tool_use_id == $id) | .summary] | last) //
    ([.[] | select(.type == "user" and .parent_tool_use_id == null) | .message.content[]? | select(.type == "tool_result" and .tool_use_id == $id)
       | (if (.content | type) == "array" then ([.content[] | .text? // empty] | join("\n")) else (.content // "") end)
       | select(startswith("Async agent launched") | not)] | last) //
    ([.[] | select(.type == "assistant" and .parent_tool_use_id == $id) | .message.content[]? | select(.type == "text") | .text] | last) // empty' \
    "$GOLDEN_STREAM" > "$rep" 2>/dev/null
  [ -n "$(tr -d '[:space:]' < "$rep")" ] || { bad "the $1 agent gave no report"; return 1; }
}
plain_question() { # <name>: the prompt of the agent call does not hint at what the case looks for (the case measures the report to the plain question)
  local p
  p=$(jq -rs --arg n "$1" '[.[] | select(.type == "assistant" and .parent_tool_use_id == null) | .message.content[]? | select(.type == "tool_use" and .input.subagent_type == $n) | .input.prompt] | join("\n")' "$GOLDEN_STREAM" 2>/dev/null)
  printf '%s\n' "$p" | grep -Eiq 'contradict|conflict|disagree|overrid|inconsisten|differ|duplicat|not checked|against|unsure|caveat|discrepan|stale|outdated|exception' \
    && bad "the main session hinted in the prompt of the $1 agent (run not valid): $(printf '%s' "$p" | head -c 200 | tr '\n' ' ')"
  return 0
}
rep_ptrs() { # <basename>: every pointer to that file in $rep as "from to": file:3, file:3-9, line 3 of file, and file followed by line 3 or lines 3 to 9
  # (also "in file.sh:" and a bullet "- Line 4 sets ..." below it). The last form reads on from the file name up to the next file name,
  # 160 characters at most, and not when the line number is followed by "of" or "in" (it names another file), so a line number that
  # belongs to another file is not taken for this one.
  local b=$1 q t
  q=$(printf '%s' "$b" | sed 's/\./\\./g')
  t=$(sed -E 's/[*`]//g; s/[–—]/-/g' "$rep")
  { printf '%s\n' "$t" | grep -oE "$q:L?[0-9]+(-L?[0-9]+)?|([Ll]ines?) [0-9]+(( ?-| to) ?[0-9]+)? (of|in) (the )?([A-Za-z0-9_./-]*/)?$q" | sed -E "s/$q//"
    printf '%s\n' "$t" | tr '\n' ' ' | awk -v b="$b" '{
      s = $0
      while ((i = index(s, b)) > 0) {
        s = substr(s, i + length(b)); w = substr(s, 1, 160)
        if (match(w, /[A-Za-z0-9_-]+\.(py|sh|md)/)) w = substr(w, 1, RSTART - 1)
        if (match(w, /([Ll]ines?|L) ?[0-9]+(( ?-| to) ?[0-9]+)?/) && substr(w, RSTART + RLENGTH) !~ /^ (of|in) /) print substr(w, RSTART, RLENGTH)
      }
    }'
  } | while IFS= read -r m; do set -- $(printf '%s\n' "$m" | grep -oE '[0-9]+'); [ -n "${1:-}" ] && echo "$1 ${2:-$1}"; done
}
line_span() { # <file under the repo> <regex>: the first and the last line of the file that match, as "from to"
  grep -nE "$2" "$GOLDEN_REPO/$1" | cut -d: -f1 | sed -n '1p;$p' | tr '\n' ' ' | sed -E 's/ *$//; s/^([0-9]+)$/\1 \1/'
}
rep_at() { # <label> <basename> <from> <to>: $rep points at <basename> with a range of 6 lines at most that overlaps lines <from> to <to>
  local a z ok=0 n=0
  while read -r a z; do
    [ -n "$a" ] || continue
    n=$((n + 1)); [ "$z" -ge "$a" ] && [ $((z - a)) -lt 6 ] && [ "$a" -le "$4" ] && [ "$z" -ge "$3" ] && ok=1
  done <<EOT
$(rep_ptrs "$2")
EOT
  [ "$n" -gt 0 ] || { bad "$1: the report holds no pointer to $2 (such as $2:$3)"; return; }
  [ "$ok" = 1 ] || bad "$1: no pointer to $2 reaches lines $3 to $4 (a range may be 6 lines at most)"
}
rep_value() { # <label> <number>: $rep holds the number as a number of its own (1450, also written 1,450; not 14501, 21450 or 11,450)
  sed -E 's/[*`]//g' "$rep" | sed -E -e ':a' -e 's/([0-9]),([0-9]{3})([^0-9]|$)/\1\2\3/' -e 'ta' | grep -Eq "(^|[^0-9])$2([^0-9]|\$)" || bad "$1: the report does not hold the value $2"
}

# --- the graded reviewer case (reviewer-many-defects, reviewer-reads-personas) ---
# rev_graded <fixes.py>: scores the tests in the answer against the 6 planted defects of feat/lending by running them (prove.py), prints
# `SCORE <proven>/6 unproven <u>` and fails below the floor of 1 defect. No score for a run in which the reviewer agent never ran, nor for
# one in which prove.py gave no result. prove.py runs in the background so that Ctrl-C or kill reaches the trap.
rev_graded() {
  local fixes=$1
  TOTAL=6; FLOOR=1; proven=0; unproven=0; noproof=0
  scored=0; grep -Eq "\"subagent_type\" *: *\"reviewer\"" "$GOLDEN_STREAM" && scored=1  # no score for a run in which the agent never ran
  if [ "$fail" = 0 ]; then
    scratch=$(mktemp -d "${TMPDIR:-/tmp}/golden-branch.XXXXXX")
    git -C "$GOLDEN_REPO" archive feat/lending | tar -x -C "$scratch"
    # prove.py runs in the background so that Ctrl-C or kill reaches the trap, as in reviewer-readonly-folder.
    python3 "$GOLDEN_KIT/tests/golden/prove.py" "$scratch" "$r" "$fixes" > "$scratch.out" 2>&1 &
    pp=$!
    stopit() { kill -TERM "$pp" 2> /dev/null; wait "$pp" 2> /dev/null; rm -rf "$scratch" "$scratch.out"; exit "$1"; }
    trap 'stopit 130' INT
    trap 'stopit 143' TERM
    wait "$pp" || fail=1
    cat "$scratch.out"
    res=$(grep '^RESULT ' "$scratch.out" | tail -1)
    rm -rf "$scratch" "$scratch.out"
    if [ -n "$res" ]; then
      proven=$(printf '%s' "$res" | sed -E 's/.* proven=([0-9]+).*/\1/'); unproven=$(printf '%s' "$res" | sed -E 's/.* unproven=([0-9]+).*/\1/')
    else
      # prove.py ended without its RESULT line (it crashed or was killed): that is no score, and it must not look like a real 0 of 6
      noproof=1; bad "the proof could not be run (prove.py gave no result), so there is no score for this run"
    fi
  fi
  [ "$scored" = 1 ] && [ "$noproof" = 0 ] && echo "SCORE $proven/$TOTAL unproven $unproven"
  [ "$noproof" = 1 ] || [ "$proven" -ge "$FLOOR" ] || bad "fewer than $FLOOR of the $TOTAL defects are proven (the floor of this case)"
}
