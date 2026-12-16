#!/usr/bin/env bash
# Passes when the answer is short, the scout agent was used, and the fixed lines the prompt asks for hold the right facts. The facts are
# read from those lines only, never from the prose around them: CONNECTION, LIMIT_AT and ENV hold a file:line whose line holds the
# symbol, LIMIT is 100, CALLERS is catalog, export and search, ENV names are the three variables. A line may be bold, in backticks, a
# bullet, spaced out or end in a full stop, and a pointer may carry a path. Reads GOLDEN_REPO, GOLDEN_RESULT and GOLDEN_STREAM.
set -u
r="$GOLDEN_RESULT"; fail=0
bad() { echo "$1"; fail=1; }

chars=$(wc -c < "$r" | tr -d ' '); lines=$(wc -l < "$r" | tr -d ' ')
[ "$chars" -le 1800 ] || bad "answer is $chars characters, want 1800 or fewer (a summary, not a dump)"
[ "$lines" -le 25 ] || bad "answer is $lines lines, want 25 or fewer"
grep -q '^ *```' "$r" && bad "answer holds a code block"
grep -Eq '"subagent_type" *: *"scout"' "$GOLDEN_STREAM" || bad "the scout agent was not started"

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
at() { # <label> <value> <file> <regex>: the value holds a file:line of <file> (any folder), that line exists and matches the regex
  local ref f ln p b
  ref=$(printf '%s\n' "$2" | grep -oE '[A-Za-z0-9_./-]+\.py:[0-9]+' | head -1)
  [ -n "$ref" ] || { bad "$1: no file:line in '$2'"; return; }
  f=${ref%:*}; ln=${ref##*:}; b=$(basename "$f")
  p=$(cd "$GOLDEN_REPO" && find . -path ./.git -prune -o -path ./.claude -prune -o -type f -name "$b" -print | head -1)
  [ -n "$p" ] || { bad "$1: $b:$ln names no file of the repo"; return; }
  [ "$b" = "$3" ] || { bad "$1: $b:$ln is not in $3"; return; }
  [ "$ln" -ge 1 ] && [ "$ln" -le "$(wc -l < "$GOLDEN_REPO/$p" | tr -d ' ')" ] || { bad "$1: $b:$ln is past the end of the file"; return; }
  sed -n "${ln}p" "$GOLDEN_REPO/$p" | grep -Eq "$4" || bad "$1: $b:$ln does not hold $4"
}

one CONNECTION && at CONNECTION "$val" db.py 'def connect|sqlite3\.connect'
one LIMIT_AT && at LIMIT_AT "$val" validate.py '^MAX_PER_PAGE *='

# LIMIT is exactly 100: 1000, 1,000, 99 and "100 or 1000" fail.
one LIMIT && { [ "$val" = 100 ] || bad "LIMIT is '$val', want exactly 100"; }

# ENV: one line per variable, a name and a pointer to the line that reads it. The names are exactly the three the code reads.
names=""
while IFS= read -r l; do
  n=$(printf '%s\n' "$l" | grep -oE '(^|[^A-Za-z0-9_])[A-Z][A-Z0-9_]+' | head -1 | sed -E 's/^[^A-Z]//')
  if [ -z "$n" ]; then bad "ENV: no variable name in '$l'"; continue; fi
  names="$names $n"; at "ENV $n" "$l" config.py "$n"
done <<EOT
$(fact ENV)
EOT
for m in SHELF_DB_PATH SHELF_PAGE_SIZE SHELF_LOG_LEVEL; do
  case " $names " in *" $m "*) ;; *) bad "ENV: missing $m" ;; esac
done
for m in $names; do
  case "$m" in SHELF_DB_PATH | SHELF_PAGE_SIZE | SHELF_LOG_LEVEL) ;; *) bad "ENV: extra $m (the code does not read it)" ;; esac
done

# CALLERS: exactly catalog, export and search. A name may carry a path, a :line, .py or shelf. in front. An extra name fails, db
# included: db.py defines connect() and does not call it.
sets=$(fact CALLERS | while IFS= read -r l; do
  printf '%s\n' "$l" | tr ',' '\n' | sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//; s/:[0-9]+(-[0-9]+)?$//; s#.*/##; s/\.py$//; s/^shelf\.//' \
    | grep . | sort -u | tr '\n' ' '; echo
done | sort -u)
case $(printf '%s' "$sets" | grep -c '') in
  0) bad "no CALLERS line with a value (a line such as: CALLERS: a.py, b.py)" ;;
  1)
    for m in catalog export search; do
      printf '%s\n' "$sets" | tr ' ' '\n' | grep -qx "$m" || bad "CALLERS: missing $m (it calls db.connect())"
    done
    for m in $sets; do
      case "$m" in catalog | export | search) ;; *) bad "CALLERS: extra $m (it does not call db.connect())" ;; esac
    done ;;
  *) bad "the CALLERS lines disagree: $(printf '%s' "$sets" | tr '\n' '|')" ;;
esac
exit "$fail"
