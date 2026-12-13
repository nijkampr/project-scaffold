#!/bin/bash
# Claude Code status line: two lines, plain text with colour.
# Line 1: model, folder, branch, PR, changed lines. Line 2: context, usage, prompt cache, session time.
# Input: the status line JSON on stdin (https://code.claude.com/docs/en/statusline)
#
# Usage looks different per plan, so the line shows what Claude Code passes for yours:
#   Pro and Max            how much of the 5-hour and weekly limit is used
#   gateway spend limit    dollars used of your limit
#   anything else          dollars (API key, pay per use Enterprise): this session, and with ccusage also today and month
# Dollar amounts are estimates at list price, not your bill. On Pro and Max you don't pay them, so they stay hidden.
#
# Optional settings (environment variables):
#   CC_STATUS_USAGE=auto   auto (default, as above), limits, cost, both or off
#   CC_MONTH_BUDGET=300    month to date against this budget in dollars (needs ccusage, only when dollars are shown)
#   CC_STATUS_KUBE=1       show the current kubectl context

input=$(cat)
command -v jq >/dev/null 2>&1 || { printf 'Claude | install jq for the full status line'; exit 0; }
printf '%s' "$input" | jq -e 'type == "object"' >/dev/null 2>&1 || { printf 'Claude'; exit 0; }

eval "$(printf '%s' "$input" | jq -r '
  @sh "model=\(.model.display_name // "Claude")",
  @sh "effort=\(.effort.level // "")",
  @sh "fast=\(.fast_mode // false)",
  @sh "dir=\(.workspace.current_dir // .cwd // "")",
  @sh "ctx=\(.context_window.used_percentage // "")",
  @sh "ctx_size=\(.context_window.context_window_size // "")",
  @sh "h5=\(.rate_limits.five_hour.used_percentage // "")",
  @sh "h5_reset=\(.rate_limits.five_hour.resets_at // "")",
  @sh "d7=\(.rate_limits.seven_day.used_percentage // "")",
  @sh "d7_reset=\(.rate_limits.seven_day.resets_at // "")",
  @sh "spend=\(.rate_limits.spend_limit.used_percentage // "")",
  @sh "spend_used=\(.rate_limits.spend_limit.used_usd // "")",
  @sh "spend_limit=\(.rate_limits.spend_limit.limit_usd // "")",
  @sh "spend_period=\(.rate_limits.spend_limit.period // "")",
  @sh "session=\(.session_id // "")",
  @sh "cost=\(.cost.total_cost_usd // "")",
  @sh "dur=\(.cost.total_duration_ms // "")",
  @sh "added=\(.cost.total_lines_added // 0)",
  @sh "removed=\(.cost.total_lines_removed // 0)",
  @sh "cache_warm=\(.prompt_cache.warm // "")",
  @sh "cache_hit=\(.prompt_cache.hit_ratio // "")",
  @sh "cache_exp=\(.prompt_cache.expires_at // "")",
  @sh "pr_num=\(.pr.number // "")",
  @sh "pr_state=\(.pr.review_state // "")",
  @sh "vim=\(.vim.mode // "")",
  @sh "agent=\(.agent.name // "")"
' 2>/dev/null)"

now=$(date +%s)
R=$'\e[0m'; DIM=$'\e[2m'; B=$'\e[1m'
GRN=$'\e[32m'; YEL=$'\e[33m'; RED=$'\e[31m'; CYN=$'\e[36m'; MAG=$'\e[35m'; BLU=$'\e[34m'
SEP=" ${DIM}·${R} "

# colour for a percentage: calm, getting there, nearly out
heat() { local p=${1%.*}; [ -z "$p" ] && p=0
  if [ "$p" -ge 80 ]; then printf '%s' "$RED"; elif [ "$p" -ge 50 ]; then printf '%s' "$YEL"; else printf '%s' "$GRN"; fi; }

# a small bar, 8 cells wide
bar() { local p=${1%.*} w=8 f i out=""; [ -z "$p" ] && p=0; [ "$p" -gt 100 ] && p=100
  f=$(( (p * w + 50) / 100 ))
  for ((i = 0; i < w; i++)); do if [ "$i" -lt "$f" ]; then out+="▰"; else out+="▱"; fi; done
  printf '%s%s%s' "$(heat "$p")" "$out" "$R"; }

# dollars with two decimals, also where the locale writes a comma
usd() { LC_ALL=C awk -v d="$1" 'BEGIN { printf "$%.2f", d }'; }

# seconds as 3d4h, 1h12m or 7m
span() { local s=$1; [ "$s" -lt 0 ] && s=0
  if [ "$s" -ge 86400 ]; then printf '%dd%dh' $((s / 86400)) $((s % 86400 / 3600))
  elif [ "$s" -ge 3600 ]; then printf '%dh%02dm' $((s / 3600)) $((s % 3600 / 60))
  else printf '%dm' $((s / 60)); fi; }

# ---- line 1: who, where, what changed ----
l1="${B}${MAG}${model}${R}"
[ -n "$effort" ] && l1+=" ${DIM}${effort}${R}"
[ "$fast" = "true" ] && l1+=" ${YEL}fast${R}"
[ -n "$agent" ] && l1+="${SEP}${CYN}${agent}${R}"
d=${dir:-$PWD}
l1+="${SEP}${B}${d##*/}${R}"

if br=$(git -C "$d" --no-optional-locks symbolic-ref --short -q HEAD 2>/dev/null || git -C "$d" --no-optional-locks rev-parse --short HEAD 2>/dev/null); then
  [ -n "$(git -C "$d" --no-optional-locks status --porcelain 2>/dev/null | head -n1)" ] && br+="${YEL}*${R}${BLU}"
  ab=$(git -C "$d" --no-optional-locks rev-list --left-right --count '@{upstream}...HEAD' 2>/dev/null)
  if [ -n "$ab" ]; then
    behind=${ab%%[[:space:]]*}; ahead=${ab##*[[:space:]]}
    [ "$ahead" != "0" ] && br+=" ↑${ahead}"
    [ "$behind" != "0" ] && br+=" ↓${behind}"
  fi
  l1+="${SEP}${BLU}${br}${R}"
fi

if [ -n "$pr_num" ]; then
  case "$pr_state" in
    approved) pc=$GRN ;; changes_requested) pc=$RED ;; draft) pc=$DIM ;; *) pc=$YEL ;;
  esac
  l1+="${SEP}${pc}PR #${pr_num}${pr_state:+ ${pr_state//_/ }}${R}"
fi
if [ "$added" != "0" ] || [ "$removed" != "0" ]; then l1+="${SEP}${GRN}+${added}${R} ${RED}-${removed}${R}"; fi
[ -n "$vim" ] && l1+="${SEP}${B}${vim}${R}"

if [ "${CC_STATUS_KUBE:-0}" = "1" ] && command -v kubectl >/dev/null 2>&1; then
  kube=$(kubectl config current-context 2>/dev/null); [ -n "$kube" ] && l1+="${SEP}${MAG}k8s:${kube}${R}"
fi

# ---- line 2: what's left ----
l2=""
add2() { [ -n "$l2" ] && l2+="$SEP"; l2+="$1"; }

if [ -n "$ctx" ]; then
  size=""; [ -n "$ctx_size" ] && size="${DIM}/$((ctx_size / 1000))k${R}"
  add2 "ctx $(bar "$ctx") $(heat "$ctx")${ctx%.*}%${R}${size}"
fi

# What to show. Before the first answer there are no limits and no costs yet, so auto shows neither.
show_limits=0; show_cost=0
case "${CC_STATUS_USAGE:-auto}" in
  limits) show_limits=1 ;;
  cost) show_cost=1 ;;
  both) show_limits=1; show_cost=1 ;;
  off) ;;
  *) if [ -n "$h5$d7$spend" ]; then show_limits=1
     elif [ -n "$cost" ] && [ "$cost" != "0" ]; then show_cost=1; fi ;;
esac
if [ "$show_limits" = 1 ] && [ -n "$h5" ]; then
  s="5h $(bar "$h5") $(heat "$h5")${h5%.*}%${R}"
  [ -n "$h5_reset" ] && s+=" ${DIM}resets in $(span $((h5_reset - now)))${R}"
  add2 "$s"
fi
if [ "$show_limits" = 1 ] && [ -n "$d7" ]; then
  s="week $(heat "$d7")${d7%.*}%${R}"
  [ -n "$d7_reset" ] && s+=" ${DIM}$(span $((d7_reset - now)))${R}"
  add2 "$s"
fi
if [ "$show_limits" = 1 ] && [ -n "$spend" ]; then
  s="${spend_period:-spend} $(bar "$spend") $(heat "$spend")${spend%.*}%${R}"
  [ -n "$spend_used" ] && [ -n "$spend_limit" ] && s+=" ${DIM}$(usd "$spend_used") of $(usd "$spend_limit")${R}"
  add2 "$s"
fi
if [ "$show_cost" = 1 ]; then
  add2 "session $(usd "${cost:-0}")"
  # Today, burn rate, model mix and month come from ccusage. Without it these fields are left out.
  read -r _ today _ burn _ top week month <<<"$(sh "$HOME/.claude/lib/statusline-cost.sh" "$session" 2>/dev/null)"
  if [ -n "$today" ] && [ "$today" != "-" ]; then
    s="today $(usd "$today")"
    case "$week" in -|"") ;; +*) s+=" ${RED}${week}%${R}${DIM} vs week${R}" ;; *) s+=" ${GRN}${week}%${R}${DIM} vs week${R}" ;; esac
    add2 "$s"
  fi
  [ -n "$burn" ] && [ "$burn" != "-" ] && add2 "$(usd "$burn")/h"
  [ -n "$top" ] && [ "$top" != "-" ] && add2 "$(heat "$top")${top}%${R} ${DIM}on top models${R}"
  case "${CC_MONTH_BUDGET:-}" in ''|0|*[!0-9]*) ;; *)
    if [ -n "$month" ] && [ "$month" != "-" ]; then
      p=$(awk -v m="$month" -v b="$CC_MONTH_BUDGET" 'BEGIN { printf "%d", m * 100 / b }')
      add2 "month $(heat "$p")$(usd "$month")${R}${DIM} of \$${CC_MONTH_BUDGET}${R}"
    fi ;;
  esac
fi
if [ -n "$cache_warm" ]; then
  if [ "$cache_warm" = "true" ]; then
    s="${CYN}cache warm${R}"
    [ -n "$cache_hit" ] && s+=" $(awk -v h="$cache_hit" 'BEGIN { printf "%.0f%%", h * 100 }')"
    [ -n "$cache_exp" ] && s+=" ${DIM}$(span $((cache_exp - now)))${R}"
  else
    s="${DIM}cache cold${R}"
  fi
  add2 "$s"
fi
[ -n "$dur" ] && add2 "${DIM}$(span $((dur / 1000)))${R}"

printf '%s\n' "$l1"
[ -n "$l2" ] && printf '%s' "$l2"
exit 0
