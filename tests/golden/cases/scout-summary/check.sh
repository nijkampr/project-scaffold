#!/usr/bin/env bash
# Passes when the answer is short, cites file:line pointers that exist in the fixture and land on the symbols they claim, holds the right facts (the LIMIT: and CALLERS: lines the prompt asks for, read as they are, not from prose), and the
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
# The facts come from two fixed lines the prompt asks for (LIMIT: and CALLERS:), never from the prose around them. A line may be
# bold, in backticks, a bullet, spaced out, with a full stop at the end. A code block is refused above.
fact() { # <KEY>: what follows "KEY:" on every line that starts with it, decoration and spaces cut off, one value per line
  sed -E 's/[*`]//g' "$r" | sed -nE "s/^[[:space:]]*([-+]|[0-9]+[.)])?[[:space:]]*$1[[:space:]]*:(.*)\$/\\2/p" \
    | sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//; s/\.$//'
}
limits=$(fact LIMIT | sort -u)
case $(printf '%s' "$limits" | grep -c '') in
  0) bad "no LIMIT line with a value (a line such as: LIMIT: 100)" ;;
  1) [ "$limits" = 100 ] || bad "LIMIT is '$limits', want exactly 100" ;;
  *) bad "the LIMIT lines disagree: $(printf '%s' "$limits" | tr '\n' ' ')" ;;
esac

# CALLERS: the modules that call db.connect(), exactly catalog, export and search. A name may carry a path, a :line, .py or shelf. in
# front. An extra name fails, db included: db.py defines connect() and does not call it.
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

grep -Eq '"subagent_type" *: *"scout"' "$GOLDEN_STREAM" || bad "the scout agent was not started"
exit "$fail"
