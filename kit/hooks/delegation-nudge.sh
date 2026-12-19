#!/usr/bin/env bash
# PreToolUse: nudge the main session to hand grunt-work to a cheaper subagent (scout or analyst, see kit/agents).
# Counts "heavy" inline tool calls (reads, greps, log and tracker pulls) since the last
# Agent spawn. Fires once per streak (at CC_DELEGATE_AT), then stays quiet until the next
# Agent spawn or user prompt resets it. Never blocks.
# The counter is read and written without a lock, on purpose. When Claude Code runs several tool calls at once, a count
# can be lost, so the reminder can come a call late or, rarely, twice. That costs less than making every tool call
# wait for a lock.
# Calls made by a subagent (agent_id present) are ignored: that is where grunt-work belongs.
# It also warns when an Agent spawn would run on the same model as this session, or on a top-tier model by name.
# A spawn of a named agent (scout, analyst, your own) runs on the model in that agent's file, so it only warns when
# the file has no model: line or says inherit. The file is found the way Claude Code finds it: by the name: line in its
# front matter (the file name does not have to match), in .claude/agents of the project first, then in ~/.claude/agents,
# subfolders included. A file without a name: line is not an agent and is skipped.
# Left alone on purpose:
#   - a named agent whose file names a top-tier model (the kit's expert-reviewer does): you chose that cost.
#     This holds when the spawn passes a top-tier model parameter too, for example a restart of that agent on opus.
#   - a file that cannot be found: the hook cannot tell what model it would use.
#   - claude-code-guide: Claude Code's built-in help agent, which runs on a cheap model of its own.
#   - plugin agent types (a colon in the name, like plugin:agent): the hook does not look them up.
#   - Claude Code's other built-in agent types (Explore, Plan and the like): they have no file the hook can read.
# Settings (environment variables):
#   CC_DELEGATE_AT=6      number of heavy inline calls that triggers the nudge
#   CC_DELEGATE_OFF=1     turn the hook off
#   CC_HEAVY_MCP          extra MCP tools that count as heavy, added to the built-in ones (never replacing them).
#                         Built in: a tool name that contains search or query (any case), and get_file_contents.
#                         Value: glob patterns separated by spaces or commas, for example "getConfluencePage get*".
#                         Each pattern is matched, ignoring case, against the tool part only (the text after
#                         mcp__<server>__), never the server name or the whole name; * and ? and [...] work.
#                         Separators: spaces, tabs, newlines and commas. The tool part starts after the first __ that
#                         follows mcp__, so a server name that contains __ shifts it. The built-in search rule matches
#                         anywhere in it, so research_notes counts too. Set it in the env block of settings.json or in
#                         the shell that starts Claude Code, like the other CC_ variables.
#                         Unset, empty or only separators adds nothing. The value is never run as a command.
#   CC_HEAVY_BASH         extra Bash commands that count as heavy, added to the built-in rule (never replacing it).
#                         Value: one extended regular expression, matched (grep -E, case sensitive) against the whole command,
#                         for example "az rest|logcli|kubectl get .* -o json". Unset or empty adds nothing. An expression that
#                         does not compile adds nothing and the built-in rule still works. The value is never run as a command.
#   CC_TOP_MODELS         which model names count as top-tier: a regular expression matched ignoring case,
#                         default opus|fable|mythos (the same variable and default as statusline-cost.sh)
#   CLAUDE_CODE_SUBAGENT_MODEL  if you set it, a spawn without a model runs on that one and does not warn
#                         (the kit's settings example sets it to haiku, so there the "same model as this session"
#                         warning for model-less spawns does not fire: such a spawn runs on haiku). If the variable
#                         names a top-tier model (see CC_TOP_MODELS), a model-less spawn warns and names the variable.
#   CLAUDE_CODE_SUBAGENT_MODEL_FORCE  Claude Code's own switch (=1, v2.1.257 and later). While it is on, Claude Code ignores the model
#                         parameter of a spawn and the model: line of an agent file, and every subagent runs on
#                         CLAUDE_CODE_SUBAGENT_MODEL, except a fork, which stays on the model of the session. The hook follows that:
#                         with the model variable set it warns only when the variable names a top-tier model; without the variable
#                         every spawn runs on the model of the session, so it warns (the built-in Explore agent keeps its own model).
#   CLAUDE_PROJECT_DIR    where to look for .claude/agents when the hook input has no cwd (then the current folder)
# A setting that is not plain digits falls back to its default.
# State (the streak counter and the prompt id of the last turn) is kept in $TMPDIR/cc-scaffold-<uid>, a folder of your own with
# mode 700. A folder that is a symlink or belongs to someone else is not used: the hook then keeps no state and never nudges
# about a streak. Files there that were not touched for 7 days are removed when the hook makes a new one (only its own, delegate-*).

[ "${CC_DELEGATE_OFF:-0}" = "1" ] && exit 0
# Hooks must never break a session: no jq means no nudge, silently.
command -v jq >/dev/null 2>&1 || exit 0
IN="$(cat)"
# One jq start reads every field this hook needs (jq 1.6 needs about 28 ms to start, and this runs before every tool call):
# the values are joined by the unit separator, and bash splits them with read. Only text, numbers and booleans count, anything
# else is an empty value, and control characters become spaces. Input that is valid JSON but not an object (an array, a string)
# is not a hook call: nothing is printed, so kind stays empty and the hook stops. The command of a Bash call is read later,
# and only for Bash, because it can be megabytes.
IFS=$'\x1f' read -r kind agent SID TOOL TURN M T CWDIN <<<"$(jq -r '
  def s(f): (try f catch null) | if type == "string" or type == "number" or type == "boolean" then tostring else "" end | gsub("[[:cntrl:]]"; " ");
  if type == "object" then
    [ "object", (if (.agent_id // "") != "" then "1" else "" end), (s(.session_id) | if . == "" then "x" else . end),
      s(.tool_name), s(.prompt_id), s(.tool_input.model), s(.tool_input.subagent_type), s(.cwd) ] | join("\u001f")
  else empty end' <<<"$IN" 2>/dev/null)"
[ "$kind" = object ] || exit 0
[ -n "$agent" ] && exit 0

SID="${SID//[^A-Za-z0-9_-]/_}"; SID="${SID:0:64}"   # 64 characters at most, so the file name stays short enough
AT="${CC_DELEGATE_AT:-6}"
case "$AT" in ''|*[!0-9]*) AT=6 ;; esac
[ "${#AT}" -le 9 ] || AT=6
[ "$AT" -gt 0 ] 2>/dev/null || AT=6   # 0 would never match: it counts as not set
TOP="${CC_TOP_MODELS:-opus|fable|mythos}"
# An expression that does not compile (status 2) falls back to the default, as in statusline-cost.sh, so it cannot turn the warnings off.
[[ "" =~ $TOP ]]; [ $? -eq 2 ] && TOP="opus|fable|mythos"
# inherit means the same as not set (the model of the main session).
SUBMODEL="${CLAUDE_CODE_SUBAGENT_MODEL:-}"; [ "$SUBMODEL" = inherit ] && SUBMODEL=""
FORCE=0; [ "${CLAUDE_CODE_SUBAGENT_MODEL_FORCE:-}" = 1 ] && FORCE=1

# The state folder is $TMPDIR/cc-scaffold-<uid>, made with mode 700. The shared temp folder is not trusted: when the name is a
# symlink, or a folder that belongs to someone else, there is no state (SD stays empty) and the hook never writes through it.
# [ -L ] and [ -O ] are shell built-ins, so a call that finds the folder in place starts no extra process.
SD="${TMPDIR:-/tmp}/cc-scaffold-$UID"
if [ -L "$SD" ]; then SD=""; else
  [ -d "$SD" ] || mkdir -m 700 "$SD" 2>/dev/null
  { [ -d "$SD" ] && [ -O "$SD" ]; } || SD=""
fi
# Files of this hook that are older than 7 days go when a new file is made (once per run), and the folder is set back to
# mode 700 then. Only names this hook makes (delegate-*), only plain files.
swept=0
sweep() {
  [ "$swept" = 1 ] && return 0; swept=1
  chmod 700 "$SD" 2>/dev/null
  find "$SD" -maxdepth 1 -type f -name 'delegate-*' -mmin +10080 -exec rm -f {} + 2>/dev/null
  return 0
}
STATE=""; [ -n "$SD" ] && STATE="$SD/delegate-$SID"
# The state file name comes from the input: it is one plain name (see above), and nothing is written through a symlink.
# A path that exists but is not a regular file (a FIFO, a device) is neither read nor written: opening it could block the hook
# for good. A folder that cannot be written makes the write fail: stderr stays clean and the hook just cannot count.
save() { [ -n "$SD" ] || return 0; [ -L "$2" ] && return 0; [ -e "$2" ] || sweep; { [ ! -e "$2" ] || [ -f "$2" ]; } && { printf '%s\n' "$1" >"$2"; } 2>/dev/null; return 0; }
load() { [ -n "$SD" ] && [ -f "$1" ] && cat "$1" 2>/dev/null; }

# New user turn (prompt_id changes) resets the streak; falls back to per-session if absent.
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
# While CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1 steps 1 and 2 are skipped (see the header), and a fork still takes the session model.
# The hook warns when step 4 is reached: a spawn with no agent type or general-purpose and no variable, a named agent
# whose file says inherit, or a named agent whose file has no model: line while the variable is not set.
# A fork always runs on the parent's model with the full context (its model setting is ignored), so it is the
# most expensive subagent: always warn.
if [ "$TOOL" = "Agent" ] || [ "$TOOL" = "Task" ]; then
  save 0 "$STATE"
  WARN=""
  if [ "$T" = "fork" ]; then
    WARN="Delegation check: a fork is a subagent on the same model as this session that inherits this entire context (the model parameter is ignored). That makes it the most expensive subagent there is. For grunt-work use subagent_type scout (Haiku) or analyst (Sonnet) with a self-contained prompt instead."
  elif [ "$T" != "claude-code-guide" ]; then
    inherits=0; am=""; found=0; viavar=0
    if [ "$FORCE" = 1 ]; then
      # The model parameter and the agent file do not count, so there is nothing to look up.
      if [ -n "$SUBMODEL" ]; then viavar=1; elif [ "$T" != Explore ]; then inherits=1; fi
    else
      # The agent file is needed when the spawn has no model, or a top-tier one (the file may name a top-tier model on purpose).
      if [[ "$T" =~ ^[A-Za-z0-9][A-Za-z0-9_-]*$ ]] && [ "$T" != "general-purpose" ] && { [ -z "$M" ] || is_top "$M"; }; then
        # A plain agent name only (it is passed to awk as text). Claude Code goes by the name: line of the front matter, not by the file name,
        # so one awk reads the front matter of every .md file in the project folder first and then the user folder, and stops at the
        # first file whose name: is T. It prints F and the model: value (empty when the line is missing). find -L follows symlinked
        # files like Claude Code does; head -1 keeps the first answer when find splits the files over several awk runs.
        CWD="${CLAUDE_PROJECT_DIR:-${CWDIN:-$PWD}}"   # cwd moves with every cd, the project folder does not
        res="$(find -L "$CWD/.claude/agents" "$HOME/.claude/agents" -name '*.md' -type f -exec awk -v want="$T" '
          function clean(v) { sub(/(^|[ \t])#.*$/, "", v); gsub(/["'"'"' \t\r]/, "", v); return v }
          { sub(/\r$/, "") }
          FNR == 1 { st = ($0 == "---"); nm = ""; md = ""; next }
          !st { next }
          /^---[ \t]*$/ { if (nm == want) { print "F" md; exit } st = 0; next }
          /^name:/ { v = $0; sub(/^name:/, "", v); nm = clean(v) }
          /^model:/ { v = $0; sub(/^model:/, "", v); md = clean(v) }' {} + 2>/dev/null | head -n 1)"
        case "$res" in F*) found=1; am="${res#F}" ;; esac
      fi
      if [ -z "$M" ]; then
        if [ -z "$T" ] || [ "$T" = "general-purpose" ]; then if [ -z "$SUBMODEL" ]; then inherits=1; else viavar=1; fi
        elif [ "$found" = 1 ]; then
          case "$am" in
            inherit) inherits=1 ;;
            '') if [ -z "$SUBMODEL" ]; then inherits=1; else viavar=1; fi ;;
          esac
        fi
      fi
    fi
    if [ "$inherits" = 1 ]; then
      WARN="Delegation check: this Agent spawn names no model, so it runs on the same model as this session. If that is a top-tier model, the subagent only moves the spend. Unless the task needs this session's level of reasoning, use subagent_type scout (Haiku) / analyst (Sonnet) or pass model haiku/sonnet."
      [ "$FORCE" = 1 ] && WARN="Delegation check: CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1 is set but CLAUDE_CODE_SUBAGENT_MODEL is not, so every subagent runs on the model of this session, whatever its file or the model parameter says. If that is a top-tier model, each spawn only moves the spend. Set CLAUDE_CODE_SUBAGENT_MODEL to a cheaper model."
    elif [ "$viavar" = 1 ] && is_top "$SUBMODEL"; then
      WARN="Delegation check: CLAUDE_CODE_SUBAGENT_MODEL is set to $SUBMODEL, a top-tier model, so this Agent spawn runs on it and only moves the spend. Set the variable to a cheaper model, or pass model haiku/sonnet, unless the task needs that level of reasoning."
      [ "$FORCE" = 1 ] && WARN="Delegation check: CLAUDE_CODE_SUBAGENT_MODEL is set to $SUBMODEL, a top-tier model, and CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1 puts every subagent on it whatever its file or the model parameter says, so each spawn only moves the spend. Set the variable to a cheaper model."
    elif [ "$FORCE" = 0 ] && [ -n "$M" ] && is_top "$M" && ! { [ -n "$am" ] && is_top "$am"; }; then
      WARN="Delegation check: this Agent spawn runs on $M, a top-tier model, so the subagent only moves the spend. Unless the task needs that level of reasoning, use subagent_type scout (Haiku) / analyst (Sonnet) or pass model haiku/sonnet."
    fi
  fi
  [ -n "$WARN" ] && jq -n --arg m "$WARN" '{hookSpecificOutput:{hookEventName:"PreToolUse",additionalContext:$m}}'
  exit 0
fi

# MCP tool names: the part after the server name is lowercased, then it counts when it contains "search" or
# "query", or is get_file_contents, or matches a pattern in CC_HEAVY_MCP. The server name is never looked at.
# CC_HEAVY_MCP is split on spaces, tabs and commas with file name expansion off, and each piece is only ever used as
# a case pattern: nothing is evaluated and nothing is matched against files. An empty or odd value adds nothing.
heavy_mcp() { # <server>__<tool>
  local t l p r=1 oldifs="$IFS"
  t="${1#*__}"
  t="$(printf '%s' "$t" | tr '[:upper:]' '[:lower:]')"
  case "$t" in *search*|*query*|get_file_contents) return 0 ;; esac
  [ -n "${CC_HEAVY_MCP:-}" ] || return 1
  l="$(printf '%s' "$CC_HEAVY_MCP" | tr '[:upper:],' '[:lower:] ')"
  set -f; IFS=$' \t\n'
  for p in $l; do
    case "$t" in $p) r=0; break ;; esac
  done
  set +f; IFS="$oldifs"
  return $r
}

heavy=0
case "$TOOL" in
  Read|Grep|Glob|WebFetch|WebSearch) heavy=1 ;;
  # MCP tools are judged on the tool part after mcp__<server>__ (see below).
  mcp__*__?*) heavy_mcp "${TOOL#mcp__}" && heavy=1 ;;
  Bash)
    CMD="$(jq -r '.tool_input.command // ""' <<<"$IN" 2>/dev/null)"
    # tail, head, sed -n and grep on one named file (no -r) are bounded reads, such as following a test log: not heavy.
    # cat, curl, jq, rg and find count where a command starts (line start, or after ; & |), so a word inside an argument
    # (git commit -m "find the bug", echo "$arg done") does not. cat > file and a here-document are writes. grep -r also as -Rn, and git grep.
    grep -qE '(^|[;&|] *)(cat [^><]|curl |jq |rg |find )|kubectl[^|]* logs|gh +api |grep -[a-zA-Z]*[rR]|git grep' <<<"$CMD" && heavy=1
    # CC_HEAVY_BASH adds to the rule above. grep exits 2 on an expression that does not compile: that counts as no match, and
    # its message goes nowhere. The value is only ever a pattern for grep, never a command.
    if [ "$heavy" = 0 ] && [ -n "${CC_HEAVY_BASH:-}" ]; then grep -qE -e "$CC_HEAVY_BASH" <<<"$CMD" 2>/dev/null && heavy=1; fi
    ;;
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
