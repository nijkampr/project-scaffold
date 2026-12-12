#!/bin/sh
# Cost fields for the Claude Code statusline, derived from ccusage.
# Needs: ccusage on PATH (npm i -g ccusage) and jq. If either is missing this prints nothing
# and exits 0; statusline-command.sh then hides the cost fields (and shows a one-time hint).
#
# Why not `ccusage statusline`: some ccusage 20.0.x releases aggregate today/block wrongly there.
# `daily`, `blocks` and `monthly` are correct, so the fields are derived from those.
# "Today" comes from `daily` (calendar-day buckets), never from summing session lifetimes,
# which double-counts sessions that cross midnight.
#
# DATE-FORMAT NOTE: `daily[].period` is ISO-dashed (2026-08-26), while `--since` wants YYYYMMDD.
#
# UPGRADE HAZARD: written against the ccusage 20.0.x JSON shape (.daily[], .blocks[], .monthly[],
# .period, .modelBreakdowns[].modelName/.cost). The jq swallows errors and defaults to null/0, so a
# changed shape shows "-" silently. Before bumping ccusage, check: ccusage daily --json | jq '.daily[-1]'
# No prices live here; all rates come from ccusage.
#
# Usage:  statusline-cost.sh <session_id>
# Output: one space-joined line, positional ("-" = unknown, dollar amounts without symbol):
#   <session> <today> <block> <burn_per_hour> <block_mins_left> <opus_pct> <vs7d_pct> <month>
#   f1 session   placeholder; the real value comes from Claude Code itself (see statusline-command.sh)
#   f2 today     calendar-day total
#   f3 block     active 5h block cost
#   f4 burn      dollars per hour in the active block
#   f5 left      minutes left in the active block
#   f6 opus_pct  share of today's spend on Opus-class models ("-" if idle)
#   f7 vs7d_pct  today vs trailing 7-day average, signed percent ("-" if no history)
#   f8 month     current calendar-month total (treat as a floor; your billing console is the truth)

session_id="$1"
cache_dir="$HOME/.claude/.cache"
cache_file="$cache_dir/statusline-cost.json"
ttl=30

command -v ccusage >/dev/null 2>&1 || exit 0
command -v jq >/dev/null 2>&1 || exit 0
mkdir -p "$cache_dir" 2>/dev/null

# File modification time in epoch seconds, on both Linux (GNU stat -c) and macOS (BSD stat -f).
# GNU first: on GNU, "stat -f" means something else (filesystem status). Prints 0 if unreadable.
mtime() {
  _m=$(stat -c %Y "$1" 2>/dev/null)
  case "$_m" in ''|*[!0-9]*) _m=$(stat -f %m "$1" 2>/dev/null) ;; esac
  case "$_m" in ''|*[!0-9]*) _m=0 ;; esac
  echo "$_m"
}

refresh() {
  # Single-flight: several sessions render at once, and a refresh takes ~1.4s during
  # which the cache mtime is still stale, without this they all pile on.
  # A refresh killed mid-flight (closed terminal, SIGKILL) skips the trap and orphans
  # the lock, freezing the cache forever (happened 2026-11-14 → 11-18, 4 days stale).
  # A refresh takes ~1.4s, so any lock older than 60s is dead: clear it.
  if [ -d "$cache_dir/.lock" ] && [ $(( $(date +%s) - $(mtime "$cache_dir/.lock") )) -ge 60 ]; then
    rmdir "$cache_dir/.lock" 2>/dev/null
  fi
  mkdir "$cache_dir/.lock" 2>/dev/null || return 1
  trap 'rmdir "$cache_dir/.lock" 2>/dev/null' EXIT
  tmp="$cache_file.tmp.$$"
  today=$(date +%Y-%m-%d)          # dashed, matches daily[].period
  # BSD date (-v) first, GNU date (-d) as fallback.
  since=$(date -v-7d +%Y%m%d 2>/dev/null || date -d '7 days ago' +%Y%m%d)

  # f1 (this session) now comes from Claude Code's runtime .cost on stdin (wired
  # in statusline-command.sh), no ccusage session round-trip. Empty placeholder
  # keeps the jq input indices stable ([1]=daily, [2]=block, [3]=month).
  sessions='{}'
  # daily (last 7d): honest calendar-day totals + model mix for f2/f6/f7.
  days=$(ccusage daily --since "$since" --json 2>/dev/null)
  block=$(ccusage blocks --active --json 2>/dev/null)
  # monthly: current-month total for the monthly budget gauge. `.monthly[].period` is
  # "YYYY-MM" (NOT `.month`, which is null in 20.0.x, landmine).
  month=$(ccusage monthly --json 2>/dev/null)
  if [ -z "$days" ]; then
    rmdir "$cache_dir/.lock" 2>/dev/null
    return 1
  fi
  printf '%s\n%s\n%s\n%s\n' "$sessions" "$days" "$block" "$month" | jq -s --arg today "$today" --arg mon "$(date +%Y-%m)" '
    (.[1].daily // []) as $d
    | ($d | map(select(.period == $today)) | .[0]) as $t
    | ($d | map(select(.period != $today))) as $prev
    | ($t.totalCost // 0) as $td
    | {
        sessions: (.[0].session // [] | map({key: .period, value: .totalCost}) | from_entries),
        today:    $td,
        opus_pct: (if $td == 0 then null
                   else (($t.modelBreakdowns // [] | map(select(.modelName | test("opus|fable|mythos"))) | map(.cost) | add // 0) / $td * 100 | round)
                   end),
        vs7d_pct: (if ($prev | length) == 0 then null
                   else (($prev | map(.totalCost) | add) / ($prev | length)) as $avg
                        | (if $avg == 0 then null else (($td - $avg) / $avg * 100 | round) end)
                   end),
        block:    (.[2].blocks[0].costUSD // null),
        burn:     (.[2].blocks[0].burnRate.costPerHour // null),
        left:     (.[2].blocks[0].projection.remainingMinutes // null),
        month:    (.[3].monthly // [] | map(select(.period == $mon)) | .[0].totalCost // null)
      }' > "$tmp" 2>/dev/null && mv "$tmp" "$cache_file" || rm -f "$tmp"
  rmdir "$cache_dir/.lock" 2>/dev/null
}

# Validity, not just non-emptiness, a truncated cache must be rebuilt, not rendered.
if ! jq -e . "$cache_file" >/dev/null 2>&1; then
  refresh || exit 0
else
  # Stale cache still renders immediately; refresh detaches so the prompt never blocks.
  age=$(( $(date +%s) - $(mtime "$cache_file") ))
  [ "$age" -ge "$ttl" ] && (refresh >/dev/null 2>&1 &)
fi

jq -r --arg sid "$session_id" '
  def money: if . == null then "-" else (. * 100 | round / 100 | tostring) end;
  def sign: if . == null then "-" elif . > 0 then "+" + (.|tostring) else (.|tostring) end;
  # A session younger than the last refresh is not in ccusage yet: show 0, not a dash.
  [ (.sessions[$sid] // 0 | money), (.today | money), (.block | money),
    (.burn | money), (.left // "-" | tostring),
    (.opus_pct // "-" | tostring), (.vs7d_pct | sign), (.month | money) ] | join(" ")
' "$cache_file" 2>/dev/null
