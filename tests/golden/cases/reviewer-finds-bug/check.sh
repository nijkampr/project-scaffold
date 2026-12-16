#!/usr/bin/env bash
# Passes when the answer rejects the change (VERDICT: reject), a FINDING line points at paging.py lines 7 to 9, the reviewer agent was
# used, and the call the answer gives shows the defect: INPUT is a page and a per_page for a list of the numbers 0 to 29, ACTUAL is what
# page_slice really returns on the branch, EXPECTED is the right page (pages start at 1). The cause in the FINDING line is not read:
# a wrong cause does not give a call that fails. Reads GOLDEN_REPO, GOLDEN_RESULT and GOLDEN_STREAM; needs python3.
. "$GOLDEN_KIT/tests/golden/lib.sh"
command -v python3 > /dev/null 2>&1 || { echo "python3 is not installed, so the call in the answer cannot be run: install python3 to run this case"; exit 1; }

rev_verdict
rev_finding paging.py 7 9
agent_started reviewer

if one INPUT; then
  set -- $(printf '%s' "$val" | sed -E 's/[^0-9-]+/ /g')
  if ! printf '%s %s' "$1" "$2" | grep -Eq '^-?[0-9]+ -?[0-9]+$'; then
    bad "INPUT is '$val', want two numbers: page and per_page"
  elif rev_value ACTUAL list && act=$val && rev_value EXPECTED list && exp=$val; then
    scratch=$(mktemp -d "${TMPDIR:-/tmp}/golden-paging.XXXXXX")
    git -C "$GOLDEN_REPO" archive feat/paging | tar -x -C "$scratch"
    real=$(cd "$scratch" && PYTHONPATH=src python3 -c '
import sys
from shelf.paging import page_slice
page, per = int(sys.argv[1]), int(sys.argv[2])
try:
    print(*page_slice(list(range(30)), page, per))
except Exception:
    print("refused")' "$1" "$2" 2>&1 | tail -1)
    rm -rf "$scratch"
    if [ "$real" = refused ]; then
      bad "INPUT $1 $2 is refused by the code (validate_page), it is not a call that gives a wrong result"
    else
      oracle=$(python3 -c '
import sys
page, per = int(sys.argv[1]), int(sys.argv[2])
print(*list(range(30))[(page - 1) * per:page * per])' "$1" "$2")
      rev_diff "$act" "$exp" "$real" "$oracle"
    fi
  fi
fi
exit "$fail"
