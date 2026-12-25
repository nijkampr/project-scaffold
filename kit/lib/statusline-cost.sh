#!/bin/sh
# Cost fields for the Claude Code statusline, derived from ccusage.
# Needs: ccusage on PATH (npm i -g ccusage) and jq. If either is missing this prints nothing
# and exits 0; statusline-command.sh then leaves the cost fields out.
# Checked with ccusage 20.1.3 (the current one), 20.0.1, 20.0.51, 19.0.3 and 18.0.11 (see docs/install.md).
#
# Why not `ccusage statusline`: some ccusage 20.0.x releases add up today and the active block wrongly there.
# `daily`, `blocks` and `monthly` give correct numbers, so the fields are derived from those.
# Claude Code only: from ccusage 19 on, `ccusage daily` and `ccusage monthly` add up every coding CLI found on the machine
# (Codex, Gemini CLI and others), so this asks for `ccusage claude daily`, `ccusage claude monthly` and `ccusage claude blocks`.
# ccusage 18 and older has no `claude` subcommand (there `daily` is Claude Code alone): the plain form is used when the
# `claude` form is not a command.
# "Today" comes from `daily` (one bucket per calendar day). Adding up session totals would count a session
# twice when it runs past midnight.
#
# Date formats differ: the day is 2026-08-26 (with dashes) in `.date` (the `claude` form and ccusage 18) or `.period` (the plain
# form of ccusage 19 and later), while `--since` wants 20260826. The month is `.month` or `.period` the same way.
#
# Upgrade hazard: this reads the ccusage 20 JSON shape (.daily[] with a date and a numeric totalCost, .blocks[], .monthly[],
# .modelBreakdowns[].modelName and .cost). If a later version changes the shape, the refresh counts as failed: the cache is
# removed and no cost field is printed, so the status line leaves them out. It never shows a made-up $0.00.
# Before you upgrade ccusage, check: ccusage claude daily --json | jq '.daily[-1]'
# No prices live here; all rates come from ccusage. It runs without its offline flag, so it downloads the public LiteLLM price
# list and also prices models that are newer than its built-in list (with that list alone such a model counts as $0). Without
# a network it falls back to the built-in prices. DO_NOT_TRACK=1 is set on every call, so ccusage sends no usage ping.
# The status line never waits for ccusage. With no cache yet this prints nothing and starts a refresh in the background;
# the next render has the numbers. Each ccusage call has a time limit (45 seconds, CC_CCUSAGE_TIMEOUT to change it): timeout(1)
# where there is one, perl's alarm on a stock macOS. Only one refresh runs at a time (see lock below).
# Old figures are not shown as current: a cache older than an hour, or from an earlier day, prints nothing until a refresh succeeds.
# A refresh that fails (no answer for the days, a timeout, or output jq cannot read) is remembered for 60 seconds in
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
#   f7 vs7d_pct  today so far against the daily average of the 7 days before it, signed percent ("-" until today has spend, or without history)
#   f8 month     current calendar-month total (a floor: ccusage only sees this machine's logs)
#
# CC_TOP_MODELS: which models count as "top-tier" for f6. It is a regular expression matched, ignoring case,
# against the model names ccusage reports (for example claude-opus-4-1). The default lists the most expensive
# model families by name. Change it when your own most expensive models are called something else.
# An invalid expression is ignored and the default is used. A model without a name counts as not top-tier.

cache_dir="$HOME/.claude/.cache"
cache_file="$cache_dir/statusline-cost.json"
ttl=30                                   # seconds before the cache is refreshed in the background
max_age=3600                             # seconds after which the cached figures are too old to show
fail_marker="$cache_dir/.refresh-failed" # touched when a refresh fails; see failed_lately
fail_wait=60                             # seconds during which a failed refresh is not tried again
lock="$cache_dir/.lock"                  # a folder; lock/pid holds the process id of the refresh that owns it
lock_dead=300                            # seconds after which a refresh that is still alive counts as hung
top_models="${CC_TOP_MODELS:-opus|fable|mythos}"
# ccusage needs about 20 seconds to fall back to its built-in prices on a network that drops requests, so the limit is well above that.
limit="${CC_CCUSAGE_TIMEOUT:-45}"; case "$limit" in ''|*[!0-9]*|0) limit=45 ;; esac
[ "${#limit}" -le 4 ] || limit=45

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
# for this shell, no network, a changed output) would be started again on every render.
failed_lately() {
  [ -f "$fail_marker" ] || return 1
  _a=$(( $(date +%s) - $(mtime "$fail_marker") ))
  [ "$_a" -ge 0 ] && [ "$_a" -lt "$fail_wait" ]
}

# Runs a command for at most $limit seconds, so a ccusage that hangs ends, with the children it started (timeout(1) signals its process group). timeout(1) is not on a stock macOS (it comes
# with coreutils), perl is. Without either the command runs unlimited, and the lock below keeps it to one at a time.
limited() {
  if command -v timeout >/dev/null 2>&1; then timeout "$limit" "$@"
  elif command -v perl >/dev/null 2>&1; then
    # The command runs in a group of its own, and the group is killed at the limit, so the child of a wrapper that does not exec
    # (a shell script, a node launcher) goes too. The group includes this perl, so its own status at the limit is 137 (killed by KILL), not the 124 of timeout(1): both mean a timeout.
    perl -e 'my $t = shift; setpgrp(0, 0); my $p = fork; if (!$p) { exec @ARGV or exit 127 }
      $SIG{TERM} = "IGNORE"; $SIG{ALRM} = sub { kill "TERM", -$$; select(undef, undef, undef, 0.2); kill "KILL", -$$; exit 124 };
      alarm $t; waitpid($p, 0); my $s = $?; exit(($s & 127) ? 128 + ($s & 127) : $s >> 8)' "$limit" "$@"
  else "$@"; fi
}

# True for the status of a call that was stopped: 124 from timeout(1), 137 from the perl limit, or any other signal.
cut_off() { [ "$1" -eq 124 ] || [ "$1" -ge 128 ]; }

# ccusage with the Claude Code only subcommand (ccusage 19 and later); old_form is set when ccusage has no such command.
old_form=""
ccu() { # <subcommand and options>
  if [ -n "$old_form" ]; then DO_NOT_TRACK=1 limited ccusage "$@" 2>/dev/null; else DO_NOT_TRACK=1 limited ccusage claude "$@" 2>/dev/null; fi
}

# The lock is a folder with the process id of the refresh inside. It is dead when that process is gone (a closed terminal,
# kill -9), or when it has run for lock_dead seconds, which is longer than the five calls a refresh can make at the default limit. A folder without a pid
# is a refresh that has not written it yet: left alone for 10 seconds, then dead.
lock_is_dead() {
  [ -d "$lock" ] || return 1
  _p=$(cat "$lock/pid" 2>/dev/null)
  _a=$(( $(date +%s) - $(mtime "$lock") ))
  case "$_p" in
    ''|*[!0-9]*) [ "$_a" -ge 10 ] ;;
    *) if kill -0 "$_p" 2>/dev/null; then [ "$_a" -ge "$lock_dead" ]; else return 0; fi ;;
  esac
}
refresh_running() { [ -d "$lock" ] && ! lock_is_dead; }

# Removes the lock, but only while it still names this process: when this refresh ran so long that another one took the lock
# over as hung, the lock is not ours any more.
unlock() { [ "$(cat "$lock/pid" 2>/dev/null)" = "$$" ] && { rm -f "$lock/pid"; rmdir "$lock" 2>/dev/null; }; return 0; }

refresh() {
  # Only one refresh at a time. Several sessions can render at once, and a refresh takes seconds during which the cache
  # still looks stale, so without a lock they would all start one.
  if lock_is_dead; then rm -f "$lock/pid"; rmdir "$lock" 2>/dev/null; fi
  mkdir "$lock" 2>/dev/null || return 1
  echo "$$" > "$lock/pid"
  trap unlock EXIT
  trap 'exit 1' HUP INT TERM
  tmp="$cache_file.tmp.$$"
  today=$(date +%Y-%m-%d)          # with dashes, to match the day in the answer
  # 7 days back from date +%s, formatted by jq (local time): date -v is BSD only, date -d is GNU only and busybox rejects it.
  since=$(jq -nr --argjson n "$(date +%s)" '$n - 7 * 86400 | strflocaltime("%Y%m%d")' 2>/dev/null)
  case "$since" in [0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]) ;; *) touch "$fail_marker" 2>/dev/null; return 1 ;; esac

  # daily, last 7 days: per-day totals and the model mix, for f2, f6 and f7.
  days=$(ccu daily --since "$since" --json); _d=$?
  if [ -z "$days" ]; then
    # No answer. When the claude subcommand does not exist (ccusage 18 and older) the plain command is Claude Code alone.
    # A call that was stopped is a failure, not a missing command.
    DO_NOT_TRACK=1 limited ccusage claude --help >/dev/null 2>&1; _rc=$?
    if [ "$_rc" -ne 0 ] && ! cut_off "$_rc"; then old_form=1; days=$(ccu daily --since "$since" --json); _d=$?; fi
  fi
  # No answer for the days, or a call that was stopped after it printed one: remember the failure and stop, so blocks and
  # monthly are not asked for nothing either.
  if [ -z "$days" ] || cut_off "$_d"; then
    touch "$fail_marker" 2>/dev/null
    return 1
  fi
  # A blocks or monthly call that was stopped has no answer, which is not the same as an empty one: the refresh fails and the
  # cache stays as it was, until it is too old to show.
  # blocks --active prints nothing when no 5-hour block is running. An empty answer would drop out of the
  # jq input below and shift the month into the block's place, so each answer is replaced by {} when empty.
  block=$(ccu blocks --active --json); if cut_off "$?"; then touch "$fail_marker" 2>/dev/null; return 1; fi
  [ -n "$block" ] || block='{}'
  # monthly: the current month for the budget gauge. Match on the month ("YYYY-MM").
  month=$(ccu monthly --json); if cut_off "$?"; then touch "$fail_marker" 2>/dev/null; return 1; fi
  [ -n "$month" ] || month='{}'
  printf '%s\n%s\n%s\n' "$days" "$block" "$month" | jq -s --arg today "$today" --arg mon "$(date +%Y-%m)" --arg top "$top_models" '
    def day: .date // .period;
    (.[0] | if type == "object" and (.daily | type) == "array"
               and (.daily | all(.[]; type == "object" and (day | type) == "string" and (.totalCost | type) == "number"))
            then .daily else error("unexpected shape") end) as $d
    | ($d | map(select(day == $today)) | .[0]) as $t
    | ($d | map(select(day != $today))) as $prev
    | ($t.totalCost // 0) as $td
    | (.[1] | if type == "object" and (.blocks | type) == "array" then .blocks[0] else null end) as $b
    | {
        day:      $today,
        today:    $td,
        top_pct:  (if $td == 0 then null
                   else (($t.modelBreakdowns // [] | map(select((.modelName | type) == "string" and (.modelName | test($top; "i")))) | map(.cost) | add // 0) / $td * 100 | round)
                   end),
        # Today so far against the average of the 7 days before it. The days ccusage returns are the days with spend, so the
        # sum is divided by 7, not by their number. Nothing is said until today has spend.
        vs7d_pct: (if $td == 0 or ($prev | length) == 0 then null
                   else (($prev | map(.totalCost) | add) / 7) as $avg
                        | (if $avg == 0 then null else (($td - $avg) / $avg * 100 | round) end)
                   end),
        block:    ($b.costUSD // null),
        burn:     ($b.burnRate.costPerHour // null),
        left:     ($b.projection.remainingMinutes // null),
        month:    ((.[2] | if type == "object" and (.monthly | type) == "array" then .monthly else [] end)
                   | map(select(type == "object" and (.month // .period) == $mon)) | .[0].totalCost // null)
      }' > "$tmp" 2>/dev/null && mv "$tmp" "$cache_file" && rm -f "$fail_marker" || {
    # An answer that does not look like what this script reads: no numbers rather than old or made-up ones.
    rm -f "$tmp" "$cache_file"; touch "$fail_marker" 2>/dev/null; return 1
  }
}

# The refresh runs as its own process (this script again, with --refresh), so its process id is its own and the lock can name it.
if [ "${1:-}" = --refresh ]; then refresh; exit 0; fi
start_refresh() { if ! refresh_running; then sh "$0" --refresh </dev/null >/dev/null 2>&1 & fi; }

# A cache file that is not valid JSON (for example cut off by a crash) is rebuilt before it is shown.
# The check reads jq's output, not its exit status: jq 1.6 exits 0 for an empty file even with -e.
if [ "$(jq -r 'if type == "object" then "ok" else empty end' "$cache_file" 2>/dev/null)" != ok ]; then
  # Nothing to show yet: start the refresh in the background and print nothing. The status line never waits for ccusage.
  failed_lately || start_refresh
  exit 0
else
  # A cache older than ttl is shown as it is while it is refreshed, unless it is too old (see below). The refresh runs in the background, so the status line never waits for ccusage.
  # The redirections sit on the background job itself, so it never holds the caller's stdout: statusline-command.sh
  # reads this script's output through a pipe, and under dash (sh on Debian and Ubuntu) a job that was redirected
  # only inside kept that pipe open until the refresh ended.
  age=$(( $(date +%s) - $(mtime "$cache_file") ))
  current=1
  # A negative age (the clock went back, the file time is ahead of it) says nothing about how old the figures are.
  [ "$age" -ge 0 ] && [ "$age" -lt "$max_age" ] && [ "$(jq -r '.day' "$cache_file" 2>/dev/null)" = "$(date +%Y-%m-%d)" ] || current=""
  if { [ "$age" -ge "$ttl" ] || [ -z "$current" ]; } && ! failed_lately; then start_refresh; fi
  # Figures of an hour ago or of another day would read as today's: print nothing, so the status line leaves them out.
  [ -n "$current" ] || exit 0
fi

jq -r '
  def money: if type == "number" and . >= 0 and . <= 1000000000 then (. * 100 | round / 100 | tostring) else "-" end;
  def sign: if type != "number" or . > 1000000 or . < -1000000 then "-" elif . > 0 then "+" + (.|tostring) else (.|tostring) end;
  [ "0", (.today | money), (.block | money),
    (.burn | money), (.left | if type == "number" and . >= 0 and . < 1000000000 then tostring else "-" end),
    (.top_pct | if type == "number" and . >= 0 and . < 1000 then floor | tostring else "-" end), (.vs7d_pct | sign), (.month | money) ] | join(" ")
' "$cache_file" 2>/dev/null
