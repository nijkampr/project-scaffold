#!/bin/sh
# Cost fields for the Claude Code statusline, derived from ccusage.
# Needs: ccusage on PATH (npm i -g ccusage) and jq. If either is missing this prints nothing
# and exits 0; statusline-command.sh then leaves the cost fields out.
#
# Why not `ccusage statusline`: some ccusage 20.0.x releases add up today and the active block wrongly there.
# `daily`, `blocks` and `monthly` give correct numbers, so the fields are derived from those.
# "Today" comes from `daily` (one bucket per calendar day). Adding up session totals would count a session
# twice when it runs past midnight.
#
# Date formats differ: `daily[].period` is 2026-08-26 (with dashes), while `--since` wants 20260826.
#
# Upgrade hazard: this reads the ccusage 20.0.x JSON shape (.daily[], .blocks[], .monthly[], .period,
# .modelBreakdowns[].modelName and .cost). If a later version changes the shape, jq finds nothing and the
# fields show "-" without any error. Before you upgrade ccusage, check: ccusage daily --json | jq '.daily[-1]'
# No prices live here; all rates come from ccusage.
# A refresh that fails (no answer for the days, or output jq cannot read) is remembered for 60 seconds in
# ~/.claude/.cache/.refresh-failed. While that file is younger than that, no new refresh is started. A good refresh removes it.
#
# Usage:  statusline-cost.sh [session_id]    (the argument is not used any more, see f1)
# Output: one space-joined line, positional ("-" = unknown, dollar amounts without symbol):
#   0 <today> <block> <burn_per_hour> <block_mins_left> <top_pct> <vs7d_pct> <month>
#   f1 session   always 0. The session cost comes from Claude Code itself (see statusline-command.sh).
#                The field stays so the others keep their positions.
#   f2 today     calendar-day total
#   f3 block     cost of the active 5-hour block
#   f4 burn      dollars per hour in the active block
#   f5 left      minutes left in the active block
#   f6 top_pct   share of today's spend on the top-tier models, see CC_TOP_MODELS ("-" if nothing spent today)
#   f7 vs7d_pct  today against the average of the previous days in the last week, signed percent ("-" if no history)
#   f8 month     current calendar-month total (a floor: ccusage only sees this machine's logs)
#
# CC_TOP_MODELS: which models count as "top-tier" for f6. It is a regular expression matched, ignoring case,
# against the model names ccusage reports (for example claude-opus-4-1). The default lists the most expensive
# model families by name. Change it when your own most expensive models are called something else.
# An invalid expression is ignored and the default is used. A model without a name counts as not top-tier.

cache_dir="$HOME/.claude/.cache"
cache_file="$cache_dir/statusline-cost.json"
ttl=30                                   # seconds before the cache is refreshed in the background
fail_marker="$cache_dir/.refresh-failed" # touched when a refresh fails; see failed_lately
fail_wait=60                             # seconds during which a failed refresh is not tried again
top_models="${CC_TOP_MODELS:-opus|fable|mythos}"

command -v ccusage >/dev/null 2>&1 || exit 0
command -v jq >/dev/null 2>&1 || exit 0
mkdir -p "$cache_dir" 2>/dev/null
# A CC_TOP_MODELS that is not a valid regular expression falls back to the default, so it cannot break the refresh.
jq -n --arg t "$top_models" '"" | test($t; "i")' >/dev/null 2>&1 || top_models="opus|fable|mythos"

# File modification time in epoch seconds, on both Linux (GNU stat -c) and macOS (BSD stat -f).
# GNU is tried first because on GNU "stat -f" means something else (filesystem status). Prints 0 if unreadable.
mtime() {
  _m=$(stat -c %Y "$1" 2>/dev/null)
  case "$_m" in ''|*[!0-9]*) _m=$(stat -f %m "$1" 2>/dev/null) ;; esac
  case "$_m" in ''|*[!0-9]*) _m=0 ;; esac
  echo "$_m"
}

# True when a refresh failed less than fail_wait seconds ago. Without this, a ccusage that fails (not installed
# for this shell, no network, a changed output) would be started again on every render: three calls in the
# foreground when there is no cache, a new background refresh per render when the cache is old.
failed_lately() {
  [ -f "$fail_marker" ] || return 1
  _a=$(( $(date +%s) - $(mtime "$fail_marker") ))
  [ "$_a" -ge 0 ] && [ "$_a" -lt "$fail_wait" ]
}

refresh() {
  # Only one refresh at a time. Several sessions can render at once, and a refresh takes about 1.4 seconds
  # during which the cache still looks stale, so without a lock they would all start one.
  # The lock is a directory. A refresh that is killed (closed terminal, kill -9) never removes it, and
  # the cache would stay stale for good. A refresh takes seconds, so a lock older than 60 seconds is dead: remove it.
  if [ -d "$cache_dir/.lock" ] && [ $(( $(date +%s) - $(mtime "$cache_dir/.lock") )) -ge 60 ]; then
    rmdir "$cache_dir/.lock" 2>/dev/null
  fi
  mkdir "$cache_dir/.lock" 2>/dev/null || return 1
  trap 'rmdir "$cache_dir/.lock" 2>/dev/null' EXIT
  tmp="$cache_file.tmp.$$"
  today=$(date +%Y-%m-%d)          # with dashes, to match daily[].period
  # BSD date (-v) first, GNU date (-d) as the fallback.
  since=$(date -v-7d +%Y%m%d 2>/dev/null || date -d '7 days ago' +%Y%m%d)

  # daily, last 7 days: per-day totals and the model mix, for f2, f6 and f7.
  days=$(ccusage daily --since "$since" --json 2>/dev/null)
  # No answer for the days: remember the failure and stop, so blocks and monthly are not asked for nothing either.
  if [ -z "$days" ]; then
    touch "$fail_marker" 2>/dev/null
    rmdir "$cache_dir/.lock" 2>/dev/null
    return 1
  fi
  # blocks --active prints nothing when no 5-hour block is running. An empty answer would drop out of the
  # jq input below and shift the month into the block's place, so each answer is replaced by {} when empty.
  block=$(ccusage blocks --active --json 2>/dev/null); [ -n "$block" ] || block='{}'
  # monthly: the current month for the budget gauge. Match on .monthly[].period ("YYYY-MM"):
  # the .month field is null in ccusage 20.0.x.
  month=$(ccusage monthly --json 2>/dev/null); [ -n "$month" ] || month='{}'
  printf '%s\n%s\n%s\n' "$days" "$block" "$month" | jq -s --arg today "$today" --arg mon "$(date +%Y-%m)" --arg top "$top_models" '
    (.[0].daily // []) as $d
    | ($d | map(select(.period == $today)) | .[0]) as $t
    | ($d | map(select(.period != $today))) as $prev
    | ($t.totalCost // 0) as $td
    | {
        today:    $td,
        top_pct:  (if $td == 0 then null
                   else (($t.modelBreakdowns // [] | map(select((.modelName | type) == "string" and (.modelName | test($top; "i")))) | map(.cost) | add // 0) / $td * 100 | round)
                   end),
        vs7d_pct: (if ($prev | length) == 0 then null
                   else (($prev | map(.totalCost) | add) / ($prev | length)) as $avg
                        | (if $avg == 0 then null else (($td - $avg) / $avg * 100 | round) end)
                   end),
        block:    (.[1].blocks[0].costUSD // null),
        burn:     (.[1].blocks[0].burnRate.costPerHour // null),
        left:     (.[1].blocks[0].projection.remainingMinutes // null),
        month:    (.[2].monthly // [] | map(select(.period == $mon)) | .[0].totalCost // null)
      }' > "$tmp" 2>/dev/null && mv "$tmp" "$cache_file" && rm -f "$fail_marker" || { rm -f "$tmp"; touch "$fail_marker" 2>/dev/null; }
  rmdir "$cache_dir/.lock" 2>/dev/null
}

# A cache file that is not valid JSON (for example cut off by a crash) is rebuilt before it is shown.
# The check reads jq's output, not its exit status: jq 1.6 exits 0 for an empty file even with -e.
if [ "$(jq -r 'if type == "object" then "ok" else empty end' "$cache_file" 2>/dev/null)" != ok ]; then
  failed_lately && exit 0
  refresh || exit 0
else
  # A stale cache is shown as it is. The refresh runs in the background, so the status line never waits for ccusage.
  # The redirection sits outside the subshell, so the background job never holds the caller's stdout: statusline-command.sh
  # reads this script's output through a pipe, and under dash (sh on Debian and Ubuntu) a job that was redirected
  # only inside kept that pipe open until the refresh ended.
  age=$(( $(date +%s) - $(mtime "$cache_file") ))
  if [ "$age" -ge "$ttl" ] && ! failed_lately; then (refresh &) </dev/null >/dev/null 2>&1; fi
fi

jq -r '
  def money: if type == "number" then (. * 100 | round / 100 | tostring) else "-" end;
  def sign: if type != "number" then "-" elif . > 0 then "+" + (.|tostring) else (.|tostring) end;
  [ "0", (.today | money), (.block | money),
    (.burn | money), (.left | if type == "number" then tostring else "-" end),
    (.top_pct | if type == "number" and . >= 0 and . < 1000 then floor | tostring else "-" end), (.vs7d_pct | sign), (.month | money) ] | join(" ")
' "$cache_file" 2>/dev/null
