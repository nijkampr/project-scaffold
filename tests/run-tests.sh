#!/usr/bin/env bash
# Usage: bash tests/run-tests.sh
# Runs gate.sh and ci-green.sh against a fake gh, and the status line with made-up input. No network, nothing outside a temporary folder.
set -u
root="$(cd "$(dirname "$0")/.." && pwd)"
S="$root/template-run/.claude"
tmp="$(mktemp -d "${TMPDIR:-/tmp}/scaffold-test.XXXXXX")"; trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/bin"
# Each call prints the next file in $FAKE (1, 2, ...), and the last one from then on. A file with "fail" makes gh fail.
cat > "$tmp/bin/gh" <<'G'
#!/usr/bin/env bash
echo "hint: noise on stderr" >&2
n=$(( $(cat "$FAKE/n" 2>/dev/null || echo 0) + 1 )); echo "$n" > "$FAKE/n"
while [ ! -f "$FAKE/$n" ]; do n=$((n - 1)); done
[ "$(cat "$FAKE/$n")" = fail ] && exit 1
cat "$FAKE/$n"
G
chmod +x "$tmp/bin/gh"
export PATH="$tmp/bin:$PATH" CI_GREEN_INTERVAL=0 CI_GREEN_MAX_TRIES=8
unset CI_CHECK SONAR_PROJECT SONAR_TOKEN
failed=0; count=0

pr() { printf '{"state":"%s","headRefOid":"%s","mergeStateStatus":"CLEAN","statusCheckRollup":%s}' "${2:-OPEN}" "${3:-aaaaaaaaaaaa}" "$1"; }
run() { printf '{"name":"%s","status":"%s","conclusion":%s}' "$1" "$2" "$3"; }
check() { # <description> <gate exit> <ci-green exit> <ci-green verdict> <gh answer>...
  local what=$1 wg=$2 wc=$3 wv=$4 i=0 g c out; shift 4
  FAKE="$tmp/case"; export FAKE; rm -rf "$FAKE"; mkdir "$FAKE"
  for a in "$@"; do i=$((i + 1)); printf '%s' "$a" > "$FAKE/$i"; done
  bash "$S/gate.sh" 1 ${SHA+"$SHA"} >/dev/null 2>&1; g=$?
  rm -f "$FAKE/n"
  out=$(bash "$S/ci-green.sh" 1 2>/dev/null); c=$?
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

export CI_CHECK=a
check "deciding check green, other busy"  0 0 GREEN "$(pr "[$good,$busy]")"
check "deciding check missing"            3 3 TIMEOUT "$(pr "[$(run z COMPLETED '"SUCCESS"')]")"
check "deciding check skipped"            1 1 RED "$(pr "[$(run a COMPLETED '"SKIPPED"')]")"
check "deciding check twice, one failed"  1 1 RED "$(pr "[$good,$(run a COMPLETED '"FAILURE"')]")"
check "deciding check running, then a new push" 3 1 HEAD_MOVED "$(pr "[$(run a IN_PROGRESS '""')]")" "$(pr "[$good]" OPEN bbbbbbbbbbbb)"
SHA=bbbbbbb check "deciding check green, expected head differs" 1 0 GREEN "$(pr "[$good]")"

# A wrong PR number has to stop at the first call, not after five tries.
unset CI_CHECK; FAKE="$tmp/case"; rm -rf "$FAKE"; mkdir "$FAKE"; printf fail > "$FAKE/1"
bash "$S/ci-green.sh" 1 >/dev/null 2>&1; count=$((count + 1))
if [ "$(cat "$FAKE/n")" = 1 ]; then echo "ok    wrong PR number stops at once"; else failed=$((failed + 1)); echo "FAIL  wrong PR number: gh was called $(cat "$FAKE/n") times"; fi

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
CC_STATUS_USAGE=both shows "both: dollars too"  "$sub" 'session $12.35' ""
CC_STATUS_USAGE=off  shows "off: no limits"     "$sub" "ctx" "week"
echo 'echo "0 8.5 2 3.25 60 82 +40 120.5"' > "$tmp/home/.claude/lib/statusline-cost.sh"
shows "pay per use with ccusage: today"  "{$base}" 'today $8.50 +40% vs week' "month"
CC_MONTH_BUDGET=300 shows "month against a budget"   "{$base}" 'month $120.50 of $300' ""
CC_MONTH_BUDGET=abc shows "budget that is no number" "{$base}" 'today $8.50' "month"

echo; echo "$count cases, $failed failed"; [ "$failed" -eq 0 ]
