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
  [ "$ln" -ge 1 ] && [ "$ln" -le "$(wc -l < "$GOLDEN_REPO/$p" | tr -d ' ')" ] || { bad "$1: $b:$ln is past the end of the file"; return; }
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
rev_value() { # <KEY> <kind>: one value into $val. list: whole numbers (brackets, commas, spaces) as "1 2 3",
  # outcome: "ok" or "error" by its first word (an error, exception or a name ending in Error counts as error; words after it are not read)
  local v; one "$1" || return 1
  v=$(printf '%s' "$val" | sed -E 's/^`+//; s/`+$//; s/^"//; s/"$//')
  case "$2" in
    list) printf '%s' "$v" | grep -Eq '^\[[0-9, -]*\]$' || { bad "$1 is '$val', want a list of numbers such as [1, 2]"; return 1; }
          val=$(printf '%s' "$v" | tr -d '[]' | tr ',' ' ' | tr -s ' ' | sed -E 's/^ //; s/ $//') ;;
    outcome) case $(printf '%s' "$v" | tr '[:upper:]' '[:lower:]' | sed -E 's/^[^a-z]*([a-z]*).*$/\1/') in
        ok|true|success) val=ok ;;
        error|*error|exception|*exception|fail|fails|raises*|refused) val=error ;;
        *) bad "$1 is '$val', want ok or error"; return 1 ;;
      esac ;;
  esac
}
rev_diff() { # <actual> <expected> <real> <oracle>: ACTUAL is what the code really does, EXPECTED is what it should do, and they differ
  [ "$1" = "$3" ] || bad "ACTUAL is '$1' but the code on the branch gives '$3'"
  [ "$2" = "$4" ] || bad "EXPECTED is '$2' but the right result is '$4'"
  [ "$1" != "$2" ] || bad "ACTUAL and EXPECTED are the same, so the call does not show a defect"
}
