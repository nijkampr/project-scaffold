#!/usr/bin/env bash
# PreToolUse: nudge the MAIN session to delegate grunt-work to a Haiku/Sonnet subagent.
# Counts "heavy" inline tool calls (reads, greps, log and tracker pulls) since the last
# Agent spawn. Fires ONCE per streak (at CC_DELEGATE_AT), then stays quiet until the next
# Agent spawn or user prompt resets it. Never blocks.
# Subagent calls (agent_id present) are ignored: that's where grunt-work belongs.
# Tune: CC_DELEGATE_AT (default 6). Disable: CC_DELEGATE_OFF=1.

[ "${CC_DELEGATE_OFF:-0}" = "1" ] && exit 0
# Hooks must never break a session: no jq means no nudge, silently.
command -v jq >/dev/null 2>&1 || exit 0
IN="$(cat)"
[ -n "$(jq -r '.agent_id // empty' <<<"$IN")" ] && exit 0

SID="$(jq -r '.session_id // "x"' <<<"$IN")"
TOOL="$(jq -r '.tool_name // ""' <<<"$IN")"
STATE="${TMPDIR:-/tmp}/cc-delegate-$SID"
AT="${CC_DELEGATE_AT:-6}"

# New user turn (prompt_id changes) resets the streak; falls back to per-session if absent.
TURN="$(jq -r '.prompt_id // empty' <<<"$IN")"
if [ -n "$TURN" ] && [ "$TURN" != "$(cat "$STATE.turn" 2>/dev/null)" ]; then
  echo "$TURN" >"$STATE.turn"; echo 0 >"$STATE"
fi

# Spawning a subagent resets the streak, but an Opus spawn is cost-shifting.
# Model-less spawns fall back to CLAUDE_CODE_SUBAGENT_MODEL (settings.json env) when set,
# else inherit the main Opus. A fork always runs on the parent Opus with the full context
# (ignores model), so it is the most expensive subagent there is: always warn.
if [ "$TOOL" = "Agent" ] || [ "$TOOL" = "Task" ]; then
  echo 0 >"$STATE"
  M="$(jq -r '.tool_input.model // ""' <<<"$IN")"
  T="$(jq -r '.tool_input.subagent_type // ""' <<<"$IN")"
  WARN=""
  if [ "$T" = "fork" ]; then
    WARN="DELEGATION CHECK: fork = a subagent on the parent Opus that inherits this ENTIRE context (model param ignored). Most expensive subagent there is. For grunt-work use subagent_type scout (Haiku) or analyst (Sonnet) with a self-contained prompt instead."
  elif [ "$T" != "claude-code-guide" ]; then
    [ -z "$M" ] && [ -z "${CLAUDE_CODE_SUBAGENT_MODEL:-}" ] && M="the inherited main model (Opus)"
    [[ "$M" =~ opus|fable|inherited ]] && WARN="DELEGATION CHECK: this Agent spawn runs on $M. An Opus subagent only moves the spend. Unless it genuinely needs Opus-level reasoning, use subagent_type scout (Haiku) / analyst (Sonnet) or pass model haiku/sonnet."
  fi
  [ -n "$WARN" ] && jq -n --arg m "$WARN" '{hookSpecificOutput:{hookEventName:"PreToolUse",additionalContext:$m}}'
  exit 0
fi

heavy=0
case "$TOOL" in
  Read|Grep|Glob|WebFetch|WebSearch) heavy=1 ;;
  # Add your own heavy MCP tools here, e.g. mcp__<server>__search_*|mcp__<server>__query_*) heavy=1 ;;
  mcp__*__search_*|mcp__*__query_*|mcp__*__get_file_contents) heavy=1 ;;
  Bash)
    CMD="$(jq -r '.tool_input.command // ""' <<<"$IN")"
    grep -qE '(^|[;&|] *)(cat|head|tail|sed -n) |kubectl[^|]* logs|curl |gh api |jq |grep -r|rg |find ' <<<"$CMD" && heavy=1 ;;
esac
[ "$heavy" = 1 ] || exit 0

n=$(( $(cat "$STATE" 2>/dev/null || echo 0) + 1 ))
echo "$n" >"$STATE"
[ "$n" -eq "$AT" ] || exit 0

MSG="DELEGATION CHECK: $n heavy inline calls since the last subagent. If more reading is coming, hand it to scout (Haiku) or analyst (Sonnet) and take back conclusions only. Shown once per streak."
jq -n --arg m "$MSG" '{hookSpecificOutput:{hookEventName:"PreToolUse",additionalContext:$m}}'
