#!/bin/sh
# Claude Code statusLine, based on robbyrussell oh-my-zsh theme
# Renders: dir  git:(branch)  model  [k8s:context]  ctx%  cost fields  vibe
# Optional settings (environment variables):
#   CC_STATUS_KUBE=1     show the current kubectl context (off by default)
#   CC_MONTH_BUDGET=500  show month-to-date spend against this budget in dollars (hidden if unset)
# Cost fields other than this session's need ccusage (https://github.com/ryoppippi/ccusage).

input=$(cat)

# Directory: basename of cwd (like %c in robbyrussell)
cwd=$(echo "$input" | jq -r '.workspace.current_dir // .cwd // empty')
dir=$(basename "$cwd")

# Git branch from workspace (skip optional lock to avoid blocking)
branch=$(git -C "$cwd" --no-optional-locks symbolic-ref --short HEAD 2>/dev/null)

# Model display name (shortened)
model=$(echo "$input" | jq -r '.model.display_name // empty')

# Context remaining percentage
remaining=$(echo "$input" | jq -r '.context_window.remaining_percentage // empty')

# Live cost + burn rate.
# This session's cost comes straight from Claude Code (.cost.total_cost_usd on stdin).
# Today, burn rate, model mix and month come from ccusage via lib/statusline-cost.sh.
# Without ccusage the fields are hidden and a one-time hint is shown (a marker file in ~/.claude/.cache remembers it).
if ! command -v ccusage >/dev/null 2>&1; then
  hint_marker="$HOME/.claude/.cache/ccusage-hint-shown"
  if [ ! -e "$hint_marker" ]; then
    mkdir -p "$HOME/.claude/.cache" 2>/dev/null && : > "$hint_marker"
    cost_hint="(cost fields need ccusage: npm i -g ccusage)"
  fi
fi
cost_session=$(printf '%.2f' "$(echo "$input" | jq -r '.cost.total_cost_usd // 0')" 2>/dev/null)
session_id=$(echo "$input" | jq -r '.session_id // empty')
cost_fields=$(sh "$HOME/.claude/lib/statusline-cost.sh" "$session_id" 2>/dev/null)
if [ -n "$cost_fields" ]; then
  cost_today=$(echo "$cost_fields" | cut -d' ' -f2)
  cost_hr=$(echo "$cost_fields" | cut -d' ' -f4)
  cost_opus=$(echo "$cost_fields" | cut -d' ' -f6)
  cost_vs7d=$(echo "$cost_fields" | cut -d' ' -f7)
  cost_month=$(echo "$cost_fields" | cut -d' ' -f8)
  cost_money="💰 \$$cost_session session / \$$cost_today today"
  [ "$cost_hr" = "-" ] || cost_burn="🔥 \$$cost_hr/hr"
  # Opus share of today's spend, standing nudge to delegate grunt-work to Haiku.
  [ "$cost_opus" = "-" ] || cost_mix="🧠 ${cost_opus}%op"
  # Today vs trailing 7-day average, burn-day detector.
  [ "$cost_vs7d" = "-" ] || cost_trend="📊 ${cost_vs7d}%/7d"
  # Month-to-date vs your budget. Only shown when CC_MONTH_BUDGET is set (dollars). Resets 1st of month.
  if [ -n "${CC_MONTH_BUDGET:-}" ] && [ "$cost_month" != "-" ]; then cost_cap="📅 \$$cost_month/$CC_MONTH_BUDGET"; fi
fi

# Kubectl current context: opt-in with CC_STATUS_KUBE=1 (strips an aks- prefix for brevity)
kube_ctx=""
if [ "${CC_STATUS_KUBE:-0}" = "1" ] && command -v kubectl >/dev/null 2>&1; then
  kube_ctx=$(kubectl config current-context 2>/dev/null | sed 's/^aks-//')
fi

# Mood: context-aware status based on how the session is going
if [ -n "$remaining" ]; then
  ctx_int=$(printf "%.0f" "$remaining")
else
  ctx_int=100
fi
hour=$(date +%H)
if [ "$ctx_int" -le 10 ]; then
  vibe="[dying]"
elif [ "$ctx_int" -le 25 ]; then
  vibe="[sweating]"
elif [ "$hour" -ge 22 ] || [ "$hour" -lt 6 ]; then
  vibe="[go to bed]"
elif [ "$hour" -ge 17 ]; then
  vibe="[evening]"
else
  vibe="[on it]"
fi

# Build the line with ANSI colors (terminal renders these dimmed)
CYAN='\033[0;36m'
BLUE='\033[1;34m'
RED='\033[0;31m'
YELLOW='\033[0;33m'
GREEN='\033[0;32m'
MAGENTA='\033[0;35m'
DIM='\033[2m'
RESET='\033[0m'

line=""

# Directory (cyan, like robbyrussell %c)
line="${line}$(printf "${CYAN}%s${RESET}" "$dir")"

# Git branch (blue/red, like robbyrussell git_prompt_info)
if [ -n "$branch" ]; then
  line="${line}  $(printf "${BLUE}git:(${RED}%s${BLUE})${RESET}" "$branch")"
fi

# Model name (dimmed)
if [ -n "$model" ]; then
  line="${line}  $(printf "${DIM}%s${RESET}" "$model")"
fi

# Kubectl context (magenta)
if [ -n "$kube_ctx" ]; then
  line="${line}  $(printf "${MAGENTA}k8s:%s${RESET}" "$kube_ctx")"
fi

# Context remaining
if [ -n "$remaining" ]; then
  printf_remaining=$(printf "%.0f" "$remaining")
  if [ "$printf_remaining" -le 20 ]; then
    line="${line}  $(printf "${YELLOW}ctx:%s%%${RESET}" "$printf_remaining")"
  else
    line="${line}  $(printf "${DIM}ctx:%s%%${RESET}" "$printf_remaining")"
  fi
fi

# Live cost / burn (ccusage), yellow money, red flame when burning hot
if [ -n "$cost_money" ]; then
  line="${line}  $(printf "${YELLOW}%s${RESET}" "$cost_money")"
fi
if [ -n "$cost_burn" ]; then
  line="${line}  $(printf "${RED}%s${RESET}" "$cost_burn")"
fi

# Opus share of today, red when Opus-heavy (delegate more), dim otherwise
if [ -n "$cost_mix" ]; then
  if [ "$cost_opus" -ge 75 ] 2>/dev/null; then
    line="${line}  $(printf "${RED}%s${RESET}" "$cost_mix")"
  else
    line="${line}  $(printf "${DIM}%s${RESET}" "$cost_mix")"
  fi
fi

# Today vs 7-day avg, red when above average, green when below
if [ -n "$cost_trend" ]; then
  case "$cost_vs7d" in
    +*) line="${line}  $(printf "${RED}%s${RESET}" "$cost_trend")" ;;
    *)  line="${line}  $(printf "${GREEN}%s${RESET}" "$cost_trend")" ;;
  esac
fi

# Month-to-date vs budget: red past 80%, yellow past 60%, else dim
if [ -n "$cost_cap" ]; then
  month_int=$(printf "%.0f" "$cost_month" 2>/dev/null || echo 0)
  if [ "$month_int" -ge "$((${CC_MONTH_BUDGET:-3000} * 80 / 100))" ] 2>/dev/null; then
    line="${line}  $(printf "${RED}%s${RESET}" "$cost_cap")"
  elif [ "$month_int" -ge "$((${CC_MONTH_BUDGET:-3000} * 60 / 100))" ] 2>/dev/null; then
    line="${line}  $(printf "${YELLOW}%s${RESET}" "$cost_cap")"
  else
    line="${line}  $(printf "${DIM}%s${RESET}" "$cost_cap")"
  fi
fi

# One-time ccusage hint
if [ -n "${cost_hint:-}" ]; then
  line="${line}  $(printf "${DIM}%s${RESET}" "$cost_hint")"
fi

# Mood (dimmed, end of line)
line="${line}  $(printf "${DIM}%s${RESET}" "$vibe")"

printf "%b\n" "$line"
