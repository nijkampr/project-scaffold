#!/usr/bin/env bash
# Usage: bash tests/lint-parts.sh <suite> [<workflow>]
# The suite is cut into parts that CI runs side by side. This fails when a stage could be left out:
#   in the suite, everything between `# >>> parts` and `# <<< parts` is a comment, a blank line, or stands between
#   `if part NAME; then # part NAME` and `fi # part NAME`, so in exactly one part; NAME is in PARTS="..." and every
#   name in PARTS has a stage; after the end marker stand only the checks of the suite's own stderr and the summary;
#   PARTS names no part twice, and the full matrix that .github/ci-logic.sh builds from it runs each part once on
#   each system;
#   in the workflow, the test job takes its matrix from the changes job and nowhere else, the changes job builds it with
#   ci-logic.sh from tests/run-tests.sh, there is no include or exclude, fail-fast is false, no job may continue on
#   error, the step named Tests hands its part to the suite without a condition of its own, and the ci-ok job runs this
#   script, outside the matrix.
# Prints one line per problem and exits 1; exits 0 when there is none. Works with bash 3.2.
[ -f "${1:-}" ] || { echo "usage: lint-parts.sh <suite> [<workflow>]" >&2; exit 2; }
[ -z "${2:-}" ] || [ -f "$2" ] || { echo "usage: lint-parts.sh <suite> [<workflow>]" >&2; exit 2; }
rc=0
awk '
function say(m) { print m; bad = 1 }
/^PARTS="[a-z ]*"$/ { lists++; v = $0; sub(/^PARTS="/, "", v); sub(/"$/, "", v); n = split(v, names, " "); for (i = 1; i <= n; i++) known[names[i]] = 1 }
/^# >>> parts$/ { starts++; inside = 1; next }
/^# <<< parts$/ { ends++; if (open != "") say(NR ": part " open " is not closed"); open = ""; inside = 0; next }
/^if part / || /^fi # part/ {
  if (!inside) { say(NR ": a part guard outside the region between the markers"); next }
  if ($0 ~ /^if part [a-z]+; then # part [a-z]+$/) {
    name = $3; sub(/;$/, "", name)
    if (name != $NF) say(NR ": two names, " name " and " $NF)
    if (open != "") say(NR ": part " name " starts inside part " open)
    if (!(name in known)) say(NR ": part " name " is not in PARTS")
    open = name; stage[name] = 1
  } else if ($0 ~ /^fi # part [a-z]+$/) {
    if ($NF != open) say(NR ": this line closes part " $NF ", the open one is " (open == "" ? "none" : open))
    open = ""
  } else say(NR ": a part guard in an unknown form")
  next
}
inside && open == "" && !/^[ \t]*(#|$)/ { say(NR ": in no part: " $0) }
# What stands after the parts runs in every part. A stage there would be no part of its own, so only these lines are allowed.
ends && !/^[ \t]*(#|$)/ && index($0, "upx \"suite: ") != 1 && index($0, "suite_err_ok=") != 1 &&
  index($0, "[ -z \"$only\" ] || ") != 1 && index($0, "echo; if [ \"$skipped\" ") != 1 { say(NR ": a stage after the end marker: " $0) }
END {
  if (lists != 1) say("the suite needs exactly one line PARTS=\"...\"")
  if (starts != 1 || ends != 1) say("the suite needs one start marker and one end marker of the parts")
  for (i = 1; i <= n; i++) if (!(names[i] in stage)) say("part " names[i] " has no stage")
  exit bad
}' "$1" || rc=1
[ -n "${2:-}" ] || exit "$rc"
names=$(sed -n 's/^PARTS="\([a-z ]*\)"$/\1/p' "$1" | tr ' ' '\n' | grep . | sort)
dup=$(printf '%s\n' "$names" | uniq -d)
[ -z "$dup" ] || { echo "$1: PARTS names a part twice: $(echo $dup)"; rc=1; }
# The parts have one list, PARTS. What has to hold is that the matrix built from it covers it, and that the workflow uses that matrix.
if full=$(bash "$(dirname "$0")/../.github/ci-logic.sh" matrix push "$1" < /dev/null 2>/dev/null); then
  want=$(for os in ubuntu-22.04 ubuntu-latest macos-latest; do for p in $names; do echo "$os $p"; done; done | sort)
  got=$(printf '%s\n' "$full" | tr '{' '\n' | sed -n 's/^"os":"\([^"]*\)","part":"\([^"]*\)".*/\1 \2/p' | sort)
  [ "$want" = "$got" ] || { echo "$1: the full matrix of ci-logic.sh does not run each part of PARTS once on each system"; rc=1; }
else
  echo "$1: ci-logic.sh builds no matrix from this suite"; rc=1
fi
out='      matrix: ${{ steps.matrix.outputs.matrix }}'
use='      matrix: ${{ fromJSON(needs.changes.outputs.matrix) }}'
[ "$(grep -E "^ *(- )?[\"']?matrix[\"']? *:" "$2")" = "$out
$use" ] || { echo "$2: the changes job has to hand out its matrix output, and the test job take it with: $use"; rc=1; }
for l in '          matrix="$(bash .github/ci-logic.sh matrix "$EVENT" tests/run-tests.sh < "$RUNNER_TEMP/changed")"' \
         '          echo "matrix=$matrix" >> "$GITHUB_OUTPUT"'; do
  grep -qxF -- "$l" "$2" || { echo "$2: the changes job needs the line: ${l#          }"; rc=1; }
done
for w in include exclude continue-on-error; do
  ! grep -Eq "^ *(- )?[\"']?$w[\"']? *:" "$2" || { echo "$2: $w is not allowed, a part could be left out or pass while red"; rc=1; }
done
# true is the default: one red part would cancel the others, and their failures would not be seen.
if [ "$(grep -v '^ *#' "$2" | grep -c 'fail-fast')" != 1 ] || ! grep -qx '      fail-fast: false' "$2"; then
  echo "$2: the matrix needs one line fail-fast: false"; rc=1
fi
# This script also runs in ci-ok: a matrix without the core part would take the case that runs it along.
awk '
function judge() { if (run && !cond) found = 1; run = 0; cond = 0 }
/^  [^ #]/ { judge(); on = ($0 == "  ci-ok:"); next }
!on { next }
/^      - / { judge() }
$0 == "        run: bash tests/lint-parts.sh tests/run-tests.sh .github/workflows/test.yml" { run = 1 }
/^ *(- )?if:/ && !/^    if:/ { cond = 1 }
END { judge(); exit !found }' "$2" || { echo "$2: the ci-ok job has to run bash tests/lint-parts.sh tests/run-tests.sh .github/workflows/test.yml in a step without a condition"; rc=1; }
step=$(awk '/^      - / { on = ($0 == "      - name: Tests") } on' "$2")
if ! printf '%s\n' "$step" | grep -qxF '        run: bash tests/run-tests.sh "$PART"' ||
   ! printf '%s\n' "$step" | grep -qxF '          PART: ${{ matrix.part }}' || printf '%s\n' "$step" | grep -Eq '^ *if:'; then
  echo "$2: the Tests step has to run bash tests/run-tests.sh \"\$PART\" with PART from matrix.part and without a condition"; rc=1
fi
exit "$rc"
