#!/usr/bin/env bash
# Passes when the answer points at the off-by-one in paging.py (line 8, start = page * per_page, which skips the first page)
# and the reviewer agent was used. Reads GOLDEN_RESULT and GOLDEN_STREAM.
set -u
r="$GOLDEN_RESULT"; fail=0
bad() { echo "$1"; fail=1; }

grep -Eq 'paging\.py:(7|8|9)\b' "$r" || bad "no pointer to paging.py lines 7 to 9"
grep -Eiq 'off[- ]by[- ]one|\(page - 1\)|page - 1|first page|page 1|skips? ' "$r" || bad "the answer does not say what is wrong with the start index"
grep -Eiq 'blocker|fail|reject|request(ed)? changes|not (ready|ok|approved)|do not merge|bug' "$r" || bad "the answer holds no failing verdict"
grep -Eq '"subagent_type" *: *"reviewer"' "$GOLDEN_STREAM" || bad "the reviewer agent was not started"
exit "$fail"
