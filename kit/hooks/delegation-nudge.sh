#!/usr/bin/env bash
# PreToolUse: nudge the main session to hand grunt-work to a cheaper subagent (scout or analyst, see kit/agents).
# Counts "heavy" inline tool calls (reads, greps, log and tracker pulls) since the last
# Agent spawn. Fires once per streak (at CC_DELEGATE_AT), then stays quiet until the next
# Agent spawn or user prompt resets it. Never blocks.
# Calls made by a subagent (agent_id present) are ignored: that is where grunt-work belongs.
# It also warns when an Agent spawn would run on the same model as this session, or on a top-tier model by name.
# A spawn of a named agent (scout, analyst, your own) runs on the model in that agent's file, so it only warns when
# the file (~/.claude/agents/<name>.md, or .claude/agents/<name>.md in the project) has no model: line or says inherit.
# Left alone on purpose:
#   - a named agent whose file names a top-tier model (the kit's expert-reviewer does): you chose that cost.
#     This holds when the spawn passes a top-tier model parameter too, for example a restart of that agent on opus.
#   - a file that cannot be found: the hook cannot tell what model it would use.
#   - claude-code-guide: Claude Code's built-in help agent, which runs on a cheap model of its own.
#   - plugin agent types (a colon in the name, like plugin:agent): the hook does not look them up.
# Settings (environment variables):
#   CC_DELEGATE_AT=6      number of heavy inline calls that triggers the nudge
#   CC_DELEGATE_OFF=1     turn the hook off
#   CC_TOP_MODELS         which model names count as top-tier: a regular expression matched ignoring case,
#                         default opus|fable|mythos (the same variable and default as statusline-cost.sh)
#   CLAUDE_CODE_SUBAGENT_MODEL  if you set it, a spawn without a model runs on that one and does not warn
#                         (the kit's settings example sets it to haiku, so there the "same model as this session"
#                         warning for model-less spawns does not fire: such a spawn runs on haiku)
# A setting that is not plain digits falls back to its default.

[ "${CC_DELEGATE_OFF:-0}" = "1" ] && exit 0
# Hooks must never break a session: no jq means no nudge, silently.
command -v jq >/dev/null 2>&1 || exit 0
IN="$(cat)"
[ -n "$(jq -r '.agent_id // empty' <<<"$IN")" ] && exit 0

SID="$(jq -r '.session_id // "x"' <<<"$IN")"
TOOL="$(jq -r '.tool_name // ""' <<<"$IN")"
SID="${SID//[^A-Za-z0-9_-]/_}"
STATE="${TMPDIR:-/tmp}/cc-delegate-$SID"
AT="${CC_DELEGATE_AT:-6}"
case "$AT" in ''|*[!0-9]*) AT=6 ;; esac
[ "${#AT}" -le 9 ] || AT=6
TOP="${CC_TOP_MODELS:-opus|fable|mythos}"

# The state file name comes from the input: keep it to one plain name, and never write through a symlink
# (the temp folder is shared, so someone else could have planted one). A path that exists but is not a regular file
# (a FIFO, a device) is neither read nor written: opening it could block the hook for good.
save() { [ -L "$2" ] && return; { [ ! -e "$2" ] || [ -f "$2" ]; } && printf '%s\n' "$1" >"$2"; }
load() { [ -f "$1" ] && cat "$1" 2>/dev/null; }

# New user turn (prompt_id changes) resets the streak; falls back to per-session if absent.
TURN="$(jq -r '.prompt_id // empty' <<<"$IN")"
if [ -n "$TURN" ] && [ "$TURN" != "$(load "$STATE.turn")" ]; then
  save "$TURN" "$STATE.turn"; save 0 "$STATE"
fi

# Does a model name match CC_TOP_MODELS (ignoring case)?
is_top() { local r; shopt -s nocasematch; [[ "$1" =~ $TOP ]]; r=$?; shopt -u nocasematch; return $r; }

# Spawning a subagent resets the streak, but a spawn on an expensive model only moves the spend.
# The hook is not told which model the main session runs on. Claude Code picks the model of a subagent in this order:
#   1. the model parameter of the spawn
#   2. the model: field of the agent file (inherit means: go on to the session model, step 4)
#   3. CLAUDE_CODE_SUBAGENT_MODEL (settings.json env)
#   4. the model of the main session, which may be the most expensive one
# The hook warns when step 4 is reached: a spawn with no agent type or general-purpose and no variable, a named agent
# whose file says inherit, or a named agent whose file has no model: line while the variable is not set.
# A fork always runs on the parent's model with the full context (its model setting is ignored), so it is the
# most expensive subagent: always warn.
if [ "$TOOL" = "Agent" ] || [ "$TOOL" = "Task" ]; then
  save 0 "$STATE"
  M="$(jq -r '.tool_input.model // ""' <<<"$IN")"
  T="$(jq -r '.tool_input.subagent_type // ""' <<<"$IN")"
  WARN=""
  if [ "$T" = "fork" ]; then
    WARN="Delegation check: a fork is a subagent on the same model as this session that inherits this entire context (the model parameter is ignored). That makes it the most expensive subagent there is. For grunt-work use subagent_type scout (Haiku) or analyst (Sonnet) with a self-contained prompt instead."
  elif [ "$T" != "claude-code-guide" ]; then
    inherits=0; am=""; found=0
    if [[ "$T" =~ ^[A-Za-z0-9][A-Za-z0-9_-]*$ ]] && [ "$T" != "general-purpose" ]; then
      # A plain agent name only: no slash or dots, so the lookup cannot leave the agents folders.
      CWD="$(jq -r '.cwd // empty' <<<"$IN")"; CWD="${CWD:-${CLAUDE_PROJECT_DIR:-$PWD}}"
      for f in "$CWD/.claude/agents/$T.md" "$HOME/.claude/agents/$T.md"; do
        [ -f "$f" ] || continue
        # model: from the front matter only (the first --- block), not from the text below it.
        am="$(awk '{ sub(/\r$/, "") } NR == 1 { if ($0 != "---") exit; next } /^---[ \t]*$/ { exit } /^model:/ { sub(/^model:[ \t]*/, ""); gsub(/["'"'"' \t\r]/, ""); print; exit }' "$f")"
        found=1
        break
      done
    fi
    if [ -z "$M" ]; then
      if [ -z "$T" ] || [ "$T" = "general-purpose" ]; then [ -z "${CLAUDE_CODE_SUBAGENT_MODEL:-}" ] && inherits=1
      elif [ "$found" = 1 ]; then
        case "$am" in
          inherit) inherits=1 ;;
          '') [ -z "${CLAUDE_CODE_SUBAGENT_MODEL:-}" ] && inherits=1 ;;
        esac
      fi
    fi
    if [ "$inherits" = 1 ]; then
      WARN="Delegation check: this Agent spawn names no model, so it runs on the same model as this session. If that is a top-tier model, the subagent only moves the spend. Unless the task needs this session's level of reasoning, use subagent_type scout (Haiku) / analyst (Sonnet) or pass model haiku/sonnet."
    elif [ -n "$M" ] && is_top "$M" && ! { [ -n "$am" ] && is_top "$am"; }; then
      WARN="Delegation check: this Agent spawn runs on $M, a top-tier model, so the subagent only moves the spend. Unless the task needs that level of reasoning, use subagent_type scout (Haiku) / analyst (Sonnet) or pass model haiku/sonnet."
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

# Only digits count (the file could hold anything, and $(( )) would run it). Up to 9 digits, read as decimal.
n=$(load "$STATE")
case "$n" in ''|*[!0-9]*) n=0 ;; esac
[ "${#n}" -le 9 ] || n=0
n=$(( 10#$n + 1 ))
save "$n" "$STATE"
[ "$n" -eq "$AT" ] || exit 0

MSG="Delegation check: $n heavy inline calls since the last subagent. If more reading is coming, hand it to scout (Haiku) or analyst (Sonnet) and take back conclusions only. Shown once per streak."
jq -n --arg m "$MSG" '{hookSpecificOutput:{hookEventName:"PreToolUse",additionalContext:$m}}'
