#!/usr/bin/env bash
# Usage: GOLDEN=1 bash tests/golden/leave-out.sh [--yes] [--list] [--keep] [--runs N] [--max-spend USD] <what to leave out>... <case> [case ...]
# Does a line of the kit still earn its place? This leaves one instruction out of a scratch copy of the kit, runs golden cases with
# and without it, alternating run by run, and prints both results next to each other. It changes no file of the kit and gives no
# advice: a person reads the numbers and the kept runs and decides.
#
# What to leave out (each one is a side "without"; give several to share one side "with"):
#   --cut <agent> <text>   the line of kit/agents/<agent>.md that holds <text>, with the lines indented under it (a bullet and its
#                          sub-bullets). <text> must occur on exactly one line, below the front matter. None or several: error.
#   --drop-agent <name>    kit/agents/<name>.md as a whole. The cases that start that agent then fail on "agent was not started".
#   --drop-hook <file>     kit/hooks/<file> as a whole. No case of the kit installs a hook, so this changes nothing for them; it
#                          shows something only for a case whose setup.sh or check.sh uses the hook from $GOLDEN_KIT.
# Refused by default: only what is on the list tests/golden/leave-out-allowed.txt can be left out. A line of an agent file that is
# not on it is refused, and so is every hook but the two advisory ones named there. A person adds an entry after checking that the
# line guards nothing; the file says why for each. A listed line takes the lines indented under it along: a sub-bullet of a listed
# line alone is not on the list. A file name must match a file of the kit exactly, case included.
#
# THIS SPENDS REAL TOKENS. It is not part of tests/run-tests.sh and CI never runs it.
#   - It prints the cost cap first (the cap of the cases times --runs times the number of sides) and stops with exit 2 unless
#     GOLDEN=1 is set or --yes is given, as run-golden.sh does. --list prints the plan and the cap and runs nothing.
#   - --runs N (1 to 20, default 10) runs every case N times per side. Each run is one `run-golden.sh --repeat 1` of a scratch copy,
#     in the order: with, without 1, without 2, ... for run 1, then the same for run 2.
#   - --max-spend USD stops between two rounds when the next round (the cost of the last one, plus a quarter) would take the spend
#     over USD, so both sides always have the same number of runs. The first round is not estimated: start with --runs 1.
#   - --keep keeps the folder of every run (a failed run is always kept). The kept folders are listed per side at the end.
#   - Ctrl-C or kill stops the running case, removes the scratch copy and ends with exit 130 (INT) or 143 (TERM). A case that
#     ignores TERM is killed after LEAVE_OUT_TERM_WAIT seconds (default 15).
#   - GOLDEN_MODEL, GOLDEN_TIMEOUT, GOLDEN_CASES_DIR and GOLDEN_FIXTURE are passed on to run-golden.sh.
# Exit 0 when the runs are done (whatever they scored), 1 when a run could not be done, 2 on a usage error or without the opt-in.
# Works on macOS (bash 3.2, BSD tools) and Linux (GNU tools). Run it with bash.
[ -n "${BASH_VERSION:-}" ] || { command -v bash >/dev/null 2>&1 && exec bash "$0" "$@"; echo "error: this script needs bash. Install bash, then run: bash $0" >&2; exit 1; }
set -u
here="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
root="$(cd "$here/../.." && pwd)"
allowed="$here/leave-out-allowed.txt"

die() { echo "error: $*" >&2; exit 2; }

# --- the list of what may be measured: tests/golden/leave-out-allowed.txt, lines
#       line|<agent>|<start of the line, after its indent and "- ">|<why it guards nothing>
#       hook|<file name>|<why it guards nothing>
[ -f "$allowed" ] || die "the list of lines that may be measured is missing: $allowed (nothing is left out without it)"
al_agent=(); al_start=(); al_why=(); ah_name=(); ah_why=()
while IFS= read -r l || [ -n "$l" ]; do
  case "$l" in ''|'#'*) continue ;; esac
  IFS='|' read -r k f1 f2 f3 <<EOF_L
$l
EOF_L
  case "$k" in
    line) [ -n "$f1" ] && [ -n "$f2" ] && [ -n "$f3" ] || die "bad line in $allowed: $l"; al_agent+=("$f1"); al_start+=("$f2"); al_why+=("$f3") ;;
    hook) [ -n "$f1" ] && [ -n "$f2" ] || die "bad line in $allowed: $l"; ah_name+=("$f1"); ah_why+=("$f2") ;;
    *) die "bad line in $allowed: $l" ;;
  esac
done < "$allowed"
allow_why=""
allowed_line() { # <agent> <line of its file>: 0 and allow_why set when an entry of the list starts that line
  local ln="$2" i
  ln="${ln#"${ln%%[![:space:]]*}"}"; ln="${ln#- }"
  for ((i = 0; i < ${#al_agent[@]}; i++)); do
    [ "${al_agent[$i]}" = "$1" ] || continue
    case "$ln" in "${al_start[$i]}"*) allow_why="${al_why[$i]}"; return 0 ;; esac
  done
  return 1
}
allowed_hook() { # <file name>
  local i
  for ((i = 0; i < ${#ah_name[@]}; i++)); do [ "${ah_name[$i]}" = "$1" ] && { allow_why="${ah_why[$i]}"; return 0; }; done
  return 1
}
[ -z "${LEAVE_OUT_LIB:-}" ] || return 0 2>/dev/null  # sourced by a test: the functions above, nothing else

yes=0; list=0; keep=0; runs=10; maxspend=""; cases=""; nv=0
vkind=(); vname=(); vtext=()
while [ $# -gt 0 ]; do
  arg="$1"; shift
  case "$arg" in
    -h|--help) awk 'NR == 1 { next } /^#/ { sub(/^# ?/, ""); print; next } { exit }' "$0"; exit 0 ;;
    --yes) yes=1 ;;
    --list) list=1 ;;
    --keep) keep=1 ;;
    --runs) [ $# -gt 0 ] || die "--runs needs a number (1 to 20)"; runs="$1"; shift ;;
    --runs=*) runs="${arg#--runs=}" ;;
    --max-spend) [ $# -gt 0 ] || die "--max-spend needs a number of dollars"; maxspend="$1"; shift ;;
    --max-spend=*) maxspend="${arg#--max-spend=}" ;;
    --cut) [ $# -ge 2 ] || die "--cut needs an agent name and the text of the line"; vkind[$nv]=cut; vname[$nv]="$1"; vtext[$nv]="$2"; nv=$((nv + 1)); shift 2 ;;
    --drop-agent) [ $# -gt 0 ] || die "--drop-agent needs an agent name"; vkind[$nv]=agent; vname[$nv]="$1"; vtext[$nv]=""; nv=$((nv + 1)); shift ;;
    --drop-hook) [ $# -gt 0 ] || die "--drop-hook needs a hook file name"; vkind[$nv]=hook; vname[$nv]="$1"; vtext[$nv]=""; nv=$((nv + 1)); shift ;;
    -*) die "unknown option: $arg (try --help)" ;;
    *) cases="$cases $arg" ;;
  esac
done
# Base 10, as --repeat of run-golden.sh: 08 is no octal number here.
case "$runs" in ''|*[!0-9]*) die "--runs is not a number (1 to 20): $runs" ;; esac
runs_digits="${runs#"${runs%%[!0]*}"}"
[ "${#runs_digits}" -le 2 ] || die "--runs is 1 to 20, not $runs"
runs=$((10#$runs)); { [ "$runs" -ge 1 ] && [ "$runs" -le 20 ]; } || die "--runs is 1 to 20, not $runs"
case "$maxspend" in '') ;; *[!0-9.]*|.|*.*.*) die "--max-spend is not a number of dollars: $maxspend" ;; esac
[ -z "$maxspend" ] || [ "$(awk -v m="$maxspend" 'BEGIN { print (m > 0) }')" = 1 ] || die "--max-spend must be more than 0: $maxspend"
[ "$nv" -gt 0 ] || die "nothing to leave out: give --cut <agent> <text>, --drop-agent <name> or --drop-hook <file> (try --help)"
case "$cases" in *[![:space:]]*) ;; *) die "no case given (cases are the folders of tests/golden/cases, see run-golden.sh --list)" ;; esac
[ "${GOLDEN:-}" = 1 ] && yes=1
[ -d "$root/kit/agents" ] || die "no kit/agents folder under $root"

# A name must be the name of a file in the folder, case included: a filesystem that ignores case would otherwise take
# Agent-Guard.sh for agent-guard.sh and miss the protected entry.
exact_file() { # <folder> <name>
  local e
  for e in "$1"/* "$1"/.[!.]*; do [ -e "$e" ] || [ -L "$e" ] || continue; [ "${e##*/}" = "$2" ] && return 0; done
  return 1
}
scratch=""
cleanup() { [ -z "$scratch" ] || rm -rf "$scratch"; }
trap cleanup EXIT
scratch="$(mktemp -d "${TMPDIR:-/tmp}/leave-out.XXXXXX")" || die "no temp folder"
mkdir -p "$scratch/a0/tests"
cp -R "$here" "$scratch/a0/tests/golden" && cp -R "$root/kit" "$scratch/a0/kit" || die "could not copy the kit to a scratch folder"

cut_line() { # <side folder> <agent> <text>: the line with the text, and what is indented under it, is removed from that side's agent file
  local d="$1" agent="$2" text="$3" f rel fm n s e cnt tmp
  case "$agent" in ''|*[!A-Za-z0-9_-]*) die "--cut: not an agent name: $agent" ;; esac
  [ -n "$text" ] || die "--cut: the text is empty (it would match every line)"
  rel="kit/agents/$agent.md"; f="$d/$rel"
  exact_file "$d/kit/agents" "$agent.md" || die "--cut: no such agent file: $rel (the name must match a file exactly, case included)"
  [ -f "$f" ] || die "--cut: no such agent file: $rel"
  [ ! -L "$f" ] || die "--cut: $rel is a symlink, so no cut is made"
  # the front matter: the first line is --- and the next --- closes it
  fm=$(awk 'NR == 1 && $0 != "---" { exit } NR > 1 && $0 == "---" { print NR; exit }' "$f")
  [ -n "$fm" ] || die "$rel has no front matter (--- ... ---), so no cut is made"
  n=$(grep -nF -- "$text" "$f" | cut -d: -f1)
  cnt=$(printf '%s\n' "$n" | grep -c .)
  [ "$cnt" -gt 0 ] || die "--cut: the text matches nothing in $rel: $text"
  [ "$cnt" -eq 1 ] || die "--cut: the text matches $cnt lines of $rel (lines $(printf '%s' "$n" | tr '\n' ' ')), it must match exactly one: $text"
  [ "$n" -gt "$fm" ] || die "--cut: the text is in the front matter of $rel (line $n), which is never cut: $text"
  s=$n
  allowed_line "$agent" "$(sed -n "${s}p" "$f")" || die "--cut: refused. This line is not on the list of lines that may be measured ($allowed), and a person adds it there after checking that it guards nothing: $(sed -n "${s}p" "$f" | cut -c1-90)"
  e=$(awk -v s="$s" 'function ind(l) { match(l, /^ */); return RLENGTH }
    NR == s { base = ind($0); end = s; next }
    NR > s { if ($0 ~ /^[[:space:]]*$/ || ind($0) <= base) exit; end = NR }
    END { print end }' "$f")
  sed -n "${s},${e}p" "$f" > "$scratch/gone.txt"
  tmp="$f.cut"; sed "${s},${e}d" "$f" > "$tmp" && mv "$tmp" "$f" || die "--cut: could not write the scratch copy"
  # still a valid agent file: the front matter is exactly as it was, and some text is left under it
  [ "$(head -n "$fm" "$f")" = "$(head -n "$fm" "$root/$rel")" ] || die "--cut: the front matter of $rel changed, so the cut is refused"
  [ -n "$(tail -n +"$((fm + 1))" "$f" | tr -d '[:space:]')" ] || die "--cut: nothing would be left of $rel under the front matter"
  cut_desc="$rel line $s$([ "$e" -gt "$s" ] && echo " to $e"): $(sed -n '1p' "$scratch/gone.txt" | cut -c1-90)"
}
drop_file() { # <side folder> <kind: agent|hook> <name>
  local d="$1" kind="$2" name="$3" rel
  case "$name" in ''|.*|*/*|*[!A-Za-z0-9_.-]*) die "--drop-$kind: not a plain file name: $name" ;; esac
  if [ "$kind" = agent ]; then rel="kit/agents/$name.md"; else rel="kit/hooks/$name"; fi
  exact_file "$d/${rel%/*}" "${rel##*/}" || die "--drop-$kind: no such file: $rel (the name must match a file exactly, case included)"
  [ -f "$d/$rel" ] || die "--drop-$kind: no such file: $rel"
  if [ "$kind" = hook ]; then
    allowed_hook "$name" || die "--drop-hook: refused. $rel is not on the list of hooks that may be dropped ($allowed), and a person adds it there after checking that it guards nothing. Only advisory hooks are listed."
    [ ! -L "$d/$rel" ] || die "--drop-hook: $rel is a symlink, so it is not dropped"
  fi
  rm -f "$d/$rel"
  cut_desc="$rel, the whole file"
}

echo "Leave one out, kit at $root"
echo "  with       the kit as it is"
i=0
while [ "$i" -lt "$nv" ]; do
  a=$((i + 1))
  cp -R "$scratch/a0" "$scratch/a$a" || die "could not copy the kit to a scratch folder"
  cut_desc=""
  case "${vkind[$i]}" in
    cut) cut_line "$scratch/a$a" "${vname[$i]}" "${vtext[$i]}" ;;
    agent) drop_file "$scratch/a$a" agent "${vname[$i]}" ;;
    hook) drop_file "$scratch/a$a" hook "${vname[$i]}" ;;
  esac
  echo "  without $a  $cut_desc"
  vdesc[$i]="$cut_desc"
  i=$((i + 1))
done
for i in $(seq 0 $((nv - 1))); do
  [ "${vkind[$i]}" != hook ] || { echo "Note: a hook acts only when a case installs it. No case of the kit does, so leaving a hook out changes nothing for them."; break; }
done
for i in $(seq 0 $((nv - 1))); do
  [ "${vkind[$i]}" != agent ] || { echo "Note: without an agent, a case that starts it fails on \"agent was not started\". That shows that the agent is used, not what one line in it does."; break; }
done

# The cap comes from run-golden.sh itself (it checks the case names and the budgets too).
capout="$(bash "$scratch/a0/tests/golden/run-golden.sh" --list $cases 2>&1)"; caprc=$?
[ "$caprc" = 0 ] || { printf '%s\n' "$capout" >&2; exit 2; }
cap1="$(printf '%s\n' "$capout" | sed -n 's/^This spends real tokens\. Cap for this run: \$\([0-9.]*\).*/\1/p' | head -1)"
case "$cap1" in ''|*[!0-9.]*) die "could not read the cost cap from run-golden.sh" ;; esac
sides=$((nv + 1))
total="$(awk -v c="$cap1" -v n="$runs" -v s="$sides" 'BEGIN { printf "%.2f", c * n * s }')"
echo
echo "Cases:$cases, $runs runs per case and side, $sides sides (with and $nv without), alternating run by run."
echo "This spends real tokens. Cap for everything: \$$total (the caps of the cases, \$$cap1 for one run of each, times $runs runs times $sides sides). A run stops at its cap."
echo "The usual spend is lower, but this script does not know it before the run."
[ -z "$maxspend" ] || echo "--max-spend \$$maxspend: no new round starts when the last one, plus a quarter, would take the spend over that."
echo "It prints numbers and gives no advice: whether a line goes is for a person to decide, after reading the kept runs."
[ "$list" = 1 ] && exit 0
if [ "$yes" != 1 ]; then
  echo "Not running. Set GOLDEN=1 or pass --yes to run these cases for real." >&2
  exit 2
fi
missing=""
for t in claude git jq; do command -v "$t" >/dev/null 2>&1 || missing="$missing $t"; done
if [ -n "$missing" ]; then echo "error: missing required tools:$missing" >&2; exit 1; fi

# --- signals: stop the running run-golden.sh (it stops its case and removes its worktree), then the scratch copy goes with the EXIT trap
descendants() { local c; for c in $(ps -A -o pid= -o ppid= 2>/dev/null | awk -v p="$1" '$2 == p { print $1 }'); do echo "$c"; descendants "$c"; done; }
killtree() { local p; for p in $(descendants "$1") "$1"; do kill -KILL "$p" 2>/dev/null; done; return 0; }
exec 3>&2
child=""
# tenths of a second to wait for TERM to work before the kill
case "${LEAVE_OUT_TERM_WAIT:-15}" in ''|*[!0-9]*) term_wait=150 ;; *) term_wait=$((${LEAVE_OUT_TERM_WAIT:-15} * 10)) ;; esac
arm_name() { if [ "$1" = 0 ]; then echo with; else echo "without $1"; fi; }
list_kept() { # the kept run folders per side, on stdout
  local a c f k any
  for a in $(seq 0 "$nv"); do
    any=""
    for c in $cases; do
      f="$scratch/rec.$a.$c"; [ -f "$f" ] || continue
      k="$(awk -F'|' '$5 != "" { print $5 }' "$f" | tr ' ' '\n' | grep .)"
      [ -z "$k" ] || { [ -n "$any" ] || echo "kept run folders, $(arm_name "$a"):"; any=1; printf '%s\n' "$k" | sed 's/^/  /'; }
    done
    [ -n "$any" ] || echo "kept run folders, $(arm_name "$a"): none"
  done
}
on_signal() { # <exit code>
  trap '' INT TERM
  if [ -n "$child" ]; then
    kill -TERM "$child" 2>/dev/null
    for _i in $(seq 1 "$term_wait"); do kill -0 "$child" 2>/dev/null || break; sleep 0.1; done
    killtree "$child"
  fi
  echo >&3; echo "interrupted: the running case was stopped and nothing else ran" >&3
  list_kept >&3
  exit "$1"
}
trap 'on_signal 130' INT
trap 'on_signal 143' TERM

# --- the runs
spent=0; nrun=0; aborted=""; rounds=0; stopped=""
run_one() { # <side> <case> <round>
  local a=$1 c=$2 out rc s0 secs cost score kept line
  nrun=$((nrun + 1)); out="$scratch/out.$nrun"; s0=$SECONDS
  GOLDEN=1 bash "$scratch/a$a/tests/golden/run-golden.sh" --yes --repeat 1 $([ "$keep" = 1 ] && echo --keep) "$c" > "$out" 2>&1 3>&- &
  child=$!
  { wait "$child"; rc=$?; } 2>/dev/null
  child=""; secs=$((SECONDS - s0))
  if [ "$rc" -gt 1 ]; then
    echo "error: run-golden.sh exited $rc on $(arm_name "$a"), $c:" >&2; head -c 600 "$out" >&2; aborted=1; return 1
  fi
  cost="$(sed -n 's/.*spent about \$\([0-9.]*\).*/\1/p' "$out" | tail -1)"; [ -n "$cost" ] || cost=0
  score="$(grep -m1 -E '^(PASS|FAIL) .* SCORE [0-9]+/[0-9]+ unproven [0-9]+' "$out" | sed -E 's/.* SCORE ([0-9]+)\/[0-9]+ unproven [0-9]+.*/\1/')"; [ -n "$score" ] || score="-"
  kept="$(grep -o 'kept: [^ )]*' "$out" | sed 's/^kept: //' | sort -u | tr '\n' ' ' | sed 's/ $//')"
  echo "$rc|$cost|$secs|$score|$kept" >> "$scratch/rec.$a.$c"
  spent="$(awk -v a="$spent" -v b="$cost" 'BEGIN { printf "%.4f", a + b }')"
  line="$(grep -m1 -E '^(PASS|FAIL) ' "$out" | cut -c1-110)"; [ -n "$line" ] || line="(no result line)"
  echo "run $3 of $runs, $(arm_name "$a"): $line  ${secs}s"
}
echo
r=1
while [ "$r" -le "$runs" ] && [ -z "$aborted" ]; do
  if [ -n "$maxspend" ] && [ "$r" -gt 1 ]; then
    est="$(awk -v a="$spent" -v b="$spent_before" 'BEGIN { printf "%.4f", (a - b) * 1.25 }')"
    if [ "$(awk -v s="$spent" -v e="$est" -v m="$maxspend" 'BEGIN { print (s + e > m) }')" = 1 ]; then
      stopped="stopped after $rounds of $runs rounds: \$$spent spent, the next round would cost about \$$est, over --max-spend \$$maxspend"; break
    fi
  fi
  spent_before="$spent"
  for a in $(seq 0 "$nv"); do
    for c in $cases; do run_one "$a" "$c" "$r" || break 3; done
  done
  [ -n "$aborted" ] || rounds=$r
  r=$((r + 1))
done

# --- the report: both sides next to each other
median() { grep -v -- '-' | sort -n | awk '{ v[NR] = $1 } END { if (NR == 0) print "-"; else if (NR % 2) print v[(NR + 1) / 2]; else printf "%g\n", (v[NR / 2] + v[NR / 2 + 1]) / 2 }'; }
echo
if [ -n "$aborted" ]; then
  echo "The round was cut short: run-golden.sh failed, so the sides may have unequal runs. The runs column shows what each side did."
fi
for c in $cases; do
  if [ -n "$aborted" ]; then echo "case $c, cut short"; else echo "case $c, $rounds runs per side"; fi
  printf '  %-10s %-7s %-7s %-5s %-9s %-8s %-6s %s\n' side passes median sum "no score" cost time "score by run"
  for a in $(seq 0 "$nv"); do
    f="$scratch/rec.$a.$c"
    if [ ! -f "$f" ]; then printf '  %-10s %s\n' "$(arm_name "$a")" "no run done"; continue; fi
    n=$(wc -l < "$f" | tr -d ' ')
    p=$(awk -F'|' '$1 == 0 { k++ } END { print k + 0 }' "$f")
    sc=$(awk -F'|' '{ printf "%s ", $4 }' "$f" | sed 's/ $//')
    ns=$(printf '%s\n' $sc | grep -c -- '-')
    if [ "$ns" -eq "$n" ]; then med="-"; sm="-"; nos="-"; else
      med=$(printf '%s\n' $sc | median); sm=$(printf '%s\n' $sc | grep -v -- '-' | awk '{ t += $1 } END { print t + 0 }'); nos=$ns
    fi
    cs=$(awk -F'|' '{ t += $2 } END { printf "%.3f", t }' "$f"); tm=$(awk -F'|' '{ t += $3 } END { print t + 0 }' "$f")
    printf '  %-10s %-7s %-7s %-5s %-9s %-8s %-6s %s\n' "$(arm_name "$a")" "$p/$n" "$med" "$sm" "$nos" "\$$cs" "${tm}s" "$([ "$ns" -eq "$n" ] && echo - || echo "$sc")"
  done
done
echo
i=0
while [ "$i" -lt "$nv" ]; do echo "without $((i + 1)) = leave out ${vdesc[$i]}"; i=$((i + 1)); done
echo "spent about \$$spent in $nrun runs"
[ -z "$stopped" ] || echo "$stopped"
echo
list_kept
echo
echo "These are the numbers of these runs and nothing more. They do not say what to delete: a person decides, after reading the kept answers"
echo "and the report of every agent. A case shows only what it exercises, and a few runs show only a large difference."
[ -z "$aborted" ]
