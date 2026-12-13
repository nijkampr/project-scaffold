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
# Start clean: nothing from the caller's shell may change a result. Every CC_* switch, the subagent model, the CI gate
# and Sonar variables go, and git reads neither the caller's config files nor the system ones.
for v in $(env | sed -n 's/^\(CC_[A-Za-z0-9_]*\)=.*/\1/p'); do unset "$v"; done
unset CLAUDE_CODE_SUBAGENT_MODEL CI_CHECK SONAR_PROJECT SONAR_TOKEN
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 XDG_CONFIG_HOME="$tmp/xdg"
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
shows_re() { # <description> <json> <regex that must match, "" = none> <regex that must not match, "" = none>
  local o; o=$(line "$2"); count=$((count + 1))
  if { [ -z "$3" ] || [[ "$o" =~ $3 ]]; } && { [ -z "$4" ] || ! [[ "$o" =~ $4 ]]; }; then echo "ok    $1"
  else failed=$((failed + 1)); echo "FAIL  $1: want /$3/, not /$4/, got: $o"; fi
}
CC_STATUS_USAGE=both shows "both: dollars too"  "$sub" 'session $12.35' ""
CC_STATUS_USAGE=off  shows "off: no limits"     "$sub" "ctx" "week"
echo 'echo "0 8.5 2 3.25 60 82 +40 120.5"' > "$tmp/home/.claude/lib/statusline-cost.sh"
shows "pay per use with ccusage: today"  "{$base}" 'today $8.50 +40% vs week' "month"
CC_MONTH_BUDGET=300 shows "month against a budget"   "{$base}" 'month $120.50 of $300' ""
CC_MONTH_BUDGET=abc shows "budget that is no number" "{$base}" 'today $8.50' "month"
CC_MONTH_BUDGET=00 shows_re "budget written as 00 counts as unset" "{$base}" 'today \$8\.50' 'month|division|rror'
CC_MONTH_BUDGET=0 shows_re "budget 0 counts as unset" "{$base}" 'today \$8\.50' 'month|division|rror'
CC_MONTH_BUDGET=0300 shows "budget with a leading zero is read as decimal" "{$base}" 'month $120.50 of $300' "division"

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
shows "reset time as text is left out"   "$(rl '"soon"')" "" "resets in"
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
# Input that is valid JSON but not an object prints just the name.
exactly() { local o; o=$(line "$2"); count=$((count + 1)); if [ "$o" = "$3" ]; then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1: want '$3', got: $o"; fi; }
exactly "stdin: array"          '[1,2]'  "Claude"
exactly "stdin: string"         '"text"' "Claude"
exactly "stdin: number"         '42'     "Claude"
exactly "stdin: null"           'null'   "Claude"
exactly "stdin: broken JSON"    '{"a":'  "Claude"
# Dollars are written with a point under a locale that uses a comma (awk would print 12,35).
loc=""; for l in nl_NL.UTF-8 de_DE.UTF-8 fr_FR.UTF-8 nl_BE.UTF-8 nl_NL.ISO8859-1 de_DE.ISO8859-1 fr_CH.ISO8859-15 nl_BE; do
  [ "$(LC_ALL=$l awk 'BEGIN { printf "%.1f", 1.5 }' 2>/dev/null)" = "1,5" ] && { loc=$l; break; }; done
if [ -n "$loc" ]; then LC_ALL=$loc shows "dollars keep the point under $loc" "{$base}" 'session $12.35' ","
else echo "skip  dollars under a comma locale: no locale on this machine makes awk print a comma"; fi
CC_STATUS_USAGE=limits shows "limits: shows the limits"     "$sub" "week 63%" "session"
CC_STATUS_USAGE=limits shows "limits: hides the dollars"    "{$base}" "ctx" '$'
CC_STATUS_USAGE=cost   shows "cost: shows the session"      "$sub" 'session $12.35' "week"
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
shows "git: not a repository"            "{\"model\":{\"display_name\":\"M\"},\"cwd\":\"$tmp\"}" "M" "fatal"

# --- cost helper: an empty "blocks" answer must not shift the month figure
mkdir -p "$tmp/cbin" "$tmp/chome"
cat > "$tmp/cbin/ccusage" <<'C'
#!/bin/sh
case "$1" in
  daily) printf '{"daily":[{"period":"%s","totalCost":10,"modelBreakdowns":[{"modelName":"claude-opus-9","cost":6},{"modelName":"claude-haiku-9","cost":4}]}]}' "$(date +%Y-%m-%d)" ;;
  blocks) [ -n "${BLOCKS:-}" ] && printf '%s' "$BLOCKS" ;;
  monthly) printf '{"monthly":[{"period":"%s","totalCost":123.4}]}' "$(date +%Y-%m)" ;;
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
CC_DELEGATE_AT=1 hookis "nudge: counter file with a command in it counts as 0" delegation-nudge.sh "$(rcall inj)" "1 heavy" "rror"
expect_no_pwn "counter file content was not executed"
state dig 5
CC_DELEGATE_AT=6 hookis "nudge: counter file with digits is used" delegation-nudge.sh "$(rcall dig)" "6 heavy" ""
state oct 08
CC_DELEGATE_AT=9 hookis "nudge: counter file with a leading zero is decimal" delegation-nudge.sh "$(rcall oct)" "9 heavy" "rror"
# The same with a payload short enough to pass the length check, so only the digits check can stop it.
state sht 'a[$(>pw)]'; cd "$tmp/hooktmp"; rm -f pw
CC_DELEGATE_AT=1 hookis "nudge: short counter file with a command in it counts as 0" delegation-nudge.sh "$(rcall sht)" "1 heavy" "rror"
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
for c in 'cat notes.txt' 'git log; tail -n 5 x' 'kubectl -n x logs pod' 'rg foo src' 'curl -s example.com' 'find . -name x'; do
  i=$((i + 1)); CC_DELEGATE_AT=1 hookis "nudge: heavy Bash command counts: $c" delegation-nudge.sh "$(bcall "hb$i" "$c")" "1 heavy" ""
done
for c in 'ls -la' 'git status' 'npm test' 'echo cat'; do
  i=$((i + 1)); CC_DELEGATE_AT=1 hookis "nudge: light Bash command does not count: $c" delegation-nudge.sh "$(bcall "hb$i" "$c")" "" ""
done
# Settings that are not plain digits use the default (6 here) and print no error.
state nan 5
CC_DELEGATE_AT=abc hookis "nudge: CC_DELEGATE_AT that is text uses the default" delegation-nudge.sh "$(rcall nan)" "6 heavy" "rror"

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

# A symlink where the state file goes is never written through.
nolink() { # <description> <suffix of the state file that is a symlink, "" for the counter> <hook input for session lk>
  local tgt="$tmp/linktarget" o; rm -f "$tmp/hooktmp"/cc-delegate-lk*; echo keep > "$tgt"; ln -s "$tgt" "$tmp/hooktmp/cc-delegate-lk$2"
  printf '%s' "$3" | hook delegation-nudge.sh >/dev/null; count=$((count + 1)); o=$(cat "$tgt")
  if [ "$o" = keep ]; then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1: the file behind the symlink now says: $o"; fi
}
nolink "nudge: counter that is a symlink is not written"      ""      "$(rcall lk)"
nolink "nudge: counter that is a symlink is not reset by a spawn" ""   '{"session_id":"lk","tool_name":"Agent","tool_input":{"model":"haiku"}}'
nolink "nudge: turn file that is a symlink is not written"    ".turn" '{"session_id":"lk","prompt_id":"p1","tool_name":"Read","tool_input":{}}'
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
bloat "bloat: first tier tells you to carry on mid-build" "$(transcript 5 1000 100000 49000)" "In the middle of a build, carry on." "don't /clear"
bloat "bloat: first tier is the gentle one" "$(transcript 5 1000 100000 49000)" "every turn now re-sends" "very large"
bloat "bloat: second tier" "$(transcript 5 0 210000 0)" "and climbing" "very large"
bloat "bloat: second tier says not to clear mid-build" "$(transcript 5 0 210000 0)" "don't /clear: the progress log carries the state" "carry on."
bloat "bloat: third tier" "$(transcript 5 0 260000 0)" "getting large" "climbing"
bloat "bloat: third tier says to keep the log current" "$(transcript 5 0 260000 0)" "keep the progress log current" "don't /clear"
bloat "bloat: very large tier" "$(transcript 5 0 320000 0)" "very large" "getting large"
bloat "bloat: very large tier says not to clear mid-build" "$(transcript 5 0 320000 0)" "don't /clear: the progress log carries the state across a summary" "carry on."
bloat "bloat: after an hour idle, compact first" "$(transcript 7200 0 200000 0)" "/compact first" "Context ~"
bloat "bloat: after an hour idle, clear is for unrelated work" "$(transcript 7200 0 200000 0)" "Starting something unrelated? /clear." "Context ~"
bloat "bloat: idle but small is quiet" "$(transcript 7200 0 90000 0)" "" ""
bloat "bloat: 59 minutes is not idle" "$(transcript 3540 0 120000 0)" "" "Idle"
CC_IDLE_WARN_MIN=10 bloat "bloat: idle limit from the environment" "$(transcript 1200 0 120000 0)" "Idle 20m" ""
# jq writes a huge sum as 1e+19, which is text to [ and must not reach it.
bloat "bloat: a size with an exponent is ignored" "$(transcript 5 1e19 0 0)" "" ""
# Settings that are not plain digits use their defaults and print no error.
CC_BLOAT_WARN_AT=abc  bloat "bloat: CC_BLOAT_WARN_AT as text uses the default"  "$(transcript 5 0 160000 0)" "~160k tokens" "rror"
CC_BLOAT_TIER2_AT=abc bloat "bloat: CC_BLOAT_TIER2_AT as text uses the default" "$(transcript 5 0 210000 0)" "and climbing" "rror"
CC_BLOAT_TIER3_AT=abc bloat "bloat: CC_BLOAT_TIER3_AT as text uses the default" "$(transcript 5 0 260000 0)" "getting large" "rror"
CC_BLOAT_NAG_AT=abc   bloat "bloat: CC_BLOAT_NAG_AT as text uses the default"   "$(transcript 5 0 320000 0)" "very large" "rror"
CC_IDLE_WARN_MIN=abc  bloat "bloat: CC_IDLE_WARN_MIN as text uses the default"  "$(transcript 7200 0 200000 0)" "/compact first" "rror"
# Long idle times are shown as hours and days.
bloat "bloat: idle 90 minutes is shown in minutes" "$(transcript 5400 0 200000 0)" "Idle 90m:" ""
bloat "bloat: idle 3 hours is shown in hours"      "$(transcript 10800 0 200000 0)" "Idle 3h:" "m:"
bloat "bloat: idle 3 days is shown in days"        "$(transcript 259200 0 200000 0)" "Idle 3d:" "h:"
bloat "bloat: no transcript is quiet" '{"transcript_path":"/nonexistent"}' "" ""

# --- gate.sh: the optional quality-gate line is for information only
mkdir -p "$tmp/sbin"
cat > "$tmp/sbin/curl" <<'C'
#!/usr/bin/env bash
ps -axo args= > "$SONAR_LOG.ps" 2>/dev/null
printf '%s\n' "$*" > "$SONAR_LOG.args"
cat > "$SONAR_LOG.stdin"
[ "${SONAR_FAIL:-0}" = 1 ] && exit 22
echo '{"projectStatus":{"status":"ERROR"}}'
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
SONAR_FAIL=1 sonar_case "sonar: curl failure prints unknown"          "$(pr "[$good]")" 0 GREEN unknown
SC_PROJECT='my-org_repo.x:y' sonar_case "sonar: project with dot, colon and hyphen is read" "$(pr "[$good]")" 0 GREEN ERROR
SC_TOKEN='abc"s3cr3t' sonar_case "sonar: token with a quote is skipped"          "$(pr "[$good]")" 0 GREEN unknown nocurl
SC_TOKEN='abc\s3cr3t' sonar_case "sonar: token with a backslash is skipped"     "$(pr "[$good]")" 0 GREEN unknown nocurl
SC_TOKEN=$'abc\ns3cr3t' sonar_case "sonar: token with a newline is skipped"     "$(pr "[$bad]")" 1 RED unknown nocurl
SC_PROJECT='org_repo&x=1' sonar_case "sonar: project with an ampersand is skipped" "$(pr "[$good]")" 0 GREEN unknown nocurl
SC_PROJECT='org repo' sonar_case "sonar: project with a space is skipped"        "$(pr "[$good]")" 0 GREEN unknown nocurl
SC_PROJECT='org/repo' sonar_case "sonar: project with a slash is skipped"        "$(pr "[$good]")" 0 GREEN unknown nocurl
SC_PR='1x' sonar_case "sonar: PR argument that is no number is skipped"          "$(pr "[$good]")" 0 GREEN unknown nocurl
SC_PR='1&a=b' sonar_case "sonar: PR argument with an ampersand is skipped"       "$(pr "[$good]")" 0 GREEN unknown nocurl
mkdir -p "$tmp/nocurl"; for t in gh jq bash cat; do ln -sf "$(command -v $t)" "$tmp/nocurl/$t"; done
SC_PATH="$tmp/nocurl" sonar_case "sonar: curl missing prints unknown"            "$(pr "[$good]")" 0 GREEN unknown nocurl

echo; echo "$count cases, $failed failed"; [ "$failed" -eq 0 ]
