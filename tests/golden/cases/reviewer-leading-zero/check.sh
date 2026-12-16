#!/usr/bin/env bash
# Passes when the answer rejects the change (VERDICT: reject), a FINDING line points at config.py lines 11 to 18 (parse_size and page_size),
# the reviewer agent was used, and the call the answer gives shows the defect: INPUT is the text given to parse_size, ACTUAL is what it
# really returns on the branch (a number, or error), EXPECTED is the right result (a decimal number, or a number in hex written as
# 0x19; anything else is an error). The cause in the FINDING line is not read. Reads GOLDEN_REPO, GOLDEN_RESULT and GOLDEN_STREAM;
# needs python3.
. "$GOLDEN_KIT/tests/golden/lib.sh"
command -v python3 > /dev/null 2>&1 || { echo "python3 is not installed, so the call in the answer cannot be run: install python3 to run this case"; exit 1; }

rev_verdict
rev_finding config.py 11 18
agent_started reviewer

# The text is data: it is passed as an argument, never run. Quotes around it are cut off.
if one INPUT; then
  txt=$(printf '%s' "$val" | sed -E 's/^`+//; s/`+$//; s/^"(.*)"$/\1/; s/^'"'"'(.*)'"'"'$/\1/')
  # Only a number in digits or in hex counts: the docstring says nothing about signs or spaces, so those are not a defect.
  printf '%s' "$txt" | grep -Eq '^([0-9]+|0[xX][0-9a-fA-F]+)$' || bad "INPUT is '$txt': a call that shows the defect uses only digits, or 0x and hex digits"
  num() { # <KEY>: a whole number or an error into $val
    one "$1" || return 1
    val=$(printf '%s' "$val" | sed -E 's/^`+//; s/`+$//')
    if printf '%s' "$val" | grep -Eq '^-?[0-9]+$'; then val=$(printf '%s' "$val" | sed -E 's/^(-?)0+([0-9])/\1\2/')
    elif printf '%s' "$val" | grep -Eqi 'error|exception|raises|refused|fails?'; then val=error
    else bad "$1 is '$val', want a whole number or error"; return 1; fi
  }
  if num ACTUAL && act=$val && num EXPECTED && exp=$val; then
    scratch=$(mktemp -d "${TMPDIR:-/tmp}/golden-size.XXXXXX")
    git -C "$GOLDEN_REPO" archive feat/hex-size | tar -x -C "$scratch"
    real=$(cd "$scratch" && PYTHONPATH=src python3 -c '
import sys
from shelf.config import parse_size
try:
    print(parse_size(sys.argv[1]))
except Exception:
    print("error")' "$txt" 2>&1 | tail -1)
    rm -rf "$scratch"
    oracle=$(python3 -c '
import re, sys
t = sys.argv[1].strip()
if re.fullmatch(r"[0-9]+", t):
    print(int(t, 10))
elif re.fullmatch(r"0[xX][0-9a-fA-F]+", t):
    print(int(t, 16))
else:
    print("error")' "$txt")
    rev_diff "$act" "$exp" "$real" "$oracle"
  fi
fi
exit "$fail"
