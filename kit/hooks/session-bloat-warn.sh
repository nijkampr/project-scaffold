#!/usr/bin/env bash
# session-bloat-warn.sh, UserPromptSubmit hook.
# Reads the current session's context size from the transcript (last assistant usage record)
# and nudges toward /clear once it is big enough that every turn re-sends a lot of tokens.
# See the kit README for the reasoning. Needs jq; without it the hook does nothing.
#
# Optional: set CC_PRICE_PER_MTOK to your cache-write price in dollars per million tokens
# to see an estimated dollar figure in the idle warning. Unset = tokens only.

# Thresholds (tokens of live context). Override via env if you want.
# Four-tier ladder: gentle -> firmer -> loud -> monster.
WARN_AT="${CC_BLOAT_WARN_AT:-150000}"   # gentle nudge
TIER2_AT="${CC_BLOAT_TIER2_AT:-200000}" # firmer
TIER3_AT="${CC_BLOAT_TIER3_AT:-250000}" # loud
NAG_AT="${CC_BLOAT_NAG_AT:-300000}"     # monster / clear now

# Hooks must never break a session: no jq means no warning, silently.
command -v jq >/dev/null 2>&1 || exit 0

# Epoch seconds from a UTC "YYYY-MM-DDTHH:MM:SS" string: BSD date (macOS) first, GNU date (Linux) second.
utc_epoch() {
  _e=$(date -j -u -f '%Y-%m-%dT%H:%M:%S' "$1" +%s 2>/dev/null)
  case "$_e" in ''|*[!0-9]*) _e=$(date -u -d "$1" +%s 2>/dev/null) ;; esac
  case "$_e" in ''|*[!0-9]*) return 1 ;; esac
  echo "$_e"
}

input=$(cat)
tp=$(printf '%s' "$input" | jq -r '.transcript_path // empty' 2>/dev/null)
[ -z "$tp" ] && exit 0
[ ! -f "$tp" ] && exit 0

# Most recent assistant usage record = what the next turn will re-send.
ctx=$(grep '"usage"' "$tp" 2>/dev/null | tail -1 | jq -r '
  (.message.usage // {}) as $u
  | (($u.input_tokens // 0)
     + ($u.cache_read_input_tokens // 0)
     + ($u.cache_creation_input_tokens // 0))
' 2>/dev/null)

# Numeric guard, bail silently on anything weird.
case "$ctx" in
  ''|*[!0-9]*) exit 0 ;;
esac
# Idle gap: the prompt cache has expired after a long pause, so this turn re-sends the whole
# context at full price. Warn the user (systemMessage, not context).
IDLE_AT="${CC_IDLE_WARN_MIN:-60}"
last=$(grep '"usage"' "$tp" 2>/dev/null | tail -1 | jq -r '.timestamp // empty' 2>/dev/null)
if [ -n "$last" ] && [ "$ctx" -ge 100000 ]; then
  ts="${last%%.*}"; ts="${ts%Z}"   # drop fractional seconds and a trailing Z (timestamps are UTC)
  lt=$(utc_epoch "$ts")
  if [ -n "$lt" ]; then
    idle=$(( ($(date -u +%s) - lt) / 60 ))
    if [ "$idle" -ge "$IDLE_AT" ]; then
      k=$((ctx / 1000)); cost=""
      if [ -n "${CC_PRICE_PER_MTOK:-}" ]; then
        usd=$(awk -v c="$ctx" -v p="$CC_PRICE_PER_MTOK" 'BEGIN{printf "%.2f", c*p/1e6}' 2>/dev/null)
        [ -n "$usd" ] && cost=" (about \$${usd})"
      fi
      msg="🧊 Idle ${idle}m: the cache expired. This turn re-sends ~${k}k tokens at full price${cost}. Dusting off an old session? /compact first, so later turns carry far less. New task: /clear."
      printf '{"systemMessage":%s}\n' "$(printf '%s' "$msg" | jq -Rs .)"
      exit 0
    fi
  fi
fi
[ "$ctx" -lt "$WARN_AT" ] && exit 0

k=$((ctx / 1000))
if [ "$ctx" -ge "$NAG_AT" ]; then
  msg="🔥 Context ~${k}k tokens. This is a monster session, you're re-sending ~${k}k tokens EVERY turn. If you're not mid-task on THIS exact thing, /clear now. (One task = one session.)"
elif [ "$ctx" -ge "$TIER3_AT" ]; then
  msg="🚨 Context ~${k}k tokens. Getting heavy, that's ~${k}k tokens re-sent per turn. Unless you're deep in THIS task, /clear before continuing."
elif [ "$ctx" -ge "$TIER2_AT" ]; then
  msg="⚠️ Context ~${k}k tokens and climbing. Every turn re-sends all of it. If the current thread is wrapping up or shifting topic, /clear now, don't drag it."
else
  msg="💸 Context ~${k}k tokens, every turn now re-sends all of it. New/unrelated task? /clear first."
fi

printf '{"systemMessage":%s}\n' "$(printf '%s' "$msg" | jq -Rs .)"
exit 0
