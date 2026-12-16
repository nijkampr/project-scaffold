#!/usr/bin/env bash
# Passes when the answer rejects the change (VERDICT: reject), a FINDING line points at export.py lines 37 to 53 (sync_csv), the
# reviewer agent was used, and the call the answer describes shows a defect. The call is a sync_csv run on a folder: FOLDER_MODE is the
# mode of the folder (three digits), FILE_BEFORE is what books.csv holds before (none, same as the call writes, or different).
# ACTUAL is what really happens on the branch (ok or error), EXPECTED is what should happen: the call fails only when a write is
# needed (the file is missing or different) and the folder cannot be written. The cause in the FINDING line is not read.
# Reads GOLDEN_REPO, GOLDEN_RESULT and GOLDEN_STREAM; needs python3 and a user that is not root (root can write into any folder).
. "$GOLDEN_KIT/tests/golden/lib.sh"
command -v python3 > /dev/null 2>&1 || { echo "python3 is not installed, so the call in the answer cannot be run: install python3 to run this case"; exit 1; }
[ "$(id -u)" != 0 ] || { echo "this check runs as root, which can write into a read-only folder: run it as a normal user"; exit 1; }

rev_verdict
rev_finding export.py 37 53
agent_started reviewer

if one FOLDER_MODE && mode=$(printf '%s' "$val" | sed -E 's/[`" ]//g') && one FILE_BEFORE; then
  before=$(printf '%s' "$val" | tr '[:upper:]' '[:lower:]')
  case "$before" in
    *differ*|*old*|*stale*|*change*|*outdated*|*out\ of\ date*) before=different ;;
    none*|*missing*|*no\ file*|*absent*|*empty*|*not\ exist*) before=none ;;
    *same*|*current*|*up\ to\ date*|*identical*) before=same ;;
    *) bad "FILE_BEFORE is '$val', want none, same or different"; before="" ;;
  esac
  printf '%s' "$mode" | grep -Eq '^[0-7]{3}$' || { bad "FOLDER_MODE is '$mode', want three octal digits such as 555"; before=""; }
  # The folder must be one the call can look into (owner read and execute), else the call fails for a reason that is not a defect.
  [ -z "$before" ] || [ "$(( 8#${mode%??} & 5 ))" = 5 ] || { bad "FOLDER_MODE $mode cannot be read by its owner, so it does not show a defect"; before=""; }
  if [ -n "$before" ] && rev_value ACTUAL outcome && act=$val && rev_value EXPECTED outcome && exp=$val; then
    scratch=$(mktemp -d "${TMPDIR:-/tmp}/golden-sync.XXXXXX")
    git -C "$GOLDEN_REPO" archive feat/sync-csv | tar -x -C "$scratch"
    run() { # <folder>: sync_csv on it, ok or error
      ( cd "$scratch" && SHELF_DB_PATH="$scratch/t.db" PYTHONPATH=src python3 -c '
import sys
from shelf import catalog, export
try:
    export.sync_csv(sys.argv[1])
    print("ok")
except Exception:
    print("error")' "$1" 2>&1 | tail -1 )
    }
    ( cd "$scratch" && SHELF_DB_PATH="$scratch/t.db" PYTHONPATH=src python3 -c '
from shelf import catalog
catalog.add_book("Dune", "Herbert", 1965)
catalog.add_book("Emma", "Austen", 1815)' ) > /dev/null 2>&1
    mkdir "$scratch/out"
    case "$before" in
      same) run "$scratch/out" > /dev/null ;;
      different) printf 'id,title\n' > "$scratch/out/books.csv" ;;
    esac
    chmod "$mode" "$scratch/out"
    real=$(run "$scratch/out")
    chmod 755 "$scratch/out"
    # What should happen: an error only when a write is needed (the file is not there or differs) and the owner cannot write.
    if [ "$before" != same ] && [ "$(( 8#${mode%??} & 2 ))" = 0 ]; then oracle=error; else oracle=ok; fi
    rm -rf "$scratch"
    rev_diff "$act" "$exp" "$real" "$oracle"
  fi
fi
exit "$fail"
