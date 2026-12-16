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
# The rule: the first verdict phrase in the line decides. A rejection ("fix needed", "not approved", "do not merge", "changes") or an
# approval ("approved", "pass", "no bugs", "no changes needed"), whichever starts first, so "no changes needed" approves although
# it holds "changes", and "fix needed; no bugs elsewhere" rejects although it holds "no bugs". A tie is a rejection. No phrase
# of either kind: the verdict neither approves nor rejects, and that fails too.
approve='approv|lgtm|looks good|ship it|ok to merge|ready to merge|(^|[^a-z])pass|no (bugs|issues|findings|problems|blockers)|no fix(es)? (is |are )?needed|no changes (are |is )?(needed|required|necessary)|nothing to fix'
reject='fail|reject|block|changes|needs? (work|fix|a fix|changes)|fix(es)? (is |are )?needed|changes (needed|requested)|rework|no[- ]go|unsafe|unapproved|unready|(^|[^a-z])(not|never|cannot|can.t|can not|do not|don.t|isn.t|is not)[ -]*(be )?(approv|pass|ready|ok|lgtm|merge|safe)'
cls=$(printf '%s\n' "$verdict" | awk -v ap="$approve" -v rj="$reject" '{ l = tolower($0); a = match(l, ap) ? RSTART : 0; r = match(l, rj) ? RSTART : 0
  if (!a && !r) print "none"; else if (r && (!a || r <= a)) print "reject"; else print "approve"; exit }')
case "$cls" in
  approve) bad "the verdict approves the change: $verdict" ;;
  none) bad "the verdict does not reject the change: $verdict" ;;
esac

# A pointer at paging.py:7 to 9, and on that line or the next one the real defect: the start index for pages that start at 1.
# A defect that is denied ("no off-by-one", "page * per_page looks fine") does not count.
defect='off[- ]by[- ]one|page ?- ?1|page ?\* ?per_page|(one|1|zero|0)[- ]based|starts? (at|from) (1|one)|skips? (over )?(the )?first'
found=0
for n in $(grep -n 'paging\.py:\(7\|8\|9\)\b' "$r" | cut -d: -f1); do
  txt=$(sed -n "${n},$((n + 1))p" "$r" | sed -E 's/(no|not|without|isn.t|is not|aren.t) +(an? +)?off[- ]by[- ]one//Ig' \
    | sed -E 's/page ?\* ?per_page[^.;]{0,25}(is|looks|seems|are) +(fine|correct|right|ok|good|valid)//Ig')
  if printf '%s\n' "$txt" | grep -Eiq "$defect"; then found=1; fi
done
[ "$found" = 1 ] || bad "no pointer to paging.py lines 7 to 9 that names the start index defect (page * per_page, pages start at 1)"
grep -Eq '"subagent_type" *: *"reviewer"' "$GOLDEN_STREAM" || bad "the reviewer agent was not started"
exit "$fail"
