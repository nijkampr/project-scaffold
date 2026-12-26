#!/usr/bin/env bash
# Usage: ci-logic.sh matrix EVENT SUITE < files
#                                     prints the matrix of the test job as JSON, one {"os","part"} per job. SUITE is
#                                     tests/run-tests.sh, its line PARTS="..." is the list of parts. pull_request: every part on
#                                     Ubuntu, only core on macOS (none when the macos rule says false). Every other event: every
#                                     part on every system. The files are read for a pull_request only.
#        ci-logic.sh macos < files    files = NUL-separated names from git diff --name-only -z (with core.quotePath=false)
#                                     prints "true" when the macOS job has to run, else "false"
#        ci-logic.sh diff BASE HEAD   prints that list of changed paths, old and new path of a rename both
#        ci-logic.sh ok CHANGES TEST MATRIX EVENT SUITE < files
#                                     exit 0 only when both results are "success" and MATRIX, the one the test job was handed,
#                                     is the one `matrix EVENT SUITE` prints for these files
# Used by .github/workflows/test.yml, tested in tests/run-tests.sh. Plain bash 3.2.
set -u
# Prints "true" or "false" for the changed files on stdin.
needs_macos() {
  # The cautious rule: a path that some test in tests/ reads or runs needs macOS. Only a path that no test reads may leave it out,
  # and a path nobody has looked at yet needs macOS too. The choice per path, from what the tests read:
  #   .sh anywhere, kit/, template-run/, tests/, .github/   run, or the code under test                      macOS
  #   install.sh, new-project.sh                            run by the tests                                 macOS
  #   template/, template-docs/, template-golden/           copied and read by the new-project tests,
  #                                                         and check-adrs.sh runs from template-docs        macOS
  #   docs/ (pages and assets)                              check-docs.sh, make-figures.py and the run-kit
  #                                                         cases read them                                  macOS
  #   README.md, CHANGELOG.md, CONTRIBUTING.md, VERSION     read by check-docs.sh and the new-project tests   macOS
  #   LICENSE                                               a test copies it, none reads its content        left out
  # So a pull request that changes only LICENSE leaves macOS out, and anything else runs it. Add a path to the left-out list below
  # only after grep shows that no file in tests/ looks at its content. A name with a control character (a newline, a tab) also counts: fail
  # closed, run macOS.
  local need f
  export LC_ALL=C
  need=false
  while IFS= read -r -d '' f || [ -n "$f" ]; do
    case "$f" in
      LICENSE) ;;
      *) need=true; break ;;
    esac
  done
  echo "$need"
}
# matrix EVENT SUITE, with the changed files on stdin.
matrix() {
  local parts macparts os p list out=''
  [ "$(grep -c '^PARTS=' "$2")" = 1 ] || { echo "ci-logic: $2 needs exactly one line PARTS=\"...\"" >&2; return 1; }
  parts=$(sed -n 's/^PARTS="\([a-z ]*\)"$/\1/p' "$2")
  case " $parts " in *" core "*) ;; *) echo "ci-logic: PARTS in $2 has to name core" >&2; return 1 ;; esac
  # Only a pull_request leaves jobs out. An event nobody has looked at gets everything.
  macparts=$parts
  if [ "$1" = pull_request ]; then
    macparts=core
    [ "$(needs_macos)" = true ] || macparts=''
  fi
  for os in ubuntu-22.04 ubuntu-latest macos-latest; do
    list=$parts; [ "$os" != macos-latest ] || list=$macparts
    for p in $list; do out="$out{\"os\":\"$os\",\"part\":\"$p\"},"; done
  done
  printf '{"include":[%s]}\n' "${out%,}"
}
case "${1:-}" in
  macos) needs_macos ;;
  matrix)
    [ "$#" -eq 3 ] || { echo "usage: ci-logic.sh matrix EVENT SUITE" >&2; exit 2; }
    matrix "$2" "$3" ;;
  diff)
    # The one git call for the workflow and the tests. --no-renames lists both the old and the new path of a moved file.
    [ "$#" -eq 3 ] || { echo "usage: ci-logic.sh diff BASE HEAD" >&2; exit 2; }
    # A revision that starts with a dash would be read as an option of git diff (--output=FILE writes a file).
    case "$2" in -*) echo "ci-logic: BASE must be a revision, not an option: $2" >&2; exit 2 ;; esac
    case "$3" in -*) echo "ci-logic: HEAD must be a revision, not an option: $3" >&2; exit 2 ;; esac
    git -c core.quotePath=false diff --name-only --no-renames -z "$2" "$3" -- ;;
  ok)
    shift
    [ "$#" -eq 5 ] || { echo "ci-ok: expected CHANGES TEST MATRIX EVENT SUITE, got $# arguments" >&2; exit 1; }
    for r in "$1" "$2"; do
      # Skipped is a failure too: a job that is left out is not in the matrix, never skipped, so both needed jobs always run.
      [ "$r" = success ] || { echo "ci-ok: a needed job ended as '$r'" >&2; exit 1; }
    done
    # The result of a matrix says nothing about a job that was never in it, so the matrix itself is compared.
    want=$(matrix "$4" "$5") || exit 1
    [ "$3" = "$want" ] || { printf 'ci-ok: the test job did not get the jobs of this event\nexpected %s\ngot      %s\n' "$want" "$3" >&2; exit 1; } ;;
  *) echo "usage: ci-logic.sh matrix EVENT SUITE | macos | diff BASE HEAD | ok CHANGES TEST MATRIX EVENT SUITE" >&2; exit 2 ;;
esac
