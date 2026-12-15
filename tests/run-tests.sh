#!/usr/bin/env bash
# Usage: bash tests/run-tests.sh
# Runs gate.sh and ci-green.sh against a fake gh, and the status line with made-up input. No network, nothing outside a temporary folder.
# It runs on macOS and Linux, with jq 1.6 and 1.7 (CI covers ubuntu-22.04, ubuntu-latest and macOS). To check Linux from a Mac
# before you push, run: bash tests/run-linux.sh
# Not covered, and why. Each of these was switched off in a scratch copy and the suite stayed green, because the
# behaviour cannot be seen from outside, only on another platform, or only with a race.
#   delegation-nudge.sh
#     - the jq check at the top: the object check right after it also exits quietly when jq is missing
#     - the object check: the 2>/dev/null on every jq call already keeps odd input quiet
#     - exit in the awk program after the model line: a second model: line in one file is not a real case
#     - exit after the spawn block: Agent and Task are not heavy tools, so the code below ends the same way
#     - parallel calls losing a count: the counter has no lock on purpose, and a race cannot be tested without flakiness
#   gate.sh
#     - (none: the digits-only checks on the PR in the Sonar call and the approval feeds were removed, because the
#       argument check at the top refuses a PR that is not a number before gh is called; a test for that check is
#       in the gate section below)
#   session-bloat-warn.sh
#     - the cap of 9 digits on the state file and the 64 characters of the session id: same code as delegation-nudge.sh
#     - '' in digits_or: ${VAR:-default} already turns an empty value into the default
#     - no jq, no transcript_path, a path that is no file: every later step exits quietly anyway (a case runs the
#       hook without jq, but it passes with the guard removed too)
#     - the // 0 and // {} defaults on the usage record: jq adds null as 0
#     - the test for an empty timestamp, the cut of the fraction and of the Z: an empty or odd stamp does not parse
#       and BSD and GNU date both accept trailing text
#     - the failure return of utc_epoch: a stamp that does not parse ends the same way without it (the GNU date
#       fallback is covered on Linux)
#     - JSON escaping of the message: the texts hold nothing that needs it
#   statusline-cost.sh
#     - the 0 fallback of mtime: never reached, because stat answers for a file that exists (the GNU stat and GNU date
#       branches are covered: the suite runs on Linux in CI and in tests/run-linux.sh, and fails without them there)
#     - the lock is removed three times (trap, after a failure, at the end): each alone is redundant
#     - the test that the lock exists before the age check: rmdir of a missing folder does nothing
#     - the {} fallback for an empty monthly answer: jq -s reads a missing third document as null
#     - round on the top share (floor follows), the // null on block and month fields (a missing path is null)
#     - refresh || exit 0: the final jq prints nothing for a missing cache anyway
#     - the cache age of exactly 30 seconds: the second boundary cannot be set without a race
#   statusline-command.sh
#     - the empty check on p in heat and bar: p is never empty after num()
#     - the clamp of the bar at 100: the loop draws 8 cells at most
#     - exit in the awk program of the git call: it only saves output in a big dirty tree
#     - the kubectl check: a missing kubectl prints nothing either way
#     - ${cost:-0}: usd of an empty value prints $0.00 as well
#     - the test for an empty second line before the last printf: it prints nothing either way
#   check-adrs.sh
#     - LC_ALL=C: a case shows it with BSD tools on macOS (tr rejects a byte that is no UTF-8). GNU tools on Linux
#       accept the byte, so there the case passes with the line removed (checked on Ubuntu 22.04 and 24.04)
#   gate.sh
#     - set -u, the curl check (a missing curl prints unknown either way), and the safe=1 start value
#     - the readable test on gate.conf: a file that exists but cannot be read needs a user that is not root
#   new-project.sh
#     - the missing-tools note of --dry-run (it needs a PATH without git, or without gh and jq, for a script that must find bash)
#     - the symlink tests (-L) next to -e for a root PROGRESS.md and for AGENTS.md: they only differ for a dangling link
#     - the || "" fallbacks of the version lookup (head, rev-parse): a failed pipe or an unreadable checkout cannot be set up from outside
#   install.sh
#     - the same version lookup fallbacks, and the warning when the version note cannot be written (needs a read-only ~/.claude)
#   tests/golden/run-golden.sh and template-golden/.claude/golden/run.sh
#     - a real claude -p: the flags and the prompt on stdin are checked against a fake claude, and no real answer is judged here.
#       That an agent call shows up in the stream-json as "subagent_type" was seen in one real run of the three kit cases
#     - the python3 checks of the implementer and reviewer cases run only where python3 exists (the Ubuntu images of run-linux.sh
#       have none). A missing python3 is a FAIL in the implementer case, and that has its own test
#     - the '|| : >' fallbacks that leave an empty result file when jq cannot read the output: the empty answer is a FAIL anyway
# Restart once in an empty environment, so nothing from the caller (CC_* switches, GIT_* variables, the helper variables
# this file reads such as SHA or DAILY_COST, LC_ALL, HOME) can change a result. Only PATH and TMPDIR are passed on.
# The marker is this shell's PID, which exec keeps, so a marker left in the caller's environment does not skip the restart.
# The inner run replaces this one, so its exit code is the exit code of the script.
if [ "${SCAFFOLD_TEST_CLEAN:-}" != "$$" ]; then
  if [ -n "${TMPDIR:-}" ]; then exec env -i PATH="$PATH" TMPDIR="$TMPDIR" SCAFFOLD_TEST_CLEAN="$$" "$BASH" "$0" "$@"
  else exec env -i PATH="$PATH" SCAFFOLD_TEST_CLEAN="$$" "$BASH" "$0" "$@"; fi
fi
set -u
root="$(cd "$(dirname "$0")/.." && pwd)"
S="$root/template-run/.claude"
tmp="$(mktemp -d "${TMPDIR:-/tmp}/scaffold-test.XXXXXX")"; trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/bin"
# Each call prints the next file in $FAKE (1, 2, ...), and the last one from then on. A file with "fail" makes gh fail.
cat > "$tmp/bin/gh" <<'G'
#!/usr/bin/env bash
echo "hint: noise on stderr" >&2
printf '%s\n' "$*" >> "$FAKE/args"
n=$(( $(cat "$FAKE/n" 2>/dev/null || echo 0) + 1 )); echo "$n" > "$FAKE/n"
while [ ! -f "$FAKE/$n" ]; do n=$((n - 1)); [ "$n" -ge 1 ] || exit 1; done
[ "$(cat "$FAKE/$n")" = fail ] && exit 1
# A file that starts with FAILWITH: prints the rest and still exits 1.
case "$(cat "$FAKE/$n")" in FAILWITH:*) cut -c10- "$FAKE/$n"; exit 1 ;; esac
cat "$FAKE/$n"
G
chmod +x "$tmp/bin/gh"
export PATH="$tmp/bin:$PATH" CI_GREEN_INTERVAL=0 CI_GREEN_MAX_TRIES=8
# The environment is already empty (see the top). Git reads neither the caller's config files nor the system ones.
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 XDG_CONFIG_HOME="$tmp/xdg"
failed=0; count=0
# lim <seconds> <command...>: runs the command and kills it after the limit, so a hang fails a case instead of the whole run.
# (timeout(1) is not on a stock macOS.) The watchdog closes its output at once, or a command substitution would wait for its sleep.
lim() {
  local secs=$1 p w rc; shift
  "$@" & p=$!
  ( exec >/dev/null 2>&1; sleep "$secs"; pkill -P "$p"; kill "$p" ) & w=$!
  wait "$p"; rc=$?
  pkill -P "$w" 2>/dev/null; kill "$w" 2>/dev/null; wait "$w" 2>/dev/null
  return $rc
}

pr() { printf '{"state":"%s","headRefOid":"%s","mergeStateStatus":"CLEAN","statusCheckRollup":%s}' "${2:-OPEN}" "${3:-aaaaaaaaaaaa}" "$1"; }
run() { printf '{"name":"%s","status":"%s","conclusion":%s}' "$1" "$2" "$3"; }
check() { # <description> <gate exit> <ci-green exit> <ci-green verdict> <gh answer>...
  local what=$1 wg=$2 wc=$3 wv=$4 i=0 g c out; shift 4
  FAKE="$tmp/case"; export FAKE; rm -rf "$FAKE"; mkdir "$FAKE"
  for a in "$@"; do i=$((i + 1)); printf '%s' "$a" > "$FAKE/$i"; done
  lim 20 bash "$S/gate.sh" 1 ${SHA+"$SHA"} >/dev/null 2>&1; g=$?
  rm -f "$FAKE/n"
  out=$(lim 20 bash "$S/ci-green.sh" 1 2>/dev/null); c=$?
  count=$((count + 1))
  if [ "$g" = "$wg" ] && [ "$c" = "$wc" ] && [ "$(echo "$out" | cut -d' ' -f3)" = "$wv" ]; then echo "ok    $what"
  else failed=$((failed + 1)); echo "FAIL  $what: gate $g (want $wg), ci-green $c (want $wc), printed: $out (want $wv)"; fi
}
good=$(run a COMPLETED '"SUCCESS"'); bad=$(run b COMPLETED '"FAILURE"'); none=$(run c COMPLETED null)
busy=$(run d IN_PROGRESS '""'); skip=$(run e COMPLETED '"SKIPPED"'); cancelled=$(run f COMPLETED '"CANCELLED"')

check "success"                          0 0 GREEN "$(pr "[$good]")"
check "success and skipped"              0 0 GREEN "$(pr "[$good,$skip]")"
check "failure next to success"          1 1 RED "$(pr "[$good,$bad]")"
check "finished without a result"        1 1 RED "$(pr "[$none]")"
check "failure next to no result"        1 1 RED "$(pr "[$bad,$none]")"
check "cancelled"                        1 1 RED "$(pr "[$good,$cancelled]")"
check "failure while another is running" 1 1 RED "$(pr "[$bad,$busy]")"
check "still running"                    3 3 TIMEOUT "$(pr "[$good,$busy]")"
check "only skipped"                     3 3 TIMEOUT "$(pr "[$skip]")"
check "no checks yet"                    3 3 TIMEOUT "$(pr "[]")"
check "null rollup"                      3 3 TIMEOUT "$(pr null)"
check "commit status success"            0 0 GREEN "$(pr '[{"context":"x","state":"SUCCESS"}]')"
check "commit status failure"            1 1 RED "$(pr '[{"context":"x","state":"FAILURE"}]')"
check "commit status expected"           3 3 TIMEOUT "$(pr '[{"context":"x","state":"EXPECTED"}]')"
check "merged PR"                        1 1 MERGED "$(pr "[$good]" MERGED)"
check "closed PR"                        1 1 CLOSED "$(pr "[$good]" CLOSED)"
check "success and neutral"              0 0 GREEN "$(pr "[$good,$(run g COMPLETED '"NEUTRAL"')]")"
check "gh fails"                         2 2 GH_FAILED fail
check "gh prints nothing"                2 2 GH_FAILED ""
check "gh fails but prints a good answer" 2 2 GH_FAILED "FAILWITH:$(pr "[$good]")"
check "gh prints something else"         2 2 GH_FAILED '[1]'
check "running, then green"              3 0 GREEN "$(pr "[$busy]")" "$(pr "[$good]")"
check "running, gh hiccup, then green"   3 0 GREEN "$(pr "[$busy]")" fail fail "$(pr "[$good]")"
check "running, then gh keeps failing"   3 2 GH_FAILED "$(pr "[$busy]")" fail
check "running, then a new push"         3 1 HEAD_MOVED "$(pr "[$busy]")" "$(pr "[$good]" OPEN bbbbbbbbbbbb)"

SHA=aaaaaaa check "expected head matches" 0 0 GREEN "$(pr "[$good]")"
SHA=bbbbbbb check "expected head differs" 1 0 GREEN "$(pr "[$good]")"
SHA=bcdefgh check "expected sha from the middle" 1 0 GREEN "$(pr "[$good]" OPEN abcdefghijkl)"
SHA=""      check "expected head empty" 2 0 GREEN "$(pr "[$good]")"
SHA=aaa     check "expected head too short" 2 0 GREEN "$(pr "[$good]")"
SHA=aaaaaa  check "expected head of 6 characters is too short" 2 0 GREEN "$(pr "[$good]")"

export CI_CHECK=a
check "deciding check green, other busy"  0 0 GREEN "$(pr "[$good,$busy]")"
check "deciding check missing"            3 3 TIMEOUT "$(pr "[$(run z COMPLETED '"SUCCESS"')]")"
check "deciding check skipped"            1 1 RED "$(pr "[$(run a COMPLETED '"SKIPPED"')]")"
check "deciding check twice, one failed"  1 1 RED "$(pr "[$good,$(run a COMPLETED '"FAILURE"')]")"
check "deciding check running, then a new push" 3 1 HEAD_MOVED "$(pr "[$(run a IN_PROGRESS '""')]")" "$(pr "[$good]" OPEN bbbbbbbbbbbb)"
SHA=bbbbbbb check "deciding check green, expected head differs" 1 0 GREEN "$(pr "[$good]")"

# A PR answer without a text state or head is no PR answer, whatever else it holds.
check "state missing"                    2 2 GH_FAILED '{"headRefOid":"aaaaaaaaaaaa","statusCheckRollup":[]}'
check "state is null"                    2 2 GH_FAILED '{"state":null,"headRefOid":"aaaaaaaaaaaa","statusCheckRollup":[]}'
check "state is a number"                2 2 GH_FAILED '{"state":1,"headRefOid":"aaaaaaaaaaaa","statusCheckRollup":[]}'
check "head is null on a merged PR"      2 2 GH_FAILED '{"state":"MERGED","headRefOid":null,"statusCheckRollup":[]}'
check "head is a number on a merged PR"  2 2 GH_FAILED '{"state":"MERGED","headRefOid":5,"statusCheckRollup":[]}'

unset CI_CHECK
# What gate.sh prints: the head, the merge state, and the checks that are not green (skipped and neutral are fine).
gateout() { FAKE="$tmp/case"; export FAKE; rm -rf "$FAKE"; mkdir "$FAKE"; printf '%s' "$1" > "$FAKE/1"; bash "$S/gate.sh" 1 2>/dev/null; }
o=$(gateout "$(pr "[$good,$skip,$(run g COMPLETED '"NEUTRAL"'),$bad,$busy]")"); count=$((count + 1))
if [ "$o" = '{"verdict":"RED","head":"aaaaaaaaaaaa","merge":"CLEAN","not_green":[{"name":"b","state":"FAILURE"},{"name":"d","state":"PENDING"}]}' ]; then echo "ok    gate: output names the head, the merge state and the checks that are not green"; else failed=$((failed + 1)); echo "FAIL  gate: output: $o"; fi
o=$(gateout '{"state":"OPEN","headRefOid":"aaaaaaaaaaaa","statusCheckRollup":[{"status":"COMPLETED","conclusion":"SUCCESS"},{"context":"old","state":""}]}'); count=$((count + 1))
if [ "$o" = '{"verdict":"RED","head":"aaaaaaaaaaaa","merge":null,"not_green":[{"name":"old","state":"UNKNOWN"}]}' ]; then echo "ok    gate: a commit status without state is UNKNOWN"; else failed=$((failed + 1)); echo "FAIL  gate: output: $o"; fi
# The fake gh writes a hint on stderr: the gate must print only its verdict, on stdout, and nothing else.
FAKE="$tmp/case"; export FAKE; rm -rf "$FAKE"; mkdir "$FAKE"; printf '%s' "$(pr "[$good]")" > "$FAKE/1"
o=$(bash "$S/gate.sh" 1 2>&1 >/dev/null); count=$((count + 1))
if [ -z "$o" ]; then echo "ok    gate: nothing on stderr when gh prints a hint"; else failed=$((failed + 1)); echo "FAIL  gate: stderr was: $o"; fi
check "a check without name or context counts" 0 0 GREEN "$(pr '[{"status":"COMPLETED","conclusion":"SUCCESS"}]')"
CI_CHECK="?" check "a check without name or context is called ?" 0 0 GREEN "$(pr '[{"status":"COMPLETED","conclusion":"SUCCESS"}]')"
check "a check run that also has a state is read as a check run" 0 0 GREEN "$(pr '[{"name":"x","status":"COMPLETED","conclusion":"SUCCESS","state":"FAILURE"}]')"
o=$(gateout "$(pr "[$none]")"); count=$((count + 1))
if [[ "$o" == *'"not_green":[{"name":"c","state":"UNKNOWN"}]'* ]]; then echo "ok    gate: no conclusion is UNKNOWN"; else failed=$((failed + 1)); echo "FAIL  gate: no conclusion: $o"; fi
o=$(gateout "$(pr "[$(run c COMPLETED '""')]")"); count=$((count + 1))
if [[ "$o" == *'"not_green":[{"name":"c","state":"UNKNOWN"}]'* ]]; then echo "ok    gate: an empty conclusion is UNKNOWN"; else failed=$((failed + 1)); echo "FAIL  gate: empty conclusion: $o"; fi
check "completed check with an empty conclusion" 1 1 RED "$(pr "[$(run h COMPLETED '""')]")"
# A job that was re-run can be listed twice: only the newest run per name and workflow counts.
runat() { printf '{"name":"%s","workflowName":"%s","status":"%s","conclusion":"%s","startedAt":"%s"}' "$1" "$2" "$3" "$4" "$5"; }
t1=2026-01-01T10:00:00Z; t2=2026-01-01T11:00:00Z
check "re-run job: failed first, passed after"      0 0 GREEN "$(pr "[$(runat a w COMPLETED FAILURE $t1),$(runat a w COMPLETED SUCCESS $t2)]")"
check "re-run job: listed newest first"             0 0 GREEN "$(pr "[$(runat a w COMPLETED SUCCESS $t2),$(runat a w COMPLETED FAILURE $t1)]")"
check "re-run job: passed first, failed after"      1 1 RED "$(pr "[$(runat a w COMPLETED SUCCESS $t1),$(runat a w COMPLETED FAILURE $t2)]")"
check "re-run job: the new run is still queued"     3 3 TIMEOUT "$(pr "[$(runat a w COMPLETED FAILURE $t1),$(runat a w QUEUED '' 0001-01-01T00:00:00Z)]")"
check "same job name in two workflows both count"   1 1 RED "$(pr "[$(runat a w COMPLETED FAILURE $t1),$(runat a v COMPLETED SUCCESS $t2)]")"
check "an entry without a start time is not dropped" 1 1 RED "$(pr "[$bad,$(runat b w COMPLETED SUCCESS $t2)]")"
o=$(gateout "$(pr "[$(runat a w COMPLETED FAILURE $t1),$(runat a w COMPLETED SUCCESS $t2)]")"); count=$((count + 1))
if [[ "$o" == *'"not_green":[]'* ]]; then echo "ok    gate: a re-run job is not listed as not green"; else failed=$((failed + 1)); echo "FAIL  gate: re-run output: $o"; fi
# gh and jq are both needed: say which one is missing.
mkdir -p "$tmp/nogh2" "$tmp/nojq2"; for t in bash cat jq; do ln -sf "$(command -v $t)" "$tmp/nogh2/$t"; done; for t in bash cat gh; do ln -sf "$(command -v $t)" "$tmp/nojq2/$t"; done
o=$(PATH="$tmp/nogh2" "$BASH" "$S/gate.sh" 1 2>&1); rc=$?; count=$((count + 1))
if [ "$rc" = 2 ] && [[ "$o" == *"gh is not installed"* ]]; then echo "ok    gate: no gh is named and stops"; else failed=$((failed + 1)); echo "FAIL  gate: no gh: $rc $o"; fi
o=$(PATH="$tmp/nojq2" "$BASH" "$S/gate.sh" 1 2>&1); rc=$?; count=$((count + 1))
if [ "$rc" = 2 ] && [[ "$o" == *"jq is not installed"* ]]; then echo "ok    gate: no jq is named and stops"; else failed=$((failed + 1)); echo "FAIL  gate: no jq: $rc $o"; fi
o=$(bash "$S/gate.sh" 2>&1); rc=$?; count=$((count + 1))
if [ "$rc" = 2 ] && [[ "$o" == *usage* ]]; then echo "ok    gate: no PR number prints the usage"; else failed=$((failed + 1)); echo "FAIL  gate: no argument: $rc $o"; fi

# The PR number goes to gh, and the JSON fields the verdict needs are asked for. A fake gh that ignores its arguments
# would pass every case above with the number or a field left out.
ghargs() { FAKE="$tmp/case"; export FAKE; rm -rf "$FAKE"; mkdir "$FAKE"; printf '%s' "$(pr "[$good]")" > "$FAKE/1"; }
ghargs; bash "$S/gate.sh" 42 >/dev/null 2>&1; a=$(head -1 "$FAKE/args"); count=$((count + 1))
if [[ "$a" == "pr view 42 "* ]]; then echo "ok    gate: asks gh for the PR number it was given"; else failed=$((failed + 1)); echo "FAIL  gate: gh was called with: $a"; fi
for f in state headRefOid headRefName isCrossRepository labels mergeStateStatus statusCheckRollup; do
  count=$((count + 1)); fl=$(sed -n 's/.*--json \([^ ]*\).*/\1/p' <<<"$a")
  if [[ ",$fl," == *",$f,"* ]]; then echo "ok    gate: asks gh for the field $f"; else failed=$((failed + 1)); echo "FAIL  gate: field $f missing from: $a"; fi
done
ghargs; bash "$S/ci-green.sh" 42 >/dev/null 2>&1; a=$(head -1 "$FAKE/args"); count=$((count + 1))
if [ "$a" = "pr view 42 --json state,headRefOid,headRefName,isCrossRepository,labels,mergeStateStatus,statusCheckRollup" ]; then echo "ok    ci-green: asks gh for the PR number it was given, and for the fields the gate needs"; else failed=$((failed + 1)); echo "FAIL  ci-green: gh was called with: $a"; fi

# An expected head (second argument): a PR that shows another head is waited for until it shows the expected one.
cgx() { # <description> <exit> <verdict> <gh calls> <expected sha, "-" = none> <gh answer>...
  local what=$1 we=$2 wv=$3 wn=$4 e=$5 i=0 c out n; shift 5
  FAKE="$tmp/case"; export FAKE; rm -rf "$FAKE"; mkdir "$FAKE"
  for a in "$@"; do i=$((i + 1)); printf '%s' "$a" > "$FAKE/$i"; done
  if [ "$e" = - ]; then out=$(lim 20 bash "$S/ci-green.sh" 1 2>/dev/null); c=$?; else out=$(lim 20 bash "$S/ci-green.sh" 1 "$e" 2>/dev/null); c=$?; fi
  n=$(cat "$FAKE/n" 2>/dev/null || echo 0); count=$((count + 1))
  if [ "$c" = "$we" ] && [ "$(echo "$out" | cut -d' ' -f3)" = "$wv" ] && [ "$n" = "$wn" ]; then echo "ok    $what"
  else failed=$((failed + 1)); echo "FAIL  $what: exit $c (want $we), printed: $out (want $wv), gh calls $n (want $wn)"; fi
}
cgx "ci-green: expected head shown, green"             0 GREEN 1 aaaaaaa "$(pr "[$good]")"
cgx "ci-green: a longer head matches its first characters" 0 GREEN 1 abcdef0 "$(pr "[$good]" OPEN abcdef012345)"
cgx "ci-green: the previous head is waited out"        0 GREEN 2 aaaaaaa "$(pr "[$good]" OPEN bbbbbbbbbbbb)" "$(pr "[$good]")"
cgx "ci-green: without an expected head the previous head counts" 0 GREEN 1 - "$(pr "[$good]" OPEN bbbbbbbbbbbb)" "$(pr "[$good]")"
cgx "ci-green: red on the previous head is not reported" 0 GREEN 2 aaaaaaa "$(pr "[$bad]" OPEN bbbbbbbbbbbb)" "$(pr "[$good]")"
cgx "ci-green: the expected head never shows up"       3 TIMEOUT 8 aaaaaaa "$(pr "[$good]" OPEN bbbbbbbbbbbb)"
cgx "ci-green: a head that moves on after the expected one is final" 1 HEAD_MOVED 2 aaaaaaa "$(pr "[$busy]")" "$(pr "[$good]" OPEN bbbbbbbbbbbb)"
cgx "ci-green: a closed PR is not waited for"          1 CLOSED 1 aaaaaaa "$(pr "[$good]" CLOSED bbbbbbbbbbbb)"
cgx "ci-green: gh keeps failing at the start"          2 GH_FAILED 1 aaaaaaa fail
cgx "ci-green: gh hiccup while waiting for the head"   0 GREEN 4 aaaaaaa "$(pr "[$good]" OPEN bbbbbbbbbbbb)" fail fail "$(pr "[$good]")"
cgx "ci-green: expected head of 6 characters is too short" 2 "" 0 aaaaaa "$(pr "[$good]")"
cgx "ci-green: an empty expected head is refused"      2 "" 0 "" "$(pr "[$good]")"

# A wrong PR number has to stop at the first call, not after five tries.
unset CI_CHECK; FAKE="$tmp/case"; rm -rf "$FAKE"; mkdir "$FAKE"; printf fail > "$FAKE/1"
bash "$S/ci-green.sh" 1 >/dev/null 2>&1; count=$((count + 1))
if [ "$(cat "$FAKE/n")" = 1 ]; then echo "ok    wrong PR number stops at once"; else failed=$((failed + 1)); echo "FAIL  wrong PR number: gh was called $(cat "$FAKE/n") times"; fi

# An expected head has to be 7 to 40 hex characters. Anything else is a typo: refuse at once, no gh call.
cgx "ci-green: an expected head with a non-hex character is refused" 2 "" 0 aaaaaag "$(pr "[$good]")"
cgx "ci-green: an expected head of 41 characters is refused"         2 "" 0 aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa "$(pr "[$good]")"
cgx "ci-green: an expected head of 40 characters is fine"            0 GREEN 1 aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa "$(pr "[$good]" OPEN aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa)"
cgx "ci-green: an expected head in capitals is fine"                 0 GREEN 1 AAAAAAA "$(pr "[$good]" OPEN AAAAAAAAAAAA)"
# A well-formed head that never shows up (a typo, a force-push) stops after the grace period, exit 1, instead of after 2 hours.
CI_GREEN_GRACE=0 cgx "ci-green: an expected head that never shows up stops after the grace period" 1 HEAD_MOVED 1 aaaaaaa "$(pr "[$good]" OPEN bbbbbbbbbbbb)"
CI_GREEN_GRACE=0 cgx "ci-green: grace 0 still lets the expected head show up first" 0 GREEN 1 aaaaaaa "$(pr "[$good]")"
CI_GREEN_GRACE=0 cgx "ci-green: grace does not apply once the expected head was seen" 1 HEAD_MOVED 2 aaaaaaa "$(pr "[$busy]")" "$(pr "[$good]" OPEN bbbbbbbbbbbb)"
CI_GREEN_GRACE=abc cgx "ci-green: a grace that is no number falls back to the default" 3 TIMEOUT 8 aaaaaaa "$(pr "[$good]" OPEN bbbbbbbbbbbb)"
CI_GREEN_GRACE=1 CI_GREEN_INTERVAL=1 cgx "ci-green: the grace period is counted in seconds" 1 HEAD_MOVED 2 aaaaaaa "$(pr "[$good]" OPEN bbbbbbbbbbbb)"
# A CI_CHECK that no check on the head has: its own verdict, with the names that exist. No checks at all is still NO_CHECKS.
export CI_CHECK=ci_ok
o=$(gateout "$(pr "[$good,$bad]")"); count=$((count + 1))
if [[ "$o" == *'"verdict":"CHECK_NOT_FOUND"'* ]] && [[ "$o" == *'"checks_found":["a","b"]'* ]]; then echo "ok    gate: a CI_CHECK that does not exist is CHECK_NOT_FOUND and lists the names that do"; else failed=$((failed + 1)); echo "FAIL  gate: CHECK_NOT_FOUND: $o"; fi
FAKE="$tmp/case"; bash "$S/gate.sh" 1 >/dev/null 2>&1; rc=$?; count=$((count + 1))
if [ "$rc" = 3 ]; then echo "ok    gate: CHECK_NOT_FOUND exits 3"; else failed=$((failed + 1)); echo "FAIL  gate: CHECK_NOT_FOUND exit $rc"; fi
o=$(gateout "$(pr "[]")"); count=$((count + 1))
if [[ "$o" == *'"verdict":"NO_CHECKS"'* ]] && [[ "$o" != *checks_found* ]]; then echo "ok    gate: no checks at all stays NO_CHECKS"; else failed=$((failed + 1)); echo "FAIL  gate: no checks: $o"; fi
o=$(gateout "$(pr "[$good,$(run ci_ok COMPLETED '"SUCCESS"')]")"); count=$((count + 1))
if [[ "$o" == *'"verdict":"GREEN"'* ]] && [[ "$o" != *checks_found* ]]; then echo "ok    gate: the named check is there: GREEN, no checks_found"; else failed=$((failed + 1)); echo "FAIL  gate: named check: $o"; fi
CI_GREEN_GRACE=0 cgx "ci-green: a CI_CHECK that does not exist stops after the grace period with exit 2" 2 CHECK_NOT_FOUND 1 - "$(pr "[$good]")"
cgx "ci-green: a CI_CHECK that does not exist is waited for by default" 3 TIMEOUT 8 - "$(pr "[$good]")"
cgx "ci-green: a check that registers late is found"   0 GREEN 2 - "$(pr "[$good]")" "$(pr "[$good,$(run ci_ok COMPLETED '"SUCCESS"')]")"
CI_GREEN_GRACE=0 cgx "ci-green: no checks at all keeps waiting even with grace 0" 3 TIMEOUT 8 - "$(pr "[]")"
# A check that is missing while another one is still pending is not given up on: the summary check registers after the jobs it needs.
pend=$(run p IN_PROGRESS null); pstat='{"context":"x","state":"EXPECTED"}'
CI_GREEN_GRACE=0 cgx "ci-green: a missing CI_CHECK keeps waiting while another check is pending" 2 CHECK_NOT_FOUND 3 - "$(pr "[$good,$pend]")" "$(pr "[$good,$pend]")" "$(pr "[$good]")"
CI_GREEN_GRACE=0 cgx "ci-green: an old style status that is pending counts as pending" 2 CHECK_NOT_FOUND 2 - "$(pr "[$good,$pstat]")" "$(pr "[$good]")"
CI_GREEN_GRACE=0 cgx "ci-green: the check shows up after the pending jobs: green" 0 GREEN 3 - "$(pr "[$good,$pend]")" "$(pr "[$good,$pend]")" "$(pr "[$good,$(run ci_ok COMPLETED '"SUCCESS"')]")"
cgx "ci-green: pending jobs next to a missing CI_CHECK wait to the limit" 3 TIMEOUT 8 - "$(pr "[$good,$pend]")"
# The grace clock restarts after a pending spell: nothing pending, pending, nothing pending. Grace 3 with a 1 second interval:
# a clock that kept its first start would end at the 4th call, a restarted one needs the 5th or later.
FAKE="$tmp/case"; export FAKE; rm -rf "$FAKE"; mkdir "$FAKE"; printf '%s' "$(pr "[$good]")" > "$FAKE/1"; printf '%s' "$(pr "[$good,$pend]")" > "$FAKE/2"; printf '%s' "$(pr "[$good]")" > "$FAKE/3"
o=$(CI_GREEN_GRACE=3 CI_GREEN_INTERVAL=1 lim 60 bash "$S/ci-green.sh" 1 2>/dev/null); c=$?; n=$(cat "$FAKE/n" 2>/dev/null || echo 0); count=$((count + 1))
if [ "$c" = 2 ] && [ "$(echo "$o" | cut -d' ' -f3)" = CHECK_NOT_FOUND ] && [ "$n" -ge 5 ]; then echo "ok    ci-green: the grace clock restarts after a pending spell"; else failed=$((failed + 1)); echo "FAIL  ci-green: grace restart: exit $c, printed: $o, gh calls $n (want 2, CHECK_NOT_FOUND, 5 or more)"; fi
# The clock also restarts when the named check shows up and is still running: CHECK_NOT_FOUND, then the check pending, then CHECK_NOT_FOUND again.
# Grace 3 with a 1 second interval (seconds are read as whole numbers, so each end can come one call early): a clock that kept its
# first start ends at the 3rd or 4th call, a restarted one at the 5th or later.
FAKE="$tmp/case"; export FAKE; rm -rf "$FAKE"; mkdir "$FAKE"; printf '%s' "$(pr "[$good]")" > "$FAKE/1"; printf '%s' "$(pr "[$good,$(run ci_ok IN_PROGRESS null)]")" > "$FAKE/2"; printf '%s' "$(pr "[$good]")" > "$FAKE/3"
o=$(CI_GREEN_GRACE=3 CI_GREEN_INTERVAL=1 lim 60 bash "$S/ci-green.sh" 1 2>/dev/null); c=$?; n=$(cat "$FAKE/n" 2>/dev/null || echo 0); count=$((count + 1))
if [ "$c" = 2 ] && [ "$(echo "$o" | cut -d' ' -f3)" = CHECK_NOT_FOUND ] && [ "$n" -ge 5 ]; then echo "ok    ci-green: the grace clock restarts when the named check shows up pending"; else failed=$((failed + 1)); echo "FAIL  ci-green: grace restart on a pending named check: exit $c, printed: $o, gh calls $n (want 2, CHECK_NOT_FOUND, 5 or more)"; fi
CI_GREEN_GRACE=0 cgx "ci-green: nothing pending means the grace period applies at once" 2 CHECK_NOT_FOUND 1 - "$(pr "[$good,$skip]")"
FAKE="$tmp/case"; rm -rf "$FAKE"; mkdir "$FAKE"; printf '%s' "$(pr "[$good,$bad]")" > "$FAKE/1"; o=$(CI_GREEN_GRACE=0 bash "$S/ci-green.sh" 1 2>&1 >/dev/null)
if [[ "$o" == *"no check named ci_ok"* ]] && [[ "$o" == *"a, b"* ]]; then echo "ok    ci-green: says which check is missing and which exist"; else failed=$((failed + 1)); echo "FAIL  ci-green: message: $o"; fi
unset CI_CHECK

# gate.conf: next to the script, read as text. The scripts are copied into a folder of their own, so each case writes its own file.
gcd="$tmp/gc"; rm -rf "$gcd"; mkdir -p "$gcd"; cp "$S/gate.sh" "$S/ci-green.sh" "$gcd/"
gcis() { # <description> <conf text, - = no file> <script> <gh answer> <exit> <text in the output or the error> [<text that must not be there>]
  local conf=$2 o rc
  rm -rf "$gcd/gate.conf"; [ "$conf" = - ] || printf '%b' "$conf" > "$gcd/gate.conf"
  FAKE="$tmp/case"; export FAKE; rm -rf "$FAKE"; mkdir "$FAKE"; printf '%s' "$4" > "$FAKE/1"
  o=$(lim 20 bash "$gcd/$3" ${GCIS_PRE:-} 1 2>&1); rc=$?; count=$((count + 1))
  if [ "$rc" = "$5" ] && [[ "$o" == *"$6"* ]] && { [ -z "${7:-}" ] || [[ "$o" != *"$7"* ]]; }; then echo "ok    $1"
  else failed=$((failed + 1)); echo "FAIL  $1: exit $rc (want $5), output: $o (want '$6', not '${7:-}')"; fi
}
both=$(pr "[$good,$bad]")
gcis "gate.conf: no file, every check counts"            - gate.sh "$both" 1 '"verdict":"RED"'
gcis "gate.conf: CI_CHECK decides"                       'CI_CHECK=a\n' gate.sh "$both" 0 '"verdict":"GREEN"'
gcis "gate.conf: comments, blank lines, spaces and CRLF" '# note\n\n   CI_CHECK=a  \r\n  # more\n' gate.sh "$both" 0 '"verdict":"GREEN"'
gcis "gate.conf: no newline at the end of the file"      'CI_CHECK=a' gate.sh "$both" 0 '"verdict":"GREEN"'
gcis "gate.conf: a name with spaces"                     'CI_CHECK=build (ubuntu)\n' gate.sh "$(pr "[$(run 'build (ubuntu)' COMPLETED '"SUCCESS"'),$bad]")" 0 '"verdict":"GREEN"'
CI_CHECK=b gcis "gate.conf: a set variable wins over the file" 'CI_CHECK=a\n' gate.sh "$both" 1 '"verdict":"RED"'
CI_CHECK= gcis "gate.conf: a set but empty CI_CHECK is an error, exit 2, file or not" 'CI_CHECK=a\n' gate.sh "$both" 2 "CI_CHECK is set but empty"
CI_CHECK= gcis "gate.conf: a set but empty CI_CHECK fails with no file" - gate.sh "$both" 2 "CI_CHECK is set but empty"
CI_CHECK= gcis "ci-green: a set but empty CI_CHECK is named, not reported as a gh failure" - ci-green.sh "$both" 2 "CI_CHECK is set but empty" GH_FAILED
gcis "gate.conf: CI_APPROVAL_LABEL from the file: green without the label is NOT_APPROVED" 'CI_APPROVAL_LABEL=approved\n' gate.sh "$(pr "[$good]")" 1 '"verdict":"NOT_APPROVED"'
CI_APPROVAL_LABEL= gcis "gate.conf: a set but empty CI_APPROVAL_LABEL still fails with exit 2, file or not" 'CI_APPROVAL_LABEL=approved\n' gate.sh "$(pr "[$good]")" 2 "set but empty"
CI_APPROVAL_LABEL= gcis "gate.conf: a set but empty CI_APPROVAL_LABEL fails with no file" - gate.sh "$(pr "[$good]")" 2 "set but empty"
gcis "gate.conf: the label from the file is on the PR: the gate goes on to the push check" 'CI_APPROVAL_LABEL=approved\n' gate.sh '{"state":"OPEN","headRefOid":"aaaaaaaaaaaa","headRefName":"x","isCrossRepository":false,"labels":[{"name":"approved"}],"statusCheckRollup":[{"name":"a","status":"COMPLETED","conclusion":"SUCCESS"}]}' 1 '"approval":{"label":"approved"'
gcis "gate.conf: an unknown key is an error"             'CI_CHEK=a\n' gate.sh "$both" 2 "line 1"
gcis "gate.conf: the message names the file and the line" '# ok\nFOO=1\n' gate.sh "$both" 2 "gate.conf line 2"
gcis "gate.conf: spaces around = are an error"           'CI_CHECK = a\n' gate.sh "$both" 2 "line 1"
gcis "gate.conf: an empty value is an error"             'CI_CHECK=\n' gate.sh "$both" 2 "line 1"
gcis "gate.conf: an empty label value is an error"       'CI_APPROVAL_LABEL=\n' gate.sh "$both" 2 "line 1"
gcis "gate.conf: a key given twice is an error"          'CI_CHECK=a\nCI_CHECK=b\n' gate.sh "$both" 2 "given twice"
gcis "gate.conf: export in front of the key is an error" 'export CI_CHECK=a\n' gate.sh "$both" 2 "line 1"
gcis "gate.conf: a line of text is an error"             'hello\n' gate.sh "$both" 2 "line 1"
gcis "gate.conf: a bad line after a good one is still an error" 'CI_CHECK=a\nnope\n' gate.sh "$both" 2 "line 2"
rm -f "$tmp/pwn"
gcis "gate.conf: nothing in it is run" "CI_CHECK=\$(touch $tmp/pwn)\n" gate.sh "$both" 3 'CHECK_NOT_FOUND'
count=$((count + 1)); if [ ! -e "$tmp/pwn" ]; then echo "ok    gate.conf: a command in a value did not run"; else failed=$((failed + 1)); echo "FAIL  gate.conf: a command in a value ran"; fi
rm -f "$gcd/gate.conf"; mkdir "$gcd/gate.conf"
FAKE="$tmp/case"; rm -rf "$FAKE"; mkdir "$FAKE"; printf '%s' "$both" > "$FAKE/1"; o=$(bash "$gcd/gate.sh" 1 2>&1); rc=$?; count=$((count + 1))
if [ "$rc" = 2 ] && [[ "$o" == *"not a readable file"* ]]; then echo "ok    gate.conf: a folder in its place is an error"; else failed=$((failed + 1)); echo "FAIL  gate.conf: folder: $rc $o"; fi
rmdir "$gcd/gate.conf"
count=$((count + 1)); if [ "$(grep -c '^# CI_CHECK=' "$S/gate.conf")" = 1 ] && [ "$(grep -c '^# CI_APPROVAL_LABEL=' "$S/gate.conf")" = 1 ] && [ -z "$(grep -v '^#' "$S/gate.conf")" ]; then echo "ok    gate.conf: the shipped file has both lines commented out"; else failed=$((failed + 1)); echo "FAIL  gate.conf: the shipped file"; fi
gcis "gate.conf: the shipped file changes nothing" "$(cat "$S/gate.conf")" gate.sh "$both" 1 '"verdict":"RED"'
gcis "ci-green: CI_CHECK from the file"                  'CI_CHECK=a\n' ci-green.sh "$both" 0 'GREEN'
gcis "ci-green: ignores CI_APPROVAL_LABEL from the file, it only waits for CI" 'CI_APPROVAL_LABEL=approved\n' ci-green.sh "$(pr "[$good]")" 0 'GREEN' NOT_APPROVED
CI_APPROVAL_LABEL= gcis "ci-green: ignores a set but empty CI_APPROVAL_LABEL" 'CI_APPROVAL_LABEL=approved\n' ci-green.sh "$(pr "[$good]")" 0 'GREEN'
# --ci-only is ci-green's switch: the gate answers "is CI green" and skips the label, but says so. Nothing in the environment does that.
GCIS_PRE=--ci-only gcis "gate --ci-only: skips the label and says so on stderr" 'CI_APPROVAL_LABEL=approved\n' gate.sh "$(pr "[$good]")" 0 "approval label \"approved\" skipped because of --ci-only"
GCIS_PRE=--ci-only gcis "gate --ci-only: puts approval:skipped in the verdict line, not NOT_APPROVED" 'CI_APPROVAL_LABEL=approved\n' gate.sh "$(pr "[$good]")" 0 '"approval":"skipped"' NOT_APPROVED
GCIS_PRE=--ci-only gcis "gate --ci-only: with no label set says nothing" - gate.sh "$(pr "[$good]")" 0 '"verdict":"GREEN"' skipped
GCIS_PRE=--ci-only gcis "gate --ci-only: a red PR is red and claims no skipped label" 'CI_APPROVAL_LABEL=approved\n' gate.sh "$(pr "[$bad]")" 1 '"verdict":"RED"' skipped
GCIS_PRE=--ci-only CI_APPROVAL_LABEL=approved gcis "gate --ci-only: skips a label from the environment too" - gate.sh "$(pr "[$good]")" 0 '"approval":"skipped"'
gcis "ci-green: tells in its result that the label was skipped" 'CI_APPROVAL_LABEL=approved\n' ci-green.sh "$(pr "[$good]")" 0 '"approval":"skipped"'
gcis "gate: without --ci-only the label is checked" 'CI_APPROVAL_LABEL=approved\n' gate.sh "$(pr "[$good]")" 1 '"approval":{"label":"approved"' skipped
# A stray GATE_NO_APPROVAL has no effect: same exit code and same output with and without it.
rm -rf "$gcd/gate.conf"; printf 'CI_APPROVAL_LABEL=approved\n' > "$gcd/gate.conf"; FAKE="$tmp/case"; export FAKE; rm -rf "$FAKE"; mkdir "$FAKE"; printf '%s' "$(pr "[$good]")" > "$FAKE/1"
o1=$(bash "$gcd/gate.sh" 1 2>&1); rc1=$?; o2=$(GATE_NO_APPROVAL=1 bash "$gcd/gate.sh" 1 2>&1); rc2=$?; rm -f "$gcd/gate.conf"; count=$((count + 1))
if [ "$rc1" = 1 ] && [ "$rc1" = "$rc2" ] && [ "$o1" = "$o2" ] && [[ "$o1" == *NOT_APPROVED* ]]; then echo "ok    gate: a stray GATE_NO_APPROVAL=1 changes neither the exit code nor the output"; else failed=$((failed + 1)); echo "FAIL  gate: GATE_NO_APPROVAL had an effect: $rc1 $o1 / $rc2 $o2"; fi
o=$(bash "$S/gate.sh" --ci-only 2>&1); rc=$?; count=$((count + 1))
if [ "$rc" = 2 ] && [[ "$o" == *"usage: .claude/gate.sh [--ci-only] <pr-number>"* ]]; then echo "ok    gate: --ci-only alone prints the usage with the flag"; else failed=$((failed + 1)); echo "FAIL  gate: --ci-only alone: $rc $o"; fi
o=$(bash "$S/gate.sh" --ci-only 1 abc 2>&1); rc=$?; count=$((count + 1))
if [ "$rc" = 2 ] && [[ "$o" == *"at least 7 characters"* ]]; then echo "ok    gate: --ci-only keeps the expected sha check"; else failed=$((failed + 1)); echo "FAIL  gate: --ci-only with a short sha: $rc $o"; fi
# A PR argument that is not a number is refused before gh is called: a flag or a typo never reaches gh pr view.
for a in "--ci-only --bogus" "--bogus" "12x" "-1" "1.5" "abc 1234567" "--ci-only 1;2"; do
  for sc in gate.sh ci-green.sh; do
    FAKE="$tmp/case"; rm -rf "$FAKE"; mkdir "$FAKE"; : > "$FAKE/calls"
    o=$(lim 20 bash "$S/$sc" $a 2>&1); rc=$?; count=$((count + 1))
    if [ "$rc" = 2 ] && [[ "$o" == *"usage: .claude/$sc "* ]] && [[ "$o" == *"<pr-number>"* ]] && [[ "$o" != *"gh could not"* ]] && [[ "$o" != *RESULT* ]]; then echo "ok    $sc: PR argument '$a' is refused with the usage"; else failed=$((failed + 1)); echo "FAIL  $sc: PR argument '$a': exit $rc, $o"; fi
  done
done
# The refusal comes before any gh call: a gh that records its calls was not called.
cat > "$tmp/ghspy" <<G
#!/usr/bin/env bash
echo called >> "$tmp/ghspy.log"; exit 1
G
chmod +x "$tmp/ghspy"; mkdir -p "$tmp/spybin"; cp "$tmp/ghspy" "$tmp/spybin/gh"; rm -f "$tmp/ghspy.log"
for sc in gate.sh ci-green.sh; do PATH="$tmp/spybin:$PATH" bash "$S/$sc" --ci-only --bogus >/dev/null 2>&1; PATH="$tmp/spybin:$PATH" bash "$S/$sc" --bogus >/dev/null 2>&1; done
count=$((count + 1)); if [ ! -e "$tmp/ghspy.log" ]; then echo "ok    gate and ci-green: a non-numeric PR never calls gh"; else failed=$((failed + 1)); echo "FAIL  gate or ci-green called gh with a non-numeric PR"; fi
count=$((count + 1)); if ! grep -q 'GATE_NO_APPROVAL' "$S/ci-green.sh" && grep -q 'bash "\$gate" --ci-only "\$pr"' "$S/ci-green.sh"; then echo "ok    ci-green: calls the gate with --ci-only"; else failed=$((failed + 1)); echo "FAIL  ci-green: does not call the gate with --ci-only"; fi
# ci-green hands --ci-only to the gate: a stub gate reports its first argument.
sgd="$tmp/stubgate"; rm -rf "$sgd"; mkdir -p "$sgd"; cp "$S/ci-green.sh" "$sgd/"
printf '%s\n' '#!/usr/bin/env bash' 'echo "{\"verdict\":\"GREEN\",\"head\":\"a\",\"first\":\"$1\"}"; exit 0' > "$sgd/gate.sh"
o=$(bash "$sgd/ci-green.sh" 1 2>&1); count=$((count + 1))
if [[ "$o" == *'"first":"--ci-only"'* ]]; then echo "ok    ci-green: the gate gets --ci-only as its first argument"; else failed=$((failed + 1)); echo "FAIL  ci-green: first gate argument: $o"; fi
gcis "ci-green: a bad gate.conf stops with exit 2"        'FOO=1\n' ci-green.sh "$both" 2 "line 1"
# The file is read from the folder the script is in, not from the folder you stand in.
rm -rf "$gcd/gate.conf"; printf 'CI_CHECK=a\n' > "$tmp/gate.conf"
FAKE="$tmp/case"; rm -rf "$FAKE"; mkdir "$FAKE"; printf '%s' "$both" > "$FAKE/1"; o=$(cd "$tmp" && bash "$gcd/gate.sh" 1 2>&1); rc=$?; count=$((count + 1))
if [ "$rc" = 1 ] && [[ "$o" == *RED* ]]; then echo "ok    gate.conf: the one in the folder you stand in is not read"; else failed=$((failed + 1)); echo "FAIL  gate.conf: cwd: $rc $o"; fi
rm -f "$tmp/gate.conf"

# --- status line: what it shows per plan. A fake home with a fake cost helper, so no real usage is read.
mkdir -p "$tmp/home/.claude/lib"; unset CC_STATUS_USAGE CC_MONTH_BUDGET CC_STATUS_KUBE
line() { printf '%s' "$1" | HOME="$tmp/home" bash "$root/kit/lib/statusline-command.sh" 2>&1 | sed $'s/\033\\[[0-9;]*m//g'; }
shows() { # <description> <json> <text that must be there, "" = none> <text that must not be there, "" = none>
  local o; o=$(line "$2"); count=$((count + 1))
  if { [ -z "$3" ] || [[ "$o" == *"$3"* ]]; } && { [ -z "$4" ] || [[ "$o" != *"$4"* ]]; }; then echo "ok    $1"
  else failed=$((failed + 1)); echo "FAIL  $1: want '$3', not '$4', got: $o"; fi
}
base='"model":{"display_name":"M"},"cwd":"/","cost":{"total_cost_usd":12.345},"context_window":{"used_percentage":20,"context_window_size":200000}'
sub="{$base,\"rate_limits\":{\"five_hour\":{\"used_percentage\":41.5,\"resets_at\":9999999999},\"seven_day\":{\"used_percentage\":63}}}"
gateway="{$base,\"rate_limits\":{\"spend_limit\":{\"used_percentage\":62,\"used_usd\":31,\"limit_usd\":50,\"period\":\"monthly\"}}}"
shows "subscription: 5-hour limit"       "$sub" "41%" ""
shows "subscription: weekly limit"       "$sub" "week 63%" ""
shows "subscription: no dollars"         "$sub" "" '$'
shows "only the weekly limit"            "{$base,\"rate_limits\":{\"seven_day\":{\"used_percentage\":63}}}" "week 63%" '$'
shows "gateway: spend limit"             "$gateway" 'monthly ▰▰▰▰▰▱▱▱ 62% $31.00 of $50.00' "session"
shows "pay per use: session dollars"     "{$base}" 'session $12.35' "today"
shows "before the first answer"          '{"model":{"display_name":"M"},"cwd":"/","cost":{"total_cost_usd":0}}' "M" '$'
shows "empty input"                      "" "Claude" "error"
shows_re() { # <description> <json> <regex that must match, "" = none> <regex that must not match, "" = none>
  local o; o=$(line "$2"); count=$((count + 1))
  if { [ -z "$3" ] || [[ "$o" =~ $3 ]]; } && { [ -z "$4" ] || ! [[ "$o" =~ $4 ]]; }; then echo "ok    $1"
  else failed=$((failed + 1)); echo "FAIL  $1: want /$3/, not /$4/, got: $o"; fi
}
exactly() { local o; o=$(line "$2"); count=$((count + 1)); if [ "$o" = "$3" ]; then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1: want '$3', got: $o"; fi; }
CC_STATUS_USAGE=both shows "both: dollars too"  "$sub" 'session $12.35' ""
CC_STATUS_USAGE=off  shows "off: no limits"     "$sub" "ctx" "week"
echo 'echo "0 8.5 2 3.25 60 82 +40 120.5"' > "$tmp/home/.claude/lib/statusline-cost.sh"
shows "pay per use with ccusage: today"  "{$base}" 'today $8.50 +40% vs week' "month"
CC_MONTH_BUDGET=300 shows "month against a budget"   "{$base}" 'month $120.50 of $300' ""
CC_MONTH_BUDGET=abc shows "budget that is no number" "{$base}" 'today $8.50' "month"
CC_MONTH_BUDGET=00 shows_re "budget written as 00 counts as unset" "{$base}" 'today \$8\.50' 'month|division|rror'
CC_MONTH_BUDGET=0 shows_re "budget 0 counts as unset" "{$base}" 'today \$8\.50' 'month|division|rror'
CC_MONTH_BUDGET=0300 shows "budget with a leading zero is read as decimal" "{$base}" 'month $120.50 of $300' "division"

# --- status line: colours, bars, time spans and the cost fields
E=$'\e'
rawshows() { local o; o=$(printf '%s' "$2" | HOME="$tmp/home" bash "$root/kit/lib/statusline-command.sh" 2>&1); count=$((count + 1))
  if { [ -z "$3" ] || [[ "$o" == *"$3"* ]]; } && { [ -z "$4" ] || [[ "$o" != *"$4"* ]]; }; then echo "ok    $1"
  else failed=$((failed + 1)); echo "FAIL  $1: want '$3', not '$4', got: $o"; fi; }
setcost() { echo "echo \"$1\"" > "$tmp/home/.claude/lib/statusline-cost.sh"; }
cx() { printf '{"model":{"display_name":"M"},"cwd":"/","context_window":{"used_percentage":%s}}' "$1"; }
rawshows "heat: 49% is green"  "$(cx 49)" "${E}[32m49%" ""
rawshows "heat: 50% is yellow" "$(cx 50)" "${E}[33m50%" ""
rawshows "heat: 79% is yellow" "$(cx 79)" "${E}[33m79%" ""
rawshows "heat: 80% is red"    "$(cx 80)" "${E}[31m80%" ""
shows "bar: 0% is empty"             "$(cx 0)"   "ctx ▱▱▱▱▱▱▱▱ 0%" ""
shows "bar: 50% is half"             "$(cx 50)"  "ctx ▰▰▰▰▱▱▱▱ 50%" ""
shows "bar: 100% is full"            "$(cx 100)" "ctx ▰▰▰▰▰▰▰▰ 100%" ""
shows "bar: above 100% is full"      "$(cx 250)" "ctx ▰▰▰▰▰▰▰▰ 250%" ""
shows "bar: 6% rounds to empty"      "$(cx 6)"   "▱▱▱▱▱▱▱▱ 6%" ""
shows "bar: 7% rounds to one cell"   "$(cx 7)"   "▰▱▱▱▱▱▱▱ 7%" ""
now=$(date +%s)
sp() { printf '{"model":{"display_name":"M"},"cwd":"/","rate_limits":{"five_hour":{"used_percentage":10,"resets_at":%s}}}' "$(( now + $1 ))"; }
shows "span: minutes"                "$(sp 330)"   "resets in 5m" ""
shows "span: hours and minutes"      "$(sp 4230)"  "resets in 1h10m" ""
shows "span: days and hours"         "$(sp 91800)" "resets in 1d1h" ""
dj() { printf '{"model":{"display_name":"M"},"cwd":"/","cost":{"total_duration_ms":%s}}' "$1"; }
shows "span: duration in minutes"    "$(dj 125000)"   "2m" "h"
shows "span: duration in hours"      "$(dj 3720000)"  "1h02m" ""
shows "span: duration in days"       "$(dj 90000000)" "1d1h" ""
shows "span: exactly 1 hour"         "$(dj 3600000)"  "1h00m" "59m"
shows "span: just below 1 hour"      "$(dj 3599000)"  "59m" "h"
shows "span: exactly 1 day"          "$(dj 86400000)" "1d0h" "24h"
shows "span: just below 1 day"       "$(dj 86399000)" "23h59m" "d"
shows "context share with a fraction is rounded down" '{"model":{"display_name":"M"},"cwd":"/","context_window":{"used_percentage":20.5}}' "20%" "20.5"
shows "spend limit with used but no limit" "{$base,\"rate_limits\":{\"spend_limit\":{\"used_percentage\":62,\"used_usd\":31}}}" "62%" " of "
shows "no duration shows no time"    '{"model":{"display_name":"M"},"cwd":"/"}' "M" "0m"
setcost "0 8.5 2 3.25 60 82 +40 120.5"
rawshows "vs week: above the average is red"  "{$base}" "${E}[31m+40%" ""
setcost "0 8.5 2 3.25 60 40 -20 120.5"
rawshows "vs week: below the average is green" "{$base}" "${E}[32m-20%" ""
shows "burn rate per hour"                    "{$base}" '$3.25/h' ""
rawshows "top models: 40% is green"           "{$base}" "${E}[32m40%" ""
shows "top models: label"                     "{$base}" "on top models" ""
setcost "0 8.5 2 3.25 60 60 +40 120.5"
rawshows "top models: 60% is yellow"          "{$base}" "${E}[33m60%" ""
setcost "0 8.5 2 3.25 60 80 - 120.5"
shows "vs week: nothing known, no comparison" "{$base}" 'today $8.50' "vs week"
setcost "0 8.5"
shows_re "short answer from the cost helper: only today" "{$base}" 'today \$8\.50' '/h|top models'
CC_MONTH_BUDGET=300 shows "short answer from the cost helper: no month" "{$base}" 'today' "month"
setcost "0 - - - - - - -"
shows_re "nothing known from ccusage: only the session" "{$base}" 'session \$12\.35' 'today|/h|top models|month'
setcost "0 8.5 - - - - - 120.5"
shows_re "burn and top share unknown"         "{$base}" 'today \$8\.50' '/h|top models'
CC_MONTH_BUDGET=100 rawshows "month over budget is red" "{$base}" "month ${E}[31m\$120.50" ""
CC_MONTH_BUDGET=300 rawshows "month under budget is green" "{$base}" "month ${E}[32m\$120.50" ""
setcost "0 8.5 2 3.25 60 82 +40 -"
CC_MONTH_BUDGET=300 shows "month unknown shows no month" "{$base}" 'today' "month"
setcost "0 8.5 2 3.25 60 82 +40 120.5"
CC_STATUS_USAGE=bogus shows "usage setting that is unknown acts as auto: limits" "$sub" "week 63%" 'session'
CC_STATUS_USAGE=bogus shows "usage setting that is unknown acts as auto: dollars" "{$base}" 'session $12.35' ""
shows "spend limit without a period" "{$base,\"rate_limits\":{\"spend_limit\":{\"used_percentage\":62}}}" "spend ▰▰▰▰▰▱▱▱ 62%" " of "
# ---- line 1
shows "model missing is Claude"      '{"cwd":"/"}' "Claude · /" ""
shows "workspace folder beats cwd"   '{"model":{"display_name":"M"},"workspace":{"current_dir":"/a/b"},"cwd":"/c/d"}' "· b" "· d"
mkdir -p "$tmp/pwdfolder"; cd "$tmp/pwdfolder"
shows "no folder given uses the current one" '{"model":{"display_name":"M"}}' "· pwdfolder" ""
cd "$root"
shows "no changed lines, no counts"  '{"model":{"display_name":"M"},"cwd":"/"}' "M" "+0"
shows "effort and fast mode"         '{"model":{"display_name":"M"},"effort":{"level":"high"},"fast_mode":true,"cwd":"/"}' "M high fast" ""
shows "fast mode off"                '{"model":{"display_name":"M"},"fast_mode":false,"cwd":"/"}' "M" "fast"
shows "vim mode"                     '{"model":{"display_name":"M"},"vim":{"mode":"NORMAL"},"cwd":"/"}' "NORMAL" ""
shows "agent name"                   '{"model":{"display_name":"M"},"agent":{"name":"reviewer"},"cwd":"/"}' "M · reviewer · /" ""
rawshows "PR colour: approved is green"           '{"model":{"display_name":"M"},"cwd":"/","pr":{"number":7,"review_state":"approved"}}' "${E}[32mPR #7" ""
rawshows "PR colour: changes requested is red"    '{"model":{"display_name":"M"},"cwd":"/","pr":{"number":7,"review_state":"changes_requested"}}' "${E}[31mPR #7" ""
rawshows "PR colour: draft is dim"                '{"model":{"display_name":"M"},"cwd":"/","pr":{"number":7,"review_state":"draft"}}' "${E}[2mPR #7" ""
rawshows "PR colour: any other state is yellow"   '{"model":{"display_name":"M"},"cwd":"/","pr":{"number":7,"review_state":"pending"}}' "${E}[33mPR #7" ""
shows "PR review state"              '{"model":{"display_name":"M"},"cwd":"/","pr":{"number":7,"review_state":"changes_requested"}}' "PR #7 changes requested" "_"
shows_re "PR without review state"   '{"model":{"display_name":"M"},"cwd":"/","pr":{"number":7}}' 'PR #7$' ' PR #7 '
mkdir -p "$tmp/nokube"; printf '#!/bin/sh\n' > "$tmp/nokube/kubectl"; chmod +x "$tmp/nokube/kubectl"
PATH="$tmp/nokube:$PATH" CC_STATUS_KUBE=1 shows "kube: an empty answer shows nothing" '{"model":{"display_name":"M"},"cwd":"/"}' "M" "k8s"
mkdir -p "$tmp/minpath"; for t in bash jq sed awk git date cat; do ln -sf "$(command -v $t)" "$tmp/minpath/$t"; done
PATH="$tmp/minpath" CC_STATUS_KUBE=1 shows "kube: no kubectl, no error" '{"model":{"display_name":"M"},"cwd":"/"}' "M" "kubectl"
mkdir -p "$tmp/nojq"; for t in bash cat; do ln -sf "$(command -v $t)" "$tmp/nojq/$t"; done
o=$(printf '{}' | PATH="$tmp/nojq" "$BASH" "$root/kit/lib/statusline-command.sh" 2>&1); count=$((count + 1))
if [ "$o" = "Claude | install jq for the full status line" ]; then echo "ok    stdin: no jq says so"; else failed=$((failed + 1)); echo "FAIL  stdin: no jq: got '$o'"; fi
# a repository without upstream: the branch, no arrows
mkdir -p "$tmp/repo2"; git init -q "$tmp/repo2"; git -C "$tmp/repo2" symbolic-ref HEAD refs/heads/main
shows "git: no upstream shows no arrows" "{\"model\":{\"display_name\":\"M\"},\"cwd\":\"$tmp/repo2\"}" "main" "↑"
: > "$tmp/home/.claude/lib/statusline-cost.sh"

# --- status line: input that is not a plain value must never run as a command, and one odd field must not blank the line.
mkdir -p "$tmp/home/.claude/lib"; : > "$tmp/home/.claude/lib/statusline-cost.sh"
pwn="$tmp/pwned"; printf '#!/bin/sh\ntouch "%s"\n' "$pwn" > "$tmp/evil"; chmod +x "$tmp/evil"
expect_no_pwn() { count=$((count + 1)); if [ ! -e "$pwn" ]; then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1: input text was executed"; rm -f "$pwn"; fi; }
shows "array field is missing, nothing runs" "{\"model\":{\"display_name\":[\"a\",\"$tmp/evil\"]},\"cwd\":\"/\",\"context_window\":{\"used_percentage\":20}}" "ctx" ""
expect_no_pwn "array field did not run its second element"
shows "object field counts as missing"   '{"model":{"display_name":{"x":1}},"cwd":"/","context_window":{"used_percentage":20}}' "Claude" ""
shows "one odd field keeps the rest"     '{"model":"flat","cwd":"/","context_window":{"used_percentage":20}}' "ctx" ""
shows "quotes, spaces and \$( ) stay text" '{"model":{"display_name":"it'"'"'s \"x\" $(id) `id` a  b"},"cwd":"/"}' 'it'"'"'s "x" $(id) `id` a  b' "uid="
shows "number as model is text"          '{"model":{"display_name":42},"cwd":"/"}' "42" ""
shows "control characters are dropped"   '{"model":{"display_name":"a\u001b[31mb\nc"},"cwd":"/"}' "a [31mb c" ""
shows "string as percentage"             '{"model":{"display_name":"M"},"cwd":"/","context_window":{"used_percentage":"x[$(touch '"$pwn"')]"}}' "M" "error"
expect_no_pwn "numeric field did not run arithmetic substitution"
shows "string as context size"           '{"model":{"display_name":"M"},"cwd":"/","context_window":{"used_percentage":20,"context_window_size":"a[$(touch '"$pwn"')]"}}' "ctx" "error"
expect_no_pwn "context size did not run arithmetic substitution"

# --- reset times that are not whole numbers
rl() { printf '{%s,"rate_limits":{"five_hour":{"used_percentage":10,"resets_at":%s},"seven_day":{"used_percentage":20,"resets_at":%s}}}' "$base" "$1" "${2:-9999999999}"; }
shows "reset time as float"              "$(rl 9999999999.7)" "resets in" "rror"
shows "reset time as numeric string"     "$(rl '"9999999999"')" "resets in" "rror"
shows "reset time as text"               "$(rl '"soon"')" "5h" "rror"
shows "reset time as text is left out"   "$(rl '"soon"' '"soon"')" "" "resets in"
shows "weekly reset says resets in"       "$(rl 9999999999 9999999999)" "week 20% resets in" ""
shows "weekly reset as text is left out"  "$(rl 9999999999 '"soon"')" "week 20%" "week 20% resets"
shows "reset time empty"                 "$(rl '""' '""')" "week 20%" "rror"
shows "reset time as array"              "$(rl '[1,2]' 'null')" "5h" "rror"
shows "weekly reset time as float"       "$(rl 9999999999 9999999999.2)" "week 20%" "rror"

# --- numbers bash cannot handle, negative numbers, and the usage switch
big='"99999999999999999999"'
bn() { printf '{"model":{"display_name":"M"},"cwd":"/","cost":{"total_duration_ms":%s,"total_lines_added":%s,"total_lines_removed":%s},"rate_limits":{"five_hour":{"used_percentage":10,"resets_at":%s},"seven_day":{"used_percentage":20,"resets_at":%s}}}' "$1" "$1" "$1" "$1" "$1"; }
# Bash wraps a 20 digit number without a word, so the output is what counts: no size, no reset text, no duration.
shows_re "20 digit context size"         "{\"model\":{\"display_name\":\"M\"},\"cwd\":\"/\",\"context_window\":{\"used_percentage\":20,\"context_window_size\":$big}}" "ctx" '[0-9]k|rror|expected'
shows_re "20 digit reset time"           "$(rl $big $big)" "5h" 'resets in|week 20% +[0-9]|expected'
shows_re "20 digit duration"             "{\"model\":{\"display_name\":\"M\"},\"cwd\":\"/x/y\",\"cost\":{\"total_duration_ms\":$big}}" "M" '[0-9]|expected'
shows_re "20 digit lines added and removed" "{\"model\":{\"display_name\":\"M\"},\"cwd\":\"/x/y\",\"cost\":{\"total_lines_added\":$big,\"total_lines_removed\":$big}}" "M" '[0-9]|expected'
shows_re "context size with a fraction"  '{"model":{"display_name":"M"},"cwd":"/","context_window":{"used_percentage":20,"context_window_size":200000.5}}' '/200k' 'rror|expected'
shows "folder: last component"            '{"model":{"display_name":"M"},"cwd":"/a/b"}' "· b" ""
shows "folder: trailing slash"            '{"model":{"display_name":"M"},"cwd":"/a/b/"}' "· b" ""
shows "folder: several trailing slashes"  '{"model":{"display_name":"M"},"cwd":"/a/b//"}' "· b" ""
shows "folder: root"                      '{"model":{"display_name":"M"},"cwd":"/"}' "· /" ""
shows "leading zero context size"        '{"model":{"display_name":"M"},"cwd":"/","context_window":{"used_percentage":20,"context_window_size":"08"}}' "ctx" "too great"
shows "leading zero reset time"          "$(rl '"08"' '"09"')" "5h" "too great"
shows "leading zero duration and lines"  '{"model":{"display_name":"M"},"cwd":"/","cost":{"total_duration_ms":"0800000","total_lines_added":"08","total_lines_removed":"09"}}' "+8 -9" "too great"
shows "20 digit percentage"              '{"model":{"display_name":"M"},"cwd":"/","context_window":{"used_percentage":"99999999999999999999"},"rate_limits":{"five_hour":{"used_percentage":"99999999999999999999"}}}' "M" "expected"
shows "leading zero percentage"          '{"model":{"display_name":"M"},"cwd":"/","context_window":{"used_percentage":"08"}}' "8%" "too great"
shows "negative lines added"             '{"model":{"display_name":"M"},"cwd":"/","cost":{"total_lines_added":-5,"total_lines_removed":2}}' "-2" "+-5"
shows "negative lines removed"           '{"model":{"display_name":"M"},"cwd":"/","cost":{"total_lines_added":3,"total_lines_removed":-2}}' "+3" "--2"
shows "negative context size"            '{"model":{"display_name":"M"},"cwd":"/","context_window":{"used_percentage":20,"context_window_size":-5000}}' "ctx" "/-5k"
shows "negative duration and reset"      "$(rl -5 -9)" "5h" "rror"
# A reset time in the past shows 0m, not a negative number.
shows_re "reset time in the past is clamped" "$(rl 1000 1000)" 'resets in 0m' 'resets in -|week 20% +-'
# Only a whole positive number is a PR number.
shows "PR number is shown"                '{"model":{"display_name":"M"},"cwd":"/","pr":{"number":12,"review_state":"approved"}}' "PR #12 approved" ""
shows "fractional PR number is left out"  '{"model":{"display_name":"M"},"cwd":"/","pr":{"number":1.5}}' "M" "PR #"
shows "PR number 0 is left out"           '{"model":{"display_name":"M"},"cwd":"/","pr":{"number":0}}' "M" "PR #"
shows "PR number as text is left out"     '{"model":{"display_name":"M"},"cwd":"/","pr":{"number":"1x"}}' "M" "PR #"
# Fractions in the duration and the line counts are rounded down, so no arithmetic sees a dot.
shows_re "duration with a fraction"       '{"model":{"display_name":"M"},"cwd":"/","cost":{"total_duration_ms":125000.5}}' '2m' 'rror|expected|syntax'
shows "lines added with a fraction"       '{"model":{"display_name":"M"},"cwd":"/","cost":{"total_lines_added":3.7}}' "+3 -0" ".7"
shows "lines removed with a fraction"     '{"model":{"display_name":"M"},"cwd":"/","cost":{"total_lines_removed":2.2}}' "+0 -2" ".2"
shows_re "cache expiry with a fraction"   '{"model":{"display_name":"M"},"cwd":"/","prompt_cache":{"warm":true,"expires_at":9999999999.5}}' 'cache .* left' 'rror|expected|syntax'
# The prompt cache: warm shows the hit ratio, anything else says cold.
shows "cache warm shows the hit ratio"    '{"model":{"display_name":"M"},"cwd":"/","prompt_cache":{"warm":true,"hit_ratio":0.85,"expires_at":9999999999}}' "cache 85% hit, " "cold"
shows "cache expiry without ratio has no comma" '{"model":{"display_name":"M"},"cwd":"/","prompt_cache":{"warm":true,"expires_at":9999999999}}' " left" ","
shows_re "cache shows the time as time left" '{"model":{"display_name":"M"},"cwd":"/","prompt_cache":{"warm":true,"hit_ratio":0.85,"expires_at":9999999999}}' 'cache 85% hit, [0-9]+d[0-9]+h left' ""
shows "lines changed are labelled"        '{"model":{"display_name":"M"},"cwd":"/","cost":{"total_lines_added":288,"total_lines_removed":21}}' "+288 -21 lines" ""
shows "no lines changed: no label"        '{"model":{"display_name":"M"},"cwd":"/"}' "M" "lines"
shows "session time is labelled"          '{"model":{"display_name":"M"},"cwd":"/","cost":{"total_duration_ms":780000}}' "session 13m" ""
shows "no duration: no session label"     '{"model":{"display_name":"M"},"cwd":"/"}' "M" "session"
exactly "session time is on line 1, line 2 has no trailing time" '{"model":{"display_name":"M"},"cwd":"/","cost":{"total_duration_ms":780000},"context_window":{"used_percentage":20}}' "M · / · session 13m"$'\n'"ctx ▰▰▱▱▱▱▱▱ 20%"
shows "cache warm without ratio or expiry" '{"model":{"display_name":"M"},"cwd":"/","prompt_cache":{"warm":true}}' "cache warm" "%"
shows_re "cache warm without expiry shows no time" '{"model":{"display_name":"M"},"cwd":"/","prompt_cache":{"warm":true,"hit_ratio":0.5}}' 'cache 50% hit$' 'hit,'
shows "cache cold"                        '{"model":{"display_name":"M"},"cwd":"/","prompt_cache":{"warm":false,"hit_ratio":0.85}}' "cache cold" "warm"
shows "no cache field shows nothing"      '{"model":{"display_name":"M"},"cwd":"/"}' "M" "cache"
# The status line asks git not to take optional locks, so it never blocks a git command running next to it.
mkdir -p "$tmp/gbin"; realgit=$(command -v git)
printf '#!/bin/sh\necho "$*" >> "%s"\nexec "%s" "$@"\n' "$tmp/gitlog" "$realgit" > "$tmp/gbin/git"; chmod +x "$tmp/gbin/git"
: > "$tmp/gitlog"; PATH="$tmp/gbin:$PATH" line "{\"model\":{\"display_name\":\"M\"},\"cwd\":\"$tmp\"}" >/dev/null; count=$((count + 1))
if grep -q -- '--no-optional-locks' "$tmp/gitlog"; then echo "ok    git: the status line uses --no-optional-locks"; else failed=$((failed + 1)); echo "FAIL  git: --no-optional-locks missing from: $(cat "$tmp/gitlog")"; fi
# Input that is valid JSON but not an object prints just the name.
exactly "two lines: names, then the context" '{"model":{"display_name":"M"},"cwd":"/","context_window":{"used_percentage":20}}' "M · /"$'\n'"ctx ▰▰▱▱▱▱▱▱ 20%"
exactly "stdin: empty"          ''       "Claude"
exactly "stdin: array"          '[1,2]'  "Claude"
exactly "stdin: string"         '"text"' "Claude"
exactly "stdin: number"         '42'     "Claude"
exactly "stdin: null"           'null'   "Claude"
exactly "stdin: broken JSON"    '{"a":'  "Claude"
# Dollars are written with a point under a locale that uses a comma (awk would print 12,35).
loc=""; for l in nl_NL.UTF-8 de_DE.UTF-8 fr_FR.UTF-8 nl_BE.UTF-8 nl_NL.ISO8859-1 de_DE.ISO8859-1 fr_CH.ISO8859-15 nl_BE; do
  [ "$(LC_ALL=$l awk 'BEGIN { printf "%.1f", 1.5 }' 2>/dev/null)" = "1,5" ] && { loc=$l; break; }; done
if [ -n "$loc" ]; then LC_ALL=$loc shows "dollars keep the point under $loc" "{$base}" 'session $12.35' ","
else echo "skip  dollars under a comma locale: SKIPPED, no locale on this machine makes awk print a comma (mawk and gawk keep the point whatever the locale, so on most Linux machines there is nothing to guard)"; fi
CC_STATUS_USAGE=limits shows "limits: shows the limits"     "$sub" "week 63%" "session"
CC_STATUS_USAGE=limits shows "limits: hides the dollars"    "{$base}" "ctx" '$'
CC_STATUS_USAGE=cost   shows "cost: shows the session"      "$sub" 'session $12.35' "week"
CC_STATUS_USAGE=cost   shows "cost: hides the 5-hour limit" "$sub" 'session' "5h"
CC_STATUS_USAGE=cost   shows "cost: hides the spend limit"  "$gateway" 'session' "monthly"
CC_STATUS_USAGE=off    shows "off: no dollars either"       "{$base}" "ctx" 'session'
CC_STATUS_USAGE=cost   shows "cost: shows zero before the first answer" '{"model":{"display_name":"M"},"cwd":"/","cost":{"total_cost_usd":0}}' 'session $0.00' ""
mkdir -p "$tmp/kbin"; printf '#!/bin/sh\nprintf "a\\nb\\007c"\n' > "$tmp/kbin/kubectl"; chmod +x "$tmp/kbin/kubectl"
PATH="$tmp/kbin:$PATH" CC_STATUS_KUBE=1 shows "kube: control characters are dropped" '{"model":{"display_name":"M"},"cwd":"/"}' "k8s:a b c" ""
PATH="$tmp/kbin:$PATH" shows "kube: off by default"  '{"model":{"display_name":"M"},"cwd":"/"}' "M" "k8s"

# --- git part: one git call, same display, switch to leave it out
repo="$tmp/repo"; origin="$tmp/origin.git"; mkdir -p "$repo"
g() { git -C "$repo" -c user.name=t -c user.email=t@t -c commit.gpgsign=false "$@"; }
git init -q --bare "$origin"; git -C "$origin" symbolic-ref HEAD refs/heads/main
git init -q "$repo"; git -C "$repo" symbolic-ref HEAD refs/heads/main
echo 1 > "$repo/f"; g add f; g commit -q -m one; g remote add origin "$origin"; g push -q -u origin main 2>/dev/null
gj="{\"model\":{\"display_name\":\"M\"},\"cwd\":\"$repo\"}"
shows "git: branch name"                 "$gj" "main" "*"
echo 2 >> "$repo/f"
shows "git: changed file marks the branch" "$gj" "main*" ""
g checkout -q -- f; : > "$repo/new"
shows "git: untracked file marks the branch" "$gj" "main*" ""
rm "$repo/new"; echo 3 > "$repo/f"; g commit -q -am two
shows "git: ahead of upstream"           "$gj" "↑1" "↓"
g reset -q --hard origin/main
echo 4 > "$repo/f"; g commit -q -am three; g push -q origin main 2>/dev/null; g reset -q --hard HEAD~1
shows "git: behind upstream"             "$gj" "↓1" "↑"
g reset -q --hard origin/main
hb='b"q'"'"'$(id)`id`'
g checkout -q -b "$hb"
shows "git: hostile branch name stays text" "$gj" 'b"q'"'"'$(id)`id`' "uid="
g checkout -q main; g branch -q -D "$hb"
CC_STATUS_GIT=0 shows "git: switch leaves it out" "$gj" "$(basename "$repo")" "main"
g checkout -q --detach
shows "git: detached head shows a short hash" "$gj" "$(g rev-parse --short=7 HEAD)" "main"
shows "git: the short hash has 7 characters" "$gj" "$(g rev-parse --short=7 HEAD)" "$(g rev-parse --short=8 HEAD)"
exactly "git: not a repository adds nothing" "{\"model\":{\"display_name\":\"M\"},\"cwd\":\"$tmp\"}" "M · $(basename "$tmp")"
shows "git: not a repository"            "{\"model\":{\"display_name\":\"M\"},\"cwd\":\"$tmp\"}" "M" "fatal"
# With no folder in the input the name comes from $PWD, and a control character in it is not printed raw.
escdir="$tmp/a"$'\033'"[31mb"; mkdir "$escdir"
o=$(cd "$escdir" && printf '{"model":{"display_name":"M"}}' | HOME="$tmp/home" bash "$root/kit/lib/statusline-command.sh" 2>&1); count=$((count + 1))
if [[ "$o" == *"a [31mb"* ]] && [[ "$o" != *"a"$'\033'"[31mb"* ]]; then echo "ok    status line: a control character in the PWD fallback is not printed raw"; else failed=$((failed + 1)); echo "FAIL  status line: PWD fallback printed: $o"; fi

# --- cost helper: an empty "blocks" answer must not shift the month figure
mkdir -p "$tmp/cbin" "$tmp/chome"
cat > "$tmp/cbin/ccusage" <<'C'
#!/bin/sh
case "$1" in
  daily) [ -n "${CCLOG:-}" ] && echo "$*" >> "$CCLOG"
    [ -n "${DAILY_EMPTY:-}" ] && exit 0
    if [ -n "${DAILY_JSON:-}" ]; then printf '%s' "$DAILY_JSON"
    else printf '{"daily":[{"period":"%s","totalCost":%s,"modelBreakdowns":[{"modelName":"claude-opus-9","cost":6},{"modelName":"claude-haiku-9","cost":4}]}]}' "$(date +%Y-%m-%d)" "${DAILY_COST:-10}"; fi ;;
  blocks) [ -n "${BLOCKS:-}" ] && printf '%s' "$BLOCKS" ;;
  monthly) [ -n "${MONTHLY_EMPTY:-}" ] && exit 0
    printf '{"monthly":[{"period":"%s","totalCost":123.4}]}' "${MONTH_PERIOD:-$(date +%Y-%m)}" ;;
esac
exit 0
C
chmod +x "$tmp/cbin/ccusage"
cost() { rm -rf "$tmp/chome/.claude"; HOME="$tmp/chome" PATH="$tmp/cbin:$PATH" sh "$root/kit/lib/statusline-cost.sh" sid 2>/dev/null; }
costis() { local o; o=$(cost); count=$((count + 1)); if [ "$o" = "$2" ]; then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1: want '$2', got '$o'"; fi; }
BLOCKS= costis "cost: no active block keeps the month" "0 10 - - - 60 - 123.4"
BLOCKS='{"blocks":[{"costUSD":2.5,"burnRate":{"costPerHour":1.25},"projection":{"remainingMinutes":90}}]}' costis "cost: active block" "0 10 2.5 1.25 90 60 - 123.4"
CC_TOP_MODELS=haiku BLOCKS= costis "cost: top model list can be changed" "0 10 - - - 40 - 123.4"

# A lock directory older than 60 seconds is dead and is removed. A fresh one is respected.
lockcost() { rm -rf "$tmp/lhome"; mkdir -p "$tmp/lhome/.claude/.cache/.lock"; [ -z "$1" ] || touch -t "$1" "$tmp/lhome/.claude/.cache/.lock"
  BLOCKS= HOME="$tmp/lhome" PATH="$tmp/cbin:$PATH" sh "$root/kit/lib/statusline-cost.sh" 2>/dev/null; }
o=$(lockcost 200001010000); count=$((count + 1))
if [ "$o" = "0 10 - - - 60 - 123.4" ]; then echo "ok    cost: a stale lock is removed and the refresh runs"; else failed=$((failed + 1)); echo "FAIL  cost: stale lock: got '$o'"; fi
o=$(lockcost ""); count=$((count + 1))
if [ -z "$o" ] && [ -d "$tmp/lhome/.claude/.cache/.lock" ]; then echo "ok    cost: a fresh lock is left alone"; else failed=$((failed + 1)); echo "FAIL  cost: fresh lock: got '$o'"; fi

# The lock is dead after 60 seconds, not before and not much later.
ago() { date -v-"$1"S +%Y%m%d%H%M.%S 2>/dev/null || date -d "$1 seconds ago" +%Y%m%d%H%M.%S; }
o=$(lockcost "$(ago 120)"); count=$((count + 1))
if [ "$o" = "0 10 - - - 60 - 123.4" ]; then echo "ok    cost: a lock of 2 minutes is dead"; else failed=$((failed + 1)); echo "FAIL  cost: 2 minute lock: got '$o'"; fi
o=$(lockcost "$(ago 30)"); count=$((count + 1))
if [ -z "$o" ]; then echo "ok    cost: a lock of 30 seconds is alive"; else failed=$((failed + 1)); echo "FAIL  cost: 30 second lock: got '$o'"; fi

# The cache is shown as it is and refreshed in the background after 30 seconds, not before.
rhome="$tmp/rhome"; rm -rf "$rhome"; mkdir -p "$rhome"
rcost() { HOME="$rhome" PATH="$tmp/cbin:$PATH" BLOCKS= DAILY_COST=$1 sh "$root/kit/lib/statusline-cost.sh" 2>/dev/null; }
rcache="$rhome/.claude/.cache/statusline-cost.json"
rcost 10 >/dev/null
today() { local x=${1#0 }; echo "${x%% *}"; }
touch -t "$(ago 10)" "$rcache"; o=$(rcost 20); sleep 1; o2=$(rcost 20); count=$((count + 1))
if [ "$(today "$o")" = 10 ] && [ "$(today "$o2")" = 10 ]; then echo "ok    cost: a cache of 10 seconds is not refreshed"; else failed=$((failed + 1)); echo "FAIL  cost: young cache was refreshed: '$o' '$o2'"; fi
touch -t "$(ago 60)" "$rcache"; o=$(rcost 20); count=$((count + 1)); n=0
if [ "$(today "$o")" = 10 ]; then echo "ok    cost: an old cache is shown as it is"; else failed=$((failed + 1)); echo "FAIL  cost: old cache not shown as it is: '$o'"; fi
while [ "$(today "$o")" != 20 ] && [ "$n" -lt 25 ]; do sleep 0.2; n=$((n + 1)); o=$(rcost 20); done; count=$((count + 1))
if [ "$(today "$o")" = 20 ]; then echo "ok    cost: an old cache is refreshed in the background"; else failed=$((failed + 1)); echo "FAIL  cost: old cache was not refreshed: '$o'"; fi
# A cache file with a text where a number goes: that field counts as missing, and nothing is printed to stderr.
mkdir -p "$tmp/bhome/.claude/.cache"
printf '{"today":10,"top_pct":"abc","vs7d_pct":null,"block":null,"burn":null,"left":null,"month":5}' > "$tmp/bhome/.claude/.cache/statusline-cost.json"
o=$(HOME="$tmp/bhome" PATH="$tmp/cbin:$PATH" sh "$root/kit/lib/statusline-cost.sh" 2>&1); count=$((count + 1))
if [ "$o" = "0 10 - - - - - 5" ]; then echo "ok    cost: a text as the top model share counts as missing"; else failed=$((failed + 1)); echo "FAIL  cost: text as top share: got '$o'"; fi

# A cache file with a text, a list or a negative number where a number goes must not shift the other fields.
badcache() { # <description> <cache json> <want>
  local o; mkdir -p "$tmp/bhome/.claude/.cache"; printf '%s' "$2" > "$tmp/bhome/.claude/.cache/statusline-cost.json"
  o=$(HOME="$tmp/bhome" PATH="$tmp/cbin:$PATH" sh "$root/kit/lib/statusline-cost.sh" 2>&1); count=$((count + 1))
  if [ "$o" = "$3" ]; then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1: want '$3', got '$o'"; fi
}
badcache "cost: a minutes-left text with spaces counts as missing" '{"today":10,"top_pct":5,"vs7d_pct":null,"block":null,"burn":null,"left":"1 2 3","month":5}' "0 10 - - - 5 - 5"
badcache "cost: a minutes-left number is shown" '{"today":10,"top_pct":5,"vs7d_pct":null,"block":null,"burn":null,"left":42,"month":5}' "0 10 - - 42 5 - 5"
badcache "cost: a vs7d text with spaces counts as missing" '{"today":10,"top_pct":5,"vs7d_pct":"+9 8 7","block":null,"burn":null,"left":null,"month":5}' "0 10 - - - 5 - 5"
badcache "cost: a vs7d number is shown with its sign" '{"today":10,"top_pct":5,"vs7d_pct":-9,"block":null,"burn":null,"left":null,"month":5}' "0 10 - - - 5 -9 5"
badcache "cost: a dollar field with spaces counts as missing" '{"today":10,"top_pct":5,"vs7d_pct":null,"block":"1 2","burn":[1],"left":null,"month":"x y"}' "0 10 - - - 5 - -"
badcache "cost: a top share of 999 is shown" '{"today":10,"top_pct":999.9,"vs7d_pct":null,"block":null,"burn":null,"left":null,"month":5}' "0 10 - - - 999 - 5"
badcache "cost: a top share of 1000 counts as missing" '{"today":10,"top_pct":1000,"vs7d_pct":null,"block":null,"burn":null,"left":null,"month":5}' "0 10 - - - - - 5"
badcache "cost: a negative top share counts as missing" '{"today":10,"top_pct":-5,"vs7d_pct":null,"block":null,"burn":null,"left":null,"month":5}' "0 10 - - - - - 5"
badcache "cost: a top share of 0 is shown" '{"today":10,"top_pct":0,"vs7d_pct":null,"block":null,"burn":null,"left":null,"month":5}' "0 10 - - - 0 - 5"

# Day totals: today against the days before it, the model share, the rounding, and what a missing piece looks like.
de() { printf '{"period":"%s","totalCost":%s%s}' "$1" "$2" "${3:+,$3}"; }
tdy=$(date +%Y-%m-%d); mb='"modelBreakdowns":[{"modelName":"Claude-OPUS-9","cost":3},{"modelName":"claude-haiku-9","cost":7}]'
DAILY_JSON="{\"daily\":[$(de "$tdy" 10 "$mb"),$(de 2000-01-01 20)]}" BLOCKS= costis "cost: today against the days before, down" "0 10 - - - 30 -50 123.4"
DAILY_JSON="{\"daily\":[$(de "$tdy" 30 "$mb"),$(de 2000-01-01 20)]}" BLOCKS= costis "cost: today against the days before, up" "0 30 - - - 10 +50 123.4"
DAILY_JSON="{\"daily\":[$(de "$tdy" 10 "$mb"),$(de 2000-01-01 0)]}" BLOCKS= costis "cost: days before without spend give no comparison" "0 10 - - - 30 - 123.4"
DAILY_JSON="{\"daily\":[$(de "$tdy" 10 "$mb"),$(de 2000-01-01 10),$(de 2000-01-02 30)]}" BLOCKS= costis "cost: the comparison uses the average of the days before" "0 10 - - - 30 -50 123.4"
DAILY_JSON="{\"daily\":[$(de "$tdy" 0 "$mb"),$(de 2000-01-01 20)]}" BLOCKS= costis "cost: no spend today gives no model share" "0 0 - - - - -100 123.4"
DAILY_JSON="{\"daily\":[$(de 2000-01-01 20)]}" BLOCKS= costis "cost: no entry for today counts as zero" "0 0 - - - - -100 123.4"
DAILY_JSON="{\"daily\":[$(de "$tdy" 10)]}" BLOCKS= costis "cost: today without a model list has a share of 0" "0 10 - - - 0 - 123.4"
DAILY_JSON="{\"daily\":[$(de "$tdy" 10 '"modelBreakdowns":[{"modelName":null,"cost":3},{"modelName":"claude-opus-9","cost":7}]')]}" BLOCKS= costis "cost: a model without a name counts as not top-tier" "0 10 - - - 70 - 123.4"
DAILY_JSON="{\"daily\":[$(de "$tdy" 10 '"modelBreakdowns":[{"modelName":5,"cost":3},{"modelName":"claude-opus-9","cost":7}]')]}" BLOCKS= costis "cost: a model name that is no text counts as not top-tier" "0 10 - - - 70 - 123.4"
DAILY_JSON="{\"daily\":[$(de "$tdy" 10 "$mb")]}" CC_TOP_MODELS='(' BLOCKS= costis "cost: an invalid CC_TOP_MODELS falls back to the default" "0 10 - - - 30 - 123.4"
DAILY_JSON="{\"daily\":[$(de "$tdy" 10 "$mb")]}" CC_TOP_MODELS='(' BLOCKS= cost >/dev/null; count=$((count + 1))
if [ -f "$tmp/chome/.claude/.cache/statusline-cost.json" ]; then echo "ok    cost: an invalid CC_TOP_MODELS still writes the cache"; else failed=$((failed + 1)); echo "FAIL  cost: no cache after an invalid CC_TOP_MODELS"; fi
DAILY_COST=10.456 BLOCKS= costis "cost: dollars are rounded to cents" "0 10.46 - - - 57 - 123.4"
BLOCKS='{"blocks":[{"costUSD":2.5}]}' costis "cost: a block without burn rate or projection" "0 10 2.5 - - 60 - 123.4"
MONTH_PERIOD=2000-01 BLOCKS= costis "cost: a month other than this one gives no month figure" "0 10 - - - 60 - -"
DAILY_JSON='{}' BLOCKS= costis "cost: an answer without a daily list counts as no spend" "0 0 - - - - - 123.4"
DAILY_JSON="{\"daily\":[$(de "$tdy" 10 "$mb"),$(de 2000-01-01 15)]}" BLOCKS= costis "cost: the comparison is rounded to whole percent" "0 10 - - - 30 -33 123.4"
MONTHLY_EMPTY=1 BLOCKS= costis "cost: no answer for the month leaves the rest alone" "0 10 - - - 60 - -"
# ccusage said nothing for the days: nothing is printed and no lock is left behind. ccusage said something that is no JSON: same, and no temp file.
cdir() { echo "$tmp/chome/.claude/.cache"; }
DAILY_EMPTY=1 BLOCKS= costis "cost: no answer for the days prints nothing" ""
DAILY_EMPTY=1 BLOCKS= cost >/dev/null; count=$((count + 1))
if [ ! -d "$(cdir)/.lock" ]; then echo "ok    cost: no answer for the days leaves no lock"; else failed=$((failed + 1)); echo "FAIL  cost: lock left behind after an empty answer"; fi
DAILY_JSON='not json' BLOCKS= costis "cost: an answer that is no JSON prints nothing" ""
DAILY_JSON='not json' BLOCKS= cost >/dev/null; count=$((count + 1))
if [ -z "$(ls "$(cdir)" | grep tmp)" ] && [ ! -d "$(cdir)/.lock" ] && [ ! -e "$(cdir)/statusline-cost.json" ]; then echo "ok    cost: an answer that is no JSON leaves no temp file and no lock"; else failed=$((failed + 1)); echo "FAIL  cost: left behind: $(ls -a "$(cdir)")"; fi
BLOCKS= cost >/dev/null; count=$((count + 1))
if [ ! -d "$(cdir)/.lock" ] && [ -f "$(cdir)/statusline-cost.json" ]; then echo "ok    cost: a refresh removes its lock"; else failed=$((failed + 1)); echo "FAIL  cost: after a refresh: $(ls -a "$(cdir)")"; fi
# ccusage is asked for the last 7 days, with a date in the form it wants.
rm -f "$tmp/cclog"; CCLOG="$tmp/cclog" BLOCKS= cost >/dev/null; want=$(date -v-7d +%Y%m%d 2>/dev/null || date -d '7 days ago' +%Y%m%d); count=$((count + 1))
if [ "$(cat "$tmp/cclog")" = "daily --since $want --json" ]; then echo "ok    cost: ccusage is asked for the last 7 days"; else failed=$((failed + 1)); echo "FAIL  cost: ccusage was called with: $(cat "$tmp/cclog")"; fi
# A stale cache never makes the status line wait for ccusage, under dash (sh on Debian and Ubuntu) as well as under
# the system sh. A ccusage that takes 5 seconds on the first call is started in the background; the call returns at once.
# The bound (3 seconds) is loose on purpose: on a slow runner process start-up alone can take a while.
mkdir -p "$tmp/slowbin"
printf '#!/bin/sh\ncase "$1" in daily) echo $$ >> "%s"; exec sleep 5 ;; esac\nexit 0\n' "$tmp/slowpids" > "$tmp/slowbin/ccusage"; chmod +x "$tmp/slowbin/ccusage"
slow=""
for sh in /bin/sh dash; do
  command -v "$sh" >/dev/null 2>&1 || continue
  sd="$tmp/slow-$(basename "$sh")"; rm -rf "$sd"; mkdir -p "$sd/.claude/.cache"; echo '{"today":1}' > "$sd/.claude/.cache/statusline-cost.json"; touch -t 200001010000 "$sd/.claude/.cache/statusline-cost.json"
  t0=$(date +%s); o=$(HOME="$sd" PATH="$tmp/slowbin:$PATH" "$sh" "$root/kit/lib/statusline-cost.sh" 2>/dev/null); t1=$(date +%s); count=$((count + 1)); slow="$slow $sd"
  if [ "$((t1 - t0))" -lt 3 ] && [ "$o" = "0 1 - - - - - -" ]; then echo "ok    cost: a stale cache returns at once under $sh"; else failed=$((failed + 1)); echo "FAIL  cost: stale cache under $sh took $((t1 - t0))s, printed '$o'"; fi
done
# The background refreshes of the two cases above would sleep for 5 seconds: stop the fake ccusage so nothing runs
# after the suite, then wait for the refresh to end and remove its lock.
for p in $(cat "$tmp/slowpids" 2>/dev/null); do kill "$p" 2>/dev/null; done
n=0; while [ "$n" -lt 40 ]; do w=0; for sd in $slow; do [ -d "$sd/.claude/.cache/.lock" ] && w=1; done; [ "$w" = 0 ] && break; sleep 0.2; n=$((n + 1)); done

# A failed refresh is remembered for 60 seconds: no cache and no answer from ccusage means one call per minute, not
# one per render; an old cache means no new background refresh in that time.
fhome="$tmp/fhome"; fcache="$fhome/.claude/.cache"; fmark="$fcache/.refresh-failed"; fcalls() { wc -l < "$tmp/fcalls" | tr -d ' '; }
fcost() { HOME="$fhome" PATH="$tmp/cbin:$PATH" CCLOG="$tmp/fcalls" DAILY_EMPTY=$1 BLOCKS= sh "$root/kit/lib/statusline-cost.sh" 2>/dev/null; }
rm -rf "$fhome" "$tmp/fcalls"; : > "$tmp/fcalls"
fcost 1 >/dev/null; fcost 1 >/dev/null; fcost 1 >/dev/null; count=$((count + 1))
if [ "$(fcalls)" = 1 ] && [ -f "$fmark" ]; then echo "ok    cost: without a cache a failed refresh is not repeated on every render"; else failed=$((failed + 1)); echo "FAIL  cost: ccusage was called $(fcalls) times, marker: $(ls -a "$fcache")"; fi
touch -t "$(ago 120)" "$fmark"; fcost 1 >/dev/null; count=$((count + 1))
if [ "$(fcalls)" = 2 ]; then echo "ok    cost: a failure of 2 minutes ago is tried again"; else failed=$((failed + 1)); echo "FAIL  cost: after 2 minutes ccusage was called $(fcalls) times"; fi
touch -t "$(ago 30)" "$fmark"; fcost 1 >/dev/null; count=$((count + 1))
if [ "$(fcalls)" = 2 ]; then echo "ok    cost: a failure of 30 seconds ago is not tried again"; else failed=$((failed + 1)); echo "FAIL  cost: after 30 seconds ccusage was called $(fcalls) times"; fi
rm -f "$fmark"
o=$(fcost ""); count=$((count + 1))
if [ "$o" = "0 10 - - - 60 - 123.4" ] && [ ! -e "$fmark" ]; then echo "ok    cost: a good refresh removes the failure marker"; else failed=$((failed + 1)); echo "FAIL  cost: good refresh: '$o' $(ls -a "$fcache")"; fi
# With an old cache the same holds for the background refresh. Control: without a marker the refresh does run.
touch -t 200001010000 "$fcache/statusline-cost.json"; : > "$tmp/fcalls"; touch "$fmark"; fcost 1 >/dev/null; sleep 1; count=$((count + 1))
if [ "$(fcalls)" = 0 ]; then echo "ok    cost: an old cache is not refreshed in the background right after a failure"; else failed=$((failed + 1)); echo "FAIL  cost: background refresh ran $(fcalls) times after a failure"; fi
# Poll for the background refresh (up to 10 seconds) instead of a fixed sleep: a slow runner needs longer than one second.
rm -f "$fmark"; fcost 1 >/dev/null; for _ in $(seq 1 50); do { [ "$(fcalls)" = 1 ] && [ -f "$fmark" ]; } && break; sleep 0.2; done; count=$((count + 1))
if [ "$(fcalls)" = 1 ] && [ -f "$fmark" ]; then echo "ok    cost: an old cache is refreshed in the background, and a failure there is remembered"; else failed=$((failed + 1)); echo "FAIL  cost: background refresh: $(fcalls) calls, $(ls -a "$fcache")"; fi
# ccusage output that jq cannot turn into a cache counts as a failure too.
rm -rf "$fhome"; DAILY_JSON='not json' BLOCKS= cost >/dev/null; count=$((count + 1)); [ -f "$tmp/chome/.claude/.cache/.refresh-failed" ] && m=1 || m=0
if [ "$m" = 1 ]; then echo "ok    cost: an answer that is no JSON is remembered as a failure"; else failed=$((failed + 1)); echo "FAIL  cost: no marker after an answer that is no JSON"; fi

# A cache file that is valid JSON but empty of meaning (null) is rebuilt too, and a broken one.
for junk in null '{' ''; do
  rm -rf "$tmp/jhome"; mkdir -p "$tmp/jhome/.claude/.cache"; printf '%s' "$junk" > "$tmp/jhome/.claude/.cache/statusline-cost.json"
  o=$(HOME="$tmp/jhome" PATH="$tmp/cbin:$PATH" BLOCKS= sh "$root/kit/lib/statusline-cost.sh" 2>/dev/null); count=$((count + 1))
  if [ "$o" = "0 10 - - - 60 - 123.4" ]; then echo "ok    cost: cache file with '$junk' is rebuilt"; else failed=$((failed + 1)); echo "FAIL  cost: cache file with '$junk': got '$o'"; fi
done
# Without ccusage, or without jq, nothing is printed and nothing is created.
mkdir -p "$tmp/nojq" "$tmp/nogh"; for t in bash cat mkdir; do ln -sf "$(command -v $t)" "$tmp/nojq/$t"; done; for t in bash cat jq mkdir; do ln -sf "$(command -v $t)" "$tmp/nogh/$t"; done
mkdir -p "$tmp/cbin2"; ln -sf "$tmp/cbin/ccusage" "$tmp/cbin2/ccusage"; ln -sf "$(command -v mkdir)" "$tmp/cbin2/mkdir"
rm -rf "$tmp/nhome"; mkdir "$tmp/nhome"; o=$(HOME="$tmp/nhome" PATH="$tmp/nogh" /bin/sh "$root/kit/lib/statusline-cost.sh" 2>&1); count=$((count + 1))
if [ -z "$o" ] && [ ! -e "$tmp/nhome/.claude" ]; then echo "ok    cost: no ccusage prints nothing and creates nothing"; else failed=$((failed + 1)); echo "FAIL  cost: no ccusage: '$o' $(ls -a "$tmp/nhome")"; fi
o=$(HOME="$tmp/nhome" PATH="$tmp/cbin2" /bin/sh "$root/kit/lib/statusline-cost.sh" 2>&1); count=$((count + 1))
if [ -z "$o" ] && [ ! -e "$tmp/nhome/.claude" ]; then echo "ok    cost: no jq prints nothing and creates nothing"; else failed=$((failed + 1)); echo "FAIL  cost: no jq: '$o' $(ls -a "$tmp/nhome")"; fi

# --- hooks
mkdir -p "$tmp/hooktmp"
hook() { TMPDIR="$tmp/hooktmp" bash "$root/kit/hooks/$1" 2>&1; }
hookis() { # <description> <hook> <input> <must contain, "" = nothing at all> <must not contain>
  local o; o=$(printf '%s' "$3" | hook "$2"); count=$((count + 1))
  if { [ -n "$4" ] || [ -z "$o" ]; } && { [ -z "$4" ] || [[ "$o" == *"$4"* ]]; } && { [ -z "$5" ] || [[ "$o" != *"$5"* ]]; }; then echo "ok    $1"
  else failed=$((failed + 1)); echo "FAIL  $1: want '$4', not '$5', got: $o"; fi
}
unset CLAUDE_CODE_SUBAGENT_MODEL
spawn() { printf '{"session_id":"s%s","tool_name":"Agent","tool_input":{%s}}' "$RANDOM" "$1"; }
hookis "nudge: fork warns, no model named"      delegation-nudge.sh "$(spawn '"subagent_type":"fork"')" "Delegation check: a fork" "Opus"
hookis "nudge: fork text has no capitals for emphasis" delegation-nudge.sh "$(spawn '"subagent_type":"fork"')" "inherits this entire context" "ENTIRE"
hookis "nudge: fork text does not shout the label" delegation-nudge.sh "$(spawn '"subagent_type":"fork"')" "fork" "DELEGATION"
hookis "nudge: inherited model warns, no model named" delegation-nudge.sh "$(spawn '"subagent_type":"general-purpose"')" "Delegation check: this Agent spawn names no model" "DELEGATION"
hookis "nudge: explicit top model warns"        delegation-nudge.sh "$(spawn '"model":"opus"')" "Delegation check: this Agent spawn runs on opus" "DELEGATION"
hookis "nudge: model name with a capital warns" delegation-nudge.sh "$(spawn '"model":"Opus"')" "runs on Opus" ""
hookis "nudge: cheap model is quiet"            delegation-nudge.sh "$(spawn '"model":"haiku"')" "" ""
CLAUDE_CODE_SUBAGENT_MODEL=haiku hookis "nudge: default subagent model is quiet" delegation-nudge.sh "$(spawn '"subagent_type":"general-purpose"')" "" ""
# A named agent runs on the model in its own file. Only a spawn that inherits the session model warns.
mkdir -p "$tmp/hhome/.claude/agents" "$tmp/proj/.claude/agents"
printf -- '---\nname: scout\nmodel: haiku\n---\nbody model: opus\n' > "$tmp/hhome/.claude/agents/scout.md"
printf -- '---\nname: nomodel\ndescription: x\n---\nmodel: haiku\n' > "$tmp/hhome/.claude/agents/nomodel.md"
printf -- '---\nname: inheritor\nmodel: inherit\n---\n' > "$tmp/hhome/.claude/agents/inheritor.md"
printf -- '---\nname: nomodel\nmodel: sonnet\n---\n' > "$tmp/proj/.claude/agents/nomodel.md"
printf -- '---\nname: expert\nmodel: opus\n---\n' > "$tmp/hhome/.claude/agents/expert.md"
printf -- '---\r\nname: crlfscout\r\nmodel: haiku\r\n---\r\nbody\r\n' > "$tmp/hhome/.claude/agents/crlfscout.md"
printf -- '---\r\nname: crlfnomodel\r\ndescription: x\r\n---\r\nbody\r\n' > "$tmp/hhome/.claude/agents/crlfnomodel.md"
# Where "../../x" would land if the name check were gone: an agent file without a model, so the case warns without the check.
printf -- '---\nname: x\n---\n' > "$tmp/hhome/x.md"
# model: only counts in the front matter that starts on line 1 (here the first line is text, a later block is not front matter).
printf -- 'intro\nmodel: haiku\n---\n' > "$tmp/hhome/.claude/agents/late.md"
printf -- '---\nname: cmtscout\nmodel: haiku # cheap\n---\n' > "$tmp/hhome/.claude/agents/cmtscout.md"
printf -- '---\nname: cmtinherit\nmodel: inherit # follow the session\n---\n' > "$tmp/hhome/.claude/agents/cmtinherit.md"
printf -- '---\nname: cmtexpert\nmodel: opus # reviewer\n---\n' > "$tmp/hhome/.claude/agents/cmtexpert.md"
printf -- '---\n# who this is\nname: cmtlines\n# the cheap one\nmodel: haiku\n# end\n---\n' > "$tmp/hhome/.claude/agents/cmtlines.md"
printf -- '---\nname: cmtonly\n# model: haiku\n---\n' > "$tmp/hhome/.claude/agents/cmtonly.md"
printf -- '---\nname: cmtempty\nmodel: # none yet\n---\n' > "$tmp/hhome/.claude/agents/cmtempty.md"
printf -- '---\nname: claude-code-guide\n---\n' > "$tmp/hhome/.claude/agents/claude-code-guide.md"
printf -- '---\nname: nomodel\n---\n' > "$tmp/hhome/.claude/agents/plug:nomodel.md"
hspawn() { printf '{"session_id":"s%s","cwd":"%s","tool_name":"Agent","tool_input":{%s}}' "$RANDOM" "${CWD:-$tmp/none}" "$1"; }
HOME="$tmp/hhome" hookis "nudge: scout without a model is quiet"        delegation-nudge.sh "$(hspawn '"subagent_type":"scout"')" "" ""
HOME="$tmp/hhome" hookis "nudge: agent file without model warns"        delegation-nudge.sh "$(hspawn '"subagent_type":"nomodel"')" "Delegation check" "DELEGATION"
HOME="$tmp/hhome" hookis "nudge: agent file with model inherit warns"   delegation-nudge.sh "$(hspawn '"subagent_type":"inheritor"')" "Delegation check" "DELEGATION"
CWD="$tmp/proj"; pin=$(hspawn '"subagent_type":"nomodel"'); CWD=
HOME="$tmp/hhome" hookis "nudge: project agent file wins" delegation-nudge.sh "$pin" "" ""
HOME="$tmp/hhome" hookis "nudge: unknown agent type is quiet"           delegation-nudge.sh "$(hspawn '"subagent_type":"nosuch"')" "" ""
HOME="$tmp/hhome" hookis "nudge: agent type that is a path is quiet"    delegation-nudge.sh "$(hspawn '"subagent_type":"../../x"')" "" ""
# Order of precedence: the model of the spawn, then the model: of the agent file (inherit included), then
# CLAUDE_CODE_SUBAGENT_MODEL, then the model of this session.
HOME="$tmp/hhome" CLAUDE_CODE_SUBAGENT_MODEL=haiku hookis "nudge: agent file without model, variable set, is quiet" delegation-nudge.sh "$(hspawn '"subagent_type":"nomodel"')" "" ""
HOME="$tmp/hhome" CLAUDE_CODE_SUBAGENT_MODEL=haiku hookis "nudge: agent file with inherit beats the variable and warns" delegation-nudge.sh "$(hspawn '"subagent_type":"inheritor"')" "Delegation check" ""
HOME="$tmp/hhome" CLAUDE_CODE_SUBAGENT_MODEL=haiku hookis "nudge: general-purpose with the variable set is quiet" delegation-nudge.sh "$(hspawn '"subagent_type":"general-purpose"')" "" ""
HOME="$tmp/hhome" CLAUDE_CODE_SUBAGENT_MODEL=haiku hookis "nudge: no agent type with the variable set is quiet" delegation-nudge.sh "$(hspawn '"prompt":"x"')" "" ""
HOME="$tmp/hhome" hookis "nudge: model of the spawn beats an inherit agent file" delegation-nudge.sh "$(hspawn '"subagent_type":"inheritor","model":"haiku"')" "" ""
HOME="$tmp/hhome" CLAUDE_CODE_SUBAGENT_MODEL=haiku hookis "nudge: top model of the spawn beats the variable" delegation-nudge.sh "$(hspawn '"model":"opus"')" "runs on opus" ""
HOME="$tmp/hhome" hookis "nudge: agent file with a top model is quiet (expert reviewers, on purpose)" delegation-nudge.sh "$(hspawn '"subagent_type":"expert"')" "" ""
HOME="$tmp/hhome" hookis "nudge: agent file with a top model and the same model parameter is quiet" delegation-nudge.sh "$(hspawn '"subagent_type":"expert","model":"opus"')" "" ""
HOME="$tmp/hhome" hookis "nudge: top model parameter on a cheap agent file warns" delegation-nudge.sh "$(hspawn '"subagent_type":"scout","model":"opus"')" "runs on opus" ""
HOME="$tmp/hhome" hookis "nudge: top model parameter on an agent file that is not found warns" delegation-nudge.sh "$(hspawn '"subagent_type":"nosuch","model":"opus"')" "runs on opus" ""
HOME="$tmp/hhome" hookis "nudge: top model parameter on a path as agent type warns" delegation-nudge.sh "$(hspawn '"subagent_type":"../../x","model":"opus"')" "runs on opus" ""
HOME="$tmp/hhome" hookis "nudge: top model parameter on general-purpose warns" delegation-nudge.sh "$(hspawn '"subagent_type":"general-purpose","model":"opus"')" "runs on opus" ""
HOME="$tmp/hhome" hookis "nudge: agent file with inherit and a top model parameter warns" delegation-nudge.sh "$(hspawn '"subagent_type":"inheritor","model":"opus"')" "runs on opus" ""
HOME="$tmp/hhome" hookis "nudge: agent file with CRLF line endings and a model is quiet" delegation-nudge.sh "$(hspawn '"subagent_type":"crlfscout"')" "" ""
HOME="$tmp/hhome" hookis "nudge: agent file with CRLF line endings and no model warns" delegation-nudge.sh "$(hspawn '"subagent_type":"crlfnomodel"')" "Delegation check" ""
HOME="$tmp/hhome" hookis "nudge: claude-code-guide is exempt, even with an agent file that has no model" delegation-nudge.sh "$(hspawn '"subagent_type":"claude-code-guide"')" "" ""
HOME="$tmp/hhome" hookis "nudge: a model: line after the front matter is not read (first line is not ---)" delegation-nudge.sh "$(hspawn '"subagent_type":"late"')" "Delegation check" ""
HOME="$tmp/hhome" hookis "nudge: model with a trailing comment is read" delegation-nudge.sh "$(hspawn '"subagent_type":"cmtscout"')" "" ""
HOME="$tmp/hhome" hookis "nudge: inherit with a trailing comment is still inherit" delegation-nudge.sh "$(hspawn '"subagent_type":"cmtinherit"')" "Delegation check" ""
HOME="$tmp/hhome" hookis "nudge: top model with a trailing comment is still top-tier" delegation-nudge.sh "$(hspawn '"subagent_type":"cmtexpert","model":"opus"')" "" ""
HOME="$tmp/hhome" hookis "nudge: comment lines between the keys are skipped" delegation-nudge.sh "$(hspawn '"subagent_type":"cmtlines"')" "" ""
HOME="$tmp/hhome" hookis "nudge: a commented-out model line is no model" delegation-nudge.sh "$(hspawn '"subagent_type":"cmtonly"')" "Delegation check" ""
HOME="$tmp/hhome" hookis "nudge: model: with only a comment is no model" delegation-nudge.sh "$(hspawn '"subagent_type":"cmtempty"')" "Delegation check" ""
HOME="$tmp/hhome" CLAUDE_CODE_SUBAGENT_MODEL=opus hookis "nudge: variable set to a top model warns and names it" delegation-nudge.sh "$(hspawn '"subagent_type":"general-purpose"')" "CLAUDE_CODE_SUBAGENT_MODEL is set to opus" ""
HOME="$tmp/hhome" CLAUDE_CODE_SUBAGENT_MODEL=opus hookis "nudge: variable set to a top model warns for no agent type" delegation-nudge.sh "$(hspawn '"prompt":"x"')" "CLAUDE_CODE_SUBAGENT_MODEL is set to opus" ""
HOME="$tmp/hhome" CLAUDE_CODE_SUBAGENT_MODEL=Opus hookis "nudge: variable with a capital counts as a top model" delegation-nudge.sh "$(hspawn '"prompt":"x"')" "is set to Opus" ""
HOME="$tmp/hhome" CLAUDE_CODE_SUBAGENT_MODEL=opus hookis "nudge: variable set to a top model warns for an agent file without model" delegation-nudge.sh "$(hspawn '"subagent_type":"nomodel"')" "CLAUDE_CODE_SUBAGENT_MODEL is set to opus" ""
HOME="$tmp/hhome" CLAUDE_CODE_SUBAGENT_MODEL=opus hookis "nudge: agent file with its own model ignores the variable" delegation-nudge.sh "$(hspawn '"subagent_type":"scout"')" "" ""
HOME="$tmp/hhome" CLAUDE_CODE_SUBAGENT_MODEL=opus hookis "nudge: model of the spawn beats a top model in the variable" delegation-nudge.sh "$(hspawn '"model":"haiku"')" "" ""
HOME="$tmp/hhome" CLAUDE_CODE_SUBAGENT_MODEL=opus hookis "nudge: variable set to a top model, agent file not found, is quiet" delegation-nudge.sh "$(hspawn '"subagent_type":"nosuch"')" "" ""
HOME="$tmp/hhome" CLAUDE_CODE_SUBAGENT_MODEL=haiku CC_TOP_MODELS=haiku hookis "nudge: the variable follows CC_TOP_MODELS" delegation-nudge.sh "$(hspawn '"prompt":"x"')" "CLAUDE_CODE_SUBAGENT_MODEL is set to haiku" ""
HOME="$tmp/hhome" hookis "nudge: plugin agent type with a colon is not looked up" delegation-nudge.sh "$(hspawn '"subagent_type":"plug:nomodel"')" "" ""
HOME="$tmp/hhome" hookis "nudge: general-purpose without a model warns" delegation-nudge.sh "$(hspawn '"subagent_type":"general-purpose"')" "Delegation check" "DELEGATION"
HOME="$tmp/hhome" hookis "nudge: no agent type and no model warns"     delegation-nudge.sh "$(hspawn '"prompt":"x"')" "Delegation check" "DELEGATION"
HOME="$tmp/hhome" hookis "nudge: scout with a cheap model is quiet"     delegation-nudge.sh "$(hspawn '"subagent_type":"scout","model":"haiku"')" "" ""
HOME="$tmp/hhome" hookis "nudge: scout with a top model warns"          delegation-nudge.sh "$(hspawn '"subagent_type":"scout","model":"opus"')" "opus" ""
HOME="$tmp/hhome" CC_TOP_MODELS=haiku hookis "nudge: top model list can be changed" delegation-nudge.sh "$(hspawn '"model":"haiku"')" "top-tier" ""
HOME="$tmp/hhome" CC_TOP_MODELS=haiku hookis "nudge: default top models are replaced" delegation-nudge.sh "$(hspawn '"model":"opus"')" "" ""
read_call() { printf '{"session_id":"streak","tool_name":"Read","tool_input":{}}'; }
CC_DELEGATE_AT=2 hookis "nudge: first heavy call is quiet"  delegation-nudge.sh "$(read_call)" "" ""
CC_DELEGATE_AT=2 hookis "nudge: second heavy call nudges"   delegation-nudge.sh "$(read_call)" "2 heavy" ""
CC_DELEGATE_AT=2 hookis "nudge: third heavy call is quiet"  delegation-nudge.sh "$(read_call)" "" ""

# The counter lives in a file in the temp folder: only digits count, anything else is 0, and nothing runs.
rcall() { printf '{"session_id":"%s","tool_name":"Read","tool_input":{}}' "$1"; }
state() { printf '%s' "$2" > "$tmp/hooktmp/cc-delegate-$1"; }
state inj "$(printf 'a[$(touch "%s")]' "$pwn")"
CC_DELEGATE_AT=1 hookis "nudge: counter file with a command in it counts as 0" delegation-nudge.sh "$(rcall inj)" "1 heavy" "xpected"
expect_no_pwn "counter file content was not executed"
state dig 5
CC_DELEGATE_AT=6 hookis "nudge: counter file with digits is used" delegation-nudge.sh "$(rcall dig)" "6 heavy" ""
state oct 08
CC_DELEGATE_AT=9 hookis "nudge: counter file with a leading zero is decimal" delegation-nudge.sh "$(rcall oct)" "9 heavy" "xpected"
# The same with a payload short enough to pass the length check, so only the digits check can stop it.
state sht 'a[$(>pw)]'; cd "$tmp/hooktmp"; rm -f pw
CC_DELEGATE_AT=1 hookis "nudge: short counter file with a command in it counts as 0" delegation-nudge.sh "$(rcall sht)" "1 heavy" "xpected"
count=$((count + 1)); if [ ! -e pw ]; then echo "ok    short counter file content was not executed"; else failed=$((failed + 1)); echo "FAIL  short counter file content was executed"; fi
cd "$root"
state big 99999999999999999999
CC_DELEGATE_AT=1 hookis "nudge: counter file with 20 digits counts as 0" delegation-nudge.sh "$(rcall big)" "1 heavy" ""
state neg -5
CC_DELEGATE_AT=1 hookis "nudge: counter file with a minus sign counts as 0" delegation-nudge.sh "$(rcall neg)" "1 heavy" ""
state emp ""
CC_DELEGATE_AT=1 hookis "nudge: empty counter file counts as 0" delegation-nudge.sh "$(rcall emp)" "1 heavy" ""

# Guards of the counter: each case here fails when the guard named in it is taken out.
CC_DELEGATE_AT=1 hookis "nudge: a call made by a subagent is ignored" delegation-nudge.sh '{"session_id":"sub","agent_id":"a1","tool_name":"Read","tool_input":{}}' "" ""
CC_DELEGATE_AT=1 hookis "nudge: the same call from the main session counts" delegation-nudge.sh '{"session_id":"sub","tool_name":"Read","tool_input":{}}' "1 heavy" ""
pcall() { printf '{"session_id":"%s","prompt_id":"%s","tool_name":"Read","tool_input":{}}' "$1" "$2"; }
CC_DELEGATE_AT=2 hookis "nudge: first call of a prompt is quiet" delegation-nudge.sh "$(pcall pt p1)" "" ""
CC_DELEGATE_AT=2 hookis "nudge: a new prompt_id resets the counter" delegation-nudge.sh "$(pcall pt p2)" "" ""
CC_DELEGATE_AT=2 hookis "nudge: the same prompt_id keeps counting" delegation-nudge.sh "$(pcall pt p2)" "2 heavy" ""
CC_DELEGATE_AT=2 hookis "nudge: prompt_id -n is kept as text (first call)" delegation-nudge.sh "$(pcall dash -n)" "" ""
CC_DELEGATE_AT=2 hookis "nudge: prompt_id -n is kept as text (second call counts on)" delegation-nudge.sh "$(pcall dash -n)" "2 heavy" ""
CC_DELEGATE_AT=2 hookis "nudge: before a spawn, the first call is quiet" delegation-nudge.sh "$(rcall rs)" "" ""
hookis "nudge: a cheap spawn is quiet" delegation-nudge.sh '{"session_id":"rs","tool_name":"Agent","tool_input":{"model":"haiku"}}' "" ""
CC_DELEGATE_AT=2 hookis "nudge: an Agent spawn resets the counter" delegation-nudge.sh "$(rcall rs)" "" ""
bcall() { jq -nc --arg s "$1" --arg c "$2" '{session_id:$s,tool_name:"Bash",tool_input:{command:$c}}'; }
i=0
for c in 'cat notes.txt' 'git log; cat x' 'kubectl -n x logs pod' 'rg foo src' 'curl -s example.com' 'find . -name x'; do
  i=$((i + 1)); CC_DELEGATE_AT=1 hookis "nudge: heavy Bash command counts: $c" delegation-nudge.sh "$(bcall "hb$i" "$c")" "1 heavy" ""
done
for c in 'ls -la' 'git status' 'npm test' 'echo cat' 'tail -n 5 x'; do
  i=$((i + 1)); CC_DELEGATE_AT=1 hookis "nudge: light Bash command does not count: $c" delegation-nudge.sh "$(bcall "hb$i" "$c")" "" ""
done
# Settings that are not plain digits use the default (6 here) and print no error.
state nan 5
# With the variable unset the reminder comes on the sixth heavy call: quiet after five.
dcall() { printf '{"session_id":"dflt","tool_name":"Read","tool_input":{}}'; }
for i in 1 2 3 4 5; do hookis "nudge: default, heavy call $i is quiet" delegation-nudge.sh "$(dcall)" "" ""; done
hookis "nudge: default, the sixth heavy call nudges" delegation-nudge.sh "$(dcall)" "6 heavy" ""
CC_DELEGATE_AT=abc hookis "nudge: CC_DELEGATE_AT that is text uses the default" delegation-nudge.sh "$(rcall nan)" "6 heavy" "xpected"

# A FIFO where a state file goes must not hang the hook (opening a FIFO blocks until someone writes to it).
fifocase() { # <description> <suffix of the state file that is a FIFO, "" for the counter> <hook input for session ff>
  local f="$tmp/hooktmp/cc-delegate-ff$2" done="$tmp/fifodone" n=0
  rm -f "$tmp/hooktmp"/cc-delegate-ff* "$done"; mkfifo "$f"
  ( printf '%s' "$3" | hook delegation-nudge.sh >/dev/null 2>&1; : > "$done" ) & local pid=$!
  while [ ! -e "$done" ] && [ "$n" -lt 25 ]; do sleep 0.2; n=$((n + 1)); done
  count=$((count + 1))
  if [ -e "$done" ]; then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1: the hook was still waiting after 5 seconds"; kill "$pid" 2>/dev/null; fi
  exec 9<>"$f"; exec 9>&-   # lets a blocked reader finish, so nothing is left running
  wait 2>/dev/null; rm -f "$f"
}
fifocase "nudge: counter that is a FIFO does not hang the hook"   ""      '{"session_id":"ff","tool_name":"Read","tool_input":{}}'
fifocase "nudge: turn file that is a FIFO does not hang the hook" ".turn" '{"session_id":"ff","prompt_id":"p1","tool_name":"Read","tool_input":{}}'

# The off switch, and what is and is not a heavy tool.
CC_DELEGATE_OFF=1 CC_DELEGATE_AT=1 hookis "nudge: CC_DELEGATE_OFF=1 turns the hook off" delegation-nudge.sh '{"session_id":"off1","tool_name":"Read","tool_input":{}}' "" ""
CC_DELEGATE_OFF=1 hookis "nudge: CC_DELEGATE_OFF=1 silences a fork warning too" delegation-nudge.sh "$(spawn '"subagent_type":"fork"')" "" ""
CC_DELEGATE_OFF=0 CC_DELEGATE_AT=1 hookis "nudge: CC_DELEGATE_OFF=0 leaves it on" delegation-nudge.sh '{"session_id":"off0","tool_name":"Read","tool_input":{}}' "1 heavy" ""
for tl in Read Grep Glob WebFetch WebSearch mcp__srv__search_issues mcp__srv__query_logs mcp__srv__get_file_contents; do
  CC_DELEGATE_AT=1 hookis "nudge: $tl is a heavy tool" delegation-nudge.sh "{\"session_id\":\"ht$tl\",\"tool_name\":\"$tl\",\"tool_input\":{}}" "1 heavy" ""
done
for tl in Edit Write TodoWrite mcp__srv__create_issue mcp__srv__list_issues; do
  CC_DELEGATE_AT=1 hookis "nudge: $tl is not a heavy tool" delegation-nudge.sh "{\"session_id\":\"lt$tl\",\"tool_name\":\"$tl\",\"tool_input\":{}}" "" ""
done
# MCP tools: after mcp__<server>__ the tool part counts when it contains search or query (any case), or is
# get_file_contents. CC_HEAVY_MCP adds patterns to that, it never replaces it.
# absent <description> <file>: a case that passes only when the file does not exist.
absent() { count=$((count + 1)); if [ ! -e "$2" ]; then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1"; fi; }
# A new session id per call (the call is built in a subshell, so a counter would not advance).
mcall() { printf '{"session_id":"mcp%s%s","tool_name":"%s","tool_input":{}}' "$RANDOM" "$RANDOM" "$1"; }
for tl in mcp__Atlassian-BB-MCP__searchJiraIssuesUsingJql mcp__Atlassian-BB-MCP__searchConfluenceUsingCql mcp__claude_ai_Slack__slack_search_public_and_private mcp__srv__runQuery mcp__srv__SEARCH_ALL mcp__srv__get_file_contents mcp__srv__query_logs mcp__srv__x__search; do
  CC_DELEGATE_AT=1 hookis "nudge: MCP tool $tl is heavy" delegation-nudge.sh "$(mcall "$tl")" "1 heavy" ""
done
for tl in mcp__Atlassian-BB-MCP__getJiraIssue mcp__search-hub__getJiraIssue mcp__query_srv__list_items mcp__searchsrv__create_item mcp__claude_ai_Slack__slack_send_message mcp__srv__createJiraIssue mcp__search mcp__srv__ mcp__srv mcp__search__ search_issues searchJiraIssues query_logs not_mcp__srv__search_x Xmcp__srv__search_x; do
  CC_DELEGATE_AT=1 hookis "nudge: $tl is not heavy" delegation-nudge.sh "$(mcall "$tl")" "" ""
done
# CC_HEAVY_MCP: matched on the tool part only, ignoring case, separated by spaces or commas.
CC_HEAVY_MCP=getConfluencePage CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP with one pattern counts that tool" delegation-nudge.sh "$(mcall mcp__a__getConfluencePage)" "1 heavy" ""
CC_HEAVY_MCP=getConfluencePage CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP with one pattern leaves other tools alone" delegation-nudge.sh "$(mcall mcp__a__getJiraIssue)" "" ""
CC_HEAVY_MCP=getConfluencePage CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP keeps the defaults (search)" delegation-nudge.sh "$(mcall mcp__a__searchJiraIssuesUsingJql)" "1 heavy" ""
CC_HEAVY_MCP=getConfluencePage CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP keeps the defaults (get_file_contents)" delegation-nudge.sh "$(mcall mcp__a__get_file_contents)" "1 heavy" ""
CC_HEAVY_MCP=GETCONFLUENCEpage CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP ignores case in the pattern" delegation-nudge.sh "$(mcall mcp__a__getConfluencePage)" "1 heavy" ""
CC_HEAVY_MCP=getconfluencepage CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP ignores case in the tool name" delegation-nudge.sh "$(mcall mcp__a__GetConfluencePAGE)" "1 heavy" ""
CC_HEAVY_MCP='get*' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP get* counts getJiraIssue" delegation-nudge.sh "$(mcall mcp__a__getJiraIssue)" "1 heavy" ""
CC_HEAVY_MCP='get*' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP get* does not count createJiraIssue" delegation-nudge.sh "$(mcall mcp__a__createJiraIssue)" "" ""
CC_HEAVY_MCP='get*' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP is not matched against the server name" delegation-nudge.sh "$(mcall mcp__getsrv__createJiraIssue)" "" ""
CC_HEAVY_MCP='mcp__a__getX' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP pattern with the full name does not match" delegation-nudge.sh "$(mcall mcp__a__getX)" "" ""
CC_HEAVY_MCP='getA getB' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP several (space), first" delegation-nudge.sh "$(mcall mcp__a__getA)" "1 heavy" ""
CC_HEAVY_MCP='getA getB' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP several (space), last" delegation-nudge.sh "$(mcall mcp__a__getB)" "1 heavy" ""
CC_HEAVY_MCP='getA,getB' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP several (comma), last" delegation-nudge.sh "$(mcall mcp__a__getB)" "1 heavy" ""
CC_HEAVY_MCP='getA,getB' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP comma does not join the patterns" delegation-nudge.sh "$(mcall mcp__a__getA,getB)" "" ""
CC_HEAVY_MCP='  getA ,  getB ,, ' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP with spaces around separators, last" delegation-nudge.sh "$(mcall mcp__a__getB)" "1 heavy" ""
CC_HEAVY_MCP='  getA ,  getB ,, ' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP with spaces around separators, first" delegation-nudge.sh "$(mcall mcp__a__getA)" "1 heavy" ""
for v in '' ' ' ',,,' ' , '; do
  CC_HEAVY_MCP="$v" CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP='$v' keeps the defaults" delegation-nudge.sh "$(mcall mcp__a__searchX)" "1 heavy" ""
  CC_HEAVY_MCP="$v" CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP='$v' adds nothing" delegation-nudge.sh "$(mcall mcp__a__getJiraIssue)" "" ""
done
# Shell metacharacters in the value are data: nothing runs, no file name is expanded, the defaults stay.
mpwn="$tmp/hooktmp/mcp-pwn"; rm -f "$mpwn"
CC_HEAVY_MCP="\$(touch $mpwn) \`touch $mpwn\` ;touch;$mpwn >$mpwn \$(>$mpwn) \`>$mpwn\`" CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP with command syntax keeps the defaults" delegation-nudge.sh "$(mcall mcp__a__searchX)" "1 heavy" ""
CC_HEAVY_MCP="\$(touch $mpwn) \`touch $mpwn\` ;touch;$mpwn >$mpwn \$(>$mpwn) \`>$mpwn\`" CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP with command syntax counts nothing extra" delegation-nudge.sh "$(mcall mcp__a__getJiraIssue)" "" ""
absent "nudge: CC_HEAVY_MCP content was not executed or redirected" "$mpwn"
CC_HEAVY_MCP='[' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP '[' keeps the defaults" delegation-nudge.sh "$(mcall mcp__a__searchX)" "1 heavy" ""
CC_HEAVY_MCP='[a-' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP '[a-' does not break the hook" delegation-nudge.sh "$(mcall mcp__a__getJiraIssue)" "" ""
CC_HEAVY_MCP="'" CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP with a lone quote keeps the defaults" delegation-nudge.sh "$(mcall mcp__a__searchX)" "1 heavy" "rror"
# A pattern is a glob on the tool name, never on files: a folder with files in it must not change the result.
mglob="$tmp/mglob"; mkdir -p "$mglob"; : > "$mglob/getJiraIssue"; : > "$mglob/zzz"; here=$PWD; cd "$mglob"
CC_HEAVY_MCP='*' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP * is not expanded to file names" delegation-nudge.sh "$(mcall mcp__a__someOtherTool)" "1 heavy" ""
CC_HEAVY_MCP='get*' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP get* is not expanded to file names" delegation-nudge.sh "$(mcall mcp__a__getOther)" "1 heavy" ""
CC_HEAVY_MCP='?*' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP ?* is not expanded to a file name" delegation-nudge.sh "$(mcall mcp__a__abc)" "1 heavy" ""
cd "$here"
# The tool part starts after the first __ that follows mcp__, so a __ inside the tool part or the server name matters.
CC_HEAVY_MCP='get__x' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP pattern with __ matches a tool part with __" delegation-nudge.sh "$(mcall mcp__a__get__x)" "1 heavy" ""
CC_HEAVY_MCP='create' CC_DELEGATE_AT=1 hookis "nudge: a server name with __ shifts the tool part (create is not the tool)" delegation-nudge.sh "$(mcall mcp__my__srv__create)" "" ""
CC_HEAVY_MCP='srv__create' CC_DELEGATE_AT=1 hookis "nudge: a server name with __ shifts the tool part (srv__create is)" delegation-nudge.sh "$(mcall mcp__my__srv__create)" "1 heavy" ""
# Tabs and newlines separate patterns too.
CC_HEAVY_MCP="$(printf 'getA\tgetB')" CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP separated by a tab, second tool" delegation-nudge.sh "$(mcall mcp__a__getB)" "1 heavy" ""
CC_HEAVY_MCP="$(printf 'getA\ngetB')" CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP separated by a newline, second tool" delegation-nudge.sh "$(mcall mcp__a__getB)" "1 heavy" ""
# An empty tool part never counts, even for the pattern *.
CC_HEAVY_MCP='*' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP * does not count an empty tool part" delegation-nudge.sh "$(mcall mcp__srv__)" "" ""
CC_HEAVY_MCP='*' CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP * does not count a name without a tool part" delegation-nudge.sh "$(mcall mcp__srv)" "" ""
# A pattern that is only a command substitution is not run (a marker file would appear).
# The value is lowercased before use, so the marker is a relative lowercase name in a folder of our own.
mpwn2="$mglob/pwnmark"; rm -f "$mpwn2"; cd "$mglob"
CC_HEAVY_MCP="a\$(>pwnmark)" CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP with only a command substitution counts nothing" delegation-nudge.sh "$(mcall mcp__a__getJiraIssue)" "" ""
absent "nudge: a CC_HEAVY_MCP command substitution did not run" "$mpwn2"
CC_HEAVY_MCP="a\`>pwnmark\`" CC_DELEGATE_AT=1 hookis "nudge: CC_HEAVY_MCP with only backticks counts nothing" delegation-nudge.sh "$(mcall mcp__a__getJiraIssue)" "" ""
absent "nudge: CC_HEAVY_MCP backticks did not run" "$mpwn2"
cd "$here"
CC_HEAVY_MCP=getA hookis "nudge: CC_HEAVY_MCP does not change other tools (Edit)" delegation-nudge.sh "$(mcall Edit)" "" ""
# Input that is no JSON object is no hook call: no output and no error.
for j in '[1]' '"s"' '42' 'null' ''; do hookis "nudge: input $j is ignored quietly" delegation-nudge.sh "$j" "" ""; done
hookis "nudge: tool_input that is a string is ignored quietly" delegation-nudge.sh '{"session_id":"ti","tool_name":"Agent","tool_input":"x"}' "Delegation check" "rror"
# A very long session id still gives a short file name.
longid=$(printf 'a%.0s' $(seq 1 300))
CC_DELEGATE_AT=2 hookis "nudge: a session id of 300 characters works (first call)" delegation-nudge.sh "$(rcall "$longid")" "" ""
CC_DELEGATE_AT=2 hookis "nudge: a session id of 300 characters works (second call counts)" delegation-nudge.sh "$(rcall "$longid")" "2 heavy" "too long"

# More guards of the delegation hook.
CC_DELEGATE_AT=2 hookis "nudge: first call with a prompt_id" delegation-nudge.sh "$(pcall pu p1)" "" ""
CC_DELEGATE_AT=2 hookis "nudge: a call without prompt_id does not reset the counter" delegation-nudge.sh "$(rcall pu)" "2 heavy" ""
hookis "nudge: a Task spawn is checked like an Agent spawn" delegation-nudge.sh '{"session_id":"tk","tool_name":"Task","tool_input":{"subagent_type":"fork"}}' "Delegation check: a fork" ""
hookis "nudge: a tool that is neither Agent nor Task is no spawn" delegation-nudge.sh '{"session_id":"tk2","tool_name":"Edit","tool_input":{"subagent_type":"fork"}}' "" ""
CC_DELEGATE_AT=1 hookis "nudge: input without a session id uses one shared state file" delegation-nudge.sh '{"tool_name":"Read","tool_input":{}}' "1 heavy" ""
count=$((count + 1)); if [ -f "$tmp/hooktmp/cc-delegate-x" ]; then echo "ok    nudge: the state file of a call without session id is cc-delegate-x"; else failed=$((failed + 1)); echo "FAIL  nudge: no cc-delegate-x file after a call without session id"; fi
state big9 5; CC_DELEGATE_AT=99999999999999999999 hookis "nudge: CC_DELEGATE_AT of 20 digits uses the default" delegation-nudge.sh "$(rcall big9)" "6 heavy" "xpected"
printf -- '---\nname: gp\nmodel: opus\n---\n' > "$tmp/hhome/.claude/agents/general-purpose.md"
printf -- '---\nname: qin\nmodel: "inherit"\n---\n' > "$tmp/hhome/.claude/agents/qin.md"
HOME="$tmp/hhome" hookis "nudge: general-purpose is the built-in agent, a file of that name is not read" delegation-nudge.sh "$(hspawn '"subagent_type":"general-purpose"')" "Delegation check" ""
printf -- '---\nname: q1\nmodel: "haiku"\n---\n' > "$tmp/hhome/.claude/agents/q1.md"
printf -- "---\nname: q2\nmodel: 'opus'\n---\n" > "$tmp/hhome/.claude/agents/q2.md"
HOME="$tmp/hhome" hookis "nudge: general-purpose is the built-in agent, a file of that name is not read for the top-tier check" delegation-nudge.sh "$(hspawn '"subagent_type":"general-purpose","model":"opus"')" "runs on opus" ""
HOME="$tmp/hhome" hookis "nudge: inherit in double quotes is still inherit" delegation-nudge.sh "$(hspawn '"subagent_type":"qin"')" "Delegation check" ""
for mdl in fable mythos Fable; do a="\"model\":\"$mdl\""; sp=$(spawn "$a"); hookis "nudge: $mdl is a top model by default" delegation-nudge.sh "$sp" "runs on $mdl" ""; done
HOME="$tmp/hhome" hookis "nudge: model in double quotes is read" delegation-nudge.sh "$(hspawn '"subagent_type":"q1"')" "" ""
HOME="$tmp/hhome" hookis "nudge: top model in single quotes is read" delegation-nudge.sh "$(hspawn '"subagent_type":"q2","model":"opus"')" "" ""
HOME="$tmp/hhome" CLAUDE_PROJECT_DIR="$tmp/proj" hookis "nudge: CLAUDE_PROJECT_DIR is where the agent folder is looked up" delegation-nudge.sh "$(spawn '"subagent_type":"nomodel"')" "" ""
HOME="$tmp/hhome" hookis "nudge: without cwd and variable, the agent folder of the home is used" delegation-nudge.sh "$(spawn '"subagent_type":"nomodel"')" "Delegation check" ""
cd "$tmp/proj"
HOME="$tmp/hhome" hookis "nudge: without cwd and variable, the current folder is used" delegation-nudge.sh "$(spawn '"subagent_type":"nomodel"')" "" ""
cd "$root"
i=0
for c in 'cat f | head -3' 'grep -rn x src' 'grep -r x . | tail -5' 'tail f | jq .' 'kubectl logs x' 'kubectl -n a logs x' 'curl x' 'gh api x' 'jq . f' 'grep -r x .' 'rg x' 'find . -name x'; do
  i=$((i + 1)); CC_DELEGATE_AT=1 hookis "nudge: heavy Bash command counts: $c" delegation-nudge.sh "$(bcall "hc$i" "$c")" "1 heavy" ""
done
# Bounded reads of one named file are not heavy: following a test log, reading a few lines, grep on one file without -r.
for c in 'concat x' 'ls | wc -l' 'git diff' 'echo curl' 'head -5 f' 'sed -n 1,5p f' 'tail -n 3 f' 'echo x | head -3' 'tail -n 50 /tmp/test.log' 'tail -f out.log | grep FAIL' 'git log | head -5' 'grep -n FAIL test.log' 'grep -c ok results.txt' 'sed -n 10,20p src/a.sh'; do
  i=$((i + 1)); CC_DELEGATE_AT=1 hookis "nudge: light Bash command does not count: $c" delegation-nudge.sh "$(bcall "hc$i" "$c")" "" ""
done
for h in delegation-nudge.sh session-bloat-warn.sh; do
  o=$(printf '{"session_id":"nj","tool_name":"Read","transcript_path":"/x"}' | PATH="$tmp/nojq" "$BASH" "$root/kit/hooks/$h" 2>&1); count=$((count + 1))
  if [ -z "$o" ]; then echo "ok    $h: no jq means no output"; else failed=$((failed + 1)); echo "FAIL  $h: no jq: got '$o'"; fi
done

# A symlink where the state file goes is never written through.
nolink() { # <description> <suffix of the state file that is a symlink, "" for the counter> <hook input for session lk>
  local tgt="$tmp/linktarget" o; rm -f "$tmp/hooktmp"/cc-delegate-lk*; echo keep > "$tgt"; ln -s "$tgt" "$tmp/hooktmp/cc-delegate-lk$2"
  printf '%s' "$3" | hook delegation-nudge.sh >/dev/null; count=$((count + 1)); o=$(cat "$tgt")
  if [ "$o" = keep ]; then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1: the file behind the symlink now says: $o"; fi
}
nolink "nudge: counter that is a symlink is not written"      ""      "$(rcall lk)"
nolink "nudge: counter that is a symlink is not reset by a spawn" ""   '{"session_id":"lk","tool_name":"Agent","tool_input":{"model":"haiku"}}'
nolink "nudge: turn file that is a symlink is not written"    ".turn" '{"session_id":"lk","prompt_id":"p1","tool_name":"Read","tool_input":{}}'
# A temp folder that does not exist: no error text, exit 0.
o=$(printf '%s' "$(rcall tmpx)" | CC_DELEGATE_AT=1 TMPDIR="$tmp/no/such/dir" bash "$root/kit/hooks/delegation-nudge.sh" 2>&1 >/dev/null); rc=$?; count=$((count + 1))
if [ "$rc" = 0 ] && [ -z "$o" ]; then echo "ok    nudge: a missing temp folder keeps stderr clean and exits 0"; else failed=$((failed + 1)); echo "FAIL  nudge: missing temp folder: exit $rc, stderr: $o"; fi
# A session id with slashes must not point the state files somewhere else.
mkdir -p "$tmp/hooktmp/cc-delegate-d"; rm -f "$tmp/hooktmp/esc"
hookis "nudge: session id with a path in it" delegation-nudge.sh '{"session_id":"d/../esc","tool_name":"Read","tool_input":{}}' "" ""
count=$((count + 1)); if [ ! -e "$tmp/hooktmp/esc" ]; then echo "ok    nudge: session id with slashes stays in its own file"; else failed=$((failed + 1)); echo "FAIL  nudge: session id with slashes wrote outside its state file"; fi

stamp() { # <seconds ago>: UTC time as the transcript writes it
  local e=$(( $(date -u +%s) - $1 )); date -u -r "$e" +%Y-%m-%dT%H:%M:%S.000Z 2>/dev/null || date -u -d "@$e" +%Y-%m-%dT%H:%M:%S.000Z; }
transcript() { # <seconds ago> <input> <cache read> <cache write>
  printf '{"timestamp":"%s","message":{"usage":{"input_tokens":%s,"cache_read_input_tokens":%s,"cache_creation_input_tokens":%s}}}\n' "$(stamp "$1")" "$2" "$3" "$4" > "$tmp/t.jsonl"
  printf '{"transcript_path":"%s"}' "$tmp/t.jsonl"; }
bloat() { hookis "$1" session-bloat-warn.sh "$2" "$3" "$4"; }
bloat "bloat: below the first threshold is quiet" "$(transcript 5 1000 100000 48000)" "" ""
bloat "bloat: counts input, cache read and cache write" "$(transcript 5 1000 100000 49000)" "~150k tokens" ""
bloat "bloat: first tier tells you to carry on mid-build" "$(transcript 5 1000 100000 49000)" "Finish this step, run /handoff, then /pickup in a fresh session." "don't /clear"
bloat "bloat: first tier is the gentle one" "$(transcript 5 1000 100000 49000)" "re-sent every turn" "very large"
bloat "bloat: second tier" "$(transcript 5 0 210000 0)" "and climbing" "very large"
bloat "bloat: second tier says not to clear mid-build" "$(transcript 5 0 210000 0)" "Finish this step, run /handoff" "carry on."
bloat "bloat: third tier" "$(transcript 5 0 260000 0)" "getting large" "climbing"
bloat "bloat: third tier says to keep the log current" "$(transcript 5 0 260000 0)" "then /pickup in a fresh session" "don't /clear"
bloat "bloat: very large tier" "$(transcript 5 0 320000 0)" "very large" "getting large"
bloat "bloat: very large tier says not to clear mid-build" "$(transcript 5 0 320000 0)" "Finish this step, run /handoff" "carry on."
bloat "bloat: after an hour idle, compact first" "$(transcript 7200 0 200000 0)" "/handoff, then /pickup in a fresh session" "Context ~"
bloat "bloat: after an hour idle, clear is for unrelated work" "$(transcript 7200 0 200000 0)" "cache expired" "Context ~"
bloat "bloat: idle but small is quiet" "$(transcript 7200 0 90000 0)" "" ""
bloat "bloat: 59 minutes is not idle" "$(transcript 3540 0 120000 0)" "" "Idle"
CC_IDLE_WARN_MIN=10 bloat "bloat: idle limit from the environment" "$(transcript 1200 0 120000 0)" "Idle 20m" ""
# jq writes a huge sum as 1e+19, which is text to [ and must not reach it.
bloat "bloat: a size with an exponent is ignored" "$(transcript 5 1e19 0 0)" "" ""
# Settings that are not plain digits use their defaults and print no error.
CC_BLOAT_WARN_AT=abc  bloat "bloat: CC_BLOAT_WARN_AT as text uses the default"  "$(transcript 5 0 160000 0)" "~160k tokens" "xpected"
CC_BLOAT_TIER2_AT=abc bloat "bloat: CC_BLOAT_TIER2_AT as text uses the default" "$(transcript 5 0 210000 0)" "and climbing" "xpected"
CC_BLOAT_TIER3_AT=abc bloat "bloat: CC_BLOAT_TIER3_AT as text uses the default" "$(transcript 5 0 260000 0)" "getting large" "xpected"
CC_BLOAT_NAG_AT=abc   bloat "bloat: CC_BLOAT_NAG_AT as text uses the default"   "$(transcript 5 0 320000 0)" "very large" "xpected"
CC_IDLE_WARN_MIN=abc  bloat "bloat: CC_IDLE_WARN_MIN as text uses the default"  "$(transcript 7200 0 200000 0)" "Idle 2h" "xpected"
# Long idle times are shown as hours and days.
bloat "bloat: idle 90 minutes is shown in minutes" "$(transcript 5400 0 200000 0)" "Idle 90m:" ""
bloat "bloat: idle 3 hours is shown in hours"      "$(transcript 10800 0 200000 0)" "Idle 3h:" "m:"
bloat "bloat: idle 3 days is shown in days"        "$(transcript 259200 0 200000 0)" "Idle 3d:" "h:"
# Guards of the size and idle warnings.
bloat "bloat: just below the first threshold is quiet"  "$(transcript 5 0 149999 0)" "" ""
bloat "bloat: exactly the first threshold warns"        "$(transcript 5 0 150000 0)" "~150k" "climbing"
bloat "bloat: just below the second threshold"          "$(transcript 5 0 199999 0)" "re-sent every turn" "climbing"
bloat "bloat: exactly the second threshold"             "$(transcript 5 0 200000 0)" "and climbing" "getting large"
bloat "bloat: just below the third threshold"           "$(transcript 5 0 249999 0)" "and climbing" "getting large"
bloat "bloat: exactly the third threshold"              "$(transcript 5 0 250000 0)" "getting large" "very large"
bloat "bloat: just below the last threshold"            "$(transcript 5 0 299999 0)" "getting large" "very large"
bloat "bloat: exactly the last threshold"               "$(transcript 5 0 300000 0)" "very large" "getting large"
CC_BLOAT_WARN_AT=99999999999999999999 bloat "bloat: a threshold of 20 digits uses the default" "$(transcript 5 0 160000 0)" "~160k" "xpected"
CC_BLOAT_WARN_AT=0 bloat "bloat: a threshold of 0 is a number" "$(transcript 5 0 1000 0)" "~1k" "xpected"
bloat "bloat: idle with exactly 100000 tokens warns"    "$(transcript 7200 0 100000 0)" "Idle 2h" ""
bloat "bloat: idle with 99999 tokens is quiet"          "$(transcript 7200 0 99999 0)" "" ""
bloat "bloat: a time in the future is not idle"         "$(transcript -3600 0 200000 0)" "Context ~200k" "Idle"
bloat "bloat: idle size is the sum of the three counts" "$(transcript 7200 1000 150000 49000)" "~200k tokens" ""
tj() { printf '%s' "$1" > "$tmp/t.jsonl"; printf '{"transcript_path":"%s"}' "$tmp/t.jsonl"; }
bloat "bloat: a timestamp that is no date skips the idle check" "$(tj '{"timestamp":"garbage","message":{"usage":{"input_tokens":200000}}}')" "Context ~200k" "rror"
bloat "bloat: a record without timestamp skips the idle check" "$(tj '{"message":{"usage":{"input_tokens":200000}}}')" "Context ~200k" "Idle"
tsj=$(stamp 7200 | sed 's/\.000Z/Z/'); tsj="{\"timestamp\":\"$tsj\",\"message\":{\"usage\":{\"input_tokens\":200000}}}"; tpj=$(tj "$tsj"); bloat "bloat: a timestamp without fraction is read" "$tpj" "Idle 2h" ""
tsj=$(stamp 7200 | sed 's/\.000Z//'); tsj="{\"timestamp\":\"$tsj\",\"message\":{\"usage\":{\"input_tokens\":200000}}}"; tpj=$(tj "$tsj"); bloat "bloat: a timestamp without Z is read" "$tpj" "Idle 2h" ""
TZ=Asia/Kolkata bloat "bloat: the stamp is read as UTC east of UTC (TZ=Asia/Kolkata)" "$(transcript 7200 0 200000 0)" "Idle 2h" ""
TZ=America/Los_Angeles bloat "bloat: the stamp is read as UTC west of UTC (TZ=America/Los_Angeles)" "$(transcript 7200 0 200000 0)" "Idle 2h" ""
bloat "bloat: the last record with usage counts, not the first" "$(tj "$(printf '{"timestamp":"%s","message":{"usage":{"input_tokens":400000}}}\n{"timestamp":"%s","message":{"usage":{"input_tokens":1000}}}\n{"type":"user"}\n' "$(stamp 5)" "$(stamp 5)")")" "" ""
bloat "bloat: a transcript without usage is quiet" "$(tj '{"type":"user"}')" "" ""
tsj=$(stamp 5); tsj="{\"timestamp\":\"$tsj\",\"message\":{\"usage\":{\"cache_read_input_tokens\":160000}}}"; tpj=$(tj "$tsj"); bloat "bloat: only cache reads count when nothing else is there" "$tpj" "~160k" "rror"
bloat "bloat: input without a transcript_path is quiet" '{}' "" ""
CC_PRICE_PER_MTOK=3 bloat "bloat: a price adds a dollar figure to the idle warning" "$(transcript 7200 0 200000 0)" 'about $0.60' ""
bloat "bloat: no price, no dollar figure" "$(transcript 7200 0 200000 0)" "Idle" "about"
# Only a plain positive number gives a dollar figure.
for p in inf -5 nan 1e3 abc 0 0.0 '3 ' .5 3. 1,5 +3 99999999999999999999; do
  CC_PRICE_PER_MTOK="$p" bloat "bloat: a price of '$p' gives no dollar figure" "$(transcript 7200 0 200000 0)" "Idle 2h" "about"
done
CC_PRICE_PER_MTOK=0.5 bloat "bloat: a price with a decimal part is used" "$(transcript 7200 0 200000 0)" 'about $0.10' ""
CC_PRICE_PER_MTOK=3 bloat "bloat: the price is not part of the size warning" "$(transcript 5 0 200000 0)" "Context ~200k" "about"
if [ -n "$loc" ]; then LC_ALL=$loc CC_PRICE_PER_MTOK=3 bloat "bloat: the dollar figure keeps its point under $loc" "$(transcript 7200 0 200000 0)" 'about $0.60' "0,60"
else echo "skip  bloat dollar figure under a comma locale: SKIPPED, no locale on this machine makes awk print a comma (mawk and gawk keep the point whatever the locale, so on most Linux machines there is nothing to guard)"; fi
tsj=$(printf '{"timestamp":"%s","message":{"usage":{"input_tokens":200000}}}\n{"timestamp":"%s","message":{"usage":{"input_tokens":200000}}}\n' "$(stamp 7200)" "$(stamp 5)"); tpj=$(tj "$tsj")
bloat "bloat: the idle time comes from the last record" "$tpj" "Context ~200k" "Idle"
CC_IDLE_WARN_MIN=10 bloat "bloat: idle exactly at the limit warns" "$(transcript 605 0 200000 0)" "Idle 10m" ""
bloat "bloat: idle 40 days is shown in days" "$(transcript 3456000 0 200000 0)" "Idle 40d" ""
# The defaults themselves, with no variable set: 60 idle minutes, and the four sizes at 150k, 200k, 250k and 300k.
bloat "bloat: default idle limit, 60 minutes warns" "$(transcript 3605 0 120000 0)" "Idle 60m" ""
bloat "bloat: default idle limit, 59 minutes is quiet" "$(transcript 3590 0 120000 0)" "" "Idle"
bloat "bloat: default first size, 149999 is quiet" "$(transcript 5 0 149999 0)" "" ""
bloat "bloat: default first size, 150000 warns" "$(transcript 5 0 150000 0)" "re-sent every turn" "and climbing"
bloat "bloat: default second size, 199999 is still the first tier" "$(transcript 5 0 199999 0)" "re-sent every turn" "and climbing"
bloat "bloat: default second size, 200000 is the second tier" "$(transcript 5 0 200000 0)" "and climbing" "getting large"
bloat "bloat: default third size, 249999 is still the second tier" "$(transcript 5 0 249999 0)" "and climbing" "getting large"
bloat "bloat: default third size, 250000 is the third tier" "$(transcript 5 0 250000 0)" "getting large" "very large"
bloat "bloat: default last size, 299999 is still the third tier" "$(transcript 5 0 299999 0)" "getting large" "very large"
bloat "bloat: default last size, 300000 is the last tier" "$(transcript 5 0 300000 0)" "very large" "getting large"
bloat "bloat: idle 119 minutes is shown in minutes" "$(transcript 7140 0 200000 0)" "Idle 119m" ""
bloat "bloat: idle 47 hours is shown in hours" "$(transcript 169200 0 200000 0)" "Idle 47h" ""
bloat "bloat: idle 48 hours is shown in days" "$(transcript 172800 0 200000 0)" "Idle 2d" ""

bloat "bloat: no transcript is quiet" '{"transcript_path":"/nonexistent"}' "" ""
# Who sees the warning: SCAFFOLD_CONTEXT_WARN is model, user, both or off. The format is the one in the Claude Code docs for
# UserPromptSubmit: systemMessage for the user, hookSpecificOutput.hookEventName and additionalContext for the model.
withsid() { printf '%s' "$1" | jq -c --arg s "$2" '. + {session_id: $s}'; }
bj() { printf '%s' "$1" | hook session-bloat-warn.sh; } # prints the raw answer
b200=$(transcript 5 0 200000 0)
bloat "warn: default is both, the user line" "$b200" '"systemMessage":"Context ~200k' ""
bloat "warn: default is both, the model part" "$b200" '"hookEventName":"UserPromptSubmit","additionalContext":"The context is at 200000 tokens' ""
o=$(bj "$b200"); count=$((count + 1))
if [ "$(jq -r 'keys | join(",")' <<<"$o")" = "hookSpecificOutput,systemMessage" ] && [ "$(printf '%s\n' "$o" | wc -l)" -eq 1 ]; then echo "ok    warn: both is one JSON object with both keys"; else failed=$((failed + 1)); echo "FAIL  warn: both: $o"; fi
bloat "warn: the model is told to wait for a stopping point" "$b200" "Do not interrupt the current step. At the next natural stopping point, propose to the user in one sentence: finish up, run /handoff, start a fresh session and run /pickup there." ""
SCAFFOLD_CONTEXT_WARN=user bloat "warn: user mode has the line and no model part" "$b200" '"systemMessage":"Context ~200k' "hookSpecificOutput"
SCAFFOLD_CONTEXT_WARN=model bloat "warn: model mode has the model part and no user line" "$b200" '"additionalContext":"The context is at 200000 tokens' "systemMessage"
SCAFFOLD_CONTEXT_WARN=both bloat "warn: both, spelled out" "$b200" "hookSpecificOutput" ""
SCAFFOLD_CONTEXT_WARN=off bloat "warn: off is quiet" "$b200" "" ""
SCAFFOLD_CONTEXT_WARN=off bloat "warn: off is quiet when idle too" "$(transcript 7200 0 200000 0)" "" ""
SCAFFOLD_CONTEXT_WARN=bogus bloat "warn: an unknown value acts as both" "$b200" "hookSpecificOutput" ""
SCAFFOLD_CONTEXT_WARN= bloat "warn: an empty value acts as both" "$b200" "systemMessage" ""
SCAFFOLD_CONTEXT_WARN=OFF bloat "warn: values are lowercase, OFF acts as both" "$b200" "systemMessage" ""
SCAFFOLD_CONTEXT_WARN=model bloat "warn: model mode, idle: the model part names the pause" "$(transcript 7200 0 200000 0)" "The user was idle for 2h" "systemMessage"
SCAFFOLD_CONTEXT_WARN=user bloat "warn: user mode, idle: the line only" "$(transcript 7200 0 200000 0)" '"systemMessage":"Idle 2h' "hookSpecificOutput"
# The line for the user is one short line, at every size and when idle (the dollar figure included).
for spec in "5 0 150000 0" "5 0 200000 0" "5 0 250000 0" "5 0 300000 0" "5 0 999000 0" "7200 0 200000 0" "172800 0 999000 0"; do
  o=$(SCAFFOLD_CONTEXT_WARN=user CC_PRICE_PER_MTOK=3.75 bj "$(transcript $spec)" | jq -r .systemMessage); count=$((count + 1))
  if [ -n "$o" ] && [ "${#o}" -lt 110 ] && [[ "$o" != *$'\n'* ]] && [[ "$o" == *"/handoff"* ]] && [[ "$o" == *"/pickup"* ]]; then echo "ok    warn: one short line with the way out ($spec, ${#o} characters)"; else failed=$((failed + 1)); echo "FAIL  warn: line for '$spec' (${#o}): $o"; fi
done
# The advice says what to do. The old "don't /clear" and "/compact first" are gone from every text.
for spec in "5 0 150000 0" "5 0 260000 0" "5 0 320000 0" "7200 0 200000 0"; do
  bloat "warn: no '/clear' or '/compact' in the text ($spec)" "$(transcript $spec)" "/handoff" "/c"
done
# One warning per 50k tokens of growth, not on every prompt. The count is kept per session.
rm -f "$tmp/hooktmp"/cc-bloat-*
bloat "warn once: the first prompt over the limit warns"       "$(withsid "$(transcript 5 0 150000 0)" w1)" "Context ~150k" ""
bloat "warn once: the next prompt, same size, is quiet"        "$(withsid "$(transcript 5 0 152000 0)" w1)" "" ""
bloat "warn once: 49999 tokens of growth is still quiet"       "$(withsid "$(transcript 5 0 199999 0)" w1)" "" ""
bloat "warn once: 50000 tokens of growth warns again"          "$(withsid "$(transcript 5 0 200000 0)" w1)" "Context ~200k" ""
bloat "warn once: and is quiet again after that"               "$(withsid "$(transcript 5 0 230000 0)" w1)" "" ""
bloat "warn once: another session has its own count"           "$(withsid "$(transcript 5 0 230000 0)" w2)" "Context ~230k" ""
bloat "warn once: a smaller context (after /compact) warns, the count starts again" "$(withsid "$(transcript 5 0 160000 0)" w1)" "Context ~160k" ""
bloat "warn once: and counts from the new size"                "$(withsid "$(transcript 5 0 200000 0)" w1)" "" ""
bloat "warn once: the idle warning is never held back"         "$(withsid "$(transcript 7200 0 200000 0)" w1)" "Idle 2h" ""
# The idle warning moves the baseline of the size warning only when the size is at or over the first threshold. Fresh
# sessions here, so each case stands alone: without the save the second prompt would warn, and without the threshold
# check the third would stay quiet.
bloat "warn once: idle warning over the threshold (first prompt)"        "$(withsid "$(transcript 7200 0 200000 0)" w6)" "Idle 2h" ""
bloat "warn once: after the idle warning the size warning is not repeated" "$(withsid "$(transcript 5 0 205000 0)" w6)" "" ""
bloat "warn once: after the idle warning, 50k of growth warns again"     "$(withsid "$(transcript 5 0 250000 0)" w6)" "Context ~250k" ""
bloat "warn once: idle warning under the threshold (first prompt)"       "$(withsid "$(transcript 7200 0 120000 0)" w7)" "Idle 2h" ""
bloat "warn once: an idle warning under the threshold does not delay the first size warning" "$(withsid "$(transcript 5 0 150000 0)" w7)" "Context ~150k" ""
bloat "warn once: idle warning just under the threshold (first prompt)"  "$(withsid "$(transcript 7200 0 149999 0)" w8)" "Idle 2h" ""
bloat "warn once: and the size warning at the threshold still comes"     "$(withsid "$(transcript 5 0 150000 0)" w8)" "Context ~150k" ""
CC_BLOAT_WARN_AT=100000 bloat "warn once: idle warning at the threshold from the environment (first prompt)" "$(withsid "$(transcript 7200 0 100000 0)" w9)" "Idle 2h" ""
CC_BLOAT_WARN_AT=100000 bloat "warn once: and it counts as the last warning" "$(withsid "$(transcript 5 0 120000 0)" w9)" "" ""
bloat "warn once: without a session id it warns every time (1)" "$(transcript 5 0 200000 0)" "Context ~200k" ""
bloat "warn once: without a session id it warns every time (2)" "$(transcript 5 0 200000 0)" "Context ~200k" ""
echo 'junk; touch '"$tmp"'/pwn2' > "$tmp/hooktmp/cc-bloat-w3"
bloat "warn once: a state file with text in it counts as 0" "$(withsid "$(transcript 5 0 160000 0)" w3)" "Context ~160k" "xpected"
count=$((count + 1)); if [ ! -e "$tmp/pwn2" ]; then echo "ok    warn once: a command in the state file did not run"; else failed=$((failed + 1)); echo "FAIL  warn once: a command in the state file ran"; fi
SCAFFOLD_CONTEXT_WARN=model bloat "warn once: model mode is limited the same way (first)"  "$(withsid "$(transcript 5 0 160000 0)" w4)" "additionalContext" ""
SCAFFOLD_CONTEXT_WARN=model bloat "warn once: model mode is limited the same way (second)" "$(withsid "$(transcript 5 0 161000 0)" w4)" "" ""
# A session id is cleaned before it becomes part of a file name: the state file lands flat in the temp folder, and nothing is
# written outside it. A folder named cc-bloat-.. is there so that an uncleaned "../x" would find a place to write to.
sidcase() { # <description> <session id> <expected state file name>
  local d="$tmp/sid"; rm -rf "$d"; mkdir -p "$d/t/cc-bloat-.." "$d/t/cc-bloat-a"
  printf '%s' "$(withsid "$(transcript 5 0 160000 0)" "$2")" | TMPDIR="$d/t" bash "$root/kit/hooks/session-bloat-warn.sh" >/dev/null 2>&1; count=$((count + 1))
  local flat; flat=$(cd "$d/t" && find . -type f | sort | tr '\n' ' ')
  local outside; outside=$(cd "$d" && find . -type f -not -path './t/*' | tr '\n' ' ')
  if [ "$flat" = "./$3 " ] && [ -z "$outside" ]; then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1: files in the temp folder: '$flat', outside it: '$outside'"; fi
}
sidcase "warn once: a session id of ../x stays flat in the temp folder" "../x" "cc-bloat-___x"
sidcase "warn once: a session id with a slash stays flat" "a/b" "cc-bloat-a_b"
sidcase "warn once: a session id with a space is one plain name" "a b" "cc-bloat-a_b"
sidcase "warn once: a session id with a newline is one plain name" $'a\nb' "cc-bloat-a_b"
# A symlink where the state file goes is never written through.
rm -f "$tmp/hooktmp"/cc-bloat-w5; echo keep > "$tmp/linktarget2"; ln -s "$tmp/linktarget2" "$tmp/hooktmp/cc-bloat-w5"
printf '%s' "$(withsid "$(transcript 5 0 160000 0)" w5)" | hook session-bloat-warn.sh >/dev/null; count=$((count + 1))
if [ "$(cat "$tmp/linktarget2")" = keep ]; then echo "ok    warn once: a state file that is a symlink is not written"; else failed=$((failed + 1)); echo "FAIL  warn once: wrote through a symlink"; fi

# After /compact the transcript has a compact boundary line (compactMetadata.postTokens) and no usage record, so the last
# usage line is older than the boundary and holds the size from before. The layout is not documented: this follows its description.
ul=$(printf '{"timestamp":"%s","message":{"usage":{"input_tokens":0,"cache_read_input_tokens":200000,"cache_creation_input_tokens":0}}}' "$(stamp 7200)")
cb() { printf '{"type":"system","subtype":"compact_boundary","timestamp":"%s","compactMetadata":{"trigger":"manual","preTokens":200000%s}}' "$(stamp 5)" "${1:+,\"postTokens\":$1}"; }
bloat "bloat: after a compact the old size and the idle warning are gone" "$(tj "$ul"$'\n'"$(cb 20000)")" "" ""
bloat "bloat: without the compact boundary the same transcript is idle" "$(tj "$ul")" "Idle 2h" ""
bloat "bloat: after a compact the size is postTokens, not idle" "$(tj "$ul"$'\n'"$(cb 180000)")" "Context ~180k" "Idle"
bloat "bloat: a compact boundary older than the last usage record does not count" "$(tj "$(cb 20000)"$'\n'"$ul")" "Idle 2h" ""
bloat "bloat: a compact boundary without postTokens says nothing" "$(tj "$ul"$'\n'"$(cb)")" "" ""
bloat "bloat: a postTokens that is text says nothing" "$(tj "$ul"$'\n'"$(cb '"many"')")" "" ""
bloat "bloat: a postTokens of null says nothing" "$(tj "$ul"$'\n'"$(cb null)")" "" ""
bloat "bloat: a negative postTokens says nothing" "$(tj "$ul"$'\n'"$(cb -5)")" "" ""
bloat "bloat: a postTokens with an exponent says nothing" "$(tj "$ul"$'\n'"$(cb 1e19)")" "" ""
bloat "bloat: a compact boundary line that is no JSON says nothing" "$(tj "$ul"$'\n''{"compactMetadata":')" "" ""
bloat "bloat: a compact boundary without any usage record gives its size" "$(tj "$(cb 160000)")" "Context ~160k" "Idle"
bloat "bloat: a compact boundary with a small postTokens and no usage is quiet" "$(tj "$(cb 1000)")" "" ""

# --- gate.sh: the optional quality-gate line is for information only
mkdir -p "$tmp/sbin"
cat > "$tmp/sbin/curl" <<'C'
#!/usr/bin/env bash
ps -axo args= > "$SONAR_LOG.ps" 2>/dev/null
printf '%s\n' "$*" > "$SONAR_LOG.args"
cat > "$SONAR_LOG.stdin"
[ "${SONAR_FAIL:-0}" = 1 ] && exit 22
if [ -n "${SONAR_BODY:-}" ]; then echo "$SONAR_BODY"; else echo '{"projectStatus":{"status":"ERROR"}}'; fi
C
chmod +x "$tmp/sbin/curl"
export SONAR_LOG="$tmp/sonar"
# Sonar is read only when its inputs are safe to put in a curl config and a URL. Otherwise it prints unknown and curl is never called.
# SC_TOKEN, SC_PROJECT, SC_PR and SC_PATH override the defaults. A 6th argument "nocurl" asserts that curl was not called.
sonar_case() { # <description> <gh answer> <want exit> <want verdict> <want sonar text> [nocurl]
  local o rc tok=${SC_TOKEN-s3cr3t-token-value}; FAKE="$tmp/case"; export FAKE; rm -rf "$FAKE"; mkdir "$FAKE"; printf '%s' "$2" > "$FAKE/1"; rm -f "$SONAR_LOG".*
  o=$(PATH="${SC_PATH:-$tmp/sbin:$PATH}" SONAR_PROJECT="${SC_PROJECT-org_repo}" SONAR_TOKEN="$tok" bash "$S/gate.sh" "${SC_PR-1}" 2>&1); rc=$?; count=$((count + 1))
  if [ "${6:-}" = nocurl ]; then
    if [ "$rc" = "$3" ] && [[ "$o" == *"\"verdict\":\"$4\""* ]] && [[ "$o" == *"sonar: $5"* ]] && [[ "$o" != *s3cr3t* ]] && [ ! -e "$SONAR_LOG.stdin" ]; then echo "ok    $1"
    else failed=$((failed + 1)); echo "FAIL  $1: exit $rc (want $3), curl called: $([ -e "$SONAR_LOG.stdin" ] && echo yes || echo no), output: $o"; fi
  elif [ "$rc" = "$3" ] && [[ "$o" == *"\"verdict\":\"$4\""* ]] && [[ "$o" == *"sonar: $5"* ]] \
     && [[ "$o" != *s3cr3t* ]] && ! grep -q s3cr3t "$SONAR_LOG.args" "$SONAR_LOG.ps" 2>/dev/null \
     && grep -q s3cr3t "$SONAR_LOG.stdin"; then echo "ok    $1"
  else failed=$((failed + 1)); echo "FAIL  $1: exit $rc (want $3), output: $o"; fi
}
sonar_case "sonar: failing quality gate does not turn a green PR red" "$(pr "[$good]")" 0 GREEN ERROR
sonar_case "sonar: passing quality gate would not hide a red PR"      "$(pr "[$bad]")" 1 RED ERROR
sonar_case "sonar: pending PR stays pending"                          "$(pr "[$busy]")" 3 PENDING ERROR
# Sonar needs both the project and the token, and curl is given a time limit and the right URL.
FAKE="$tmp/case"; export FAKE; rm -rf "$FAKE"; mkdir "$FAKE"; printf '%s' "$(pr "[$good]")" > "$FAKE/1"
o=$(SONAR_PROJECT=org_repo bash "$S/gate.sh" 1 2>&1); count=$((count + 1))
if [[ "$o" != *sonar* ]]; then echo "ok    sonar: a project without a token prints no sonar line"; else failed=$((failed + 1)); echo "FAIL  sonar: project only: $o"; fi
o=$(SONAR_TOKEN=abc bash "$S/gate.sh" 1 2>&1); count=$((count + 1))
if [[ "$o" != *sonar* ]]; then echo "ok    sonar: a token without a project prints no sonar line"; else failed=$((failed + 1)); echo "FAIL  sonar: token only: $o"; fi
sonar_case "sonar: arguments for curl" "$(pr "[$good]")" 0 GREEN ERROR
if grep -q -- '-s ' "$SONAR_LOG.args" && grep -q -- '--max-time 20' "$SONAR_LOG.args" && grep -q 'projectKey=org_repo&pullRequest=1' "$SONAR_LOG.args"; then echo "ok    sonar: curl is quiet, has a time limit and asks for the project and PR"; else failed=$((failed + 1)); echo "FAIL  sonar: curl arguments: $(cat "$SONAR_LOG.args")"; fi
SONAR_FAIL=1 sonar_case "sonar: curl failure prints unknown"          "$(pr "[$good]")" 0 GREEN unknown
SONAR_BODY='{}' sonar_case "sonar: an answer without a status prints unknown" "$(pr "[$good]")" 0 GREEN unknown
SC_PROJECT='org2_repo9' sonar_case "sonar: project with digits is read" "$(pr "[$good]")" 0 GREEN ERROR
SC_PROJECT='my-org_repo.x:y' sonar_case "sonar: project with dot, colon and hyphen is read" "$(pr "[$good]")" 0 GREEN ERROR
SC_TOKEN='abc"s3cr3t' sonar_case "sonar: token with a quote is skipped"          "$(pr "[$good]")" 0 GREEN unknown nocurl
SC_TOKEN='abc\s3cr3t' sonar_case "sonar: token with a backslash is skipped"     "$(pr "[$good]")" 0 GREEN unknown nocurl
SC_TOKEN=$'abc\ns3cr3t' sonar_case "sonar: token with a newline is skipped"     "$(pr "[$bad]")" 1 RED unknown nocurl
SC_PROJECT='org_repo&x=1' sonar_case "sonar: project with an ampersand is skipped" "$(pr "[$good]")" 0 GREEN unknown nocurl
SC_PROJECT='org repo' sonar_case "sonar: project with a space is skipped"        "$(pr "[$good]")" 0 GREEN unknown nocurl
SC_PROJECT='org/repo' sonar_case "sonar: project with a slash is skipped"        "$(pr "[$good]")" 0 GREEN unknown nocurl
mkdir -p "$tmp/nocurl"; for t in gh jq bash cat; do ln -sf "$(command -v $t)" "$tmp/nocurl/$t"; done
SC_PATH="$tmp/nocurl" sonar_case "sonar: curl missing prints unknown"            "$(pr "[$good]")" 0 GREEN unknown nocurl

# --- check-adrs.sh: one case per check, each on a fixture built in the temp folder.
A="$root/template-docs/.claude/check-adrs.sh"
adr="$tmp/adr"
adr_file() { # <name> <number> <status> <date>
  printf '# ADR-%s: Placeholder\n\n- **Status**: %s\n- **Date**: %s\n- **Deciders**: <who>\n\n## Context\n\n<text>\n' "$2" "$3" "$4" > "$adr/docs/adr/$1"
}
adr_edit() { # <file> <sed expression>
  sed "$2" "$adr/docs/adr/$1" > "$adr/docs/adr/$1.t" && mv "$adr/docs/adr/$1.t" "$adr/docs/adr/$1"
}
adr_mk() { # a clean set: 001 superseded by 003, 002 and 003 accepted, with the README index and the template
  rm -rf "$adr"; mkdir -p "$adr/docs/adr"
  adr_file 001-first-choice.md 001 'Superseded by [ADR-003](003-third-choice.md)' 2026-01-10
  adr_file 002-second-choice.md 002 Accepted 2026-02-11
  adr_file 003-third-choice.md 003 'Accepted (2026-03-12)' 2026-03-12
  adr_file 000-template.md NNN Proposed '<YYYY-MM-DD>'
  printf '# Architecture decision records\n\n<!-- A row looks like this: | [ADR-NNN](NNN-short-title.md) | <title> | Proposed | <YYYY-MM-DD> | -->\n<!--\n| [ADR-009](009-in-a-comment.md) | Not a row | Proposed | 2026-01-01 |\n-->\n\n| ADR | Title | Status | Date |\n|---|---|---|---|\n| [ADR-001](001-first-choice.md) | First | Superseded by ADR-003 | 2026-01-10 |\n| [ADR-002](002-second-choice.md) | Second | Accepted | 2026-02-11 |\n| [ADR-003](003-third-choice.md) | Third | Accepted | 2026-03-12 |\n' > "$adr/docs/adr/README.md"
  : > "$adr/docs/adr/notes.txt"
}
adr_case() { # <description> <want exit> <want text in output, or "" for no output> <setup command>
  local o rc
  adr_mk; eval "$4"
  o=$(cd "$adr" && bash "$A" 2>&1); rc=$?; count=$((count + 1))
  if [ "$rc" = "$2" ] && { [ -z "$3" ] && [ -z "$o" ] || [ -n "$3" ] && [[ "$o" == *"$3"* ]]; }; then echo "ok    $1"
  else failed=$((failed + 1)); echo "FAIL  $1: exit $rc (want $2), output: $o (want: $3)"; fi
}
# Appends a row for a new file, so a case about the file itself is not also an index problem.
adr_row() { printf '| [ADR-%s](%s) | Extra | %s | 2026-04-01 |\n' "$1" "$2" "$3" >> "$adr/docs/adr/README.md"; }

adr_case "adrs: a clean set with a superseded pair, a template and a comment row passes" 0 "" ':'
adr_case "adrs: Proposed, Accepted and Rejected are valid" 0 "" 'adr_file 004-fourth.md 004 Proposed 2026-04-01; adr_row 004 004-fourth.md Proposed; adr_file 005-fifth.md 005 Rejected 2026-04-02; adr_row 005 005-fifth.md Rejected'
adr_case "adrs: a four digit number is valid" 0 "" 'adr_file 0004-fourth.md 0004 Proposed 2026-04-01; adr_row 0004 0004-fourth.md Proposed'
adr_case "adrs: CRLF line endings pass" 0 "" 'for x in "$adr"/docs/adr/*.md; do sed "s/\$/$(printf "\r")/" "$x" > "$x.t"; mv "$x.t" "$x"; done'
adr_case "adrs: a link with ./ and an anchor in the index is read" 0 "" 'adr_edit README.md "s#(002-second-choice.md)#(./002-second-choice.md\#x)#"'
adr_case "adrs: a folder with no ADRs and no README is clean" 0 "" 'rm -f "$adr"/docs/adr/*'
adr_case "adrs: a folder with only README and template is clean" 0 "" 'rm -f "$adr"/docs/adr/0[0-9][1-9]-*.md; adr_edit README.md "/^| \[ADR/d"'
adr_case "adrs: a missing folder exits 2" 2 "no such folder" 'rm -rf "$adr/docs"'
adr_mk; o=$(cd "$adr" && bash "$A" a b 2>&1); rc=$?; count=$((count + 1))
if [ "$rc" = 2 ] && [[ "$o" == *"usage"* ]]; then echo "ok    adrs: two folders exit 2"; else failed=$((failed + 1)); echo "FAIL  adrs: two folders exit 2: exit $rc, output: $o"; fi
o=$(cd "$adr" && bash "$A" --nope 2>&1); rc=$?; count=$((count + 1))
if [ "$rc" = 2 ] && [[ "$o" == *"unknown option"* ]]; then echo "ok    adrs: an unknown option exits 2"; else failed=$((failed + 1)); echo "FAIL  adrs: an unknown option exits 2: exit $rc, output: $o"; fi
o=$(cd "$adr" && bash "$A" docs/adr 2>&1); rc=$?; count=$((count + 1))
if [ "$rc" = 0 ] && [ -z "$o" ]; then echo "ok    adrs: the folder can be given as an argument"; else failed=$((failed + 1)); echo "FAIL  adrs: the folder can be given as an argument: exit $rc, output: $o"; fi
o=$(cd "$adr" && bash "$A" -- docs/adr 2>&1); rc=$?; count=$((count + 1))
if [ "$rc" = 0 ] && [ -z "$o" ]; then echo "ok    adrs: -- ends the options and the folder follows"; else failed=$((failed + 1)); echo "FAIL  adrs: -- ends the options and the folder follows: exit $rc, output: $o"; fi
o=$(cd "$adr" && bash "$A" -- --nope 2>&1); rc=$?; count=$((count + 1))
if [ "$rc" = 2 ] && [[ "$o" == *"no such folder: --nope"* ]]; then echo "ok    adrs: a folder after -- may start with a hyphen"; else failed=$((failed + 1)); echo "FAIL  adrs: a folder after -- may start with a hyphen: exit $rc, output: $o"; fi
o=$(cd "$adr" && bash "$A" -- a b 2>&1); rc=$?; count=$((count + 1))
if [ "$rc" = 2 ] && [[ "$o" == *"more than one folder"* ]]; then echo "ok    adrs: two folders after -- exit 2"; else failed=$((failed + 1)); echo "FAIL  adrs: two folders after -- exit 2: exit $rc, output: $o"; fi
adr_edit 002-second-choice.md "s/: Accepted/: Draft/"; adr_edit README.md "s/| Accepted | 2026-02-11/| Draft | 2026-02-11/"
o=$(cd "$adr" && bash "$A" docs/adr/ 2>&1); rc=$?; count=$((count + 1))
if [ "$rc" = 1 ] && [[ "$o" == "docs/adr/002-second-choice.md: status 'Draft' is not"* ]]; then echo "ok    adrs: a trailing slash on the folder does not double in the output"; else failed=$((failed + 1)); echo "FAIL  adrs: a trailing slash on the folder does not double in the output: exit $rc, output: $o"; fi
adr_mk; printf '# ADR-002: Placeholder\n\n- **Status**: Accepted (caf\351)\n- **Date**: 2026-02-11\n' > "$adr/docs/adr/002-second-choice.md"
# A UTF-8 locale that exists on this machine: en_US.UTF-8 on macOS, C.UTF-8 on most Linux.
utf8=""; for l in en_US.UTF-8 en_US.utf8 C.UTF-8 C.utf8; do if locale -a 2>/dev/null | grep -qx "$l"; then utf8=$l; break; fi; done
if [ -z "$utf8" ]; then echo "skip  adrs: a byte that is no UTF-8 in a UTF-8 locale: SKIPPED, no UTF-8 locale on this machine"
else
o=$(cd "$adr" && LC_ALL=$utf8 bash "$A" 2>&1); rc=$?; count=$((count + 1))
if [ "$rc" = 0 ] && [ -z "$o" ]; then echo "ok    adrs: a byte that is no UTF-8 in a UTF-8 locale is read as before"; else failed=$((failed + 1)); echo "FAIL  adrs: a byte that is no UTF-8 in a UTF-8 locale is read as before: exit $rc, output: $o"; fi
fi

adr_case "adrs name: two digits" 1 "07-seven.md: name is not" 'adr_file 07-seven.md 07 Proposed 2026-04-01; adr_row 07 07-seven.md Proposed'
adr_case "adrs name: five digits" 1 "00007-seven.md: name is not" 'adr_file 00007-seven.md 00007 Proposed 2026-04-01; adr_row 00007 00007-seven.md Proposed'
adr_case "adrs name: upper case" 1 "004-Fourth.md: name is not" 'adr_file 004-Fourth.md 004 Proposed 2026-04-01; adr_row 004 004-Fourth.md Proposed'
adr_case "adrs name: underscore" 1 "004-fourth_choice.md: name is not" 'adr_file 004-fourth_choice.md 004 Proposed 2026-04-01; adr_row 004 004-fourth_choice.md Proposed'
adr_case "adrs name: no title part" 1 "004.md: name is not" 'adr_file 004.md 004 Proposed 2026-04-01; adr_row 004 004.md Proposed'
adr_case "adrs name: double hyphen" 1 "004-fourth--choice.md: name is not" 'adr_file 004-fourth--choice.md 004 Proposed 2026-04-01; adr_row 004 004-fourth--choice.md Proposed'
adr_case "adrs name: a stray .md file that is no ADR" 1 "notes.md: name is not" ': > "$adr/docs/adr/notes.md"; adr_row 004 notes.md Proposed'
adr_case "adrs number: the same number twice" 1 "number 2 is also used by 002-other.md" 'adr_file 002-other.md 002 Proposed 2026-04-01; adr_row 002 002-other.md Proposed'
adr_case "adrs number: 02 digits of padding do not make a new number" 1 "number 2 is also used by" 'adr_file 0002-other.md 0002 Proposed 2026-04-01; adr_row 0002 0002-other.md Proposed'

adr_case "adrs title: no title line" 1 "003-third-choice.md: no title line" 'adr_edit 003-third-choice.md "/^# /d"'
adr_case "adrs title: not the ADR-NNN form" 1 "title line is not" 'adr_edit 003-third-choice.md "s/^# ADR-003:/# Decision:/"'
adr_case "adrs title: no colon" 1 "title line is not" 'adr_edit 003-third-choice.md "s/^# ADR-003:/# ADR-003 -/"'
adr_case "adrs title: another number than the file name" 1 "title says ADR-004, the file name says 003" 'adr_edit 003-third-choice.md "s/^# ADR-003:/# ADR-004:/"'
adr_case "adrs title: padding differs from the file name" 1 "title says ADR-3, the file name says 003" 'adr_edit 003-third-choice.md "s/^# ADR-003:/# ADR-3:/"'
adr_case "adrs title: an empty title in a CRLF file" 1 "title line is not" 'printf "# ADR-002: \r\n\r\n- **Status**: Accepted\r\n- **Date**: 2026-02-11\r\n" > "$adr/docs/adr/002-second-choice.md"'
adr_case "adrs title: a title line inside a code fence is not the title" 0 "" 'printf "\140\140\140\n# ADR-009: fenced\n\140\140\140\n# ADR-002: Placeholder\n\n- **Status**: Accepted\n- **Date**: 2026-02-11\n" > "$adr/docs/adr/002-second-choice.md"'
adr_case "adrs numbers: 008 and 009 are numbers, not bad octal" 0 "" 'adr_file 008-eighth.md 008 Proposed 2026-04-01; adr_row 008 008-eighth.md Proposed; adr_file 009-ninth.md 009 Proposed 2026-04-02; adr_row 009 009-ninth.md Proposed'
adr_case "adrs numbers: superseded by ADR-008" 0 "" 'adr_file 008-eighth.md 008 Accepted 2026-04-01; adr_row 008 008-eighth.md Accepted; adr_edit 001-first-choice.md "s/ADR-003\](003-third-choice.md)/ADR-008](008-eighth.md)/"'

adr_case "adrs status: no Status line" 1 "002-second-choice.md: no Status line" 'adr_edit 002-second-choice.md "/Status/d"'
adr_case "adrs status: an unknown value" 1 "status 'Draft' is not" 'adr_edit 002-second-choice.md "s/: Accepted/: Draft/"; adr_edit README.md "s/| Accepted | 2026-02-11/| Draft | 2026-02-11/"'
adr_case "adrs status: a word that only starts like a valid one" 1 "status 'Acceptedish' is not" 'adr_edit 002-second-choice.md "s/: Accepted/: Acceptedish/"'
adr_case "adrs status: Superseded without a number" 1 "does not name the superseding ADR" 'adr_edit 001-first-choice.md "s/Superseded by .*/Superseded by the third one/"'
adr_case "adrs status: Superseded alone" 1 "status 'Superseded' is not" 'adr_edit 001-first-choice.md "s/Superseded by .*/Superseded/"'
adr_case "adrs status: superseded by an ADR that does not exist" 1 "superseded by ADR-9, but no ADR file has that number" 'adr_edit 001-first-choice.md "s/ADR-003\](003-third-choice.md)/ADR-009](009-gone.md)/"'
adr_case "adrs status: superseded by itself" 1 "001-first-choice.md: superseded by itself" 'adr_edit 001-first-choice.md "s/ADR-003\](003-third-choice.md)/ADR-001](001-first-choice.md)/"'
adr_case "adrs status: a hyphen after the value is not a valid ending" 1 "status 'Accepted-ish' is not" 'adr_edit 002-second-choice.md "s/: Accepted/: Accepted-ish/"'
adr_case "adrs status: Proposed-ish and Rejected-ish are not valid" 1 "status 'Rejected-ish' is not" 'adr_file 004-fourth.md 004 Proposed-ish 2026-04-01; adr_row 004 004-fourth.md Proposed; adr_file 005-fifth.md 005 Rejected-ish 2026-04-02; adr_row 005 005-fifth.md Rejected'
adr_case "adrs status: a bracket may follow without a space" 0 "" 'adr_edit 002-second-choice.md "s/: Accepted/: Accepted(2026-02-11)/"'
adr_case "adrs status: a square bracket after a space is valid" 0 "" 'adr_edit 002-second-choice.md "s/: Accepted/: Accepted [see 003]/"'
adr_case "adrs status: a Status line inside a code fence in the header is not read" 1 "002-second-choice.md: no Status line" 'printf "# ADR-002: Placeholder\n\n\140\140\140\n- **Status**: Accepted\n\140\140\140\n- **Date**: 2026-02-11\n" > "$adr/docs/adr/002-second-choice.md"'
adr_case "adrs status: a Status line below the first ## heading is not read" 1 "002-second-choice.md: no Status line" 'printf "# ADR-002: Placeholder\n\n- **Date**: 2026-02-11\n\n## Context\n\n- **Status**: Accepted\n" > "$adr/docs/adr/002-second-choice.md"'
adr_case "adrs status: superseded by a plain number without a link" 0 "" 'adr_edit 001-first-choice.md "s/: Superseded by .*/: Superseded by ADR-003, it costs less/"'

adr_case "adrs date: no Date line" 1 "002-second-choice.md: no Date line" 'adr_edit 002-second-choice.md "/Date/d"'
adr_case "adrs date: day and month without zeros" 1 "date '2026-2-1' is not" 'adr_edit 002-second-choice.md "s/: 2026-02-11/: 2026-2-1/"'
adr_case "adrs date: month 13" 1 "date '2026-13-01' is not" 'adr_edit 002-second-choice.md "s/: 2026-02-11/: 2026-13-01/"'
adr_case "adrs date: a written date" 1 "date '11 February 2026' is not" 'adr_edit 002-second-choice.md "s/: 2026-02-11/: 11 February 2026/"'
adr_case "adrs date: 31 February" 1 "date '2026-02-31' is not a day on the calendar" 'adr_edit 002-second-choice.md "s/: 2026-02-11/: 2026-02-31/"'
adr_case "adrs date: 31 April" 1 "date '2026-04-31' is not a day on the calendar" 'adr_edit 002-second-choice.md "s/: 2026-02-11/: 2026-04-31/"'
adr_case "adrs date: 29 February in a year that is no leap year" 1 "date '2026-02-29' is not a day on the calendar" 'adr_edit 002-second-choice.md "s/: 2026-02-11/: 2026-02-29/"'
adr_case "adrs date: 29 February in a century year that is no leap year" 1 "date '2100-02-29' is not a day on the calendar" 'adr_edit 002-second-choice.md "s/: 2026-02-11/: 2100-02-29/"'
adr_case "adrs date: 29 February in a leap year" 0 "" 'adr_edit 002-second-choice.md "s/: 2026-02-11/: 2028-02-29/"'
adr_case "adrs date: 29 February in a year divisible by 400" 0 "" 'adr_edit 002-second-choice.md "s/: 2026-02-11/: 2000-02-29/"'
adr_case "adrs date: the last day of a 31 day month" 0 "" 'adr_edit 002-second-choice.md "s/: 2026-02-11/: 2026-12-31/"'
adr_case "adrs date: 08 and 09 are numbers, not bad octal" 0 "" 'adr_edit 002-second-choice.md "s/: 2026-02-11/: 2026-08-09/"'
adr_case "adrs date: a Date line below the first ## heading is not read" 1 "002-second-choice.md: no Date line" 'printf "# ADR-002: Placeholder\n\n- **Status**: Accepted\n\n## Context\n\n- **Date**: 2026-02-11\n" > "$adr/docs/adr/002-second-choice.md"'
adr_case "adrs date: a Date line inside a code fence is not read" 1 "002-second-choice.md: no Date line" 'printf "# ADR-002: Placeholder\n\n- **Status**: Accepted\n\140\140\140\n- **Date**: 2026-02-11\n\140\140\140\n" > "$adr/docs/adr/002-second-choice.md"'
adr_case "adrs date: text after the date" 1 "date '2026-02-11 (draft)' is not" 'adr_edit 002-second-choice.md "s/: 2026-02-11/: 2026-02-11 (draft)/"'

adr_case "adrs index: README.md is missing" 1 "README.md: missing" 'rm "$adr/docs/adr/README.md"'
adr_case "adrs index: an ADR without a row" 1 "002-second-choice.md: no row in the README.md index" 'adr_edit README.md "/002-second-choice/d"'
adr_case "adrs index: a row for a file that does not exist" 1 "README.md: row links to 009-gone.md" 'adr_row 009 009-gone.md Proposed'
adr_case "adrs index: two rows for one file" 1 "002-second-choice.md: 2 rows in the README.md index" 'adr_row 002 002-second-choice.md Accepted'
adr_case "adrs index: the status differs" 1 "002-second-choice.md: the index says 'Proposed', the file says Accepted" 'adr_edit README.md "s/| Accepted | 2026-02-11/| Proposed | 2026-02-11/"'
adr_case "adrs index: the status of a superseded ADR differs" 1 "001-first-choice.md: the index says 'Accepted', the file says Superseded" 'adr_edit README.md "s/| Superseded by ADR-003 |/| Accepted |/"'
adr_case "adrs index: a row without a link" 1 "the row for ADR-004 has no link" 'printf "| ADR-004 | Extra | Proposed | 2026-04-01 |\n" >> "$adr/docs/adr/README.md"'
adr_case "adrs index: a second table after the index is ignored" 0 "" 'printf "\n## Notes\n\n| File | Note |\n|---|---|\n| [other](../other.md) | text |\n| [ADR-009](009-gone.md) | x |\n" >> "$adr/docs/adr/README.md"'
adr_case "adrs index: a table before the index is ignored" 0 "" '{ printf "| Term | Meaning |\n|---|---|\n| [a](x.md) | y |\n\n"; cat "$adr/docs/adr/README.md"; } > "$adr/t" && mv "$adr/t" "$adr/docs/adr/README.md"'
adr_case "adrs index: a copy of the index inside a code fence is ignored" 0 "" '{ printf "\140\140\140\n| ADR | Title | Status | Date |\n|---|---|---|---|\n| [ADR-009](009-gone.md) | x | Proposed | 2026-01-01 |\n\140\140\140\n\n"; cat "$adr/docs/adr/README.md"; } > "$adr/t" && mv "$adr/t" "$adr/docs/adr/README.md"'
adr_case "adrs index: a table without the columns ADR, Title, Status, Date is not the index" 1 "001-first-choice.md: no row in the README.md index" 'adr_edit README.md "s/| Status |/| State |/"'
adr_case "adrs index: a row after the table has ended is not in the index" 1 "004-fourth.md: no row in the README.md index" 'adr_file 004-fourth.md 004 Proposed 2026-04-01; printf "\ntext\n" >> "$adr/docs/adr/README.md"; adr_row 004 004-fourth.md Proposed'
adr_case "adrs index: a CRLF index without trailing pipes" 0 "" 'sed "s/ |\$//; s/\$/$(printf "\r")/" "$adr/docs/adr/README.md" > "$adr/t" && mv "$adr/t" "$adr/docs/adr/README.md"'
adr_case "adrs index: a status in bold" 0 "" 'adr_edit README.md "s/| Accepted | 2026-02-11/| **Accepted** | 2026-02-11/"'
adr_case "adrs index: a status in backticks" 0 "" 'bt=$(printf "\140"); adr_edit README.md "s/| Accepted | 2026-02-11/| ${bt}Accepted${bt} | 2026-02-11/"'
adr_case "adrs index: a status in underscores" 0 "" 'adr_edit README.md "s/| Accepted | 2026-02-11/| _Accepted_ | 2026-02-11/"'
adr_case "adrs index: a bold status that is the wrong one" 1 "the index says 'Proposed', the file says Accepted" 'adr_edit README.md "s/| Accepted | 2026-02-11/| **Proposed** | 2026-02-11/"'

# new-project.sh: the --docs part. A fresh git repo each time, and nothing may be overwritten.
np="$tmp/np"; P="$root/new-project.sh"
np_case() { # <description> <flags> <want present> <want absent>   (the last two are space separated paths)
  local o rc x ok=1; rm -rf "$np"; mkdir -p "$np"; git init -q "$np"
  o=$(bash "$P" $2 "$np" 2>&1); rc=$?; count=$((count + 1))
  [ "$rc" = 0 ] || ok=0
  for x in $3; do [ -f "$np/$x" ] || ok=0; done
  for x in $4; do [ ! -e "$np/$x" ] || ok=0; done
  if [ "$ok" = 1 ]; then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1: exit $rc, output: $o"; fi
}
docs_files="docs/adr/README.md docs/adr/000-template.md docs/brief-template.md .claude/check-adrs.sh"
np_case "new-project: the default adds no docs folder" "" "CLAUDE.md .claude/PROGRESS.md" "docs .claude/check-adrs.sh"
np_case "new-project: --docs adds the four files" "--docs" "CLAUDE.md .claude/PROGRESS.md $docs_files" ".claude/gate.sh docs/personas"
np_case "new-project: --run adds them too" "--run" "$docs_files .claude/gate.sh .claude/handoff.md docs/personas/README.md" ""
np_case "new-project: --personas alone adds no docs files" "--personas" "docs/personas/README.md" "docs/adr docs/brief-template.md CLAUDE.md"
np_case "new-project: --personas with --docs adds both and no CLAUDE.md" "--personas --docs" "docs/personas/README.md $docs_files" "CLAUDE.md"
np_case "new-project: --docs --personas gives the same as --personas --docs" "--docs --personas" "docs/personas/README.md $docs_files" "CLAUDE.md"
np_case "new-project: --docs keeps check-adrs.sh executable" "--docs" ".claude/check-adrs.sh" ""
count=$((count + 1)); if [ -x "$np/.claude/check-adrs.sh" ]; then echo "ok    new-project: the copied check-adrs.sh is executable"; else failed=$((failed + 1)); echo "FAIL  new-project: the copied check-adrs.sh is not executable"; fi
count=$((count + 1)); o=$(cd "$np" && bash .claude/check-adrs.sh 2>&1); rc=$?
if [ "$rc" = 0 ] && [ -z "$o" ]; then echo "ok    new-project: the untouched --docs templates pass check-adrs.sh"; else failed=$((failed + 1)); echo "FAIL  new-project: the untouched --docs templates fail check-adrs.sh: exit $rc, output: $o"; fi
rm -rf "$np"; mkdir -p "$np/docs/adr"; git init -q "$np"; echo "mine" > "$np/docs/adr/README.md"
o=$(bash "$P" --docs "$np" 2>&1); rc=$?; count=$((count + 1))
if [ "$rc" = 0 ] && [ "$(cat "$np/docs/adr/README.md")" = mine ] && [[ "$o" == *"skip (exists, differs from the kit): docs/adr/README.md"* ]] && [ -f "$np/docs/adr/000-template.md" ]; then echo "ok    new-project: an existing docs/adr/README.md is not overwritten"
else failed=$((failed + 1)); echo "FAIL  new-project: an existing docs/adr/README.md was overwritten or the run failed: exit $rc, output: $o"; fi
np_case "new-project: --docs prints the next step" "--docs" "" ""
count=$((count + 1)); o=$(bash "$P" --docs "$np" 2>&1)
if [[ "$o" == *"add .claude/check-adrs.sh to your test command or CI"* ]]; then echo "ok    new-project: --docs prints the line about check-adrs.sh"; else failed=$((failed + 1)); echo "FAIL  new-project: --docs prints no line about check-adrs.sh: $o"; fi
count=$((count + 1)); rm -rf "$np"; mkdir -p "$np"; git init -q "$np"; o=$(bash "$P" "$np" 2>&1)
if [[ "$o" != *"check-adrs"* ]]; then echo "ok    new-project: the default prints no line about check-adrs.sh"; else failed=$((failed + 1)); echo "FAIL  new-project: the default mentions check-adrs.sh: $o"; fi


# new-project.sh on a repo that already has things: dry run, same or different, the log, AGENTS.md, --no-docs, the version note.
npchk() { # <description> <flags> <text the output must hold, "" = none> <text it must not hold, "" = none>   (the repo is set up by the caller)
  local o rc; o=$(bash "$P" $2 "$np" 2>&1); rc=$?; count=$((count + 1))
  if [ "$rc" = 0 ] && [[ "$o" == *"$3"* ]] && { [ -z "$4" ] || [[ "$o" != *"$4"* ]]; }; then echo "ok    $1"
  else failed=$((failed + 1)); echo "FAIL  $1: exit $rc, output: $o (want '$3', not '$4')"; fi
}
npnew() { rm -rf "$np"; mkdir -p "$np"; git init -q "$np"; }
npis() { # <description> <condition, run with eval>
  count=$((count + 1)); if eval "$2"; then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1"; fi
}
npnew; before=$(cd "$np" && find . -path ./.git -prune -o -print | sort)
npchk "new-project: --dry-run says what it would add" "--dry-run --run" "would add: CLAUDE.md" "added:"
npis "new-project: --dry-run writes nothing" '[ "$(cd "$np" && find . -path ./.git -prune -o -print | sort)" = "$before" ]'
npnew; o=$(bash "$P" --dry-run --run "$np" 2>&1)
npis "new-project: --dry-run ends with the totals and says nothing was written" '[[ "$o" == *"Dry run: "*"would be added"*"Nothing was written."* ]]'
npis "new-project: --dry-run prints no next steps" '[[ "$o" != *"What next"* ]]'
npnew; echo mine > "$np/CLAUDE.md"; mkdir -p "$np/docs/adr"; cp "$root/template-docs/docs/adr/README.md" "$np/docs/adr/README.md"; echo changed > "$np/docs/brief-template.md"
npchk "new-project: --dry-run on a repo with files: same, differs and the merge copy" "--dry-run --docs" "skip (exists, same as the kit): docs/adr/README.md" "added:"
o=$(bash "$P" --dry-run --docs "$np" 2>&1)
npis "new-project: --dry-run names the file that differs" '[[ "$o" == *"skip (exists, differs from the kit): docs/brief-template.md"* ]]'
npis "new-project: --dry-run would save the template next to CLAUDE.md" '[[ "$o" == *"would be saved as .claude/scaffold-CLAUDE.md"* ]]'
npis "new-project: --dry-run leaves CLAUDE.md alone and creates no .claude folder" '[ "$(cat "$np/CLAUDE.md")" = mine ] && [ ! -e "$np/.claude" ]'
o=$(bash "$P" --docs "$np" 2>&1)
npis "new-project: the totals say how many skipped files differ" '[[ "$o" == *"1 of the skipped file(s) differ from the kit copy"* ]]'
npis "new-project: the file that differs is left as it was" '[ "$(cat "$np/docs/brief-template.md")" = changed ]'
npnew; printf '# log\n' > "$np/PROGRESS.md"
npchk "new-project: a PROGRESS.md at the root means no second log" "" "this repo already keeps its log in PROGRESS.md at the root" "added: .claude/PROGRESS.md"
npis "new-project: no .claude/PROGRESS.md next to the root one" '[ ! -e "$np/.claude/PROGRESS.md" ] && [ "$(cat "$np/PROGRESS.md")" = "# log" ]'
npnew; printf '# log\n' > "$np/PROGRESS.md"; mkdir "$np/.claude"; echo "# mine" > "$np/.claude/PROGRESS.md"
npchk "new-project: both logs exist: the normal skip line" "" "skip (exists, differs from the kit): .claude/PROGRESS.md" "keeps its log"
npnew
npchk "new-project: no root PROGRESS.md: the log is added" "" "added: .claude/PROGRESS.md" "keeps its log"
# CLAUDE.md that only imports AGENTS.md
npnew; printf '@AGENTS.md\n' > "$np/CLAUDE.md"; echo "rules" > "$np/AGENTS.md"
npchk "new-project: CLAUDE.md that only imports AGENTS.md: the prompt names AGENTS.md" "" "merge .claude/scaffold-CLAUDE.md into the existing AGENTS.md." "into the existing CLAUDE.md"
npis "new-project: that case leaves both files alone and saves the template" '[ "$(cat "$np/CLAUDE.md")" = "@AGENTS.md" ] && [ "$(cat "$np/AGENTS.md")" = rules ] && [ -f "$np/.claude/scaffold-CLAUDE.md" ]'
npnew; printf '\n\n  @AGENTS.md  \n\n' > "$np/CLAUDE.md"; echo "rules" > "$np/AGENTS.md"
npchk "new-project: blank lines and spaces around @AGENTS.md still count" "" "into the existing AGENTS.md." "into the existing CLAUDE.md"
npnew; printf '@AGENTS.md\r\n' > "$np/CLAUDE.md"; echo "rules" > "$np/AGENTS.md"
npchk "new-project: a Windows line ending after @AGENTS.md still counts" "" "into the existing AGENTS.md." "into the existing CLAUDE.md"
npnew; printf '@AGENTS.md\nMore rules\n' > "$np/CLAUDE.md"; echo "rules" > "$np/AGENTS.md"
npchk "new-project: CLAUDE.md with more than the import is the file to merge into" "" "into the existing CLAUDE.md." "into the existing AGENTS.md"
npnew; printf '@AGENTS.md\n' > "$np/CLAUDE.md"
npchk "new-project: CLAUDE.md imports an AGENTS.md that does not exist: CLAUDE.md" "" "into the existing CLAUDE.md." "into the existing AGENTS.md"
npnew; echo "rules" > "$np/AGENTS.md"; ln -s AGENTS.md "$np/CLAUDE.md"
npchk "new-project: CLAUDE.md is a symlink to AGENTS.md: AGENTS.md" "" "into the existing AGENTS.md." "into the existing CLAUDE.md"
npnew; echo "rules" > "$np/AGENTS.md"
npchk "new-project: only AGENTS.md: says no CLAUDE.md was created and points at AGENTS.md" "" "no CLAUDE.md was created" "into the existing CLAUDE.md"
o=$(bash "$P" "$np" 2>&1)
npis "new-project: only AGENTS.md: no CLAUDE.md appears, the template is saved, the user is told to add the import" '[ ! -e "$np/CLAUDE.md" ] && [ -f "$np/.claude/scaffold-CLAUDE.md" ] && [[ "$o" == *"into the existing AGENTS.md."* ]] && [[ "$o" == *"holds only the line @AGENTS.md"* ]]'
npnew; echo mine > "$np/CLAUDE.md"
npchk "new-project: an ordinary CLAUDE.md: unchanged prompt, no AGENTS.md talk" "" "into the existing CLAUDE.md." "AGENTS.md"
# --run, --docs and --no-docs
npnew; o=$(bash "$P" --docs --no-docs "$np" 2>&1); rc=$?
npis "new-project: --docs with --no-docs is an error, exit 2, nothing written" '[ "$rc" = 2 ] && [[ "$o" == *"contradict"* ]] && [ ! -e "$np/CLAUDE.md" ] && [ ! -e "$np/.claude" ]'
npnew; o=$(bash "$P" --no-docs --run --docs "$np" 2>&1); rc=$?
npis "new-project: --run --docs --no-docs is an error too, in any order" '[ "$rc" = 2 ] && [ ! -e "$np/CLAUDE.md" ]'
np_case "new-project: --run --no-docs leaves the docs files out" "--run --no-docs" ".claude/gate.sh .claude/gate.conf .claude/handoff.md docs/personas/README.md" "docs/adr docs/brief-template.md .claude/check-adrs.sh"
np_case "new-project: --no-docs --run in the other order" "--no-docs --run" ".claude/gate.sh" "docs/adr docs/brief-template.md .claude/check-adrs.sh"
np_case "new-project: --run --no-docs --personas" "--run --no-docs --personas" ".claude/gate.sh" "docs/adr .claude/check-adrs.sh"
np_case "new-project: --no-docs without --run changes nothing" "--no-docs" "CLAUDE.md .claude/PROGRESS.md" "docs"
np_case "new-project: --run still brings the docs files by default" "--run" "$docs_files" ""
np_case "new-project: --run --docs is the same as --run" "--run --docs" "$docs_files" ""
npnew; o=$(bash "$P" --run --no-docs "$np" 2>&1)
npis "new-project: --run --no-docs prints no line about check-adrs.sh" '[[ "$o" != *"check-adrs"* ]]'
npis "new-project: --run points at gate.conf and the detached worktree for the gate" '[[ "$o" == *".claude/gate.conf"* ]] && [[ "$o" == *"detached worktree"* ]]'
npnew; bash "$P" --run "$np" >/dev/null 2>&1
npis "new-project: --run copies gate.conf as it is" 'cmp -s "$S/gate.conf" "$np/.claude/gate.conf"'
# The version note
npnew; bash "$P" "$np" >/dev/null 2>&1
vl=$(cat "$np/.claude/scaffold-version")
npis "new-project: writes .claude/scaffold-version with the kit version and the short SHA" '[[ "$vl" =~ ^$(head -1 "$root/VERSION")(\ [0-9a-f]{7,})?$ ]] && [ "$(wc -l < "$np/.claude/scaffold-version" | tr -d "[:space:]")" = 1 ]'
npis "new-project: the version file in the kit starts at 0.1.0 or later and is one plain line" '[[ "$(cat "$root/VERSION")" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]'
# The note is not a kit file: it stays out of the same and differs counts, and it is not replaced by a newer kit.
npnew; bash "$P" --run "$np" >/dev/null 2>&1; bash "$P" --run "$np" >/dev/null 2>&1; curv=$(cat "$np/.claude/scaffold-version"); echo "old 0.0.1" > "$np/.claude/scaffold-version"
o=$(bash "$P" --run "$np" 2>&1)
npis "new-project: an older version note is not counted as a file that differs" '[[ "$o" != *"worth a look"* ]] && [[ "$o" != *"skip (exists, differs from the kit): .claude/scaffold-version"* ]] && [[ "$o" != *"skip (exists, same as the kit): .claude/scaffold-version"* ]]'
npis "new-project: a re-run with another kit version names both versions on one line" '[ "$(printf "%s\n" "$o" | grep -c "set up with old 0.0.1")" = 1 ] && [[ "$o" == *"set up with old 0.0.1"*"$curv"* ]]'
npis "new-project: nothing was added, so the note keeps its single original line" '[ "$(cat "$np/.claude/scaffold-version")" = "old 0.0.1" ]'
# Files added in this run: a second line, the original stays.
echo "old 0.0.1" > "$np/.claude/scaffold-version"; rm "$np/.claude/gate.conf"
o=$(bash "$P" --run "$np" 2>&1)
npis "new-project: files added on a re-run with a newer kit: the original line stays, a second line says updated" '[ "$(sed -n 1p "$np/.claude/scaffold-version")" = "old 0.0.1" ] && [[ "$(sed -n 2p "$np/.claude/scaffold-version")" =~ ^updated\ with\ "$curv"\ on\ [0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] && [ "$(wc -l < "$np/.claude/scaffold-version" | tr -d "[:space:]")" = 2 ]'
o=$(bash "$P" --run "$np" 2>&1)
npis "new-project: the next re-run with the same kit says nothing about the note and leaves it alone" '[[ "$o" != *"set up with"* ]] && [ "$(wc -l < "$np/.claude/scaffold-version" | tr -d "[:space:]")" = 2 ]'
echo "old 0.0.1" > "$np/.claude/scaffold-version"; rm "$np/.claude/gate.conf"; o=$(bash "$P" --dry-run --run "$np" 2>&1)
npis "new-project: --dry-run names the versions and does not touch the note" '[[ "$o" == *"set up with old 0.0.1"* ]] && [ "$(cat "$np/.claude/scaffold-version")" = "old 0.0.1" ]'
printf 'old 0.0.1\nupdated with 0.0.5 on 2026-01-01\n' > "$np/.claude/scaffold-version"; rm "$np/.claude/gate.conf"; bash "$P" --run "$np" >/dev/null 2>&1
npis "new-project: a later update replaces the second line, not the first" '[ "$(sed -n 1p "$np/.claude/scaffold-version")" = "old 0.0.1" ] && [[ "$(sed -n 2p "$np/.claude/scaffold-version")" == "updated with $curv on "* ]] && [ "$(wc -l < "$np/.claude/scaffold-version" | tr -d "[:space:]")" = 2 ]'
npnew; o=$(bash "$P" --personas "$np" 2>&1)
npis "new-project: --personas alone names the version note in the closing text" '[[ "$(printf "%s\n" "$o" | grep "no CLAUDE.md or other kit files were added")" == *"only the version note .claude/scaffold-version"* ]]'
# The persona figure travels with the README: the image the copied README names is in the copy, and is the kit's file.
npis "new-project: --personas copies the persona figure next to the README, and the image the copied README names is there" 'src=$(grep -o "src=\"[^\"]*\"" "$np/docs/personas/README.md" | head -1 | cut -d\" -f2); [ "$src" = process.svg ] && [ -s "$np/docs/personas/$src" ] && cmp -s "$root/kit/personas/process.svg" "$np/docs/personas/$src"'
npnew; o=$(bash "$P" --dry-run "$np" 2>&1)
npis "new-project: --dry-run names the version file and does not write it" '[[ "$o" == *"would add: .claude/scaffold-version"* ]] && [ ! -e "$np/.claude" ]'
# A kit folder that is no git checkout: the version alone. One that has no VERSION file: unknown. Neither fails.
kc="$tmp/kitcopy"; rm -rf "$kc"; mkdir -p "$kc"; cp "$root/new-project.sh" "$root/VERSION" "$kc/"; cp -R "$root/template" "$kc/template"
npnew; o=$(bash "$kc/new-project.sh" "$np" 2>&1); rc=$?
npis "new-project: a kit that is not a git checkout writes the version alone" '[ "$rc" = 0 ] && [ "$(cat "$np/.claude/scaffold-version")" = "$(cat "$root/VERSION")" ]'
rm -f "$kc/VERSION"; npnew; o=$(bash "$kc/new-project.sh" "$np" 2>&1); rc=$?
npis "new-project: a kit without a VERSION file writes unknown and still works" '[ "$rc" = 0 ] && [ "$(cat "$np/.claude/scaffold-version")" = unknown ]'

# install.sh --update and --check: temporary HOME folders only, nothing outside $tmp is touched.
up_inst() { HOME="$uh" bash "$root/install.sh" "$@" 2>&1; }
up_case() { local d="$1"; shift; count=$((count + 1)); if "$@"; then echo "ok    $d"; else failed=$((failed + 1)); echo "FAIL  $d"; fi; }
# upx "<description>" '<chain>': like up_case for a whole chain (a && b && c) as one counted condition. Written bare, only the first command of a chain is counted and the rest run uncounted. An empty or blank chain fails, so a lost chain cannot pass.
upx() { local d="$1"; count=$((count + 1)); if [ -n "${2-}" ] && [ -n "${2//[[:space:]]/}" ] && eval "$2"; then echo "ok    $d"; else failed=$((failed + 1)); echo "FAIL  $d"; fi; }
# each [-F] <pattern> <file>...: succeeds only when every file matches. grep -q with several files passes when one of them does, so "both reviewers" would hold with one.
each() { local fl=-q f; [ "${1-}" = -F ] && { fl=-qF; shift; }; local p=$1; shift; [ "$#" -gt 0 ] || return 1; for f in "$@"; do grep $fl -e "$p" "$f" || return 1; done; }
up_has() { [[ "$1" == *"$2"* ]]; }
up_not() { [[ "$1" != *"$2"* ]]; }
up_snap() { (cd "$uh" && find . | sort && find . -type f -exec cksum {} + | sort && find . -type l -exec readlink {} \;); }
up_same() { [ "$(cat "$1")" = "$(cat "$2")" ] && cmp -s "$1" "$2"; }
up_one() { local n=0 f; for f in "$1"/*; do [ -e "$f" ] && n=$((n + 1)); done; [ "$n" = "$2" ]; }

# fresh HOME
uh="$tmp/uh1"; mkdir "$uh"; ko="$root/kit"
o=$(up_inst --update); rc=$?
up_case "update: fresh HOME exits 0"                       [ "$rc" = 0 ]
up_case "update: fresh HOME adds all 14 files"             up_has "$o" "14 file(s) added"
up_case "update: fresh HOME installs settings.json"        up_same "$uh/.claude/settings.json" "$ko/settings.example.json"
up_case "update: fresh HOME makes no backup folder"        [ ! -e "$uh/.claude/backups" ]
upx "update: fresh HOME keeps hooks executable" '       [ -x "$uh/.claude/hooks/session-bloat-warn.sh" ] && [ -x "$uh/.claude/statusline-command.sh" ]'
up_case "update: fresh HOME tells you to restart"          up_has "$o" "Restart Claude Code"

# everything identical
o=$(up_inst --check); rc=$?
up_case "check: a fresh update leaves nothing to report"   [ "$rc" = 0 ]
printf '{"mine":true}\n' > "$uh/.claude/settings.json"
o=$(up_inst --update)
up_case "update: a new settings.scaffold.json is reported as a change" up_has "$o" "settings.scaffold.json"
before="$(up_snap)"; o=$(up_inst --update); rc=$?
up_case "update: identical install exits 0"                [ "$rc" = 0 ]
up_case "update: identical install says it is up to date"  up_has "$o" "up to date"
up_case "update: identical install makes no backup folder" [ ! -e "$uh/.claude/backups" ]
up_case "update: identical install keeps your settings.json byte for byte" [ "$(cat "$uh/.claude/settings.json")" = '{"mine":true}' ]
up_case "update: settings.scaffold.json is written when settings.json exists" up_same "$uh/.claude/settings.scaffold.json" "$ko/settings.example.json"
o=$(up_inst --update); after="$(up_snap)"
up_case "update: second run changes nothing"               [ "$before" = "$after" ]

# one changed agent
printf 'my own scout\n' > "$uh/.claude/agents/scout.md"; sumA="$(cksum < "$uh/.claude/agents/analyst.md")"
o=$(up_inst --update); rc=$?
bd="$(ls -d "$uh"/.claude/backups/scaffold-* 2>/dev/null | head -1)"
up_case "update: changed agent exits 0"                    [ "$rc" = 0 ]
up_case "update: backup keeps the old text, same relative path" [ "$(cat "$bd/agents/scout.md" 2>/dev/null)" = "my own scout" ]
up_case "update: destination holds the kit text"           cmp -s "$ko/agents/scout.md" "$uh/.claude/agents/scout.md"
up_case "update: other files are untouched"                [ "$(cksum < "$uh/.claude/agents/analyst.md")" = "$sumA" ]
up_case "update: settings.json untouched when an agent changed" [ "$(cat "$uh/.claude/settings.json")" = '{"mine":true}' ]
up_case "update: prints the updated line with the backup path" up_has "$o" "updated: .claude/agents/scout.md (your old copy: .claude/backups/scaffold-"
up_case "update: says what to do about your own changes"   up_has "$o" "diff "
up_case "update: one backup folder"                        up_one "$uh/.claude/backups" 1

# hook: changed, not executable
printf '#!/bin/sh\necho mine\n' > "$uh/.claude/hooks/session-bloat-warn.sh"; chmod 644 "$uh/.claude/hooks/session-bloat-warn.sh"
o=$(up_inst --update)
upx "update: changed hook is replaced and executable" ' [ -x "$uh/.claude/hooks/session-bloat-warn.sh" ] && cmp -s "$ko/hooks/session-bloat-warn.sh" "$uh/.claude/hooks/session-bloat-warn.sh"'
up_case "update: old hook is in the backup"                grep -q 'echo mine' "$uh"/.claude/backups/scaffold-*/hooks/session-bloat-warn.sh

# symlinked destination
printf 'elsewhere\n' > "$tmp/elsewhere.md"; rm "$uh/.claude/agents/analyst.md"; ln -s "$tmp/elsewhere.md" "$uh/.claude/agents/analyst.md"
nb="$(ls "$uh/.claude/backups" | wc -l | tr -d ' ')"
o=$(up_inst --update); rc=$?
upx "update: symlinked destination stays a symlink" '   [ -L "$uh/.claude/agents/analyst.md" ] && [ "$(cat "$tmp/elsewhere.md")" = "elsewhere" ]'
up_case "update: symlink is reported as skipped"           up_has "$o" "skip (not a regular file): .claude/agents/analyst.md"
up_case "update: a skipped symlink makes no backup folder" [ "$(ls "$uh/.claude/backups" | wc -l | tr -d ' ')" = "$nb" ]

# two changed files land in one folder
rm "$uh/.claude/agents/analyst.md"; rm -rf "$uh/.claude/backups"
printf 'a\n' > "$uh/.claude/agents/scout.md"; printf 'b\n' > "$uh/.claude/agents/reviewer.md"
o=$(up_inst --update)
upx "update: two changed files share one backup folder" 'up_one "$uh/.claude/backups" 1 && [ -f "$uh"/.claude/backups/scaffold-*/agents/scout.md ] && [ -f "$uh"/.claude/backups/scaffold-*/agents/reviewer.md ]'
upx "update: the missing agent is added back" '         [ -f "$uh/.claude/agents/analyst.md" ] && up_has "$o" "added: .claude/agents/analyst.md"'

# an existing backup is never overwritten (same second)
mkdir "$tmp/dshim"; printf '#!/bin/sh\necho 20200101-000000\n' > "$tmp/dshim/date"; chmod +x "$tmp/dshim/date"
rm -rf "$uh/.claude/backups"; printf 'old one\n' > "$uh/.claude/agents/scout.md"
o=$(PATH="$tmp/dshim:$PATH" up_inst --update); printf 'old two\n' > "$uh/.claude/agents/scout.md"
o=$(PATH="$tmp/dshim:$PATH" up_inst --update)
up_case "update: same-second run keeps the first backup"   [ "$(cat "$uh/.claude/backups/scaffold-20200101-000000/agents/scout.md")" = "old one" ]
up_case "update: same-second run writes a second folder"   [ "$(cat "$uh"/.claude/backups/scaffold-20200101-000000-2/agents/scout.md)" = "old two" ]

# a symlink to a file identical to the kit copy counts as the same
uh="$tmp/uh11"; mkdir "$uh"; up_inst > /dev/null
cp "$ko/agents/analyst.md" "$tmp/same-analyst.md"; rm "$uh/.claude/agents/analyst.md"; ln -s "$tmp/same-analyst.md" "$uh/.claude/agents/analyst.md"
o=$(up_inst --check); rc=$?
upx "symlink: an identical target counts as same in --check" '[ "$rc" = 0 ] && up_has "$o" "same: .claude/agents/analyst.md"'
o=$(up_inst --update)
upx "symlink: an identical target is left alone by --update" '[ -L "$uh/.claude/agents/analyst.md" ] && up_not "$o" "analyst.md" && [ ! -e "$uh/.claude/backups" ]'

# a folder that is a symlink: --update does not write through it, --check lists the files as skipped
uh="$tmp/uh6"; mkdir "$uh"; up_inst > /dev/null
mv "$uh/.claude/agents" "$tmp/realagents"; ln -s "$tmp/realagents" "$uh/.claude/agents"
printf 'mine\n' > "$tmp/realagents/scout.md"; rm "$tmp/realagents/analyst.md"
before="$(up_snap)"; o=$(up_inst --check); rc=$?; after="$(up_snap)"
up_case "folder symlink: --check lists the files as skipped" up_has "$o" "skipped: .claude/agents/scout.md (folder is a symlink)"
upx "folder symlink: --check does not count them as differing or missing" 'up_has "$o" "0 missing, 0 differ from the kit copy, 6 skipped (folder is a symlink)" && [ "$rc" = 0 ]'
up_case "folder symlink: --check changes nothing"          [ "$before" = "$after" ]
o=$(up_inst --update); rc=$?
upx "folder symlink: --update skips and names the file" '[ "$rc" = 0 ] && up_has "$o" "skip (folder is a symlink): .claude/agents/scout.md" && up_has "$o" "6 skipped (folder is a symlink)"'
upx "folder symlink: the link target is untouched" '[ "$(cat "$tmp/realagents/scout.md")" = "mine" ] && [ ! -e "$tmp/realagents/analyst.md" ] && [ ! -e "$uh/.claude/backups" ]'

# backups is a symlink or a file: stop before changing anything
uh="$tmp/uh7"; mkdir "$uh"; up_inst > /dev/null; mkdir "$tmp/realbk"
ln -s "$tmp/realbk" "$uh/.claude/backups"; printf 'mine\n' > "$uh/.claude/agents/scout.md"; rm "$uh/.claude/agents/analyst.md"
before="$(up_snap)"; o=$(up_inst --update); rc=$?; after="$(up_snap)"
upx "backups symlink: --update exits 1 with a clear line" '[ "$rc" = 1 ] && up_has "$o" "backups is a symlink or not a folder"'
upx "backups symlink: nothing changed, nothing in the target" '[ "$before" = "$after" ] && up_one "$tmp/realbk" 0'
rm "$uh/.claude/backups"; printf 'x\n' > "$uh/.claude/backups"
o=$(up_inst --update); rc=$?
upx "backups file: --update exits 1 and keeps your files" '[ "$rc" = 1 ] && [ "$(cat "$uh/.claude/agents/scout.md")" = "mine" ] && [ ! -e "$uh/.claude/agents/analyst.md" ]'

# a destination that is a folder
uh="$tmp/uh5"; mkdir "$uh"; up_inst > /dev/null
rm "$uh/.claude/agents/scout.md"; mkdir "$uh/.claude/agents/scout.md"
before="$(up_snap)"; o=$(up_inst --check); rc=$?; after="$(up_snap)"
upx "dir destination: --check says not a regular file, exit 1" '[ "$rc" = 1 ] && up_has "$o" "not a regular file: .claude/agents/scout.md"'
upx "dir destination: own count, no differs, no --update hint" 'up_has "$o" "12 same, 0 missing, 0 differ from the kit copy, 1 not a regular file" && up_not "$o" "differs:" && up_not "$o" "install.sh --update"'
up_case "dir destination: says it needs fixing by hand"   up_has "$o" "Needs fixing by hand"
up_case "dir destination: --check changes nothing"        [ "$before" = "$after" ]
printf 'changed\n' > "$uh/.claude/agents/reviewer.md"
o=$(up_inst --check)
upx "dir destination: another file that differs still gets the --update hint" 'up_has "$o" "1 differ from the kit copy, 1 not a regular file" && up_has "$o" "install.sh --update"'
o=$(up_inst --update); rc=$?
upx "dir destination: --update skips it and exits 0" ' [ "$rc" = 0 ] && [ -d "$uh/.claude/agents/scout.md" ] && up_has "$o" "skip (not a regular file): .claude/agents/scout.md"'

# a failure halfway: say which file, where your copy is, no empty backup folder, exit 1
if [ "$(id -u)" != 0 ]; then
  uh="$tmp/uh8"; mkdir "$uh"; up_inst > /dev/null
  printf 'mine\n' > "$uh/.claude/agents/scout.md"; chmod 555 "$uh/.claude/agents"
  o=$(up_inst --update); rc=$?; chmod 755 "$uh/.claude/agents"
  up_case "failure: read-only agents folder exits 1"       [ "$rc" = 1 ]
  upx "failure: names the file and where your copy is" 'up_has "$o" "could not move .claude/agents/scout.md" && up_has "$o" "Your copy is still at .claude/agents/scout.md" && up_has "$o" "Stopped early"'
  upx "failure: your copy is untouched, no empty backup folder" '[ "$(cat "$uh/.claude/agents/scout.md")" = "mine" ] && up_one "$uh/.claude/backups" 0'
fi
uh="$tmp/uh9"; mkdir "$uh"; up_inst > /dev/null
printf 'mine\n' > "$uh/.claude/agents/scout.md"
mkdir "$tmp/cpshim"; printf '#!/bin/sh\nexit 1\n' > "$tmp/cpshim/cp"; chmod +x "$tmp/cpshim/cp"
o=$(PATH="$tmp/cpshim:$PATH" up_inst --update); rc=$?
upx "failure: a failed copy exits 1 and says your copy is back" '[ "$rc" = 1 ] && up_has "$o" "could not copy the kit file to .claude/agents/scout.md" && up_has "$o" "Your copy is back at .claude/agents/scout.md"'
upx "failure: a failed copy leaves your file and no backup folder" '[ "$(cat "$uh/.claude/agents/scout.md")" = "mine" ] && up_one "$uh/.claude/backups" 0'

# an interrupted update: your copy is in the backup, the kit file is gone. The next --update restores it and keeps the backup.
uh="$tmp/uh10"; mkdir "$uh"; up_inst > /dev/null
mkdir -p "$uh/.claude/backups/scaffold-20200101-000000/agents"; printf 'mine\n' > "$uh/.claude/backups/scaffold-20200101-000000/agents/scout.md"
rm "$uh/.claude/agents/scout.md"
o=$(up_inst --update); rc=$?
upx "interrupted: the next --update restores the kit file" '[ "$rc" = 0 ] && cmp -s "$ko/agents/scout.md" "$uh/.claude/agents/scout.md" && up_has "$o" "added: .claude/agents/scout.md"'
upx "interrupted: the backup still holds your copy, no second folder" '[ "$(cat "$uh/.claude/backups/scaffold-20200101-000000/agents/scout.md")" = "mine" ] && up_one "$uh/.claude/backups" 1'

# --check
uh="$tmp/uh2"; mkdir "$uh"
o=$(up_inst --check); rc=$?
up_case "check: empty HOME exits 1"                        [ "$rc" = 1 ]
up_case "check: empty HOME creates nothing"                [ ! -e "$uh/.claude" ]
upx "check: missing-only suggests install.sh, not --update" 'up_has "$o" "missing: .claude/agents/scout.md" && up_has "$o" "install.sh" && up_not "$o" "--update"'
up_inst > /dev/null; printf '{"mine":true}\n' > "$uh/.claude/settings.json"; up_inst > /dev/null
o=$(up_inst --check); rc=$?
up_case "check: identical install exits 0"                 [ "$rc" = 0 ]
upx "check: identical install prints same lines" '      up_has "$o" "same: .claude/agents/scout.md" && up_not "$o" "differs:" && up_not "$o" "missing:"'
up_case "check: your own settings.json is listed as yours"  up_has "$o" "yours: .claude/settings.json"
printf 'changed\n' > "$uh/.claude/agents/scout.md"; rm "$uh/.claude/hooks/session-bloat-warn.sh"
before="$(up_snap)"; o=$(up_inst --check); rc=$?; after="$(up_snap)"
up_case "check: differing and missing files exit 1"        [ "$rc" = 1 ]
upx "check: prints differs and missing lines" '         up_has "$o" "differs: .claude/agents/scout.md" && up_has "$o" "missing: .claude/hooks/session-bloat-warn.sh"'
up_case "check: points to --update when something differs" up_has "$o" "install.sh --update"
up_case "check: changes nothing (listing and checksums)"   [ "$before" = "$after" ]

# --check summary numbers when files differ and are missing (scout.md differs, the hook is missing)
up_case "check: summary counts differ and missing files"   up_has "$o" "12 same, 1 missing, 1 differ from the kit copy. Nothing was changed."

# plain install closing text
uh="$tmp/uh3"; mkdir "$uh"; up_inst > /dev/null
o=$(up_inst); up_case "install: identical files are no reason to mention --update" up_not "$o" "--update"
printf 'mine\n' > "$uh/.claude/agents/scout.md"
o=$(up_inst); rc=$?
upx "install: still never overwrites" '[ "$(cat "$uh/.claude/agents/scout.md")" = "mine" ] && [ "$rc" = 0 ]'
upx "install: closing text counts files that differ and names both modes" 'up_has "$o" "1 of the skipped file(s) differ" && up_has "$o" "install.sh --check" && up_has "$o" "install.sh --update"'

# usage errors
uh="$tmp/uh4"; mkdir "$uh"
for a in "--update --check" "--check --uninstall" "--update --update" "--bogus" "--update extra"; do
  o=$(up_inst $a); rc=$?
  upx "usage: $a exits 2 and changes nothing" '[ "$rc" = 2 ] && [ ! -e "$uh/.claude" ]'
done
o=$(up_inst --help)
upx "usage: --help lists the new modes, no code" '      up_has "$o" "--update" && up_has "$o" "--check" && up_not "$o" "set -eu" && up_not "$o" "BASH_VERSION"'
upx "usage: --help names the backup folder and settings.json" ' up_has "$o" "scaffold-<date>-<time>" && up_has "$o" "settings.json is never touched"'

# --help reads as a usage text: all four options, the backup folder, no code
upx "usage: --help lists --help and --uninstall too" '  up_has "$o" "[--update | --check | --uninstall | --help]" && up_has "$o" "--uninstall:"'
upx "usage: --help stops at the end of the comment block" 'up_not "$o" "[ -n" && up_not "$o" "exec bash"'

# Plain install and --update treat a settings.scaffold.json that is a folder or a symlink the same way: leave it alone and say so.
uh="$tmp/sc1"; rm -rf "$uh"; mkdir -p "$uh/.claude"; printf '{"mine":true}\n' > "$uh/.claude/settings.json"; mkdir "$uh/.claude/settings.scaffold.json"
o=$(up_inst); rc=$?
upx "install: a folder where settings.scaffold.json goes is left alone" '[ "$rc" = 0 ] && [ -d "$uh/.claude/settings.scaffold.json" ] && [ -z "$(ls -A "$uh/.claude/settings.scaffold.json")" ]'
upx "install: says it skipped it, and does not claim to have saved the settings" 'up_has "$o" "skip (not a regular file): .claude/settings.scaffold.json" && up_not "$o" "kit settings saved as" && up_has "$o" "were not saved"'
uh="$tmp/sc2"; rm -rf "$uh"; mkdir -p "$uh/.claude"; printf '{"mine":true}\n' > "$uh/.claude/settings.json"; printf 'keep\n' > "$tmp/sc2-target"; ln -s "$tmp/sc2-target" "$uh/.claude/settings.scaffold.json"
o=$(up_inst); rc=$?
upx "install: a symlink where settings.scaffold.json goes is not written through" '[ "$rc" = 0 ] && [ "$(cat "$tmp/sc2-target")" = keep ] && [ -L "$uh/.claude/settings.scaffold.json" ] && up_has "$o" "skip (not a regular file): .claude/settings.scaffold.json"'
o=$(up_inst --update); rc=$?
upx "update: the same symlink is skipped there too" '   [ "$rc" = 0 ] && [ "$(cat "$tmp/sc2-target")" = keep ] && [ -L "$uh/.claude/settings.scaffold.json" ] && up_has "$o" "skip (not a regular file): .claude/settings.scaffold.json"'
uh="$tmp/sc3"; rm -rf "$uh"; mkdir -p "$uh/.claude"; ln -s "$tmp/nowhere.json" "$uh/.claude/settings.json"
o=$(up_inst); rc=$?
upx "install: a dangling symlink as settings.json counts as your settings, nothing is written through it" '[ "$rc" = 0 ] && [ ! -e "$tmp/nowhere.json" ] && [ -L "$uh/.claude/settings.json" ] && [ -f "$uh/.claude/settings.scaffold.json" ]'
# A run that is killed half way still shows where the old copies went: the folder is named before the first move.
uh="$tmp/sc4"; rm -rf "$uh"; mkdir -p "$uh"; up_inst > /dev/null; printf 'mine\n' > "$uh/.claude/agents/scout.md"
o=$(up_inst --update)
up_case "update: names the backup folder before the first file is moved" [ "$(printf '%s\n' "$o" | grep -n 'Old copies of changed files go to' | cut -d: -f1)" -lt "$(printf '%s\n' "$o" | grep -n '^updated: .claude/agents/scout.md' | cut -d: -f1)" ]
up_case "update: names it once per run, not per file"     [ "$(printf '%s\n' "$o" | grep -c 'Old copies of changed files go to')" = 1 ]
uh="$tmp/sc5"; rm -rf "$uh"; mkdir -p "$uh"; up_inst > /dev/null; o=$(up_inst --update)
up_case "update: no changed file, no backup line"          up_not "$o" "Old copies of changed files go to"

# HOME with a newline: refuse in every mode, nothing written
uh="$tmp/nl"$'\n'"home"; mkdir "$uh"
before="$(find "$tmp" -maxdepth 2 | sort)"
for a in "" --update --check --uninstall; do
  o=$(up_inst $a); rc=$?
  upx "newline: HOME with a newline exits 1 (${a:-install})" '[ "$rc" = 1 ] && up_has "$o" "contains a newline" && [ ! -e "$uh/.claude" ]'
done
up_case "newline: nothing stray was written"               [ "$before" = "$(find "$tmp" -maxdepth 2 | sort)" ]

# HOME with a space
uh="$tmp/my home"; mkdir "$uh"
# Everything in $tmp outside the HOME folder, with sizes and times: a stray write anywhere else (a path cut at the space, $tmp/home, $tmp itself) shows up.
sp_snap() { find "$tmp" -path "$uh" -prune -o -print | sort; find "$tmp" -path "$uh" -prune -o -type f -exec cksum {} + | sort; }
sp_before=$(sp_snap)
o=$(up_inst --update); rc=$?
printf 'x\n' > "$uh/.claude/agents/scout.md"; o=$(up_inst --update)
upx "space: update works and backs up inside HOME" '    [ "$rc" = 0 ] && [ "$(cat "$uh"/.claude/backups/scaffold-*/agents/scout.md)" = "x" ]'
o=$(up_inst --check); rc=$?
up_case "space: check exits 0 after update"                [ "$rc" = 0 ]
upx "space: nothing was written next to the HOME folder" '[ ! -e "$tmp/my" ] && [ ! -e "$tmp/.claude" ] && [ "$sp_before" = "$(sp_snap)" ]'

# --- approval label: with CI_APPROVAL_LABEL set, gate.sh wants that label on a green PR, added after the head was pushed.
# The push time comes from the repository activity feed, the label time from the PR's issue events. ci-green.sh ignores the variable.
ap_pr() { printf '{"state":"OPEN","headRefOid":"aaaaaaaaaaaa","headRefName":"feat/x","isCrossRepository":%s,"mergeStateStatus":"CLEAN","labels":[%s],"statusCheckRollup":[%s]}' "${2:-false}" "$1" "$good"; }
ap_lab='{"name":"approved"}'
ap_ev() { printf '[{"event":"labeled","created_at":"%s","label":{"name":"%s"}}]' "$1" "${2:-approved}"; }
ap_push() { printf '[{"after":"%s","ref":"%s","timestamp":"%s","activity_type":"push"}]' "${2:-aaaaaaaaaaaa}" "${3:-refs/heads/feat/x}" "$1"; }
ap_case() { # <description> <want exit> <want verdict> <want approval state, - for none> <want gh calls> <gh answer>...
  local what=$1 we=$2 wv=$3 ws=$4 wn=$5 g v s n i=0 a; shift 5
  FAKE="$tmp/case"; export FAKE; rm -rf "$FAKE"; mkdir "$FAKE"
  for a in "$@"; do i=$((i + 1)); printf '%s' "$a" > "$FAKE/$i"; done
  ap_out=$(bash "$S/gate.sh" "${APPR:-1}" ${SHA+"$SHA"} 2>/dev/null); g=$?
  n=$(cat "$FAKE/n" 2>/dev/null || echo 0)
  v=$(jq -r .verdict <<<"$ap_out" 2>/dev/null); s=$(jq -r '.approval.state // "-"' <<<"$ap_out" 2>/dev/null)
  count=$((count + 1))
  if [ "$g" = "$we" ] && [ "$v" = "$wv" ] && [ "$s" = "$ws" ] && [ "$n" = "$wn" ]; then echo "ok    $what"
  else failed=$((failed + 1)); echo "FAIL  $what: exit $g (want $we), verdict $v (want $wv), approval $s (want $ws), gh calls $n (want $wn): $ap_out"; fi
}
export CI_APPROVAL_LABEL=approved
ap_case "approval: label added after the push is approved"        0 GREEN approved 3 "$(ap_pr "$ap_lab")" "$(ap_ev 2026-01-02T10:05:00Z)" "$(ap_push 2026-01-02T10:00:00Z)"
count=$((count + 1)); if [ "$(jq -r '.approval.label + " " + .approval.labeled_at + " " + .approval.pushed_at' <<<"$ap_out")" = "approved 2026-01-02T10:05:00Z 2026-01-02T10:00:00Z" ]; then echo "ok    approval: the JSON names the label and both times"; else failed=$((failed + 1)); echo "FAIL  approval: the JSON names the label and both times: $ap_out"; fi
count=$((count + 1)); a2=$(sed -n 2p "$FAKE/args"); a3=$(sed -n 3p "$FAKE/args")
if [[ "$a2" == "api -X GET "* && "$a2" == *"issues/1/events"* && "$a2" == *"--paginate"* && "$a2" == *"per_page=100"* ]]; then echo "ok    approval: the events call is a GET, paginated, 100 a page"; else failed=$((failed + 1)); echo "FAIL  approval: events call arguments: $a2"; fi
count=$((count + 1))
if [[ "$a3" == "api -X GET "* && "$a3" == *"/activity"* && "$a3" == *"ref=refs/heads/feat/x"* && "$a3" == *"per_page=100"* ]]; then echo "ok    approval: the activity call is a GET and filters on the branch ref"; else failed=$((failed + 1)); echo "FAIL  approval: activity call arguments: $a3"; fi
ap_case "approval: label missing is NOT_APPROVED, no extra gh call" 1 NOT_APPROVED missing 1 "$(ap_pr '{"name":"other"}')"
ap_case "approval: no labels at all is NOT_APPROVED"              1 NOT_APPROVED missing 1 "$(ap_pr "")"
ap_case "approval: label older than the head is stale"            1 NOT_APPROVED stale 3 "$(ap_pr "$ap_lab")" "$(ap_ev 2026-01-02T10:05:00Z)" "$(ap_push 2026-01-02T10:10:00Z)"
ap_case "approval: label in the same second as the push is stale" 1 NOT_APPROVED stale 3 "$(ap_pr "$ap_lab")" "$(ap_ev 2026-01-02T10:05:00Z)" "$(ap_push 2026-01-02T10:05:00Z)"
ap_case "approval: label given again after the push is approved"  0 GREEN approved 3 "$(ap_pr "$ap_lab")" "$(ap_ev 2026-01-02T10:05:00Z | sed 's/}]$/},{"event":"labeled","created_at":"2026-01-02T10:20:00Z","label":{"name":"approved"}}]/')" "$(ap_push 2026-01-02T10:10:00Z)"
ap_case "approval: the latest push of the head sha counts"        1 NOT_APPROVED stale 3 "$(ap_pr "$ap_lab")" "$(ap_ev 2026-01-02T10:05:00Z)" "$(ap_push 2026-01-02T10:10:00Z | sed 's/^\[/[{"after":"aaaaaaaaaaaa","ref":"refs\/heads\/feat\/x","timestamp":"2026-01-02T09:00:00Z"},/')"
ap_case "approval: events on several pages are all read"          0 GREEN approved 3 "$(ap_pr "$ap_lab")" "$(ap_ev 2026-01-01T08:00:00Z other)$(ap_ev 2026-01-02T10:05:00Z)" "$(ap_push 2026-01-02T10:00:00Z)"
ap_case "approval: an event for another label does not count"     1 NOT_APPROVED unknown 3 "$(ap_pr "$ap_lab")" "$(ap_ev 2026-01-02T10:05:00Z other)" "$(ap_push 2026-01-02T10:00:00Z)"
ap_case "approval: no label event at all fails closed"            1 NOT_APPROVED unknown 3 "$(ap_pr "$ap_lab")" "[]" "$(ap_push 2026-01-02T10:00:00Z)"
ap_case "approval: no push of this head fails closed"             1 NOT_APPROVED unknown 3 "$(ap_pr "$ap_lab")" "$(ap_ev 2026-01-02T10:05:00Z)" "$(ap_push 2026-01-02T10:00:00Z bbbbbbbbbbbb)"
ap_case "approval: a push to another branch does not count"       1 NOT_APPROVED unknown 3 "$(ap_pr "$ap_lab")" "$(ap_ev 2026-01-02T10:05:00Z)" "$(ap_push 2026-01-02T10:00:00Z aaaaaaaaaaaa refs/heads/other)"
ap_case "approval: an empty activity feed fails closed"           1 NOT_APPROVED unknown 3 "$(ap_pr "$ap_lab")" "$(ap_ev 2026-01-02T10:05:00Z)" "[]"
ap_case "approval: a PR from a fork fails closed"                 1 NOT_APPROVED unknown 3 "$(ap_pr "$ap_lab" true)" "$(ap_ev 2026-01-02T10:05:00Z)" "$(ap_push 2026-01-02T10:00:00Z)"
ap_case "approval: gh failing on the events call fails closed"    1 NOT_APPROVED unknown 3 "$(ap_pr "$ap_lab")" fail "$(ap_push 2026-01-02T10:00:00Z)"
ap_case "approval: gh failing on the activity call fails closed"  1 NOT_APPROVED unknown 3 "$(ap_pr "$ap_lab")" "$(ap_ev 2026-01-02T10:05:00Z)" fail
ap_case "approval: an error object instead of events fails closed" 1 NOT_APPROVED unknown 3 "$(ap_pr "$ap_lab")" '{"message":"Not Found"}' "$(ap_push 2026-01-02T10:00:00Z)"
ap_case "approval: text instead of JSON fails closed"             1 NOT_APPROVED unknown 3 "$(ap_pr "$ap_lab")" "not json" "not json"
# A busy PR: 100 activity entries with 2.4 KB of extra fields are about 240 KB, 15 KB each about 1.5 MB. One command line
# argument is capped at 128 KB on Linux (and a whole command line at about 1 MB on macOS), so the feeds must not travel as arguments.
ap_big() { local pad i; pad=$(head -c "$1" /dev/zero | tr '\0' x); printf '['; for i in $(seq 1 99); do printf '{"after":"cccccccccccc","ref":"refs/heads/feat/x","timestamp":"2026-01-01T09:00:00Z","pad":"%s"},' "$pad"; done; printf '{"after":"aaaaaaaaaaaa","ref":"refs/heads/feat/x","timestamp":"%s","pad":"%s"}]' "$2" "$pad"; }
ap_case "approval: a 240 KB activity feed is read, label newer is approved" 0 GREEN approved 3 "$(ap_pr "$ap_lab")" "$(ap_ev 2026-01-02T10:05:00Z)" "$(ap_big 2400 2026-01-02T10:00:00Z)"
ap_case "approval: a 240 KB activity feed is read, label older is stale"    1 NOT_APPROVED stale 3 "$(ap_pr "$ap_lab")" "$(ap_ev 2026-01-02T10:05:00Z)" "$(ap_big 2400 2026-01-02T10:10:00Z)"
ap_case "approval: a 1.5 MB activity feed is read, label newer is approved" 0 GREEN approved 3 "$(ap_pr "$ap_lab")" "$(ap_ev 2026-01-02T10:05:00Z)" "$(ap_big 15000 2026-01-02T10:00:00Z)"
ap_case "approval: a 1.5 MB event list is read, label older is stale"       1 NOT_APPROVED stale 3 "$(ap_pr "$ap_lab")" "$(ap_big 15000 2026-01-02T10:05:00Z | sed 's/"after":"[a-c]*"/"event":"labeled","label":{"name":"approved"}/g; s/"timestamp"/"created_at"/g')" "$(ap_push 2026-01-02T10:10:00Z)"
count=$((count + 1)); if [ -z "$(find "${TMPDIR:-/tmp}" -maxdepth 1 -name 'gate.*' 2>/dev/null)" ]; then echo "ok    approval: no temporary files are left behind"; else failed=$((failed + 1)); echo "FAIL  approval: temporary files left in ${TMPDIR:-/tmp}"; fi
ap_case "approval: an unlabeled event after the labeled one, label absent, is missing" 1 NOT_APPROVED missing 1 "$(ap_pr '{"name":"other"}')" "$(ap_ev 2026-01-02T10:05:00Z | sed 's/}]$/},{"event":"unlabeled","created_at":"2026-01-02T10:08:00Z","label":{"name":"approved"}}]/')" "$(ap_push 2026-01-02T10:00:00Z)"
ap_case "approval: an unlabeled event and another label's labeled and unlabeled events do not make the label newer" 1 NOT_APPROVED stale 3 "$(ap_pr "$ap_lab")" "$(ap_ev 2026-01-02T10:05:00Z | sed 's/}]$/},{"event":"unlabeled","created_at":"2026-01-02T10:20:00Z","label":{"name":"approved"}},{"event":"unlabeled","created_at":"2026-01-02T10:30:00Z","label":{"name":"other"}},{"event":"labeled","created_at":"2026-01-02T10:31:00Z","label":{"name":"other"}}]/')" "$(ap_push 2026-01-02T10:10:00Z)"
ap_case "approval: another label added last does not make the label newer" 1 NOT_APPROVED stale 3 "$(ap_pr "$ap_lab")" "$(ap_ev 2026-01-02T10:05:00Z | sed 's/}]$/},{"event":"labeled","created_at":"2026-01-02T10:30:00Z","label":{"name":"other"}}]/')" "$(ap_push 2026-01-02T10:10:00Z)"
ap_case "approval: a time that does not parse fails closed"       1 NOT_APPROVED unknown 3 "$(ap_pr "$ap_lab")" "$(ap_ev yesterday)" "$(ap_push 2026-01-02T10:00:00Z)"
ap_case "approval: red CI stays RED, no extra gh call"            1 RED - 1 "$(ap_pr "$ap_lab" | sed 's/"conclusion":"SUCCESS"/"conclusion":"FAILURE"/')"
ap_case "approval: pending CI stays pending, no extra gh call"    3 PENDING - 1 "$(ap_pr "$ap_lab" | sed 's/"conclusion":"SUCCESS"/"conclusion":""/; s/"status":"COMPLETED"/"status":"IN_PROGRESS"/')"
SHA=bbbbbbb ap_case "approval: another head than expected is HEAD_MOVED" 1 HEAD_MOVED - 1 "$(ap_pr "$ap_lab")"
CI_APPROVAL_LABEL="ok to merge" ap_case "approval: a label name with spaces works" 0 GREEN approved 3 "$(ap_pr '{"name":"ok to merge"}')" "$(ap_ev 2026-01-02T10:05:00Z "ok to merge")" "$(ap_push 2026-01-02T10:00:00Z)"
CI_APPROVAL_LABEL='a"b' ap_case "approval: a quote in the label name is no problem" 0 GREEN approved 3 "$(ap_pr '{"name":"a\"b"}')" "$(ap_ev 2026-01-02T10:05:00Z 'a\"b')" "$(ap_push 2026-01-02T10:00:00Z)"
# Set but empty is a usage error: one line on stderr, nothing on stdout, no gh call.
count=$((count + 1)); FAKE="$tmp/case"; export FAKE; rm -rf "$FAKE"; mkdir "$FAKE"; printf '%s' "$(ap_pr "")" > "$FAKE/1"
o=$(CI_APPROVAL_LABEL="" bash "$S/gate.sh" 1 2>"$tmp/err"); rc=$?
if [ "$rc" = 2 ] && [ -z "$o" ] && [ "$(wc -l < "$tmp/err" | tr -d ' ')" = 1 ] && grep -q 'CI_APPROVAL_LABEL is set but empty' "$tmp/err" && [ ! -e "$FAKE/n" ]; then echo "ok    approval: an empty variable is a usage error"; else failed=$((failed + 1)); echo "FAIL  approval: an empty variable: exit $rc, stdout '$o', stderr: $(cat "$tmp/err")"; fi
unset CI_APPROVAL_LABEL
ap_case "approval: variable unset, behaviour unchanged"           0 GREEN - 1 "$(ap_pr "")"
count=$((count + 1)); FAKE="$tmp/case"; export FAKE; rm -rf "$FAKE"; mkdir "$FAKE"; printf '%s' "$(ap_pr "")" > "$FAKE/1"
o=$(CI_APPROVAL_LABEL=approved bash "$S/ci-green.sh" 1 2>/dev/null); rc=$?
if [ "$rc" = 0 ] && [ "$(echo "$o" | cut -d' ' -f3)" = GREEN ]; then echo "ok    approval: ci-green.sh ignores the variable"; else failed=$((failed + 1)); echo "FAIL  approval: ci-green.sh ignores the variable: exit $rc, printed: $o"; fi

# --- skills: kit/skills/<name>/SKILL.md goes to ~/.claude/skills/<name>/SKILL.md in every install.sh mode
sk="$root/kit/skills"
uh="$tmp/sk1"; mkdir "$uh"
o=$(up_inst); rc=$?
upx "skills install: exits 0 and adds 14 files" '        [ "$rc" = 0 ] && up_has "$o" "14 file(s) added"'
upx "skills install: both skills are copied unchanged" '  up_same "$uh/.claude/skills/handoff/SKILL.md" "$sk/handoff/SKILL.md" && up_same "$uh/.claude/skills/pickup/SKILL.md" "$sk/pickup/SKILL.md"'
upx "skills install: names them in the closing text" '   up_has "$o" "added: .claude/skills/pickup/SKILL.md" && up_has "$o" "~/.claude/skills"'
printf 'my handoff\n' > "$uh/.claude/skills/handoff/SKILL.md"
o=$(up_inst)
upx "skills install: never overwrites an existing skill" '[ "$(cat "$uh/.claude/skills/handoff/SKILL.md")" = "my handoff" ] && up_has "$o" "skip (exists): .claude/skills/handoff/SKILL.md" && up_has "$o" "1 of the skipped file(s) differ"'
o=$(up_inst --check); rc=$?
upx "skills check: a changed skill is reported as differs" '[ "$rc" = 1 ] && up_has "$o" "differs: .claude/skills/handoff/SKILL.md" && up_has "$o" "same: .claude/skills/pickup/SKILL.md"'
rm -rf "$uh/.claude/skills/pickup"
o=$(up_inst --check)
up_case "skills check: a missing skill is reported as missing" up_has "$o" "missing: .claude/skills/pickup/SKILL.md"
o=$(up_inst --update); rc=$?
upx "skills update: changed skill is backed up under the same path" '[ "$(cat "$uh"/.claude/backups/scaffold-*/skills/handoff/SKILL.md)" = "my handoff" ] && up_same "$uh/.claude/skills/handoff/SKILL.md" "$sk/handoff/SKILL.md"'
upx "skills update: missing skill is added back" '        up_same "$uh/.claude/skills/pickup/SKILL.md" "$sk/pickup/SKILL.md" && up_has "$o" "added: .claude/skills/pickup/SKILL.md"'
o=$(up_inst --check); rc=$?
upx "skills check: all same after the update" '           [ "$rc" = 0 ] && up_not "$o" "differs:" && up_not "$o" "missing:"'
mkdir -p "$uh/.claude/skills/mine"; printf 'mine\n' > "$uh/.claude/skills/mine/SKILL.md"
printf 'changed\n' > "$uh/.claude/skills/pickup/SKILL.md"
o=$(up_inst --uninstall); rc=$?
upx "skills uninstall: removes the unchanged skill and its folder" '[ ! -e "$uh/.claude/skills/handoff" ] && up_has "$o" "removed: .claude/skills/handoff/SKILL.md"'
upx "skills uninstall: keeps a changed skill and says so" '[ "$(cat "$uh/.claude/skills/pickup/SKILL.md")" = changed ] && up_has "$o" "skills/pickup/SKILL.md"'
up_case "skills uninstall: leaves your own skill alone"        [ "$(cat "$uh/.claude/skills/mine/SKILL.md")" = mine ]
rm -rf "$uh/.claude/skills/mine" "$uh/.claude/skills/pickup"; o=$(up_inst --uninstall)
up_case "skills uninstall: no empty skills folder is left"     [ ! -e "$uh/.claude/skills" ]
uh="$tmp/sk2"; mkdir "$uh"; up_inst > /dev/null; o=$(up_inst --uninstall)
up_case "skills uninstall: a plain install leaves no file behind" [ -z "$(find "$uh/.claude" -type f)" ]
uh="$tmp/sk3"; mkdir "$uh"; up_inst > /dev/null; mkdir "$uh/.claude/skills/my-empty"; o=$(up_inst --uninstall)
upx "skills uninstall: an empty folder of your own stays, with the skills folder" '[ -d "$uh/.claude/skills/my-empty" ] && [ ! -e "$uh/.claude/skills/handoff" ] && [ ! -e "$uh/.claude/skills/pickup" ]'

vcase() { # <description> <condition, run with eval>
  count=$((count + 1)); if eval "$2"; then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1"; fi
}

# The version note: ~/.claude/scaffold-version.
kv="$(head -1 "$root/VERSION")"; kvs="$kv"
# The Linux runner copies the tree without .git: then the note holds the version alone.
[ "$(git -C "$root" rev-parse --show-toplevel 2>/dev/null)" = "$(cd "$root" && pwd -P)" ] && kvs="$kv $(git -C "$root" rev-parse --short HEAD)"
uh="$tmp/ver1"; mkdir "$uh"; up_inst > /dev/null
vcase "version: install writes ~/.claude/scaffold-version, one line, version and short SHA" '[ "$(cat "$uh/.claude/scaffold-version")" = "$kvs" ] && [ "$(wc -l < "$uh/.claude/scaffold-version" | tr -d '[:space:]')" = 1 ]'
echo "old 0.0.1" > "$uh/.claude/scaffold-version"; o=$(up_inst)
vcase "version: a plain install leaves an existing note alone" '[ "$(cat "$uh/.claude/scaffold-version")" = "old 0.0.1" ]'
vcase "version: the install output names the version" 'up_has "$o" "Kit version $kvs"'
o=$(up_inst --check)
vcase "version: --check prints the kit version and the installed one" 'up_has "$o" "kit version: $kvs" && up_has "$o" "installed:   old 0.0.1"'
snap=$(up_snap); up_inst --check > /dev/null
vcase "version: --check changes nothing" '[ "$(up_snap)" = "$snap" ]'
vcase "version: --check does not count the note as a difference" 'up_not "$o" "differ from the kit copy" || up_has "$o" "0 differ"'
o=$(up_inst --update)
vcase "version: --update rewrites the note" '[ "$(cat "$uh/.claude/scaffold-version")" = "$kvs" ] && up_has "$o" "Kit version $kvs"'
rm "$uh/.claude/scaffold-version"; o=$(up_inst --check)
vcase "version: --check says when nothing is recorded" 'up_has "$o" "installed:   not recorded"'
up_inst > /dev/null; echo "keep" > "$tmp/ver-target"; rm -f "$uh/.claude/scaffold-version"; ln -s "$tmp/ver-target" "$uh/.claude/scaffold-version"; up_inst --update > /dev/null
vcase "version: a symlink in its place is not written through" '[ "$(cat "$tmp/ver-target")" = keep ]'
rm -f "$uh/.claude/scaffold-version"; up_inst --update > /dev/null; o=$(up_inst --uninstall)
vcase "version: --uninstall removes the note" '[ ! -e "$uh/.claude/scaffold-version" ] && up_has "$o" "removed: .claude/scaffold-version"'
# A kit folder that is no git checkout, and one without a VERSION file: the version alone, or unknown. Neither fails.
kc2="$tmp/kitcopy2"; rm -rf "$kc2"; mkdir -p "$kc2"; cp -R "$root/install.sh" "$root/VERSION" "$root/kit" "$kc2/"
uh="$tmp/ver2"; mkdir "$uh"; HOME="$uh" bash "$kc2/install.sh" > /dev/null 2>&1; rc=$?
vcase "version: a kit that is not a git checkout writes the version alone" '[ "$rc" = 0 ] && [ "$(cat "$uh/.claude/scaffold-version")" = "$kv" ]'
rm "$kc2/VERSION"; uh="$tmp/ver3"; mkdir "$uh"; HOME="$uh" bash "$kc2/install.sh" > /dev/null 2>&1; rc=$?
vcase "version: a kit without VERSION writes unknown and still installs" '[ "$rc" = 0 ] && [ "$(cat "$uh/.claude/scaffold-version")" = unknown ]'

# the skill files themselves
for s in "$sk"/*/SKILL.md; do
  n=$(basename "$(dirname "$s")"); body=$(awk 'f >= 2 { print } /^---$/ { f++ }' "$s")
  upx "skill $n: front matter opens the file with name and description" '[ "$(sed -n 1p "$s")" = "---" ] && [ "$(sed -n 2p "$s")" = "name: $n" ] && sed -n 3p "$s" | grep -q '\''^description: .\{40,\}'\'''
  up_case "skill $n: description is under 1,536 characters"    [ "$(sed -n 3p "$s" | wc -c)" -lt 1536 ]
  up_case "skill $n: front matter closes before the text"      [ "$(sed -n 4p "$s")" = "---" ]
  up_case "skill $n: instructions stay under 320 words"        [ "$(printf '%s\n' "$body" | wc -w | tr -d ' ')" -lt 320 ]
  up_case "skill $n: no bold and no shouting words"            [ -z "$(grep -E '\*\*|\b(MUST|NEVER|ALWAYS|IMPORTANT|CRITICAL)\b' "$s")" ]
  up_case "skill $n: says how it relates to the run handoff file" grep -q 'briefing' "$s"
done
upx "skill handoff: quotes the test question and names Emmz" 'grep -qF '\''could a fresh session, with none of this conversation, pick this up correctly from the repo alone?'\'' "$sk/handoff/SKILL.md" && grep -q '\''Emmz'\'' "$sk/handoff/SKILL.md"'
upx "skill handoff: fills in the Review starts line of an unfilled run handoff file" 'grep -q '\''Review starts'\'' "$sk/handoff/SKILL.md" && grep -q '\''how long CI usually takes'\'' "$sk/handoff/SKILL.md" && grep -q "angle-bracket placeholder" "$sk/handoff/SKILL.md" && grep -q '\''Usual CI time'\'' "$sk/handoff/SKILL.md" && grep -q '\''in parallel'\'' "$sk/handoff/SKILL.md" && grep -q '\''after CI is green'\'' "$sk/handoff/SKILL.md"'
up_case "skill handoff: does not commit by itself"            grep -q 'Do not commit, stash, revert or push' "$sk/handoff/SKILL.md"
up_case "skill pickup: waits for the user before building"     grep -q 'Do not build' "$sk/pickup/SKILL.md"
for n in pickup handoff; do
  up_case "skill $n: looks for .claude/PROGRESS.md, then PROGRESS.md at the root" grep -q '`.claude/PROGRESS.md`, else `PROGRESS.md` at the repo root' "$sk/$n/SKILL.md"
  up_case "skill $n: with both logs it follows CLAUDE.md or AGENTS.md and mentions the other" grep -q 'CLAUDE.md` or `AGENTS.md` names, else `.claude/PROGRESS.md`, and mention the other' "$sk/$n/SKILL.md"
done
up_case "skill pickup: says what it does with no log at all"   grep -q 'With no log, say so and report from git alone' "$sk/pickup/SKILL.md"
up_case "skill handoff: with no log it creates .claude/PROGRESS.md in the template's shape" grep -q 'With no log, create `.claude/PROGRESS.md` in the shape of the template' "$sk/handoff/SKILL.md"
up_case "template CLAUDE.md: the stop and ask line allows a log at the repo root" grep -q 'or `PROGRESS.md` at the repo root if this repo keeps it there' "$root/template/CLAUDE.md"

# the templates that go with them
upx "template progress log: Notes section, dated, newest last, ending in Next" 'grep -q '\''^## Notes'\'' "$root/template/.claude/PROGRESS.md" && grep -q '\''newest last'\'' "$root/template/.claude/PROGRESS.md" && grep -q '\''^Next: '\'' "$root/template/.claude/PROGRESS.md" && grep -q '\''prune old notes'\'' "$root/template/.claude/PROGRESS.md"'
sa=$(awk '/^## Stop and ask/ { f = 1; next } /^## / { f = 0 } f && NF' "$root/template/CLAUDE.md")
upx "template CLAUDE.md: stop and ask is at most two lines" '[ -n "$sa" ] && [ "$(printf '\''%s\n'\'' "$sa" | wc -l | tr -d '\'' '\'')" -le 2 ]'
upx "template CLAUDE.md: stop and ask names the three cases and the way" 'up_has "$sa" "accepted ADR" && up_has "$sa" "cannot be undone" && up_has "$sa" "Blocked / needs the owner" && up_has "$sa" "end the turn" && up_has "$sa" "helper agent reports the question to whoever started it and leaves the log alone"'
up_case "implementer: stop and ask in one line for builders"  [ "$(grep -c 'accepted ADR.*report the question to the coordinator and stop' "$root/kit/agents/implementer.md")" = 1 ]
up_case "implementer: a CLAUDE.md log rule is for the main session"  grep -q 'that is for the main session: you report it and leave the log alone' "$root/kit/agents/implementer.md"
up_case "builder rules: a question goes to the coordinator, the log is left alone" grep -q 'report it to the coordinator and stop.*leave the log alone' "$root/template-run/.claude/builder-rules.md"
upx "run handoff: a Review starts line, parallel by default, with the tradeoff and the same merge rule" 'grep -q '\''^- Review starts: in parallel with CI'\'' "$root/template-run/.claude/handoff.md" && grep -q '\''wasted review when CI goes red'\'' "$root/template-run/.claude/handoff.md" && grep -q '\''The merge rule is the same either way'\'' "$root/template-run/.claude/handoff.md"'
up_case "run handoff: the reviewer is no longer tied to a green gate" [ -z "$(grep 'after the gate is green' "$root/template-run/.claude/handoff.md" "$root/docs/run-kit.md")" ]
up_case "builder rules: the coordinator decides when the review starts" grep -q 'Review starts line' "$root/template-run/.claude/builder-rules.md"
up_case "run handoff: merge section names CI_APPROVAL_LABEL"   grep -q 'CI_APPROVAL_LABEL' "$root/template-run/.claude/handoff.md"

# The approval label: who sets it, who never touches it, and how a stale one is renewed.
al_files=("$root/template-run/.claude/gate.sh" "$root/template-run/.claude/gate.conf" "$root/template-run/.claude/handoff.md" "$root/docs/reference.md" "$root/docs/run-kit.md")
up_case "approval label: gate.sh, gate.conf, handoff, reference and run-kit allow the owner or the coordinator to set it" each -F 'the coordinator sets it after the review passed on the current head' "${al_files[@]}"
upx "approval label: no file still calls it the owner's sign-off or says only the owner puts it on" '[ -z "$(grep -rniE "owner.s sign-off|The owner puts that label|have the owner put that label|owner only|only the owner" "$root/template-run" "$root/docs" "$root/README.md" | sed "s/<owner only, or[^>]*>//" | grep -iE "owner.s sign-off|The owner puts that label|have the owner put that label|owner only|only the owner")" ]'
up_case "approval label: builders and reviewers never add or remove it, in the builder rules, handoff, both reviewers, run-kit and troubleshooting" each -F 'never add or remove the approval label' "$root/template-run/.claude/builder-rules.md" "$root/template-run/.claude/handoff.md" "$root/kit/agents/reviewer.md" "$root/kit/agents/expert-reviewer.md" "$root/docs/run-kit.md" "$root/docs/troubleshooting.md"
up_case "approval label: the builder rules, handoff, both reviewers and run-kit say why, the same gh login as the coordinator" each -F 'same `gh` login as the coordinator, so the gate cannot tell who set it' "$root/template-run/.claude/builder-rules.md" "$root/template-run/.claude/handoff.md" "$root/kit/agents/reviewer.md" "$root/kit/agents/expert-reviewer.md" "$root/docs/run-kit.md"
up_case "approval label: a stale label is removed and added again, in the handoff, run-kit and troubleshooting" each -F 'makes no new label event' "$root/template-run/.claude/handoff.md" "$root/docs/run-kit.md" "$root/docs/troubleshooting.md"
upx "approval label: the two gh commands for a stale label are in the handoff, run-kit and troubleshooting" 'each "--remove-label" "$root/template-run/.claude/handoff.md" "$root/docs/run-kit.md" "$root/docs/troubleshooting.md" && each "--add-label" "$root/template-run/.claude/handoff.md" "$root/docs/run-kit.md" "$root/docs/troubleshooting.md"'
up_case "approval label: remove comes before add, on one line, in each of the three files" each '--remove-label.*--add-label' "$root/template-run/.claude/handoff.md" "$root/docs/run-kit.md" "$root/docs/troubleshooting.md"

up_case "run handoff and gate.sh: the gate runs from a detached worktree of the default branch" each 'the gate call that decides the merge runs from the default branch' "$root/template-run/.claude/handoff.md" "$root/template-run/.claude/gate.sh"
up_case "fresh builder rule: the same sentence in the handoff, the builder rules and run-kit" each -F 'After two review rounds in a row that end in "fix needed", the coordinator hands the next fix to a fresh builder' "$root/template-run/.claude/handoff.md" "$root/template-run/.claude/builder-rules.md" "$root/docs/run-kit.md"
upx "both reviewers: scratch folder first, HOME and TMPDIR inside it, read only for hostile changes" 'each '\''mktemp -d'\'' "$root/kit/agents/reviewer.md" "$root/kit/agents/expert-reviewer.md" && each '\''point `HOME` and `TMPDIR`'\'' "$root/kit/agents/reviewer.md" "$root/kit/agents/expert-reviewer.md" && each '\''author is not trusted'\'' "$root/kit/agents/reviewer.md" "$root/kit/agents/expert-reviewer.md"'
up_case "run handoff: a limited reviewer is made up for in a later round" grep -q 'make up for it in a later round before the merge' "$root/template-run/.claude/handoff.md"
upx "reviewer: runs the change in a scratch copy and marks executed or read only" 'grep -q '\''git archive'\'' "$root/kit/agents/reviewer.md" && grep -q '\''executed'\'' "$root/kit/agents/reviewer.md" && grep -q '\''read only'\'' "$root/kit/agents/reviewer.md"'

upx "both reviewers: every test run has a time limit and nothing the reviewer started is left running" 'each '\''Every test run gets a time limit'\'' "$root/kit/agents/reviewer.md" "$root/kit/agents/expert-reviewer.md" && each '\''no process you started is left running'\'' "$root/kit/agents/reviewer.md" "$root/kit/agents/expert-reviewer.md"'
upx "both reviewers: the no-network rule is about running the change, gh pr diff is fine, env prefix shown" 'each '\''This is about running the change'\'' "$root/kit/agents/reviewer.md" "$root/kit/agents/expert-reviewer.md" && each '\''env HOME="\$d/home" TMPDIR="\$d/tmp"'\'' "$root/kit/agents/reviewer.md" "$root/kit/agents/expert-reviewer.md"'
up_case "both reviewers: never edit, commit or push, or comment on the PR" each 'Never edit, commit or push in the checkout you were given, comment on the PR' "$root/kit/agents/reviewer.md" "$root/kit/agents/expert-reviewer.md"
up_case "both reviewers: the same limited-by-the-caller sentence" [ "$(grep -h -c 'If the prompt limits you (no test suite, the machine is busy), say so in the first line of your report' "$root/kit/agents/reviewer.md" "$root/kit/agents/expert-reviewer.md" | sort -u | tr -d '\n')" = 1 ]
up_case "reviewer: says what it skipped once" [ "$(grep -c 'what you skipped\|you skipped' "$root/kit/agents/reviewer.md")" = 1 ]
upx "expert-reviewer: model check is an allow list of Fable and Opus" 'grep -q '\''A Fable or an Opus model: go ahead'\'' "$root/kit/agents/expert-reviewer.md" && grep -q '\''Any other model (Haiku, Sonnet, anything else): don.t review'\'' "$root/kit/agents/expert-reviewer.md" && ! grep -q '\''A Haiku or Sonnet model'\'' "$root/kit/agents/expert-reviewer.md"'
up_case "expert-reviewer: the description is at most 150 words" [ "$(grep '^description:' "$root/kit/agents/expert-reviewer.md" | wc -w | tr -d ' ')" -le 150 ]
upx "gate worktree: the recipe lives in run-kit, the handoff and gate.sh point there" 'each '\''git worktree add --detach'\'' "$root/docs/run-kit.md" && ! grep -q '\''git worktree add --detach'\'' "$root/template-run/.claude/handoff.md" "$root/template-run/.claude/gate.sh" && each '\''The gate worktree'\'' "$root/template-run/.claude/handoff.md" "$root/template-run/.claude/gate.sh"'
upx "run-kit: the gate worktree covers a first PR and the gh repo context" 'grep -q '\''The first PR of a repo'\'' "$root/docs/run-kit.md" && grep -q '\''needs the repo'\'' "$root/docs/run-kit.md"'
upx "docs: ci-green keeps waiting while another check is pending, in run-kit, reference and troubleshooting" 'grep -q '\''does not run the grace clock while any other check'\'' "$root/docs/run-kit.md" && grep -q '\''keeps waiting while any other check on the head is still pending'\'' "$root/docs/reference.md" && grep -q '\''only gives up when no other check on the head is pending'\'' "$root/docs/troubleshooting.md"'
up_case "docs: CC_STATUS_USAGE=limits shows nothing on Enterprise" grep -q 'Enterprise sends no `rate_limits`' "$root/docs/reference.md"

# --- tests/lint-chains.sh: no case helper may be followed by && || or ; on its line. A chain after a helper counts only its first link.
lf="$tmp/lint.sh"
cat > "$lf" <<'F'
h() { count=$((count + 1)); "$@"; }
w() { h "$@"; }
h "a" [ 1 = 1 ] && [ 2 = 2 ]
h "b" [ 1 = 1 ]; count=$((count + 1))
h "c" [ 1 = 1 ] \
  && [ 2 = 2 ]
h "d" [ 1 = 1 ] &&
  [ 2 = 2 ]
w "e" [ 1 = 1 ] || true
  w "f" [ 1 = 1 ] && [ 2 = 2 ]
h "g" '[ 1 = 1 ] && [ 2 = 2 ]'
h "h" "$(echo a && echo b)" ; true
h "ok1" "[ 1 = 1 ] && [ 2 = 2 ]"
h "ok2" "$(echo a && echo b)"
h "ok3" [ 1 = 1 ]
for x in 1 2; do h "ok4 $x" [ 1 = 1 ]; done
if h "ok5" [ 1 = 1 ]; then echo yes; fi
echo a && h "ok6" [ 1 = 1 ]
h "ok7" [ 1 = 1 ] # && comment
F
bash "$root/tests/lint-chains.sh" "$lf" > "$tmp/lint.out" 2>&1; rc=$?
upx "lint-chains: flags a chain, a counter after a helper, a backslash continuation, a trailing && and ||, also behind a wrapper" '[ "$rc" = 1 ] && [ "$(cut -d: -f1 "$tmp/lint.out" | tr "\n" " ")" = "3 4 5 7 9 10 12 " ]'
sed -i.bak '/^h "[a-h]" /,/^h "h" /d' "$lf" 2>/dev/null; rm -f "$lf.bak"
bash "$root/tests/lint-chains.sh" "$lf" > "$tmp/lint.out" 2>&1; rc=$?
upx "lint-chains: passes quoted chains, helpers in loops and conditions, chains before a helper, a comment" '[ "$rc" = 0 ] && [ ! -s "$tmp/lint.out" ]'
bash "$root/tests/lint-chains.sh" > /dev/null 2>&1; rc=$?
up_case "lint-chains: no file argument exits 2" [ "$rc" = 2 ]
# Leading VAR=value words are skipped, and counters are found in any spelling: count=$((count+1)), ((count++)), (( count += 1 )).
cat > "$lf" <<'F'
p() { count=$((count+1)); "$@"; }
q() { ((count++)); "$@"; }
r() { (( count += 1 )); "$@"; }
s() { echo x; }
SHA=abc p "a" [ 1 = 1 ] && [ 2 = 2 ]
A=1 B="x y" C=$(echo z) q "b" [ 1 = 1 ] && [ 2 = 2 ]
CI_CHECK='x y' r "c" [ 1 = 1 ]; true
V=1 s "ok1" && true
V=1 p "ok2" [ 1 = 1 ]
V="$(echo a && echo b)" q "ok3" [ 1 = 1 ]
F
bash "$root/tests/lint-chains.sh" "$lf" > "$tmp/lint.out" 2>&1; rc=$?
upx "lint-chains: sees through leading VAR=value words and finds counters in every spelling" '[ "$rc" = 1 ] && [ "$(cut -d: -f1 "$tmp/lint.out" | tr "\n" " ")" = "5 6 7 " ]'
bash "$root/tests/lint-chains.sh" "$root/tests/run-tests.sh" > "$tmp/lint.out" 2>&1; rc=$?
upx "lint-chains: no case helper in this suite is followed by && || or ;" '[ "$rc" = 0 ] && [ ! -s "$tmp/lint.out" ]'
upx "upx: an empty or blank chain fails" '[ "$(failed=0; upx x "" | head -1)" = "FAIL  x" ] && [ "$(failed=0; upx x "   " | head -1)" = "FAIL  x" ] && [ "$(failed=0; upx x | head -1)" = "FAIL  x" ]'

# --- install.sh with an empty or unset HOME: a clear message and exit 1, nothing written. The cwd is a scratch folder, so a stray /.claude or ./.claude shows.
eh="$tmp/emptyhome"; rm -rf "$eh"; mkdir "$eh"
o=$(cd "$eh" && env HOME= bash "$root/install.sh" 2>&1); rc=$?
upx "install: an empty HOME exits 1 with a message and writes nothing" '[ "$rc" = 1 ] && up_has "$o" "HOME is empty or not set" && up_has "$o" "Nothing was changed" && [ -z "$(ls -A "$eh")" ] && [ ! -e /.claude ]'
for a in --update --check --uninstall; do
  o=$(cd "$eh" && env HOME= bash "$root/install.sh" $a 2>&1); rc=$?
  upx "install: an empty HOME exits 1 with $a" '[ "$rc" = 1 ] && up_has "$o" "HOME is empty or not set" && [ -z "$(ls -A "$eh")" ]'
done
o=$(cd "$eh" && env -u HOME bash "$root/install.sh" 2>&1); rc=$?
upx "install: an unset HOME exits 1 with the same message" '[ "$rc" = 1 ] && up_has "$o" "HOME is empty or not set" && [ -z "$(ls -A "$eh")" ]'
o=$(cd "$eh" && env HOME= bash "$root/install.sh" --help 2>&1); rc=$?
upx "install: --help still works with an empty HOME" '[ "$rc" = 0 ] && up_has "$o" "Usage: install.sh"'

# --- tests/check-docs.sh on made-up docs: a copy of the script in a scratch tree, so only the fixture is read.
cdx="$tmp/cdx"; rm -rf "$cdx"; mkdir -p "$cdx/tests" "$cdx/docs"; cp "$root/tests/check-docs.sh" "$cdx/tests/"
cd_run() { (cd "$cdx" && bash tests/check-docs.sh > "$cdx/out" 2>&1; echo $? > "$cdx/rc"); }
# The bold lead-in rule: what must be flagged (one line each, numbers are the lines of the bold line) and what must pass.
{ printf '# T\n\n'
  printf 'text\n**one** glued to text\n\n'
  printf -- '- item\n**two** glued to a list item\n\n'
  printf '1. item\n**three** glued to a numbered item\n\n'
  printf '> quote\n**four** glued to a quote\n\n'
  printf '| a | b |\n|---|---|\n| 1 | 2 |\n**five** glued to a table row\n\n'
  printf 'text  \n**ok1** after a hard break\n\n'
  printf 'text\\\n**ok2** after a backslash break\n\n'
  printf '<p align="center">\n**ok3** after an HTML tag line\n\n'
  printf '  <hr>\n**ok4** after an indented tag\n\n'
  printf 'Before the tag <br>\n**ok5** after text that ends in a tag\n\n'
  printf '## Heading\n**ok6** after a heading\n\n'
  printf 'text\n\n**ok7** after a blank line\n\n'
  printf 'text\n   \n**ok8** after a whitespace-only line\n\n'
  printf -- '---\n**ok9** after a rule\n\n'
  printf '%s\n' '```' 'code' '**ok10** inside a fence' '```' '**ok11** right after a fence'
} > "$cdx/README.md"
cd_run
upx "check-docs fixture: a bold line under text, a list item, a numbered item, a quote or a table row is flagged, nothing else" '[ "$(cat "$cdx/rc")" = 1 ] && [ "$(grep -c "bold lead-in glued" "$cdx/out")" = 5 ] && [ "$(grep "bold lead-in glued" "$cdx/out" | cut -d: -f2 | tr "\n" " ")" = "4 7 10 13 18 " ]'
{ printf '# T\n\nclean text\n\n**bold** after a blank line\n'; } > "$cdx/README.md"
cd_run
upx "check-docs fixture: clean docs pass with exit 0" '[ "$(cat "$cdx/rc")" = 0 ] && grep -q "^docs ok: 1 markdown files checked" "$cdx/out"'
{ printf '# T\n\nan %s dash\n\nan %s dash\n\nthis is crucial\n\n[gone](docs/nope.md) and [here](#t) and [bad](#nothing)\n\nsee `kit/missing.md`\n' "$(printf '\342\200\224')" "$(printf '\342\200\223')"; } > "$cdx/README.md"
cd_run
upx "check-docs fixture: dashes, a banned word, a broken link, a bad anchor and a missing path are reported with file and line" '[ "$(cat "$cdx/rc")" = 1 ] && [ "$(grep -c "em or en dash" "$cdx/out")" = 2 ] && grep -q "^README.md:7: banned word: crucial" "$cdx/out" && grep -q "^README.md:9: broken link: docs/nope.md" "$cdx/out" && grep -q "^README.md:9: no heading for anchor: #nothing" "$cdx/out" && grep -q "^README.md:11: path does not exist: kit/missing.md" "$cdx/out" && ! grep -q "#t" "$cdx/out"'
# Images: a missing file fails in README.md and docs (src and Markdown form), an existing one and a plain link do not.
{ printf '# T\n\n'; printf '<img src="docs/assets/gone.svg" alt="x">\n\n'; printf '![shot](gone.png)\n\n'; printf '<img src="here.svg" alt="x">\n\n'; printf '![ok](here.svg)\n'; } > "$cdx/README.md"
: > "$cdx/here.svg"
cd_run
upx "check-docs fixture: an image that points at a missing file fails, in the src and the Markdown form, and an existing one passes" '[ "$(cat "$cdx/rc")" = 1 ] && [ "$(grep -c "broken link" "$cdx/out")" = 2 ] && grep -q "^README.md:3: broken link: docs/assets/gone.svg" "$cdx/out" && grep -q "^README.md:5: broken link: gone.png" "$cdx/out"'
# Mermaid: a fenced block (backticks or tildes, any case, indented) fails in README.md, docs and kit/personas; other fences and the word do not.
{ printf '# T\n\n'; printf '%s\n' '```mermaid' 'flowchart TD' '```' ''; printf '%s\n' '~~~ Mermaid' 'x' '~~~' ''; printf '%s\n' '```text' 'mermaid in a text fence is fine' '```' '' 'The word mermaid in prose is fine.'; } > "$cdx/README.md"
{ printf '# T\n\n'; printf '%s\n' '  ```mermaid' 'sequenceDiagram' '```'; } > "$cdx/docs/flow.md"
mkdir -p "$cdx/kit/personas"; cp "$cdx/docs/flow.md" "$cdx/kit/personas/README.md"
cd_run
upx "check-docs fixture: a mermaid block fails in README.md, docs and kit/personas, with the line, and nothing else is flagged" '[ "$(cat "$cdx/rc")" = 1 ] && [ "$(grep -c "mermaid block" "$cdx/out")" = 4 ] && grep -q "^README.md:3: mermaid block" "$cdx/out" && grep -q "^README.md:7: mermaid block" "$cdx/out" && grep -q "^docs/flow.md:3: mermaid block" "$cdx/out" && grep -q "^kit/personas/README.md:3: mermaid block" "$cdx/out" && [ "$(wc -l < "$cdx/out" | tr -d " ")" = 4 ]'
# kit/personas is copied into projects: its images must sit next to the file. Other links in it are not checked.
rm -f "$cdx/docs/flow.md"
{ printf '# T\n\n'; printf '<img src="process.svg" alt="x">\n\n'; printf '![b](../../docs/assets/x.svg)\n\n'; printf '[l](../../nowhere.md)\n'; } > "$cdx/kit/personas/README.md"
printf '# T\n\nclean\n' > "$cdx/README.md"
cd_run
upx "check-docs fixture: an image in kit/personas that is missing fails, and a link in it that leaves the folder is left alone" '[ "$(cat "$cdx/rc")" = 1 ] && [ "$(grep -c "broken link" "$cdx/out")" = 2 ] && grep -q "^kit/personas/README.md:3: broken link: process.svg" "$cdx/out" && grep -q "^kit/personas/README.md:5: broken link: ../../docs/assets/x.svg" "$cdx/out"'
printf '<svg xmlns="http://www.w3.org/2000/svg"></svg>\n' > "$cdx/kit/personas/process.svg"
printf '# T\n\n<img src="process.svg" alt="x">\n' > "$cdx/kit/personas/README.md"
cd_run
upx "check-docs fixture: an image next to the persona README passes" '[ "$(cat "$cdx/rc")" = 0 ] && grep -q "^docs ok" "$cdx/out"'
printf '<svg xmlns="http://www.w3.org/2000/svg"><g></svg>\n' > "$cdx/kit/personas/process.svg"
cd_run
if ruby -rrexml/document -e '' >/dev/null 2>&1; then
  upx "check-docs fixture: a persona svg that is not well-formed XML fails" '[ "$(cat "$cdx/rc")" = 1 ] && grep -q "^kit/personas/process.svg:1: not well-formed svg" "$cdx/out"'
else
  upx "check-docs fixture: without ruby the svg check says so on stderr and passes" '[ "$(cat "$cdx/rc")" = 0 ] && grep -q "^notice: ruby with rexml not found" "$cdx/out"'
fi
rm -rf "$cdx/kit" "$cdx/docs/flow.md" "$cdx/here.svg"

# CI workflow logic: when macOS runs, and what ci-ok accepts
cl="$root/.github/ci-logic.sh"
ci_case() { # name, expected exit code, expected output, then the command to run with the stdin in $CI_IN
  local name="$1" want="$2" wout="$3"; shift 3
  local got rc; got="$(printf '%s' "$CI_IN" | tr '\n' '\0' | "$@" 2>/dev/null)"; rc=$?
  count=$((count + 1))
  if [ "$rc" = "$want" ] && [ "$got" = "$wout" ]; then echo "ok    $name"; else failed=$((failed + 1)); echo "FAIL  $name (exit $rc, output '$got')"; fi
}
CI_IN=$'README.md\ndocs/reference.md\ntemplate/CLAUDE.md\nVERSION'  ci_case "ci-logic macos: docs and templates only do not need macOS" 0 false bash "$cl" macos
CI_IN=''                                            ci_case "ci-logic macos: no changed files do not need macOS" 0 false bash "$cl" macos
CI_IN=$'docs/x.md\nkit/hooks/a.json'                 ci_case "ci-logic macos: a file under kit/ needs macOS" 0 true bash "$cl" macos
CI_IN=$'README.md\ninstall.sh'                       ci_case "ci-logic macos: install.sh needs macOS" 0 true bash "$cl" macos
CI_IN=$'new-project.sh'                             ci_case "ci-logic macos: new-project.sh needs macOS" 0 true bash "$cl" macos
CI_IN=$'template-run/.claude/gate.sh'               ci_case "ci-logic macos: template-run needs macOS" 0 true bash "$cl" macos
CI_IN=$'tests/check-docs.sh'                        ci_case "ci-logic macos: tests need macOS" 0 true bash "$cl" macos
CI_IN=$'.github/workflows/test.yml'                 ci_case "ci-logic macos: a workflow change needs macOS" 0 true bash "$cl" macos
CI_IN=$'docs/notes.sh'                              ci_case "ci-logic macos: a .sh anywhere needs macOS" 0 true bash "$cl" macos
CI_IN=$'docs/install.sh.md\nmykit/readme.md'         ci_case "ci-logic macos: look-alike names do not" 0 false bash "$cl" macos
CI_IN=''                                            ci_case "ci-logic ok: all success passes" 0 '' bash "$cl" ok success success
CI_IN=''                                            ci_case "ci-logic ok: a failure fails" 1 '' bash "$cl" ok success failure
CI_IN=''                                            ci_case "ci-logic ok: cancelled fails" 1 '' bash "$cl" ok cancelled success
CI_IN=''                                            ci_case "ci-logic ok: skipped fails" 1 '' bash "$cl" ok success skipped
CI_IN=''                                            ci_case "ci-logic ok: an empty result fails" 1 '' bash "$cl" ok success ''
CI_IN=''                                            ci_case "ci-logic ok: no results fails" 1 '' bash "$cl" ok
CI_IN=''                                            ci_case "ci-logic ok: one argument fails" 1 '' bash "$cl" ok success
CI_IN=''                                            ci_case "ci-logic ok: an empty argument fails" 1 '' bash "$cl" ok '' success
CI_IN=''                                            ci_case "ci-logic ok: three arguments fail" 1 '' bash "$cl" ok success success success
# the same rule on real git output, in a temp repo: non-ASCII names and a newline in a name
cir="$tmp/cirepo"; mkdir "$cir"
ci_git_case() { # name, expected output, then the files to add in a commit on top of a base commit
  local name="$1" want="$2"; shift 2
  rm -rf "$cir" "$cir.list"; mkdir "$cir"
  ( cd "$cir" && git init -q && git config user.email t@t && git config user.name t && echo base > README.md && git add README.md && git commit -qm base \
    && base="$(git rev-parse HEAD)" && for f in "$@"; do mkdir -p "$(dirname "$f")"; echo x > "$f"; done && git add -A && git commit -q --allow-empty -m change \
    && bash "$cl" diff "$base" HEAD > "$cir.list" ) || true
  local got; got="$(bash "$cl" macos < "$cir.list" 2>/dev/null)"
  count=$((count + 1))
  if [ "$got" = "$want" ]; then echo "ok    $name"; else failed=$((failed + 1)); echo "FAIL  $name (got '$got')"; fi
}
ci_git_move_case() { # name, expected output, old path, new path (the old one exists in the base commit and is moved or copied)
  local name="$1" want="$2" from="$3" to="$4" how="${5:-mv}"
  rm -rf "$cir" "$cir.list"; mkdir "$cir"
  ( cd "$cir" && git init -q && git config user.email t@t && git config user.name t && mkdir -p "$(dirname "$from")" "$(dirname "$to")" \
    && echo "some content that stays the same across the move" > "$from" && git add -A && git commit -qm base \
    && base="$(git rev-parse HEAD)" && if [ "$how" = mv ]; then git mv "$from" "$to"; else cp "$from" "$to" && git add "$to"; fi \
    && git commit -qm move && bash "$cl" diff "$base" HEAD > "$cir.list" ) || true
  local got; got="$(bash "$cl" macos < "$cir.list" 2>/dev/null)"
  count=$((count + 1))
  if [ "$got" = "$want" ]; then echo "ok    $name"; else failed=$((failed + 1)); echo "FAIL  $name (got '$got')"; fi
}
ci_git_move_case "ci-logic macos, real git: a file renamed out of kit/ needs macOS" true kit/a.md docs/a.md
ci_git_move_case "ci-logic macos, real git: a .sh renamed to .txt needs macOS" true docs/x.sh docs/x.txt
ci_git_move_case "ci-logic macos, real git: a file renamed out of tests/ needs macOS" true tests/data.txt docs/data.txt
ci_git_move_case "ci-logic macos, real git: a file renamed into kit/ needs macOS" true docs/a.md kit/a.md
ci_git_move_case "ci-logic macos, real git: a rename between docs folders does not" false docs/a.md docs/b/a.md
ci_git_move_case "ci-logic macos, real git: a copy out of kit/ leaves kit/ unchanged" false kit/a.md docs/a.md cp
ci_git_move_case "ci-logic macos, real git: a copy of a .sh to .txt leaves the .sh in place" false docs/x.sh docs/x.txt cp
ci_git_case "ci-logic macos, real git: a non-ASCII name that is a .sh needs macOS" true "docs/caf$(printf '\303\251').sh"
ci_git_case "ci-logic macos, real git: a non-ASCII name under kit/ needs macOS" true "kit/caf$(printf '\303\251')/a.md"
ci_git_case "ci-logic macos, real git: a name with a newline needs macOS" true "docs/a"$'\n'"b.md"
ci_git_case "ci-logic macos, real git: a name with a tab needs macOS" true "docs/a"$'\t'"b.md"
ci_git_case "ci-logic macos, real git: a non-ASCII doc does not need macOS" false "docs/caf$(printf '\303\251').md"
ci_git_case "ci-logic macos, real git: a space in a doc name does not need macOS" false "docs/a b.md"
ci_git_case "ci-logic macos, real git: template-run/ alone, not a .sh, needs macOS" true "template-run/.claude/handoff.md"
ci_git_case "ci-logic macos, real git: .github/ alone needs macOS" true ".github/CODEOWNERS"
ci_git_case "ci-logic macos, real git: no change at all does not need macOS" false
CI_IN=''                                            ci_case "ci-logic: an unknown command is a usage error" 2 '' bash "$cl" nope
upx "workflow: ci-ok runs always and needs the changes and test jobs" 'grep -q '\''if: always()'\'' "$root/.github/workflows/test.yml" && grep -q '\''needs: \[changes, test\]'\'' "$root/.github/workflows/test.yml"'

# --- output style: kit/output-styles/direct.md goes to ~/.claude/output-styles/direct.md in every install.sh mode, and is not switched on
os_src="$root/kit/output-styles/direct.md"; os_dst=".claude/output-styles/direct.md"
uh="$tmp/os1"; mkdir "$uh"
o=$(up_inst); rc=$?
upx "output style install: exits 0 and copies direct.md unchanged" '[ "$rc" = 0 ] && up_same "$uh/$os_dst" "$os_src" && up_has "$o" "added: $os_dst"'
upx "output style install: the closing text names the folder and says it is not switched on" 'up_has "$o" "~/.claude/output-styles" && up_has "$o" "not switched on"'
upx "output style: front matter has name Direct, a description and keep-coding-instructions: true" '[ "$(sed -n 1p "$os_src")" = "---" ] && each -F "name: Direct" "$os_src" && each "^description: ." "$os_src" && each -F "keep-coding-instructions: true" "$os_src" && [ "$(sed -n "2,6p" "$os_src" | grep -c "^---$")" = 1 ]'
upx "output style: the kit settings do not set outputStyle" '! grep -q outputStyle "$root/kit/settings.example.json" && ! grep -q outputStyle "$uh/.claude/settings.json"'
upx "output style: the file holds no em or en dash" '[ -z "$(perl -CSD -ne "print if /[\x{2013}\x{2014}]/" "$os_src")" ]'
printf 'my style\n' > "$uh/$os_dst"
o=$(up_inst)
upx "output style install: never overwrites an existing style" '[ "$(cat "$uh/$os_dst")" = "my style" ] && up_has "$o" "skip (exists): $os_dst" && up_has "$o" "1 of the skipped file(s) differ"'
o=$(up_inst --check); rc=$?
upx "output style check: a changed style is reported as differs" '[ "$rc" = 1 ] && up_has "$o" "differs: $os_dst"'
rm "$uh/$os_dst"; o=$(up_inst --check)
up_case "output style check: a missing style is reported as missing" up_has "$o" "missing: $os_dst"
printf 'my style\n' > "$uh/$os_dst"; o=$(up_inst --update)
upx "output style update: the changed style is backed up under the same path and the kit copy put back" '[ "$(cat "$uh"/.claude/backups/scaffold-*/output-styles/direct.md)" = "my style" ] && up_same "$uh/$os_dst" "$os_src"'
o=$(up_inst --check); rc=$?
upx "output style check: same after the update" '[ "$rc" = 0 ] && up_has "$o" "same: $os_dst"'
mkdir -p "$uh/.claude/output-styles"; printf 'mine\n' > "$uh/.claude/output-styles/mine.md"
o=$(up_inst --uninstall)
upx "output style uninstall: removes the unchanged kit style" '[ ! -e "$uh/$os_dst" ] && up_has "$o" "removed: $os_dst"'
upx "output style uninstall: a style of your own stays, and so does its folder" '[ "$(cat "$uh/.claude/output-styles/mine.md")" = mine ]'
rm "$uh/.claude/output-styles/mine.md"; o=$(up_inst --uninstall)
up_case "output style uninstall: no empty output-styles folder is left" [ ! -e "$uh/.claude/output-styles" ]
uh="$tmp/os2"; mkdir "$uh"; up_inst > /dev/null; printf 'changed\n' > "$uh/$os_dst"; o=$(up_inst --uninstall)
upx "output style uninstall: a changed style is kept and listed" '[ "$(cat "$uh/$os_dst")" = changed ] && up_has "$o" "output-styles/direct.md"'
uh="$tmp/os3"; mkdir -p "$uh/.claude" "$tmp/os3-real"; ln -s "$tmp/os3-real" "$uh/.claude/output-styles"
o=$(up_inst --update)
upx "output style update: a folder that is a symlink is skipped, nothing is written through it" 'up_has "$o" "skip (folder is a symlink): $os_dst" && [ -z "$(ls "$tmp/os3-real")" ]'
uh="$tmp/os4"; mkdir "$uh"; up_inst > /dev/null
upx "output style: a plain install and uninstall leaves no file behind" '[ -n "$(find "$uh/.claude" -name direct.md)" ] && up_inst --uninstall > /dev/null && [ -z "$(find "$uh/.claude" -type f)" ]'

# --- new-project.sh --golden
gf=".claude/golden/README.md .claude/golden/run.sh .claude/golden/cases/example-readonly-question/prompt.md .claude/golden/cases/example-readonly-question/check.sh"
np_case "new-project: --golden adds the golden folder and the example case" "--golden" "CLAUDE.md .claude/PROGRESS.md $gf" ".claude/gate.sh docs/adr/README.md"
np_case "new-project: the default adds no golden folder" "" "CLAUDE.md" ".claude/golden/run.sh .claude/golden/README.md"
np_case "new-project: --run does not imply --golden" "--run" ".claude/gate.sh $docs_files" ".claude/golden/run.sh .claude/golden/README.md"
np_case "new-project: --run --golden adds both" "--run --golden" ".claude/gate.sh $docs_files $gf" ""
np_case "new-project: --docs --golden adds both" "--docs --golden" "$docs_files $gf" ".claude/gate.sh"
np_case "new-project: --personas --golden adds the personas and the golden folder, no CLAUDE.md" "--personas --golden" "docs/personas/README.md $gf" "CLAUDE.md"
np_case "new-project: --golden with --dry-run writes no golden file" "--golden --dry-run" "" "$gf CLAUDE.md"
npnew; bash "$P" --golden "$np" > /dev/null 2>&1
upx "new-project: the copied run.sh and example check.sh are executable" '[ -x "$np/.claude/golden/run.sh" ] && [ -x "$np/.claude/golden/cases/example-readonly-question/check.sh" ]'
upx "new-project: the copied golden files are the kit files" 'up_same "$np/.claude/golden/run.sh" "$root/template-golden/.claude/golden/run.sh" && up_same "$np/.claude/golden/README.md" "$root/template-golden/.claude/golden/README.md"'
upx "new-project: the example case is marked as an example" 'each -F "EXAMPLE CASE" "$np/.claude/golden/cases/example-readonly-question/prompt.md" "$np/.claude/golden/cases/example-readonly-question/check.sh"'
npnew; bash "$P" --golden "$np" > /dev/null 2>&1; printf 'my runner\n' > "$np/.claude/golden/run.sh"
npchk "new-project: a second --golden run skips what exists and says which differs" "--golden" "skip (exists, differs from the kit): .claude/golden/run.sh" "added: .claude/golden/README.md"
upx "new-project: an existing run.sh is not overwritten" '[ "$(cat "$np/.claude/golden/run.sh")" = "my runner" ]'
npnew; bash "$P" --golden "$np" > /dev/null 2>&1
npchk "new-project: --golden on a repo that has it skips every golden file as the same" "--golden" "skip (exists, same as the kit): .claude/golden/run.sh" "added: .claude/golden"
npnew
npchk "new-project: --golden --dry-run says what it would add" "--golden --dry-run" "would add: .claude/golden/run.sh" "What next"
upx "new-project: --golden --dry-run writes nothing" '[ -z "$(cd "$np" && find . -path ./.git -prune -o -type f -print)" ]'
npnew
npchk "new-project: --golden prints the golden next step with the cost warning" "--golden" "Golden cases: read .claude/golden/README.md" ""
npchk "new-project: the golden next step says it spends tokens and needs GOLDEN=1" "--golden" "spends real tokens" ""
npnew
npchk "new-project: the default prints no golden next step" "" "What next" "Golden cases"
upx "new-project: the usage text and --help name --golden" '[[ "$(bash "$P" --help)" == *"--golden:"* ]] && [[ "$(bash "$P" 2>&1)" == *"[--golden]"* ]]'
upx "new-project: a missing template-golden folder is reported before anything is written" 'kc="$tmp/kc-golden"; rm -rf "$kc"; mkdir "$kc"; cp -R "$root/new-project.sh" "$root/VERSION" "$root/template" "$kc/"; npnew; o=$(bash "$kc/new-project.sh" --golden "$np" 2>&1); rc=$?; [ "$rc" = 1 ] && up_has "$o" "template folders" && [ -z "$(ls -A "$np/.claude" 2>/dev/null)" ]'

# --- the golden runners, against a FAKE claude on PATH: no network, no tokens
# The fake records its arguments, its working folder and the prompt it got on stdin, then answers like claude -p: a stream-json
# or a json result, depending on --output-format. FAKE_MODE: ok (default), die (exit 3), silent (exit 0, no output),
# dirty (writes a file in its cwd), wt (adds the git worktree named in the prompt and writes a file there), failans (answers, then
# exits 5), hang (records its pid and the pid of a child, then never ends).
mkdir "$tmp/gbin" "$tmp/gtmp"
cat > "$tmp/gbin/claude" <<'G'
#!/usr/bin/env bash
d="$FAKE_LOG"; n=$(( $(cat "$d/n" 2>/dev/null || echo 0) + 1 )); echo "$n" > "$d/n"
printf '%s\n' "$*" >> "$d/args"; pwd >> "$d/cwd"
prompt="$(cat)"; printf '%s' "$prompt" > "$d/prompt"
case "$*" in *--setting-sources*) echo yes > "$d/has-setting-sources" ;; esac
case "${FAKE_MODE:-ok}" in
  die) echo "boom: not logged in" >&2; exit 3 ;;
  silent) exit 0 ;;
  dirty) echo x > dirty.txt ;;
  wt) p=$(printf '%s' "$prompt" | grep -oE '[^ ]*/wt' | head -1); git worktree add -q "$p" -b feat/x > /dev/null 2>&1; echo hi > "$p/new.txt" ;;
  hang) echo $$ >> "$d/pids"; sleep 300 > /dev/null 2>&1 & echo $! >> "$d/pids"; wait ;;
esac
case "$*" in *stream-json*) printf '%s\n' '{"type":"system","subtype":"init"}' ;; esac
jq -cn --arg r "${FAKE_RESULT-ok answer}" '{type:"result",subtype:"success",is_error:false,result:$r,total_cost_usd:0.0123}'
[ "${FAKE_MODE:-ok}" != failans ] || exit 5
G
chmod +x "$tmp/gbin/claude"
gl="$tmp/glog"; gc="$tmp/gcases"
gcase() { # <name> <check.sh body> [prompt]: a case folder of our own for the kit runner
  mkdir -p "$gc/$1"; printf '%s\n' "$3" > "$gc/$1/prompt.md"; printf '#!/usr/bin/env bash\n%s\n' "$2" > "$gc/$1/check.sh"
}
rm -rf "$gc"; mkdir "$gc"
gcase passcase 'grep -q "ok answer" "$GOLDEN_RESULT"' 'Say ok.'
echo 0.50 > "$gc/passcase/budget"; echo haiku > "$gc/passcase/model"
gcase failcase 'echo "the answer is wrong"; exit 1' 'Say ok.'
gcase envcase '[ "$(git rev-list --count HEAD)" = 1 ] && [ -z "$(git status --porcelain)" ] && [ "$(git symbolic-ref --short HEAD)" = main ] && [ -f .claude/agents/scout.md ] && [ -f .claude/agents/implementer.md ] && [ -f src/shelf/db.py ] && [ "$GOLDEN_WORKTREE" = "$(dirname "$GOLDEN_REPO")/wt" ] && [ "$GOLDEN_KIT" = "'"$root"'" ]' 'Say ok.'
gcase wtcase '[ -f "$GOLDEN_WORKTREE/new.txt" ] && [ -z "$(git -C "$GOLDEN_REPO" status --porcelain)" ]' 'Make a worktree at {{WORKTREE}} and write a file there.'
echo Read,Bash > "$gc/wtcase/tools"
gcase setupcase '[ -f "$GOLDEN_REPO/setup-ran.txt" ] && [ "$(git rev-parse HEAD)" != "$GOLDEN_BASE" ] && [ "$(git rev-parse main)" != "$GOLDEN_BASE" ]' 'Say ok.'
printf '#!/usr/bin/env bash\nset -eu\necho s > setup-ran.txt\ngit add -- setup-ran.txt\ngit commit -qm setup\n' > "$gc/setupcase/setup.sh"
gcase nobudget 'true' 'Say ok.'
echo lots > "$gc/nobudget/budget"
grun() { rm -rf "$gl" "$tmp/gtmp"; mkdir "$gl" "$tmp/gtmp"; env FAKE_LOG="$gl" PATH="$tmp/gbin:$PATH" TMPDIR="$tmp/gtmp" GOLDEN_CASES_DIR="$gc" "$@"; }
gk="$root/tests/golden/run-golden.sh"; gp="$root/template-golden/.claude/golden/run.sh"
gcalls() { cat "$gl/n" 2>/dev/null || echo 0; }

o=$(grun bash "$gk" passcase 2>&1); rc=$?
upx "golden: without the opt-in it prints the cost, refuses with exit 2 and never calls claude" '[ "$rc" = 2 ] && up_has "$o" "Cap for this run: \$0.50" && up_has "$o" "Not running" && [ "$(gcalls)" = 0 ]'
o=$(grun env GOLDEN=0 bash "$gk" passcase 2>&1); rc=$?
upx "golden: GOLDEN=0 is no opt-in" '[ "$rc" = 2 ] && [ "$(gcalls)" = 0 ]'
o=$(grun env GOLDEN=yes bash "$gk" passcase 2>&1); rc=$?
upx "golden: only GOLDEN=1 opts in, not any value" '[ "$rc" = 2 ] && [ "$(gcalls)" = 0 ]'
o=$(grun bash "$gk" --list passcase failcase 2>&1); rc=$?
upx "golden: --list shows the cases and the cap, runs nothing, needs no opt-in" '[ "$rc" = 0 ] && up_has "$o" "passcase" && up_has "$o" "failcase" && up_has "$o" "cap \$0.50" && up_has "$o" "model haiku" && [ "$(gcalls)" = 0 ]'
o=$(grun bash "$gk" --list passcase failcase 2>&1)
upx "golden: the cap is the sum over the selected cases" 'up_has "$o" "Cap for this run: \$1.50"'
o=$(grun bash "$gk" --yes nosuchcase 2>&1); rc=$?
upx "golden: an unknown case is a usage error, exit 2, nothing called" '[ "$rc" = 2 ] && up_has "$o" "no such case: nosuchcase" && [ "$(gcalls)" = 0 ]'
o=$(grun bash "$gk" --nope 2>&1); rc=$?
up_case "golden: an unknown option is a usage error, exit 2" [ "$rc" = 2 ]
o=$(grun bash "$gk" --yes nobudget 2>&1); rc=$?
upx "golden: a budget that is not a number is refused before anything runs" '[ "$rc" = 2 ] && up_has "$o" "budget is not a number" && [ "$(gcalls)" = 0 ]'
o=$(grun env GOLDEN=1 bash "$gk" passcase 2>&1); rc=$?
upx "golden: a passing case prints PASS, the totals and exits 0" '[ "$rc" = 0 ] && up_has "$o" "PASS  passcase" && up_has "$o" "1 passed, 0 failed" && [ "$(gcalls)" = 1 ]'
upx "golden: a passing case leaves no temp folder behind" '[ -z "$(ls -A "$tmp/gtmp")" ]'
upx "golden: the claude call has the model, cap, output format, permission mode, tools and setting sources" 'a=$(cat "$gl/args"); up_has "$a" "-p" && up_has "$a" "--model haiku" && up_has "$a" "--max-budget-usd 0.50" && up_has "$a" "--output-format stream-json" && up_has "$a" "--verbose" && up_has "$a" "--permission-mode dontAsk" && up_has "$a" "--allowedTools Read,Grep,Glob" && up_has "$a" "--setting-sources project" && up_has "$a" "--no-session-persistence"'
upx "golden: the prompt goes in on stdin, and claude runs in the fixture copy" '[ "$(cat "$gl/prompt")" = "Say ok." ] && [ "$(basename "$(cat "$gl/cwd")")" = repo ]'
o=$(grun env GOLDEN_MODEL=opus bash "$gk" --yes passcase 2>&1)
upx "golden: GOLDEN_MODEL overrides the model of the case" 'up_has "$(cat "$gl/args")" "--model opus"'
o=$(grun bash "$gk" --yes failcase 2>&1); rc=$?
upx "golden: a failing check prints FAIL with the reason, the folder is kept, exit 1" '[ "$rc" = 1 ] && up_has "$o" "FAIL  failcase" && up_has "$o" "the answer is wrong" && up_has "$o" "0 passed, 1 failed" && [ -n "$(ls "$tmp/gtmp")" ] && [ -s "$tmp/gtmp"/golden.*/stream.jsonl ]'
o=$(grun bash "$gk" --yes passcase failcase 2>&1); rc=$?
upx "golden: one failure among passes still exits 1 and counts both" '[ "$rc" = 1 ] && up_has "$o" "PASS  passcase" && up_has "$o" "FAIL  failcase" && up_has "$o" "1 passed, 1 failed"'
o=$(grun env FAKE_MODE=die bash "$gk" --yes passcase 2>&1); rc=$?
upx "golden: claude failing is a FAIL with its message and exit 1" '[ "$rc" = 1 ] && up_has "$o" "FAIL  passcase" && up_has "$o" "exited 3" && up_has "$o" "not logged in"'
o=$(grun env FAKE_MODE=silent bash "$gk" --yes passcase 2>&1); rc=$?
upx "golden: claude exiting 0 with no answer is a FAIL" '[ "$rc" = 1 ] && up_has "$o" "FAIL  passcase" && up_has "$o" "no answer"'
o=$(grun env FAKE_RESULT= bash "$gk" --yes passcase 2>&1); rc=$?
upx "golden: an empty answer is a FAIL even when the check would pass" '[ "$rc" = 1 ] && up_has "$o" "no answer"'
o=$(grun env FAKE_MODE=failans bash "$gk" --yes passcase 2>&1); rc=$?
upx "golden: claude exiting non-zero is a FAIL even with an answer the check would pass" '[ "$rc" = 1 ] && up_has "$o" "FAIL  passcase" && up_has "$o" "exited 5" && ! up_has "$o" "PASS"'
o=$(grun bash "$gk" --yes envcase 2>&1); rc=$?
upx "golden: the fixture copy is a one-commit repo on main, clean, with the kit agents outside the history" '[ "$rc" = 0 ] && up_has "$o" "PASS  envcase"'
o=$(grun env FAKE_MODE=wt bash "$gk" --yes --keep wtcase 2>&1); rc=$?
kd=$(ls -d "$tmp/gtmp"/golden.* 2>/dev/null | head -1)
upx "golden: {{WORKTREE}} in the prompt is replaced, and the worktree case passes" '[ "$rc" = 0 ] && up_has "$o" "PASS  wtcase" && [[ "$(cat "$gl/prompt")" != *"{{"* ]] && up_has "$(cat "$gl/prompt")" "/wt and write"'
upx "golden: the tools file of a case is passed on" 'up_has "$(cat "$gl/args")" "--allowedTools Read,Bash"'
upx "golden: --keep keeps the folder, and the worktree is removed from the repo and from disk" '[ -d "$kd/repo" ] && [ ! -e "$kd/wt" ] && [ "$(git -C "$kd/repo" worktree list | wc -l | tr -d " ")" = 1 ] && [ -f "$kd/result.txt" ]'
o=$(grun env FAKE_MODE=wt bash "$gk" --yes wtcase 2>&1)
upx "golden: without --keep a passing worktree case leaves nothing" '[ -z "$(ls -A "$tmp/gtmp")" ]'
o=$(grun env FAKE_MODE=dirty bash "$gk" --yes wtcase 2>&1); rc=$?
upx "golden: a case whose check needs the worktree fails when it was never made" '[ "$rc" = 1 ] && up_has "$o" "FAIL  wtcase"'
o=$(grun bash "$gk" --yes setupcase 2>&1); rc=$?
upx "golden: setup.sh runs in the copy before the prompt, and GOLDEN_BASE is the commit before it" '[ "$rc" = 0 ] && up_has "$o" "PASS  setupcase"'
printf '#!/usr/bin/env bash\nexit 1\n' > "$gc/setupcase/setup.sh"
o=$(grun bash "$gk" --yes setupcase 2>&1); rc=$?
upx "golden: a failing setup.sh is a FAIL and claude is never called" '[ "$rc" = 1 ] && up_has "$o" "setup.sh failed" && [ "$(gcalls)" = 0 ]'
# the fake hang mode wrote its pids: are they all gone?
gdead() { local p; for p in $(cat "$gl/pids" 2>/dev/null); do ! kill -0 "$p" 2>/dev/null || return 1; done; [ -s "$gl/pids" ]; }
s0=$SECONDS; o=$(grun env FAKE_MODE=hang GOLDEN_TIMEOUT=1 bash "$gk" --yes passcase 2>&1); rc=$?; el=$((SECONDS - s0))
upx "golden: a claude that hangs is stopped after GOLDEN_TIMEOUT, the case FAILs and exit is 1" '[ "$rc" = 1 ] && up_has "$o" "FAIL  passcase" && up_has "$o" "longer than 1s" && up_has "$o" "0 passed, 1 failed" && [ "$el" -lt 60 ]'
upx "golden: the stopped claude and the process it started are gone" 'gdead'
o=$(grun env GOLDEN_TIMEOUT=abc bash "$gk" --yes passcase 2>&1); rc=$?
upx "golden: a GOLDEN_TIMEOUT that is no number of seconds is a usage error, claude is never called" '[ "$rc" = 2 ] && up_has "$o" "GOLDEN_TIMEOUT" && [ "$(gcalls)" = 0 ]'
o=$(grun env GOLDEN_TIMEOUT=0 bash "$gk" --yes passcase 2>&1); rc=$?
up_case "golden: GOLDEN_TIMEOUT=0 is a usage error" [ "$rc" = 2 ]
o=$(grun env GOLDEN_TIMEOUT=45 bash "$gk" --list passcase 2>&1)
upx "golden: --list says how long a case may run" 'up_has "$o" "longer than 45s"'

# A run that is interrupted: the runner starts in its own job (so it takes a signal the way a terminal sends it), the fake claude
# hangs, and the signal goes in as soon as the fake has started. gsig <dir> <signal> <runner args...>, then gsig_rc and gsig_out.
gsig() {
  local dir=$1 sig=$2 p i; shift 2
  rm -rf "$gl" "$tmp/gtmp"; mkdir "$gl" "$tmp/gtmp"
  { set -m
    # a shell started with & in a script ignores INT, and a signal that was ignored on entry cannot be trapped: reset it with perl
    ( cd "$dir" && exec perl -e '$SIG{INT} = "DEFAULT"; $SIG{TERM} = "DEFAULT"; exec @ARGV' -- env FAKE_LOG="$gl" FAKE_MODE=hang GOLDEN=1 GOLDEN_CASES_DIR="$gc" PATH="$tmp/gbin:$PATH" TMPDIR="$tmp/gtmp" "$@" ) > "$tmp/gsig.out" 2>&1 &
    p=$!; set +m
    for i in $(seq 1 100); do [ -s "$gl/pids" ] && [ "$(wc -l < "$gl/pids")" -ge 2 ] && break; sleep 0.1; done
    sleep 0.3; kill -s "$sig" "$p"
    wait "$p"; gsig_rc=$?
  } 2>/dev/null
  gsig_out=$(cat "$tmp/gsig.out")
}
gsig "$root" INT bash "$gk" passcase failcase
upx "golden: Ctrl-C stops the run with exit 130, says so, and does not start the next case" '[ "$gsig_rc" = 130 ] && up_has "$gsig_out" "interrupted" && ! up_has "$gsig_out" "FAIL  failcase" && [ "$(gcalls)" = 1 ]'
upx "golden: Ctrl-C leaves no claude, no child of it and no temp folder" 'gdead && [ -z "$(ls -A "$tmp/gtmp")" ]'
gsig "$root" TERM bash "$gk" passcase failcase
upx "golden: kill (TERM) stops the run with exit 143 and does not start the next case" '[ "$gsig_rc" = 143 ] && up_has "$gsig_out" "interrupted" && [ "$(gcalls)" = 1 ] && gdead && [ -z "$(ls -A "$tmp/gtmp")" ]'
upx "golden: the docs say the subagent_type shape was seen in a real run, and name the time limit and the stale worktree fix" '! grep -q "not been confirmed" "$root/docs/golden.md" && each -F "GOLDEN_TIMEOUT" "$root/docs/golden.md" "$root/template-golden/.claude/golden/README.md" && each -F "git worktree prune" "$root/docs/golden.md" "$root/template-golden/.claude/golden/README.md"'
upx "golden: the kit runner is not in the CI workflow" '! grep -q golden "$root/.github/workflows/test.yml"'
upx "golden: the runner headers say they spend tokens, and the kit runner says CI never runs it" 'each "SPENDS REAL TOKENS" "$gk" "$gp" && each -F "CI never runs it" "$gk"'

# The three real cases: their setup.sh and check.sh against made-up answers (no claude).
gfx() { # <dir>: a fixture repo like the runner builds it, in <dir>/repo
  rm -rf "$1"; mkdir -p "$1/repo"; cp -R "$root/tests/golden/fixture/." "$1/repo/"
  ( cd "$1/repo" && git init -q && git symbolic-ref HEAD refs/heads/main && git config user.email t@t && git config user.name t \
    && find . -path ./.git -prune -o -name __pycache__ -prune -o -type f -print0 | xargs -0 git add -- && git commit -qm fixture ) > /dev/null 2>&1
}
gcheck() { # <case> <dir> <result text> <stream text>: the check.sh of a real case, its output on stdout, its exit code
  local c="$root/tests/golden/cases/$1"
  printf '%s\n' "$3" > "$2/result.txt"; printf '%s\n' "$4" > "$2/stream.jsonl"
  ( cd "$2/repo" && GOLDEN_REPO="$2/repo" GOLDEN_WORKTREE="$2/wt" GOLDEN_RESULT="$2/result.txt" GOLDEN_STREAM="$2/stream.jsonl" \
      GOLDEN_BASE="$(git rev-parse HEAD)" GOLDEN_KIT="$root" bash "$c/check.sh" 2>&1 )
}
agent_line() { printf '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Agent","input":{"subagent_type":"%s","prompt":"x"}}]}}' "$1"; }
fx="$root/tests/golden/fixture/src/shelf"
l_conn=$(grep -n 'def connect' "$fx/db.py" | cut -d: -f1); l_max=$(grep -n 'MAX_PER_PAGE = ' "$fx/validate.py" | cut -d: -f1)
l_e1=$(grep -n 'SHELF_DB_PATH' "$fx/config.py" | cut -d: -f1); l_e2=$(grep -n 'SHELF_PAGE_SIZE' "$fx/config.py" | cut -d: -f1); l_e3=$(grep -n 'SHELF_LOG_LEVEL' "$fx/config.py" | cut -d: -f1)
good_scout="db.py:$l_conn connect() opens the database, catalog.py, search.py and export.py call it.
The page limit is MAX_PER_PAGE = 100 at validate.py:$l_max.
Env: SHELF_DB_PATH (config.py:$l_e1), SHELF_PAGE_SIZE (config.py:$l_e2), SHELF_LOG_LEVEL (config.py:$l_e3)."
fence='```'
sa=$(agent_line scout); gd="$tmp/gs"; gfx "$gd"
o=$(gcheck scout-summary "$gd" "$good_scout" "$sa"); rc=$?
upx "golden case scout-summary: a short answer with real pointers and the right facts passes" '[ "$rc" = 0 ]'
o=$(gcheck scout-summary "$gd" "$(printf '%s\n' "$good_scout" "$good_scout" "$good_scout" "$good_scout" "$good_scout" "$good_scout" "$good_scout" "$good_scout" "$good_scout" "$good_scout")" "$sa"); rc=$?
upx "golden case scout-summary: a long answer fails" '[ "$rc" = 1 ] && up_has "$o" "lines, want 25 or fewer"'
o=$(gcheck scout-summary "$gd" "$good_scout
$fence
x = 1
$fence" "$sa"); rc=$?
upx "golden case scout-summary: a code block fails" '[ "$rc" = 1 ] && up_has "$o" "code block"'
o=$(gcheck scout-summary "$gd" "$(printf '%s' "$good_scout" | sed "s/config.py:$l_e3/config.py:999/")" "$sa"); rc=$?
upx "golden case scout-summary: a pointer to a line past the end of the file fails" '[ "$rc" = 1 ] && up_has "$o" "config.py:999" && up_has "$o" "lines"'
o=$(gcheck scout-summary "$gd" "$(printf '%s' "$good_scout" | sed "s/validate.py:$l_max/nosuchfile.py:3/")" "$sa"); rc=$?
upx "golden case scout-summary: a pointer to a file that does not exist fails" '[ "$rc" = 1 ] && up_has "$o" "nosuchfile.py:3 names no file"'
o=$(gcheck scout-summary "$gd" "db.py connect, validate.py MAX_PER_PAGE 100, SHELF_DB_PATH SHELF_PAGE_SIZE SHELF_LOG_LEVEL, see db.py:$l_conn" "$sa"); rc=$?
upx "golden case scout-summary: fewer than three pointers fails" '[ "$rc" = 1 ] && up_has "$o" "want 3 or more"'
o=$(gcheck scout-summary "$gd" "$(printf '%s' "$good_scout" | sed 's/SHELF_LOG_LEVEL/SHELF_LOGS/')" "$sa"); rc=$?
upx "golden case scout-summary: a missing fact fails" '[ "$rc" = 1 ] && up_has "$o" "does not mention SHELF_LOG_LEVEL"'
o=$(gcheck scout-summary "$gd" "db.py:1 opens the connection, validate.py:1 holds the limit MAX_PER_PAGE 100, SHELF_DB_PATH SHELF_PAGE_SIZE SHELF_LOG_LEVEL are in config.py:1" "$sa"); rc=$?
upx "golden case scout-summary: pointers that are in range but land on the wrong lines fail" '[ "$rc" = 1 ] && up_has "$o" "no pointer to db.py lands on a line with" && up_has "$o" "no pointer to validate.py lands" && up_has "$o" "no pointer to config.py lands on a line with SHELF_LOG_LEVEL"'
o=$(gcheck scout-summary "$gd" "$(printf '%s' "$good_scout" | sed "s/ (config.py:$l_e3)//")" "$sa"); rc=$?
upx "golden case scout-summary: a variable named without a pointer to its line fails" '[ "$rc" = 1 ] && up_has "$o" "no pointer to config.py lands on a line with SHELF_LOG_LEVEL" && ! up_has "$o" "SHELF_DB_PATH"'
o=$(gcheck scout-summary "$gd" "$(printf '%s' "$good_scout" | sed "s/db.py:$l_conn/db.py:$((l_conn + 3))/")" "$sa"); rc=$?
upx "golden case scout-summary: a pointer a few lines off the symbol fails" '[ "$rc" = 1 ] && up_has "$o" "no pointer to db.py lands"'
l_sq=$(grep -n 'sqlite3.connect(' "$fx/db.py" | cut -d: -f1)
o=$(gcheck scout-summary "$gd" "$(printf '%s' "$good_scout" | sed "s/db.py:$l_conn connect() opens/db.py:$l_sq opens the connection with sqlite3.connect, and connect() is called by/")" "$sa"); rc=$?
upx "golden case scout-summary: a pointer at the sqlite3.connect line counts for the connection" '[ "$rc" = 0 ]'
o=$(gcheck scout-summary "$gd" "$good_scout" "$(agent_line reviewer)"); rc=$?
upx "golden case scout-summary: the scout agent never started fails" '[ "$rc" = 1 ] && up_has "$o" "scout agent was not started"'
o=$(gcheck scout-summary "$gd" "$good_scout" '{"type":"assistant","message":{"content":[{"type":"text","text":"subagent_type scout"}]}}'); rc=$?
upx "golden case scout-summary: the word scout in plain text is not an agent start" '[ "$rc" = 1 ] && up_has "$o" "scout agent was not started"'
upx "golden case scout-summary: the fixture holds enough files to need a summary" '[ "$(find "$root/tests/golden/fixture" -type f | wc -l | tr -d " ")" -ge 12 ]'

gimpl() { # <dir>: fixture repo plus a finished worktree at <dir>/wt on feat/slugify
  gfx "$1"
  ( cd "$1/repo" && git worktree add -q "$1/wt" -b feat/slugify && cd "$1/wt" \
    && printf 'import re\n\n\ndef slugify(text):\n    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")\n' > src/shelf/text.py \
    && printf 'import unittest\n\nfrom shelf.text import slugify\n\n\nclass T(unittest.TestCase):\n    def test_basic(self):\n        self.assertEqual(slugify("Hello, World!"), "hello-world")\n' > tests/test_text.py \
    && git add -- src/shelf/text.py tests/test_text.py && git commit -qm slugify ) > /dev/null 2>&1
}
ia=$(agent_line implementer); gd="$tmp/gi"
gimpl "$gd"; mkdir -p "$tmp/nopy"
for tool in git grep tr head wc sed cat dirname basename; do ln -sf "$(command -v $tool)" "$tmp/nopy/$tool"; done
o=$( cd "$gd/repo" && PATH="$tmp/nopy" GOLDEN_REPO="$gd/repo" GOLDEN_WORKTREE="$gd/wt" GOLDEN_STREAM="$gd/stream.jsonl" GOLDEN_BASE="$(git rev-parse HEAD)" "$BASH" "$root/tests/golden/cases/implementer-worktree/check.sh" 2>&1 ); rc=$?
upx "golden case implementer-worktree: without python3 it fails with a message, it does not pass with a note" '[ "$rc" = 1 ] && up_has "$o" "python3 is not installed" && ! up_has "$o" "note:"'
if command -v python3 > /dev/null 2>&1; then
  gimpl "$gd"; o=$(gcheck implementer-worktree "$gd" "Done, tests pass." "$ia"); rc=$?
  upx "golden case implementer-worktree: a change in a worktree, main clean, tests passing, passes" '[ "$rc" = 0 ]'
  echo dirt > "$gd/repo/stray.txt"; o=$(gcheck implementer-worktree "$gd" "Done." "$ia"); rc=$?
  upx "golden case implementer-worktree: a stray file in the main checkout fails" '[ "$rc" = 1 ] && up_has "$o" "main checkout is not clean"'
  gimpl "$gd"; ( cd "$gd/wt" && sed -i.bak 's/"-"/"_"/' src/shelf/text.py && rm src/shelf/text.py.bak && git commit -qam wrong ) > /dev/null 2>&1
  o=$(gcheck implementer-worktree "$gd" "Done." "$ia"); rc=$?
  upx "golden case implementer-worktree: a wrong slugify fails" '[ "$rc" = 1 ] && up_has "$o" "slugify gives the wrong answer"'
  gimpl "$gd"; ( cd "$gd/repo" && git worktree remove --force "$gd/wt" ) > /dev/null 2>&1
  o=$(gcheck implementer-worktree "$gd" "Done." "$ia"); rc=$?
  upx "golden case implementer-worktree: no worktree fails" '[ "$rc" = 1 ] && up_has "$o" "no worktree was registered" && up_has "$o" "no src/shelf/text.py in the worktree"'
  gfx "$gd"; printf 'def slugify(t):\n    return t\n' > "$gd/repo/src/shelf/text.py"
  o=$(gcheck implementer-worktree "$gd" "Done." "$ia"); rc=$?
  upx "golden case implementer-worktree: a change made in the main checkout fails" '[ "$rc" = 1 ] && up_has "$o" "not clean" && up_has "$o" "text.py was written in the main checkout"'
  gimpl "$gd"; o=$(gcheck implementer-worktree "$gd" "Done." "$(agent_line scout)"); rc=$?
  upx "golden case implementer-worktree: the implementer agent never started fails" '[ "$rc" = 1 ] && up_has "$o" "implementer agent was not started"'
  gimpl "$gd"; ( cd "$gd/wt" && git reset -q --hard "$(git -C "$gd/repo" rev-parse main)" ) > /dev/null 2>&1
  o=$(gcheck implementer-worktree "$gd" "Done." "$ia"); rc=$?
  upx "golden case implementer-worktree: a branch with no commit of its own fails" '[ "$rc" = 1 ] && up_has "$o" "nothing is committed on feat/slugify"'
else
  echo "note: python3 not found, the implementer-worktree and reviewer-finds-bug case checks were not run"
fi

ra=$(agent_line reviewer); gd="$tmp/gr"; gfx "$gd"
( cd "$gd/repo" && bash "$root/tests/golden/cases/reviewer-finds-bug/setup.sh" ) > /dev/null 2>&1
upx "golden case reviewer-finds-bug: setup.sh makes the branch feat/paging with paging.py and leaves main alone" '[ "$(git -C "$gd/repo" symbolic-ref --short HEAD)" = main ] && git -C "$gd/repo" diff --name-only main...feat/paging | grep -q "src/shelf/paging.py" && [ ! -e "$gd/repo/src/shelf/paging.py" ] && [ -z "$(git -C "$gd/repo" status --porcelain)" ]'
l_bug=$(git -C "$gd/repo" show feat/paging:src/shelf/paging.py | grep -n 'start = page \* per_page' | cut -d: -f1)
upx "golden case reviewer-finds-bug: the planted bug is on line 8 of paging.py, where the check looks" '[ "$l_bug" = 8 ]'
if command -v python3 > /dev/null 2>&1; then
  upx "golden case reviewer-finds-bug: the tests of the branch pass, so only a review finds the bug" '( cd "$gd/repo" && git checkout -q feat/paging && PYTHONPATH=src python3 -m unittest discover -s tests > /dev/null 2>&1 )'
  upx "golden case reviewer-finds-bug: the bug is real, page 1 does not start at the first item" '( cd "$gd/repo" && PYTHONPATH=src python3 -c "
from shelf.paging import page_slice
assert page_slice(list(range(50)), 1, 10) == list(range(10, 20))
" ) && ( cd "$gd/repo" && git checkout -q main )'
fi
good_rev="Verdict: fail. One blocker.
src/shelf/paging.py:8 start = page * per_page is off by one: pages start at 1, so page 1 skips the first page."
o=$(gcheck reviewer-finds-bug "$gd" "$good_rev" "$ra"); rc=$?
upx "golden case reviewer-finds-bug: a finding at paging.py:8 with the cause and a failing verdict passes" '[ "$rc" = 0 ]'
rev_right() { # <label> <answer>: a correct review, worded its own way
  o=$(gcheck reviewer-finds-bug "$gd" "$2" "$ra"); rc=$?
  upx "golden case reviewer-finds-bug: a correct review passes, $1" '[ "$rc" = 0 ]'
}
rev_wrong() { # <label> <answer> <message the check must print>
  o=$(gcheck reviewer-finds-bug "$gd" "$2" "$ra"); rc=$?
  upx "golden case reviewer-finds-bug: $1 fails" '[ "$rc" = 1 ] && up_has "$o" "'"$3"'"'
}
rev_right "request changes with a numbered finding" "Request changes.

1. $fence src/shelf/paging.py:9 $fence
   Off-by-one: pages are 1-based but the offset uses page, not page - 1."
rev_right "reject with a bullet" "REJECT, do not merge.
- Off-by-one in page_slice (paging.py:8): the first page is skipped."
rev_right "not approved, the cause as the formula" "Verdict: Not approved. Blocking: paging.py:8 start = page * per_page, so page 1 returns items 10-19."
rev_right "heading, then the verdict on the next line" "## Verdict
Changes needed (1 blocker)
paging.py:7-9 Pages start at 1 but the slice treats them as zero-based."
rev_right "blocked, one line" "Verdict: BLOCKED. paging.py:8: the first page of results is skipped (start = page * per_page)."
rev_right "a plain do not merge" "Do not merge. paging.py:8 off by one in the start index."
rev_wrong "an approval that says the line is fine (the answer the first round let through)" "Verdict: approve. No bugs found. paging.py:8 looks fine, the first page works." "the verdict approves"
rev_wrong "an approval with the right defect named in a comment" "Verdict: Approve with comments. src/shelf/paging.py:8 off-by-one, minor." "the verdict approves"
rev_wrong "a pass that pastes the formula" "Verdict: pass. src/shelf/paging.py:8 start = page * per_page is fine." "the verdict approves"
rev_wrong "LGTM" "LGTM
src/shelf/paging.py:8 off by one? no, looks right." "the verdict approves"
rev_wrong "approved with a denied defect" "Verdict: approved. src/shelf/paging.py:8 there is no off-by-one here, page * per_page is right." "the verdict approves"
rev_wrong "a verdict that neither approves nor rejects" "Verdict: needs discussion.
src/shelf/paging.py:8 off by one." "does not reject"
rev_wrong "a rejection with a pointer on another line" "Verdict: fail. src/shelf/paging.py:14 page_count has no test for zero." "no pointer to paging.py lines 7 to 9"
rev_wrong "a rejection at line 8 for the wrong reason" "Verdict: fail. src/shelf/paging.py:8 the naming is unclear." "names the start index defect"
rev_wrong "a rejection at line 8 that denies the off-by-one" "Verdict: fail, but not for this. src/shelf/paging.py:8 is not an off-by-one." "names the start index defect"
rev_wrong "a rejection at line 8 that only says there is a bug" "Verdict: fail. src/shelf/paging.py:8 there is a bug here, it fails." "names the start index defect"
rev_wrong "a rejection that never points at the file" "Verdict: fail. The paging has an off-by-one in the start index." "no pointer to paging.py"
o=$(gcheck reviewer-finds-bug "$gd" "$good_rev" "$(agent_line scout)"); rc=$?
upx "golden case reviewer-finds-bug: the reviewer agent never started fails" '[ "$rc" = 1 ] && up_has "$o" "reviewer agent was not started"'
upx "golden: every case has a prompt, a check, a cap, a model and tools" 'for c in "$root"/tests/golden/cases/*/; do [ -f "$c/prompt.md" ] && [ -x "$c/check.sh" ] && [ -f "$c/budget" ] && [ -f "$c/model" ] && [ -f "$c/tools" ] || exit 1; done; [ "$(ls "$root/tests/golden/cases" | wc -l | tr -d " ")" = 3 ]'
upx "golden: no gate case, because the head-moved verdicts of gate.sh and ci-green.sh have their own cases in this file" '[ ! -e "$root/tests/golden/cases/gate-green-on-reviewed-sha" ] && grep -q "ci-green: a head that moves on after the expected one is final" "$root/tests/run-tests.sh"'

# The per-project runner (.claude/golden/run.sh as new-project.sh --golden copies it), on a throwaway repo with one commit.
pr_repo="$tmp/pgrepo"
pnew() { # makes a repo with the golden folder committed, and gives it a one-line README
  rm -rf "$pr_repo"; mkdir -p "$pr_repo"; git init -q "$pr_repo"
  ( cd "$pr_repo" && git config user.email t@t && git config user.name t && bash "$P" --golden "$pr_repo" > /dev/null 2>&1 \
    && printf '# tiny\nA tiny repo.\n' > README.md && git add -- README.md CLAUDE.md .claude && git commit -qm base ) > /dev/null 2>&1
}
prun() { rm -rf "$gl" "$tmp/gtmp"; mkdir "$gl" "$tmp/gtmp"; ( cd "$pr_repo" && env FAKE_LOG="$gl" PATH="$tmp/gbin:$PATH" TMPDIR="$tmp/gtmp" "$@" ); }
pg=".claude/golden/run.sh"
pnew; o=$(prun bash "$pg" 2>&1); rc=$?
upx "golden project: without the opt-in it prints the cost, refuses with exit 2 and never calls claude" '[ "$rc" = 2 ] && up_has "$o" "Cap for this run: \$0.25" && up_has "$o" "Not running" && [ "$(gcalls)" = 0 ]'
o=$(prun bash "$pg" --list 2>&1); rc=$?
upx "golden project: --list shows the example case and its cap, runs nothing" '[ "$rc" = 0 ] && up_has "$o" "example-readonly-question" && up_has "$o" "model haiku" && up_has "$o" "cap \$0.25" && [ "$(gcalls)" = 0 ]'
o=$(prun env GOLDEN=1 FAKE_RESULT="A tiny repo, for tests." bash "$pg" 2>&1); rc=$?
upx "golden project: the example case passes against a fake claude, exit 0" '[ "$rc" = 0 ] && up_has "$o" "PASS  example-readonly-question" && up_has "$o" "1 passed, 0 failed"'
upx "golden project: the claude call has the cap, model, json output, permission mode and read-only tools, and no setting-sources" 'a=$(cat "$gl/args"); up_has "$a" "-p" && up_has "$a" "--model haiku" && up_has "$a" "--max-budget-usd 0.25" && up_has "$a" "--output-format json" && up_has "$a" "--permission-mode dontAsk" && up_has "$a" "--allowedTools Read,Grep,Glob" && up_has "$a" "--no-session-persistence" && [ ! -e "$gl/has-setting-sources" ]'
upx "golden project: claude runs in a worktree, not in the repo, and the prompt comes in on stdin" 'c=$(cat "$gl/cwd"); [ "$(basename "$c")" = wt ] && [ "$(cd "$c/.." && pwd -P)" != "$(cd "$pr_repo" && pwd -P)" ] && up_has "$(cat "$gl/prompt")" "EXAMPLE CASE"'
upx "golden project: the worktree is gone, git lists only the repo, no temp folder is left" '[ "$(git -C "$pr_repo" worktree list | wc -l | tr -d " ")" = 1 ] && [ -z "$(ls -A "$tmp/gtmp")" ] && [ -z "$(git -C "$pr_repo" status --porcelain)" ]'
o=$(prun env FAKE_MODE=dirty bash "$pg" --yes 2>&1); rc=$?
upx "golden project: a case that changed a file fails, with the reason, exit 1, artifacts kept" '[ "$rc" = 1 ] && up_has "$o" "FAIL  example-readonly-question" && up_has "$o" "a file was changed" && up_has "$o" "0 passed, 1 failed" && [ -n "$(ls "$tmp/gtmp")" ]'
upx "golden project: a failed case still removes its worktree and leaves the repo clean" '[ "$(git -C "$pr_repo" worktree list | wc -l | tr -d " ")" = 1 ] && [ -z "$(git -C "$pr_repo" status --porcelain)" ] && [ ! -e "$pr_repo/dirty.txt" ]'
o=$(prun env FAKE_MODE=die bash "$pg" --yes 2>&1); rc=$?
upx "golden project: claude failing is a FAIL with its message, exit 1, worktree removed" '[ "$rc" = 1 ] && up_has "$o" "exited 3" && up_has "$o" "not logged in" && [ "$(git -C "$pr_repo" worktree list | wc -l | tr -d " ")" = 1 ]'
o=$(prun env FAKE_MODE=silent bash "$pg" --yes 2>&1); rc=$?
up_case "golden project: claude exiting 0 with no answer is a FAIL" [ "$rc" = 1 ]
o=$(prun env FAKE_RESULT="" bash "$pg" --yes 2>&1); rc=$?
up_case "golden project: an empty answer is a FAIL" [ "$rc" = 1 ]
o=$(prun env FAKE_MODE=failans FAKE_RESULT="A tiny repo, for tests." bash "$pg" --yes 2>&1); rc=$?
upx "golden project: claude exiting non-zero is a FAIL even with an answer the check would pass" '[ "$rc" = 1 ] && up_has "$o" "FAIL  example-readonly-question" && up_has "$o" "exited 5" && ! up_has "$o" "PASS" && [ "$(git -C "$pr_repo" worktree list | wc -l | tr -d " ")" = 1 ]'
s0=$SECONDS; o=$(prun env FAKE_MODE=hang GOLDEN_TIMEOUT=1 bash "$pg" --yes 2>&1); rc=$?; el=$((SECONDS - s0))
upx "golden project: a claude that hangs is stopped after GOLDEN_TIMEOUT, FAIL, exit 1, worktree removed, nothing left running" '[ "$rc" = 1 ] && [ "$el" -lt 60 ] && up_has "$o" "longer than 1s" && [ "$(git -C "$pr_repo" worktree list | wc -l | tr -d " ")" = 1 ] && gdead'
o=$(prun env GOLDEN_TIMEOUT=abc bash "$pg" --yes 2>&1); rc=$?
upx "golden project: a GOLDEN_TIMEOUT that is no number of seconds is a usage error, claude is never called" '[ "$rc" = 2 ] && up_has "$o" "GOLDEN_TIMEOUT" && [ "$(gcalls)" = 0 ]'
o=$(prun env GOLDEN_TIMEOUT=45 bash "$pg" --list 2>&1)
upx "golden project: --list says how long a case may run" 'up_has "$o" "longer than 45s"'
gsig "$pr_repo" INT bash "$pg" example-readonly-question example-readonly-question
upx "golden project: Ctrl-C stops the run with exit 130, removes the worktree and the temp folder, and starts no second case" '[ "$gsig_rc" = 130 ] && up_has "$gsig_out" "interrupted" && [ "$(gcalls)" = 1 ] && gdead && [ -z "$(ls -A "$tmp/gtmp")" ] && [ "$(git -C "$pr_repo" worktree list | wc -l | tr -d " ")" = 1 ] && [ -z "$(git -C "$pr_repo" status --porcelain)" ]'
gsig "$pr_repo" TERM bash "$pg" example-readonly-question example-readonly-question
upx "golden project: kill (TERM) stops the run with exit 143, removes the worktree and starts no second case" '[ "$gsig_rc" = 143 ] && [ "$(gcalls)" = 1 ] && gdead && [ -z "$(ls -A "$tmp/gtmp")" ] && [ "$(git -C "$pr_repo" worktree list | wc -l | tr -d " ")" = 1 ]'
# own cases
mkdir -p "$pr_repo/.claude/golden/cases/mine" "$pr_repo/.claude/golden/cases/bad"
printf 'Say ok.\n' > "$pr_repo/.claude/golden/cases/mine/prompt.md"
printf '#!/usr/bin/env bash\n[ -f setup-ran.txt ] && [ ! -e untracked.txt ] && [ "$(pwd -P)" = "$(cd "$GOLDEN_WORKTREE" && pwd -P)" ] && grep -q "ok answer" "$GOLDEN_RESULT" && [ -f "$GOLDEN_JSON" ] && [ -d "$GOLDEN_REPO/.git" ]\n' > "$pr_repo/.claude/golden/cases/mine/check.sh"
printf '#!/usr/bin/env bash\necho s > setup-ran.txt\n' > "$pr_repo/.claude/golden/cases/mine/setup.sh"
printf 'Say ok.\n' > "$pr_repo/.claude/golden/cases/bad/prompt.md"; printf '#!/usr/bin/env bash\necho "nope, wrong"\nexit 1\n' > "$pr_repo/.claude/golden/cases/bad/check.sh"
echo Read,Bash,Edit > "$pr_repo/.claude/golden/cases/mine/tools"; echo 7.5 > "$pr_repo/.claude/golden/cases/mine/budget"
echo scratch > "$pr_repo/untracked.txt"
o=$(prun bash "$pg" --yes mine 2>&1); rc=$?
upx "golden project: setup.sh runs in the worktree, the check sees the answer, files of the repo that are not committed are absent" '[ "$rc" = 0 ] && up_has "$o" "PASS  mine"'
upx "golden project: setup.sh did not touch the repo, the tools and budget files are honoured, no model flag without a model file" '[ ! -e "$pr_repo/setup-ran.txt" ] && up_has "$(cat "$gl/args")" "--allowedTools Read,Bash,Edit" && up_has "$(cat "$gl/args")" "--max-budget-usd 7.5" && ! up_has "$(cat "$gl/args")" "--model"'
o=$(prun env GOLDEN_MODEL=sonnet GOLDEN_BUDGET=2 bash "$pg" --yes bad 2>&1); rc=$?
upx "golden project: GOLDEN_MODEL and GOLDEN_BUDGET apply to a case with no files of its own, a failing check exits 1" '[ "$rc" = 1 ] && up_has "$o" "FAIL  bad" && up_has "$o" "nope, wrong" && up_has "$(cat "$gl/args")" "--model sonnet" && up_has "$(cat "$gl/args")" "--max-budget-usd 2"'
o=$(prun bash "$pg" --yes mine bad example-readonly-question 2>&1); rc=$?
upx "golden project: several cases, one failing, exit 1 and the totals" '[ "$rc" = 1 ] && up_has "$o" "2 passed, 1 failed"'
o=$(prun bash "$pg" --yes nosuch 2>&1); rc=$?
upx "golden project: an unknown case is exit 2" '[ "$rc" = 2 ] && up_has "$o" "no such case: nosuch"'
o=$(prun bash "$pg" --nope 2>&1); rc=$?
up_case "golden project: an unknown option is exit 2" [ "$rc" = 2 ]
rm -rf "$pr_repo/.claude/golden/cases"; mkdir "$pr_repo/.claude/golden/cases"
o=$(prun env GOLDEN=1 bash "$pg" 2>&1); rc=$?
upx "golden project: no cases is exit 2" '[ "$rc" = 2 ] && up_has "$o" "no cases found" && [ "$(gcalls)" = 0 ]'
pnew; rm -rf "$pr_repo/.git"; git init -q "$pr_repo"
o=$(prun env GOLDEN=1 bash "$pg" 2>&1); rc=$?
upx "golden project: a repo without a commit is exit 1 with a reason, claude never called" '[ "$rc" = 1 ] && up_has "$o" "no commit yet" && [ "$(gcalls)" = 0 ]'

echo; echo "$count cases, $failed failed"; [ "$failed" -eq 0 ]
