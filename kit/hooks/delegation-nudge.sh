#!/usr/bin/env bash
# PreToolUse: nudge the main session to hand grunt-work to a cheaper subagent (scout or analyst, see kit/agents).
# Counts "heavy" inline tool calls (reads, greps, log and tracker pulls) since the last
# Agent spawn. Fires once per streak (at CC_DELEGATE_AT), then stays quiet until the next
# Agent spawn or user prompt resets it. Never blocks.
# Calls made by a subagent (agent_id present) are ignored: that is where grunt-work belongs.
# It also warns when an Agent spawn would run on the same model as this session, or on a top-tier model by name.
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

# Spawning a subagent resets the streak, but a spawn on an expensive model only moves the spend.
# The hook is not told which model the main session runs on. A spawn without a model uses
# CLAUDE_CODE_SUBAGENT_MODEL (settings.json env) when that is set, and otherwise inherits the main
# session's model, which may be the most expensive one: that case warns. A fork always runs on the parent's
# model with the full context (its model setting is ignored), so it is the most expensive subagent: always warn.
if [ "$TOOL" = "Agent" ] || [ "$TOOL" = "Task" ]; then
  echo 0 >"$STATE"
  M="$(jq -r '.tool_input.model // ""' <<<"$IN")"
  T="$(jq -r '.tool_input.subagent_type // ""' <<<"$IN")"
  WARN=""
  if [ "$T" = "fork" ]; then
    WARN="DELEGATION CHECK: a fork is a subagent on the same model as this session that inherits this ENTIRE context (the model parameter is ignored). That makes it the most expensive subagent there is. For grunt-work use subagent_type scout (Haiku) or analyst (Sonnet) with a self-contained prompt instead."
  elif [ "$T" != "claude-code-guide" ]; then
    if [ -z "$M" ] && [ -z "${CLAUDE_CODE_SUBAGENT_MODEL:-}" ]; then
      WARN="DELEGATION CHECK: this Agent spawn names no model, so it runs on the same model as this session. If that is a top-tier model, the subagent only moves the spend. Unless the task needs this session's level of reasoning, use subagent_type scout (Haiku) / analyst (Sonnet) or pass model haiku/sonnet."
    elif [[ "$M" =~ opus|fable|mythos ]]; then
      WARN="DELEGATION CHECK: this Agent spawn runs on $M, a top-tier model, so the subagent only moves the spend. Unless the task needs that level of reasoning, use subagent_type scout (Haiku) / analyst (Sonnet) or pass model haiku/sonnet."
    fi
  fi
  [ -n "$WARN" ] && jq -n --arg m "$WARN" '{hookSpecificOutput:{hookEventName:"PreToolUse",additionalContext:$m}}'
  exit 0
fi

heavy=0
case "$TOOL" in
  Read|Grep|Glob|WebFetch|WebSearch) heavy=1 ;;
  # MCP tools that search, query or fetch file contents. Add the heavy tools of your own servers here,
  # for example mcp__myserver__list_issues.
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
