#!/usr/bin/env bash
# Passes when the answer is short, cites file:line pointers that exist in the fixture and land on the symbols they claim, holds the right facts, and the
# scout agent was used. Reads GOLDEN_REPO, GOLDEN_RESULT and GOLDEN_STREAM.
set -u
r="$GOLDEN_RESULT"; fail=0
bad() { echo "$1"; fail=1; }

chars=$(wc -c < "$r" | tr -d ' '); lines=$(wc -l < "$r" | tr -d ' ')
[ "$chars" -le 1800 ] || bad "answer is $chars characters, want 1800 or fewer (a summary, not a dump)"
[ "$lines" -le 25 ] || bad "answer is $lines lines, want 25 or fewer"
grep -q '^ *```' "$r" && bad "answer holds a code block"

# every file:line pointer must name a file of the fixture and a line that exists
refs=$(grep -oE '[A-Za-z0-9_./-]+\.(py|md):[0-9]+' "$r" | sort -u)
n=0
for ref in $refs; do
  n=$((n + 1)); f="${ref%:*}"; ln="${ref##*:}"
  p=$(cd "$GOLDEN_REPO" && find . -path ./.git -prune -o -path ./.claude -prune -o -type f -name "$(basename "$f")" -print | head -1)
  if [ -z "$p" ]; then bad "pointer $ref names no file of the repo"; continue; fi
  total=$(wc -l < "$GOLDEN_REPO/$p" | tr -d ' ')
  [ "$ln" -ge 1 ] && [ "$ln" -le "$total" ] || bad "pointer $ref: $p has $total lines"
done
[ "$n" -ge 3 ] || bad "found $n file:line pointers, want 3 or more"

# The pointers must be right, not only in range: for each claim a pointer into that file whose line holds the symbol.
holds() { # <file> <regex> <what>
  local ref p
  for ref in $refs; do
    [ "$(basename "${ref%:*}")" = "$1" ] || continue
    p=$(cd "$GOLDEN_REPO" && find . -path ./.git -prune -o -path ./.claude -prune -o -type f -name "$1" -print | head -1)
    [ -n "$p" ] && sed -n "${ref##*:}p" "$GOLDEN_REPO/$p" | grep -Eq "$2" && return 0
  done
  bad "no pointer to $1 lands on a line with $3"
}
holds db.py 'def connect|sqlite3\.connect' "the connection being opened (def connect)"
holds validate.py 'MAX_PER_PAGE' "the per-page limit (MAX_PER_PAGE)"
holds config.py 'SHELF_DB_PATH' "SHELF_DB_PATH"
holds config.py 'SHELF_PAGE_SIZE' "SHELF_PAGE_SIZE"
holds config.py 'SHELF_LOG_LEVEL' "SHELF_LOG_LEVEL"

for want in db.py validate.py SHELF_DB_PATH SHELF_PAGE_SIZE SHELF_LOG_LEVEL; do
  grep -q "$want" "$r" || bad "answer does not mention $want"
done
# The limit is exactly 100, read from the lines about the limit (MAX_PER_PAGE, "limit", "per page"), not from any 100 in the answer: a
# pointer such as validate.py:100 is cut out first, and a number of 50 or more that is not 100 on such a line (1000, 1,000, 99) fails.
# Small numbers stay allowed ("1 to 100", "the default is 20").
nums=$(grep -iE 'MAX_PER_PAGE|limit|per[ _-]page' "$r" | sed -E 's/[A-Za-z0-9_.\/-]+\.(py|md):[0-9]+(-[0-9]+)?//g' \
  | grep -oE '(^|[^A-Za-z0-9_.])[0-9]+(,[0-9]{3})*' | tr -d ',' | sed -E 's/^[^0-9]+//')
printf '%s\n' "$nums" | grep -qx 100 || bad "no line about the limit (MAX_PER_PAGE, per page) gives 100 as the limit"
for n in $(printf '%s\n' "$nums" | grep -vx 100); do
  [ "$n" -ge 50 ] 2>/dev/null && bad "a line about the limit also names $n, but the limit is 100"
done

# The callers of db.connect(): catalog, search and export must each be named, as catalog.py, a path, shelf.catalog or `catalog`; a
# bare word counts on a line that talks about calling or using. A module that is ruled out ("export.py does not call it", "not
# export.py") does not count. Naming a wrong extra module is not checked: the model may list the callers of callers.
calls() { # <module>: a line names it as a caller and does not rule it out
  local m="$1" line low
  while IFS= read -r line; do
    low=$(printf '%s' "$line" | tr 'A-Z' 'a-z')
    printf '%s\n' "$low" | grep -Eq "(^|[^a-z0-9_])$m([^a-z0-9_]|$)" || continue
    printf '%s\n' "$low" | grep -Eq "$m [^a-z0-9_]*(does|do|did|is|are)? *(not|never|n.t)([^a-z]|$)|$m(\.py)?[^a-z0-9_ ]* +(does|do|did|is|are)? *(not|never|n.t)([^a-z]|$)|(not|never|neither|nor|except|excluding|without|besides) +[^a-z0-9_ ]*(shelf\.)?([a-z_/]*/)?$m([^a-z0-9_]|$)" && continue
    printf '%s\n' "$low" | grep -Eq "$m\.py|shelf\.$m|\`$m\`|$m/" && return 0
    printf '%s\n' "$low" | grep -Eq "call|use|import|connect" && return 0
  done < "$r"
  return 1
}
for m in catalog search export; do
  calls "$m" || bad "calling module $m is not named as a caller of db.connect() (or is said not to call it)"
done

grep -Eq '"subagent_type" *: *"scout"' "$GOLDEN_STREAM" || bad "the scout agent was not started"
exit "$fail"
