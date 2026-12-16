#!/bin/bash
# Claude Code status line: two lines, plain text with colour.
# Line 1: model, folder, branch, PR, changed lines, session time. Line 2: context, usage, prompt cache.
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
#   CC_STATUS_GIT=0        leave out the branch part (name, changes, ahead and behind), for very large repositories
#   CC_TOP_MODELS          which models count as top-tier for "on top models" (see statusline-cost.sh, default opus|fable|mythos)
#   CLAUDE_AUTOCOMPACT_PCT_OVERRIDE  not ours: Claude Code's own setting (kit default 30). When it is a number from 1 to 100, the context
#                          bar and its colour are scaled to that percentage of the window (see the comment above the context code).

input=$(cat)
command -v jq >/dev/null 2>&1 || { printf 'Claude | install jq for the full status line'; exit 0; }
# The check reads jq's output, not its exit status: jq 1.6 exits 0 for empty input even with -e.
[ "$(printf '%s' "$input" | jq -r 'type' 2>/dev/null)" = object ] || { printf 'Claude'; exit 0; }

# Read the fields without ever running input text as code. jq prints one line: the values joined by the
# unit separator (0x1f), and bash splits it with read. Only strings, numbers and booleans count. An array,
# an object, null or a missing field is an empty value. Control characters (escape codes, newlines) become
# spaces. num() accepts only plain, non-negative numbers like 12 or 41.5, because bash arithmetic would run text
# such as "a[$(cmd)]". It also cleans the number once: leading zeros go ("08" would be octal to bash), and more than
# 15 digits is too big for bash, so both a negative and a huge value count as missing. A field that jq cannot read
# (for example .model is a string, not an object) is empty, not fatal.
IFS=$'\x1f' read -r model effort fast dir cwd ctx ctx_size h5 h5_reset d7 d7_reset spend spend_used spend_limit \
  spend_period cost dur added removed cache_warm cache_hit cache_exp pr_num pr_state vim agent ctx_tok <<<"$(
  printf '%s' "$input" | jq -r '
    def val(f): (try f catch null)
      | if type == "string" or type == "number" or type == "boolean" then tostring else "" end;
    def txt(f): val(f) | gsub("[[:cntrl:]\u0080-\u009f\u202a-\u202e\u2066-\u2069]"; " ");
    def num(f): val(f) | sub("^0+(?=[0-9])"; "") | if test("^[0-9]{1,15}(\\.[0-9]+)?$") then . else "" end;
    [ txt(.model.display_name), txt(.effort.level), txt(.fast_mode),
      txt(.workspace.current_dir), txt(.cwd), num(.context_window.used_percentage), num(.context_window.context_window_size),
      num(.rate_limits.five_hour.used_percentage), num(.rate_limits.five_hour.resets_at),
      num(.rate_limits.seven_day.used_percentage), num(.rate_limits.seven_day.resets_at),
      num(.rate_limits.spend_limit.used_percentage), num(.rate_limits.spend_limit.used_usd),
      num(.rate_limits.spend_limit.limit_usd), txt(.rate_limits.spend_limit.period),
      num(.cost.total_cost_usd), num(.cost.total_duration_ms),
      num(.cost.total_lines_added), num(.cost.total_lines_removed),
      txt(.prompt_cache.warm), num(.prompt_cache.hit_ratio), num(.prompt_cache.expires_at),
      num(.pr.number), txt(.pr.review_state), txt(.vim.mode), txt(.agent.name),
      num(.context_window.total_input_tokens)
    ] | join("\u001f")' 2>/dev/null
)"
[ -n "$model" ] || model=Claude
[ -n "$dir" ] || dir=$cwd
# A PR number is a whole positive number, so 1.5 and 0 are left out.
case "$pr_num" in ''|*[!0-9]*|0) pr_num="" ;; esac
[ -n "$added" ] || added=0
[ -n "$removed" ] || removed=0
# Whole numbers only where bash does the arithmetic: a reset time like 1767225600.7 is rounded down.
ctx_size=${ctx_size%.*}; h5_reset=${h5_reset%.*}; d7_reset=${d7_reset%.*}; cache_exp=${cache_exp%.*}
dur=${dur%.*}; added=${added%.*}; removed=${removed%.*}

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
# Last path component, also when the path ends in a slash. The root has none, so it shows as /.
name=${d%"${d##*[!/]}"}; name=${name##*/}; [ -n "$name" ] || name=/
name=${name//[[:cntrl:]]/ }   # $PWD is not cleaned like the input fields are
l1+="${SEP}${B}${name}${R}"

# Git: one process. Porcelain v2 with --branch prints the branch, the upstream distance and, after the headers,
# one line per changed or untracked file. awk stops at the first of those, so a big dirty tree costs no output.
# --no-optional-locks keeps this read-only, so it never blocks a git command you run in parallel.
# CC_STATUS_GIT=0 skips all of it, for repositories where even this is slow.
if [ "${CC_STATUS_GIT:-1}" != "0" ] && gs=$(git -C "$d" --no-optional-locks status --porcelain=v2 --branch 2>/dev/null |
    awk '/^#/ { print; next } { print "dirty"; exit }') && [ -n "$gs" ]; then
  br=""; oid=""; ahead=0; behind=0; dirty=""
  while IFS= read -r row; do
    case "$row" in
      "# branch.oid "*) oid=${row#\# branch.oid } ;;
      "# branch.head "*) br=${row#\# branch.head } ;;
      "# branch.ab "*) set -- ${row#\# branch.ab }; ahead=${1#+}; behind=${2#-} ;;
      dirty) dirty=1 ;;
    esac
  done <<<"$gs"
  if [ "$br" = "(detached)" ]; then br=${oid:0:7}; fi
  # A branch name is the one text that is not cleaned by jq. git allows the bytes of C1 codes (a CSI for some terminals) and of
  # the bidi overrides in a ref name, so they become spaces here. LC_ALL=C makes the patterns plain bytes.
  br=$(printf '%s' "$br" | LC_ALL=C sed $'s/\xc2[\x80-\x9f]/ /g; s/\xe2\x80[\xaa-\xae]/ /g; s/\xe2\x81[\xa6-\xa9]/ /g')
  br=${br//[[:cntrl:]]/ }
  [ -n "$dirty" ] && br+="${YEL}*${R}${BLU}"
  [ "$ahead" != "0" ] && br+=" ↑${ahead}"
  [ "$behind" != "0" ] && br+=" ↓${behind}"
  l1+="${SEP}${BLU}${br}${R}"
fi

if [ -n "$pr_num" ]; then
  case "$pr_state" in
    approved) pc=$GRN ;; changes_requested) pc=$RED ;; draft) pc=$DIM ;; *) pc=$YEL ;;
  esac
  l1+="${SEP}${pc}PR #${pr_num}${pr_state:+ ${pr_state//_/ }}${R}"
fi
if [ "$added" != "0" ] || [ "$removed" != "0" ]; then l1+="${SEP}${GRN}+${added}${R} ${RED}-${removed}${R} ${DIM}lines${R}"; fi
[ -n "$dur" ] && l1+="${SEP}${DIM}session $(span $((dur / 1000)))${R}"
[ -n "$vim" ] && l1+="${SEP}${B}${vim}${R}"

if [ "${CC_STATUS_KUBE:-0}" = "1" ] && command -v kubectl >/dev/null 2>&1; then
  kube=$(kubectl config current-context 2>/dev/null); kube=${kube//[[:cntrl:]]/ }; [ -n "$kube" ] && l1+="${SEP}${MAG}k8s:${kube}${R}"
fi

# ---- line 2: what's left ----
l2=""
add2() { [ -n "$l2" ] && l2+="$SEP"; l2+="$1"; }

# What is measured: the number Claude Code sends as context_window.used_percentage, and the token count when it sends one.
# The documentation (2.1.336 and later) calls it the share of the auto-compact window that total_input_tokens fills. Checked once in
# a live session (2.1.347, 200k window): 29118 tokens gave 15. The whole window and the auto-compact window were
# both 200k there, so it does not tell them apart. /context shows its own estimate, which was a little lower (13%).
# Compaction starts at CLAUDE_AUTOCOMPACT_PCT_OVERRIDE percent of that window. Claude Code's countdown in that session fitted this
# with the variable at 25. The session was not filled until it compacted. So the plain figure never gets past 30% with the kit's 30:
# when the variable is a number from 1 to 100, the bar and its colour are scaled to it. The text is the token count
# (total_input_tokens) when Claude Code sends it, else the percentage.
if [ -n "$ctx" ]; then
  pct=$ctx; ap=${CLAUDE_AUTOCOMPACT_PCT_OVERRIDE:-}
  case "$ap" in ''|*[!0-9]*|0) ;; *) if [ "${#ap}" -le 3 ] && [ "$ap" -le 100 ]; then pct=$(awk -v u="$ctx" -v a="$ap" 'BEGIN { p = u * 100 / a; if (p > 100) p = 100; printf "%d", p }'); fi ;; esac
  size=""; [ -n "$ctx_size" ] && size="${DIM}/$((ctx_size / 1000))k${R}"
  if [ -n "$ctx_tok" ]; then shown="$((${ctx_tok%.*} / 1000))k"; else shown="${ctx%.*}%"; fi
  add2 "ctx $(bar "$pct") $(heat "$pct")${shown}${R}${size}"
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
  [ -n "$d7_reset" ] && s+=" ${DIM}resets in $(span $((d7_reset - now)))${R}"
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
  read -r _ today _ burn _ top week month <<<"$(sh "$HOME/.claude/lib/statusline-cost.sh" 2>/dev/null)"
  if [ -n "$today" ] && [ "$today" != "-" ]; then
    s="today $(usd "$today")"
    case "$week" in -|"") ;; +*) s+=" ${RED}${week}%${R}${DIM} vs week${R}" ;; *) s+=" ${DIM}${week}% vs week${R}" ;; esac
    add2 "$s"
  fi
  [ -n "$burn" ] && [ "$burn" != "-" ] && add2 "$(usd "$burn")/h"
  [ -n "$top" ] && [ "$top" != "-" ] && add2 "$(heat "$top")${top}%${R} ${DIM}on top models${R}"
  # The budget counts only as a positive whole number: 0, 00 and text are the same as not set. Leading zeros go.
  budget=${CC_MONTH_BUDGET:-}; budget=${budget#"${budget%%[!0]*}"}
  case "$budget" in ''|*[!0-9]*) ;; *)
    if [ -n "$month" ] && [ "$month" != "-" ]; then
      p=$(awk -v m="$month" -v b="$budget" 'BEGIN { printf "%d", m * 100 / b }')
      add2 "month $(heat "$p")$(usd "$month")${R}${DIM} of \$${budget}${R}"
    fi ;;
  esac
fi
if [ -n "$cache_warm" ]; then
  if [ "$cache_warm" = "true" ]; then
    # "cache 92% hit, 58m left": the share of the input served from the cache, and when the cache expires.
    if [ -z "$cache_hit$cache_exp" ]; then s="${CYN}cache warm${R}"; else s="${CYN}cache${R}"; fi
    [ -n "$cache_hit" ] && s+=" $(awk -v h="$cache_hit" 'BEGIN { printf "%.0f%%", h * 100 }') ${DIM}hit${R}"
    [ -n "$cache_exp" ] && s+="${DIM}${cache_hit:+,} $(span $((cache_exp - now))) left${R}"
  else
    s="${DIM}cache cold${R}"
  fi
  add2 "$s"
fi

printf '%s\n' "$l1"
[ -n "$l2" ] && printf '%s' "$l2"
exit 0
