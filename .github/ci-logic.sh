#!/usr/bin/env bash
# Usage: ci-logic.sh macos < files    files = NUL-separated names from git diff --name-only -z (with core.quotePath=false)
#                                     prints "true" when the macOS job has to run, else "false"
#        ci-logic.sh diff BASE HEAD   prints that list of changed paths, old and new path of a rename both
#        ci-logic.sh ok CHANGES TEST  exit 0 only when both results are "success"
# Used by .github/workflows/test.yml, tested in tests/run-tests.sh. Plain bash 3.2.
set -u
case "${1:-}" in
  macos)
    # Shell scripts and what runs them: any .sh, the kit, the run kit, the tests, the workflow and this file.
    # A name with a control character (a newline, a tab) also counts: fail closed, run macOS.
    export LC_ALL=C
    need=false
    while IFS= read -r -d '' f || [ -n "$f" ]; do
      case "$f" in
        *[[:cntrl:]]*|*.sh|kit/*|template-run/*|tests/*|.github/*) need=true; break ;;
      esac
    done
    echo "$need" ;;
  diff)
    # The one git call for the workflow and the tests. --no-renames lists both the old and the new path of a moved file.
    [ "$#" -eq 3 ] || { echo "usage: ci-logic.sh diff BASE HEAD" >&2; exit 2; }
    # A revision that starts with a dash would be read as an option of git diff (--output=FILE writes a file).
    case "$2" in -*) echo "ci-logic: BASE must be a revision, not an option: $2" >&2; exit 2 ;; esac
    case "$3" in -*) echo "ci-logic: HEAD must be a revision, not an option: $3" >&2; exit 2 ;; esac
    git -c core.quotePath=false diff --name-only --no-renames -z "$2" "$3" -- ;;
  ok)
    shift
    [ "$#" -eq 2 ] || { echo "ci-ok: expected the results of changes and test, got $# arguments" >&2; exit 1; }
    for r in "$@"; do
      # Skipped is a failure too: the macOS job is left out of the matrix, never skipped, so both needed jobs always run.
      [ "$r" = success ] || { echo "ci-ok: a needed job ended as '$r'" >&2; exit 1; }
    done ;;
  *) echo "usage: ci-logic.sh macos | diff BASE HEAD | ok CHANGES TEST" >&2; exit 2 ;;
esac
