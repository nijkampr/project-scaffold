#!/usr/bin/env bash
# Usage: ci-logic.sh macos < changed-files   prints "true" when the macOS job has to run, else "false"
#        ci-logic.sh ok RESULT...            exit 0 only when every result is "success"
# Used by .github/workflows/test.yml, tested in tests/run-tests.sh. Plain bash 3.2.
set -u
case "${1:-}" in
  macos)
    # Shell scripts and what runs them: any .sh, the kit, the run kit, the tests, the workflow and this file.
    if grep -qE '(\.sh$|^kit/|^template-run/|^tests/|^\.github/)'; then echo true; else echo false; fi ;;
  ok)
    shift
    [ "$#" -gt 0 ] || { echo "ci-ok: no results given" >&2; exit 1; }
    for r in "$@"; do
      # Skipped is a failure too: the macOS job is left out of the matrix, never skipped, so both needed jobs always run.
      [ "$r" = success ] || { echo "ci-ok: a needed job ended as '$r'" >&2; exit 1; }
    done ;;
  *) echo "usage: ci-logic.sh macos | ok RESULT..." >&2; exit 2 ;;
esac
