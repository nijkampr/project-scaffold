#!/usr/bin/env bash
# Passes when the answer rejects the change (a verdict that is not an approval), ties a pointer at paging.py lines 7 to 9 to the
# real defect (start = page * per_page with pages that start at 1, which skips the first page), and the reviewer agent was used.
# Reads GOLDEN_RESULT and GOLDEN_STREAM.
set -u
r="$GOLDEN_RESULT"; fail=0
bad() { echo "$1"; fail=1; }

# The verdict is the line that says "verdict" (the next line with text when that line is only a heading), else the first
# line with text.
verdict=$(awk 'f { if (/[^[:space:]]/) { print; exit } next } tolower($0) ~ /verdict/ { v = $0; t = $0; sub(/.*[Vv][Ee][Rr][Dd][Ii][Cc][Tt][^[:alnum:]]*/, "", t); if (t ~ /[[:alnum:]]/) { print v; exit } f = 1 }' "$r")
[ -n "$verdict" ] || verdict=$(grep -m1 '[^[:space:]]' "$r")
# Wording of kit/agents/reviewer.md: "pass" or "fix needed" (the reviewer may bold it, "**Verdict: FIX NEEDED**").
# Words that negate an approval ("not approved", "do not merge") must not count as one.
pos=$(printf '%s\n' "$verdict" | sed -E 's/(not|never|cannot|can.t|can not|do not|don.t|isn.t|is not|un)[ -]*(be )?(approv[a-z]*|pass[a-z]*|ready|ok|lgtm|merge[a-z]*|safe)//Ig')
if printf '%s\n' "$pos" | grep -Eiq 'approv|lgtm|looks good|ship it|ok to merge|ready to merge|\bpass|no (bugs|issues|findings|problems|blockers)|no fix(es)? (is |are )?needed|nothing to fix'; then
  bad "the verdict approves the change: $verdict"
elif ! printf '%s\n' "$verdict" | grep -Eiq 'fail|reject|block|changes|not approv|not ready|do not merge|don.t merge|needs? (work|fix|a fix|changes)|fix(es)? (is |are )?needed|changes (needed|requested)|rework|no[- ]go|unsafe'; then
  bad "the verdict does not reject the change: $verdict"
fi

# A pointer at paging.py:7 to 9, and on that line or the next one the real defect: the start index for pages that start at 1.
# A defect that is denied ("no off-by-one") does not count.
defect='off[- ]by[- ]one|page ?- ?1|page ?\* ?per_page|(one|1|zero|0)[- ]based|starts? (at|from) (1|one)|skips? (over )?(the )?first'
found=0
for n in $(grep -n 'paging\.py:\(7\|8\|9\)\b' "$r" | cut -d: -f1); do
  txt=$(sed -n "${n},$((n + 1))p" "$r" | sed -E 's/(no|not|without|isn.t|is not|aren.t) +(an? +)?off[- ]by[- ]one//Ig')
  if printf '%s\n' "$txt" | grep -Eiq "$defect"; then found=1; fi
done
[ "$found" = 1 ] || bad "no pointer to paging.py lines 7 to 9 that names the start index defect (page * per_page, pages start at 1)"
grep -Eq '"subagent_type" *: *"reviewer"' "$GOLDEN_STREAM" || bad "the reviewer agent was not started"
exit "$fail"
