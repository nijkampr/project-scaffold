#!/usr/bin/env bash
# session-bloat-warn.sh, UserPromptSubmit hook.
# Reads the size of the conversation from the transcript and warns when every turn re-sends a lot of tokens.
# Needs jq; without it the hook does nothing. The advice is the same at every size and after a pause: finish the
# current step, run /handoff, start a fresh session and run /pickup there. The progress log carries the state.
#
# Who sees the warning (SCAFFOLD_CONTEXT_WARN):
#   both   (default) one line for you (systemMessage) and a short instruction for the model (additionalContext)
#   user   the line for you only
#   model  the instruction for the model only, so a coordinating session can propose the handoff itself
#   off    nothing
# Any other value acts as both. Output format: https://code.claude.com/docs/en/hooks (UserPromptSubmit).
#
# The size warning is not repeated on every prompt: it comes again only after the context has grown by 50k tokens
# since the last warning (or has shrunk, after a /compact or /clear). The count is kept per session in a small file
# in the temp folder. Without a session_id in the input there is nothing to key it on, and it warns every time.
# The idle warning is not limited this way: the next prompt after it has a fresh cache. It does set the baseline
# when the context is at or over the first threshold (the size warning right after it would repeat the advice), and leaves it alone below.
#
# The size is what the next turn re-sends: input tokens + cache read + cache write of the last reply that
# has a usage record. Output tokens are not counted. After a /compact (a compact boundary line with
# compactMetadata.postTokens, newer than the last usage record) the size is postTokens and the idle warning is skipped. The numbers in the messages are that sum divided by 1000.
#
# Settings (environment variables, all optional):
#   CC_BLOAT_WARN_AT=150000   first, gentle warning, in tokens
#   CC_BLOAT_TIER2_AT=200000  firmer wording
#   CC_BLOAT_TIER3_AT=250000  firmer again
#   CC_BLOAT_NAG_AT=300000    "very large"
#   CC_IDLE_WARN_MIN=60       minutes of idle time after which the cache counts as expired (use 5 for the 5-minute cache)
#   CC_PRICE_PER_MTOK         your cache-write price in dollars per million tokens, for an estimated dollar figure in
#                             the idle warning. A plain positive number only (digits, optional decimal part);
#                             anything else, or unset = tokens only.

# Size thresholds in tokens. Override with the CC_BLOAT_* variables.
# Four steps: from a gentle reminder to "very large". The advice is the same, the wording gets firmer.
WARN_AT="${CC_BLOAT_WARN_AT:-150000}"
TIER2_AT="${CC_BLOAT_TIER2_AT:-200000}"
TIER3_AT="${CC_BLOAT_TIER3_AT:-250000}"
NAG_AT="${CC_BLOAT_NAG_AT:-300000}"
# A setting that is not plain digits (up to 9) falls back to its default, so [ never sees text.
digits_or() { case "$1" in ''|*[!0-9]*) echo "$2" ;; *) if [ "${#1}" -le 9 ]; then echo "$1"; else echo "$2"; fi ;; esac; }
WARN_AT=$(digits_or "$WARN_AT" 150000); TIER2_AT=$(digits_or "$TIER2_AT" 200000)
TIER3_AT=$(digits_or "$TIER3_AT" 250000); NAG_AT=$(digits_or "$NAG_AT" 300000)

# Hooks must never break a session: no jq means no warning, silently.
MODE="${SCAFFOLD_CONTEXT_WARN:-both}"
case "$MODE" in user|model|both|off) ;; *) MODE=both ;; esac
[ "$MODE" = off ] && exit 0
command -v jq >/dev/null 2>&1 || exit 0

# Epoch seconds from a UTC "YYYY-MM-DDTHH:MM:SS" string: BSD date (macOS) first, GNU date (Linux) second.
utc_epoch() {
  _e=$(date -j -u -f '%Y-%m-%dT%H:%M:%S' "$1" +%s 2>/dev/null)
  case "$_e" in ''|*[!0-9]*) _e=$(date -u -d "$1" +%s 2>/dev/null) ;; esac
  case "$_e" in ''|*[!0-9]*) return 1 ;; esac
  echo "$_e"
}

# Prints the hook answer for the chosen mode: $1 is the line for the user, $2 the instruction for the model.
emit() {
  jq -nc --arg u "$1" --arg m "$2" --arg mode "$MODE" '
    (if $mode != "model" then {systemMessage: $u} else {} end)
    + (if $mode != "user" then {hookSpecificOutput: {hookEventName: "UserPromptSubmit", additionalContext: $m}} else {} end)'
}
# The instruction for the model. It must not interrupt the step it is in.
model_text() { # $1 = what happened
  echo "$1 Do not interrupt the current step. At the next natural stopping point, propose to the user in one sentence: finish up, run /handoff, start a fresh session and run /pickup there."
}

input=$(cat)
tp=$(printf '%s' "$input" | jq -r '.transcript_path // empty' 2>/dev/null)
[ -z "$tp" ] && exit 0
[ ! -f "$tp" ] && exit 0
# One state file per session, for the size warning only. Same care as delegation-nudge.sh: one plain name, never written
# through a symlink, and a path that is not a regular file is left alone.
SID=$(printf '%s' "$input" | jq -r '.session_id // empty' 2>/dev/null); SID="${SID//[^A-Za-z0-9_-]/_}"; SID="${SID:0:64}"
STATE=""; [ -n "$SID" ] && STATE="${TMPDIR:-/tmp}/cc-bloat-$SID"
save() { [ -n "$STATE" ] || return 0; [ -L "$STATE" ] && return 0; { [ ! -e "$STATE" ] || [ -f "$STATE" ]; } && { printf '%s\n' "$1" >"$STATE"; } 2>/dev/null; return 0; }
load() { [ -n "$STATE" ] && [ -f "$STATE" ] && cat "$STATE" 2>/dev/null; }

# Most recent assistant usage record = what the next turn will re-send. grep -n keeps the line number, to compare
# with the compact boundary below.
lu=$(grep -n '"usage"' "$tp" 2>/dev/null | tail -1)
un="${lu%%:*}"; uline="${lu#*:}"
ctx=$(printf '%s\n' "$uline" | jq -r '
  (.message.usage // {}) as $u
  | (($u.input_tokens // 0)
     + ($u.cache_read_input_tokens // 0)
     + ($u.cache_creation_input_tokens // 0))
' 2>/dev/null)
# A /compact writes no usage record, so after it the last usage line still holds the size from before. When a compact
# boundary line (it carries compactMetadata) comes after the last usage record, the size is compactMetadata.postTokens,
# and the idle warning is skipped for this prompt: the context it would advise to compact was just compacted. A
# boundary without a numeric postTokens leaves the size unknown, so the hook says nothing.
lc=$(grep -n '"compactMetadata"' "$tp" 2>/dev/null | tail -1)
cn="${lc%%:*}"; compacted=""
case "$cn" in
  ''|*[!0-9]*) ;;
  *) if [ -z "$lu" ] || [ "$cn" -gt "$un" ]; then
       compacted=1
       ctx=$(printf '%s\n' "${lc#*:}" | jq -r '.compactMetadata.postTokens | if type == "number" and . >= 0 then floor else empty end' 2>/dev/null)
     fi ;;
esac

# Numeric guard, bail silently on anything weird: not digits only (jq writes a huge sum as 1e+19, which is text to [).
case "$ctx" in
  ''|*[!0-9]*) exit 0 ;;
esac
# Idle gap: after a long pause the prompt cache has expired and this turn re-sends the whole context
# without it. The cache lasts 5 minutes or 1 hour, depending on your settings, so the default of 60 minutes
# is past both. Set CC_IDLE_WARN_MIN=5 if you only use the 5-minute cache.
# Below IDLE_MIN_CTX tokens an expired cache costs too little to mention.
IDLE_AT=$(digits_or "${CC_IDLE_WARN_MIN:-60}" 60)
IDLE_MIN_CTX=100000
last=""; [ -n "$compacted" ] || last=$(printf '%s\n' "$uline" | jq -r '.timestamp // empty' 2>/dev/null)
if [ -n "$last" ] && [ "$ctx" -ge "$IDLE_MIN_CTX" ]; then
  ts="${last%%.*}"; ts="${ts%Z}"   # drop fractional seconds and a trailing Z (timestamps are UTC)
  lt=$(utc_epoch "$ts")
  if [ -n "$lt" ]; then
    idle=$(( ($(date -u +%s) - lt) / 60 ))
    if [ "$idle" -ge "$IDLE_AT" ]; then
      k=$((ctx / 1000)); cost=""
      # Only a plain positive number gives a figure (digits, optional decimal part): not inf, nan, a minus sign or text.
      if [[ "${CC_PRICE_PER_MTOK:-}" =~ ^[0-9]{1,9}(\.[0-9]+)?$ ]]; then
        usd=$(LC_ALL=C awk -v c="$ctx" -v p="$CC_PRICE_PER_MTOK" 'BEGIN{ if (p + 0 > 0) printf "%.2f", c*p/1e6 }' 2>/dev/null)
        [ -n "$usd" ] && cost=" (about \$${usd})"
      fi
      # Minutes up to 2 hours, then hours up to 2 days, then days.
      if [ "$idle" -lt 120 ]; then idle_txt="${idle}m"; elif [ "$idle" -lt 2880 ]; then idle_txt="$((idle / 60))h"; else idle_txt="$((idle / 1440))d"; fi
      msg="Idle ${idle_txt}: cache expired, ~${k}k tokens re-sent${cost}. Run /handoff, then /pickup in a fresh session."
      emit "$msg" "$(model_text "The user was idle for ${idle_txt}, so the prompt cache expired and this turn re-sends the whole context (~${ctx} tokens)${cost}.")"
      # Below the first size threshold there is no size warning to hold back, so the baseline stays where it was.
      [ "$ctx" -ge "$WARN_AT" ] && save "$ctx"
      exit 0
    fi
  fi
fi
[ "$ctx" -lt "$WARN_AT" ] && exit 0

# Warn again only after 50k tokens of growth since the last warning. A smaller size than the last one means a /compact or
# /clear happened: start counting again.
last=$(load); case "$last" in ''|*[!0-9]*) last=0 ;; esac
[ "${#last}" -le 9 ] || last=0
if [ "$ctx" -ge "$last" ] && [ "$last" -gt 0 ] && [ "$ctx" -lt $((10#$last + 50000)) ]; then exit 0; fi

k=$((ctx / 1000))
advice="Finish this step, run /handoff, then /pickup in a fresh session."
if [ "$ctx" -ge "$NAG_AT" ]; then
  msg="Context ~${k}k tokens, very large. $advice"
elif [ "$ctx" -ge "$TIER3_AT" ]; then
  msg="Context ~${k}k tokens, getting large. $advice"
elif [ "$ctx" -ge "$TIER2_AT" ]; then
  msg="Context ~${k}k tokens and climbing. $advice"
else
  msg="Context ~${k}k tokens, re-sent every turn. $advice"
fi

emit "$msg" "$(model_text "The context is at ${ctx} tokens and every turn re-sends all of it.")"
save "$ctx"
exit 0
