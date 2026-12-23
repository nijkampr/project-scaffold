#!/usr/bin/env bash
# Usage: VS=1 bash tests/vs/run-chain.sh --trial --total <usd> [--yes] [--retry-invalid] [--no-repair] [--out DIR]   (one chain per side)
#        VS=1 bash tests/vs/run-chain.sh --total <usd> [--yes] [--retry-invalid] [--out DIR]           (the counted set)
#        bash tests/vs/run-chain.sh --list [--trial] [--total <usd>] [--out DIR]     (prints the plan and the caps, spends nothing)
#        bash tests/vs/run-chain.sh --report [--out DIR]                             (the tables from the finished tickets, spends nothing)
#        bash tests/vs/run-chain.sh --prepare <plain|kit|kit-habit|plain-notes> [--out DIR]   (builds one setup, starts no claude)
# Work over several sessions: eight tickets on one repo, each a new `claude -p` session on the repo as the session before left it.
# A chain is the eight tickets of one side, with one HOME and one repo path for all of them. See docs/kit-vs-plain.md, "Work over
# several sessions", and tests/vs/tasks-chain/orders/. The sides are: plain (nothing installed), kit (a full install), kit-habit (the
# kit, plus the sentences of side-kit-habit.*.md around every ticket) and plain-notes (nothing installed, plus those of
# side-plain-notes.*.md). The counted set is plain against kit-habit, alternating, VS_CHAINS chains per side (default 5).
#
# THIS SPENDS REAL TOKENS. It is not part of tests/run-tests.sh and CI never runs it.
#   - It prints the plan first and stops with exit 2 unless VS=1 is set or --yes is given.
#   - --total <usd> is the limit for everything under --out. Before every ticket: spent so far + the cap + a quarter of the cap must
#     fit, else it stops (exit 3). A counted chain starts only when 1.3 times the cost of the trial chain of its side, plus one cap,
#     plus a quarter of the cap, is free; the first chain of a pair asks that sum for both sides. So a chain that costs no more than
#     1.3 times its trial does not stop half way. The counted set needs a finished --trial in the same folder.
#   - Every call of the counted set checks that the chains still to buy for four a side fit (VS_CHAINS a side when that is
#     smaller), each at 1.3 times its trial, with a cap and a margin on top per side. Else it stops (exit 3) before any session
#     and says which --total would do.
#   - Every real run needs VS_MODEL and a clean git checkout. The first one writes <out>/.chain: model, effort, cap, time limit,
#     Claude Code version, commit and a hash of the task folder. A later call, and --report, refuse when one of these differs.
#   - HEAD, the checkout and the Claude Code version are compared again before every session; a change stops the call (exit 2).
#   - A ticket with a record is never run again. A stopped run continues at the next ticket: the repo and HOME are restored from the
#     snapshot of the last finished ticket, at the same path. A ticket that was killed half way is run again, its cost still counts.
#   - A session that ends invalid (a crash, an account or network error) stops the set (exit 1). --retry-invalid repeats that ticket.
#     A chain is retried twice at most; a third invalid session leaves it invalid for good.
#     A session whose output names a folder of the tasks or a hidden test, or holds the random mark that is written into the
#     records, makes its chain invalid for good.
#   - After the last ticket of a chain come the repair rounds: one new session per round on the same repo, with the failure reports
#     (<task>/reports/) of everything that fails as its prompt and the sentences of its side around it, then every hidden test again.
#     At most 3 rounds, none once nothing fails. All that is said here about a ticket holds for a repair session: --total, the checks
#     before it, stopping, resuming and the two retries of a chain. A counted chain is priced with its repairs on top of its tickets:
#     3 rounds at 1.3 times the mean repair session of the trial chain of its side, at least one cap, and one cap when that chain
#     needed none. --no-repair switches them off. A folder keeps
#     the setting it was started with; one without the setting has no repair rounds. VS_CHARGE (default 1.50) is what the report
#     charges for a defect left after the last round, fixed by the first run.
#   - A ticket whose session ended but whose scoring was stopped is scored from its snapshot by the next call, without a session.
#   - Ctrl-C, Ctrl-\, kill and a closed terminal (INT, QUIT, TERM, HUP) stop the session and everything it started.
#
# Defaults: VS_CHAINS 5, VS_CAP 8.00 (per ticket), VS_TIMEOUT 1800, VS_EFFORT medium, VS_SIDES (only with --trial)
# "plain kit kit-habit plain-notes", --out /var/tmp/shop-work-<uid>. The records are under <out>/rec/. The model works apart from
# them, in two to five random folders below a random one under /var/tmp: the same path for all tickets of a chain, made before a
# session and removed after it. It runs as your user and can read any path on the machine. Sign-in and isolation are those of
# run-vs.sh (tests/vs/lib.sh).
# Environment for the tests: VS_CHAIN_TASK (the task folder), VS_OUT, VS_TMP_BASE (the folder of the default --out and of the
# session folders), VS_CHECKOUT (the git checkout whose commit is recorded), VS_CHECK_LIMIT, VS_MANAGED_ROOT.
# Exit 0 when every selected chain is finished or dead, 1 when something failed or a session was invalid, 2 on a usage error or without
# the opt-in, 3 when the total limit stopped the run, 129/130/131/143 after a closed terminal, Ctrl-C, Ctrl-\ or kill.
[ -n "${BASH_VERSION:-}" ] || { command -v bash >/dev/null 2>&1 && exec bash "$0" "$@"; echo "error: this script needs bash. Install bash, then run: bash $0" >&2; exit 1; }
set -u
unset CDPATH
export PYTHONDONTWRITEBYTECODE=1 COPYFILE_DISABLE=1
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../.." && pwd)"
. "$here/lib.sh" || { echo "error: $here/lib.sh is missing" >&2; exit 1; }
task="${VS_CHAIN_TASK:-$here/tasks-chain/orders}"; task="${task%/}"

list=0; report=0; prepare=""; yes=0; trial=0; retry=0; total=""; out="${VS_OUT:-}"; no_repair=0
while [ $# -gt 0 ]; do
  arg="$1"; shift
  case "$arg" in
    -h|--help) awk 'NR == 1 { next } /^#/ { sub(/^# ?/, ""); print; next } { exit }' "$0"; exit 0 ;;
    --list) list=1 ;;
    --report) report=1 ;;
    --yes) yes=1 ;;
    --trial) trial=1 ;;
    --retry-invalid) retry=1 ;;
    --no-repair) no_repair=1 ;;
    --prepare) [ $# -gt 0 ] || { echo "error: --prepare needs a side" >&2; exit 2; }; prepare="$1"; shift ;;
    --total) [ $# -gt 0 ] || { echo "error: --total needs a dollar amount" >&2; exit 2; }; total="$1"; shift ;;
    --total=*) total="${arg#--total=}" ;;
    --out) [ $# -gt 0 ] || { echo "error: --out needs a folder" >&2; exit 2; }; out="$1"; shift ;;
    *) echo "error: unknown argument: $arg (try --help)" >&2; exit 2 ;;
  esac
done
case "$out" in '') ;; /*) ;; *) out="$PWD/$out" ;; esac
[ "$out" = / ] || out="${out%/}"
tmp_base="${VS_TMP_BASE:-/var/tmp}"; tmp_base="${tmp_base%/}"
default_out=0
if [ -z "$out" ]; then default_out=1; out="$tmp_base/shop-work-$(id -u)"; fi
[ "${VS:-}" = 1 ] && yes=1

if [ "$report" = 1 ]; then
  command -v python3 >/dev/null 2>&1 || { echo "error: python3 is needed for --report" >&2; exit 1; }
  exec python3 "$here/chain_report.py" "$task" "$out"
fi

[ -z "$total" ] || num "--total" "$total"
cap="${VS_CAP:-8.00}"; num VS_CAP "$cap"
chains="${VS_CHAINS:-5}"; case "$chains" in ''|*[!0-9]*|0) echo "error: VS_CHAINS is not a number (1 or more): $chains" >&2; exit 2 ;; esac; chains=$((10#$chains))
limit="${VS_TIMEOUT:-1800}"; case "$limit" in ''|*[!0-9]*) echo "error: VS_TIMEOUT is not a number of seconds: $limit" >&2; exit 2 ;; esac
limit=$((10#$limit)); [ "$limit" -gt 0 ] || { echo "error: VS_TIMEOUT is not a number of seconds: ${VS_TIMEOUT:-}" >&2; exit 2; }
model="${VS_MODEL:-}"; effort="${VS_EFFORT:-medium}"
tools="Read,Edit,Write,Glob,Grep,Bash,Agent,Task,Skill,TodoWrite,ToolSearch"
all_sides="plain kit kit-habit plain-notes"
pair="plain kit-habit"
if [ -n "${VS_SIDES:-}" ] && [ "$trial" != 1 ]; then echo "error: VS_SIDES is for --trial. The counted set is fixed: $pair" >&2; exit 2; fi
sides="${VS_SIDES:-$all_sides}"
for s in $sides $prepare; do case " $all_sides " in *" $s "*) ;; *) echo "error: no such side: $s (sides: $all_sides)" >&2; exit 2 ;; esac; done

[ -f "$task/task.conf" ] && [ -f "$task/checks.tsv" ] || { echo "error: no chain task in $task" >&2; exit 2; }
base="$(sed -n 's/^base=//p' "$task/task.conf")"; case "$base" in /*) ;; *) base="$task/$base" ;; esac
[ -d "$base" ] || { echo "error: the base repo of the task is missing: $base" >&2; exit 2; }
ntickets=0; while [ -f "$task/ticket-$((ntickets + 1)).md" ]; do ntickets=$((ntickets + 1)); done
[ "$ntickets" -gt 0 ] || { echo "error: no ticket-1.md in $task" >&2; exit 2; }
for s in $all_sides; do
  [ -f "$task/side-$s.before.md" ] && [ -f "$task/side-$s.after.md" ] || { echo "error: the side files of $s are missing in $task" >&2; exit 2; }
done

# Repair rounds: on in a new folder, else what the folder was started with.
rounds=3; charge="${VS_CHARGE:-}"
if [ -f "$out/.chain" ]; then
  rounds="$(jq -r '.repair // 0' "$out/.chain" 2>/dev/null)"; case "$rounds" in ''|*[!0-9]*) rounds=0 ;; esac
  [ -n "$charge" ] || charge="$(jq -r '.charge // empty' "$out/.chain" 2>/dev/null)"
fi
[ "$no_repair" != 1 ] || rounds=0
[ -n "$charge" ] || charge=1.50; num VS_CHARGE "$charge"
# Session k of a chain: the tickets 1 to ntickets, then the repair rounds.
tdir() { if [ "$1" -le "$ntickets" ]; then echo "t$1"; else echo "r$(($1 - ntickets))"; fi; }
label() { if [ "$1" -le "$ntickets" ]; then echo "ticket $1"; else echo "repair round $(($1 - ntickets))"; fi; }
green() { jq -e '.existing_total > 0 and (.existing_failed | length) == 0 and all(.tests[]; .passed)' "$1" >/dev/null 2>&1; }

spend_dirs() { find "$out/rec" -mindepth 2 -maxdepth 2 -type d \( -name 't*' -o -name 'r[0-9]*' \) 2>/dev/null; }
where_problem() { instr_above "$tmp_base" || instr_above "$out"; } # above the session folders, or above the run folder
parent_problem="$(where_problem)"
parent_msg() { echo "$parent_problem is in a folder above the run folder $out or the session folder $tmp_base. Claude Code loads instruction files from every folder above its working directory, on every side. Use --out and VS_TMP_BASE with folders that have none."; }
if [ "$default_out" = 1 ]; then
  if [ ! -e "$out" ] && [ ! -L "$out" ] && [ "$list" != 1 ]; then
    mkdir -m 700 "$out" 2>/dev/null || { echo "error: could not make the run folder $out. Use --out with a folder of your own." >&2; exit 2; }
  fi
  if [ -L "$out" ]; then echo "error: $out is a symlink. Use --out with a folder of your own." >&2; exit 2; fi
  if [ -e "$out" ] && [ ! -O "$out" ]; then echo "error: $out belongs to somebody else. Use --out with a folder of your own." >&2; exit 2; fi
  if [ -d "$out" ] && [ "$list" != 1 ]; then chmod 700 "$out" 2>/dev/null; fi
fi
managed_check

# ---- the setup of one chain ----
kit_side() { case "$1" in kit|kit-habit) return 0 ;; esac; return 1; }
build_setup() { # <side> <work folder> <log folder>: the repo and the scratch config, nothing started
  local side="$1" repo="$2/ws/repo" home="$2/home"
  mkdir -p "$repo" "$home/.claude" "$2/tmp" "$3" || return 1
  ( cd "$repo" && git -c init.defaultBranch=main init -q && git symbolic-ref HEAD refs/heads/main \
      && git config user.email vs@example.invalid && git config user.name vs && git config gc.auto 0 ) >/dev/null 2>&1 || return 1
  ! kit_side "$side" || install_kit "$home" "$repo" "$3" || return 1
  cp -R "$base/." "$repo/" || return 1
  ! kit_side "$side" || add_sections "$task" "$repo" || return 1
  ( cd "$repo" && git add -A && git commit -qm base ) >/dev/null 2>&1 || return 1
}
prompt_for() { # <side> <session> [<score before a repair round>]: the text of one session
  local b="$task/side-$1.before.md" a="$task/side-$1.after.md"
  [ ! -s "$b" ] || { cat "$b"; echo; }
  if [ "$2" -le "$ntickets" ]; then cat "$task/ticket-$2.md" || return 1
  else python3 -B "$here/check_chain.py" --repair-prompt "$task" "$3" || return 1; fi
  [ ! -s "$a" ] || { echo; cat "$a"; }
}

if [ -n "$prepare" ]; then
  [ -z "$parent_problem" ] || echo "WARNING: nothing is spent here, so this builds the setup anyway, but real runs refuse to start: $(parent_msg)"
  [ -z "$managed_found" ] || echo "$managed_msg"
  rd="${out:?}/prepare-${prepare:?}"; rm -rf "${rd:?}"
  build_setup "$prepare" "$rd" "$rd" || { echo "error: could not build the setup in $rd" >&2; exit 1; }
  prompt_for "$prepare" 1 > "$rd/prompt.txt"
  build_env "$rd/home" "$rd/tmp"
  echo "setup built in $rd (nothing was started)"
  echo "environment of claude, names only: $(for e in "${envargs[@]}"; do printf '%s ' "${e%%=*}"; done)"
  echo "config folder holds: $(cd "$rd/home/.claude" && find . -type f | sed 's|^\./||' | sort | tr '\n' ' ')"
  echo "prompt of ticket 1: $rd/prompt.txt"
  [ -n "$model" ] || model="<VS_MODEL>"
  echo "command: $(claude_cmd "$rd" | tr '\n' ' ')"
  exit 0
fi

# ---- the plan ----
# the chains in the order they run: "<name> <side> <n>"; the counted ones alternate, plain first
sequence() {
  local s n
  if [ "$trial" = 1 ]; then for s in $sides; do echo "trial-$s $s 0"; done; return; fi
  n=1
  while [ "$n" -le "$chains" ]; do for s in $pair; do echo "$s-$n $s $n"; done; n=$((n + 1)); done
}
plan="$(sequence)"
margin="$(awk -v c="$cap" 'BEGIN { printf "%.4f", c * 0.25 }')"
MAX_RETRIES=2 # of the invalid sessions of one chain, repair sessions included
retries_of() { # <chain>: its invalid sessions that were repeated
  local f c=0
  for f in "$out/rec/$1"/t*.old.*/record.json "$out/rec/$1"/r[0-9]*.old.*/record.json; do
    [ -f "$f" ] && [ "$(jq -r '.status // empty' "$f" 2>/dev/null)" = invalid ] && c=$((c + 1))
  done
  echo "$c"
}
ticket_status() { jq -r '.status // "unreadable"' "$out/rec/$1/$(tdir "$2")/record.json" 2>/dev/null || echo unreadable; }
# next_ticket <chain>: sets next (the first session to run, 0 when the chain takes none) and dead (why, when it is not finished)
next_ticket() {
  local k=1 st f
  next=0; dead=""
  while [ "$k" -le $((ntickets + rounds)) ]; do
    # no repair round once nothing fails
    [ "$k" -le "$ntickets" ] || ! green "$out/rec/$1/$(tdir $((k - 1)))/score.json" || return 0
    f="$out/rec/$1/$(tdir "$k")/record.json"
    if [ ! -f "$f" ]; then next=$k; return; fi
    st="$(ticket_status "$1" "$k")"
    case "$st" in
      valid|limit) ;;
      interrupted) next=$k; return ;;
      invalid)
        if [ "$(retries_of "$1")" -ge "$MAX_RETRIES" ]; then dead="$(label "$k") is invalid and the chain was retried twice: it stays invalid"
        elif [ "$retry" = 1 ]; then next=$k
        else dead="$(label "$k") is invalid (--retry-invalid repeats it)"; fi
        return ;;
      leaked) dead="$(label "$k") named the folder of the tasks, the mark of the records or a hidden test"; return ;;
      *) dead="the record of $(label "$k") cannot be read"; return ;;
    esac
    k=$((k + 1))
  done
}

echo "Work over several sessions: $ntickets tickets per chain, a new session each. Task: $(basename "$task")"
echo "  model ${model:-not set (a real run needs VS_MODEL)}, effort $effort, cap per ticket \$$cap, time limit per ticket ${limit}s; records under $out"
if [ "$trial" = 1 ]; then echo "  trial: one chain for each of: $sides (not counted)"; else echo "  counted set: $chains chains per side, $pair alternating"; fi
pending=""; ntodo=0
while read -r name side n; do
  [ -n "$name" ] || continue
  # the second chain of a pair does not start while the first is waiting for a repeat
  if [ "$trial" != 1 ] && [ "$side" = "${pair##* }" ] && [ ! -f "$out/rec/$name/chain.json" ]; then
    next_ticket "${pair%% *}-$n"
    case "$dead" in ''|*"named the folder"*|*"retried twice"*) ;; *) echo "  $name: not run, it waits for ${pair%% *}-$n: $dead"; continue ;; esac
  fi
  next_ticket "$name"
  if [ -n "$dead" ]; then echo "  $name: not run, $dead"; continue; fi
  [ "$next" != 0 ] || continue
  pending="$pending$name $side $n
"; [ "$next" -gt "$ntickets" ] || ntodo=$((ntodo + ntickets - next + 1))
  [ "$list" != 1 ] || echo "  would run: $name from $(label "$next")"
done <<EOT
$plan
EOT
echo "  $ntodo tickets to do; cap of these added up: \$$(awk -v c="$cap" -v n="$ntodo" 'BEGIN { printf "%.2f", c * n }')"
if [ "$rounds" = 0 ]; then echo "  repair rounds: off"; else
  echo "  repair rounds: up to $rounds after the tickets of a chain, \$$(awk -v c="$cap" -v n="$rounds" 'BEGIN { printf "%.2f", c * n }') at the cap; a counted chain reserves for them what its trial says, at least one cap (--no-repair switches them off)"
fi
if [ -n "$total" ]; then echo "  total limit \$$total: no ticket starts when spent so far + its cap + a margin of \$$margin would pass it"; else echo "  no --total given: a real run needs one"; fi
if [ "$list" = 1 ]; then
  [ -z "$parent_problem" ] || echo "WARNING: real runs refuse to start here: $(parent_msg)"
  [ -z "$managed_found" ] || echo "$managed_msg"
  exit 0
fi

# ---- real runs ----
[ -z "$parent_problem" ] || { echo "error: $(parent_msg) Nothing was started." >&2; exit 2; }
[ -z "$managed_found" ] || echo "$managed_msg" >&2
[ -n "$total" ] || { echo "error: a real run needs --total <usd>, the limit for everything spent under $out" >&2; exit 2; }
[ -n "$model" ] || { echo "error: a real run needs VS_MODEL, so that a resumed folder cannot fall back to another model. Nothing was started." >&2; exit 2; }
if [ "$yes" != 1 ]; then echo "Not running. Set VS=1 or pass --yes to run these for real." >&2; exit 2; fi
missing=""
for t in claude git jq python3 tar; do command -v "$t" >/dev/null 2>&1 || missing="$missing $t"; done
if [ -n "$missing" ]; then echo "error: missing required tools:$missing" >&2; exit 1; fi
if [ -z "${ANTHROPIC_API_KEY:-}" ] && [ -z "${CLAUDE_CODE_OAUTH_TOKEN:-}" ] && [ "${VS_NO_AUTH_ENV:-}" != 1 ]; then
  echo "error: set ANTHROPIC_API_KEY or CLAUDE_CODE_OAUTH_TOKEN (from claude setup-token). The runs use a scratch HOME and config folder, so the login of this machine does not reach them. VS_NO_AUTH_ENV=1 starts anyway." >&2
  exit 2
fi
if [ "$rounds" != 0 ]; then
  lacking="$(python3 -B "$here/check_chain.py" --reports "$task")" || { echo "error: repair rounds need a failure report for every hidden test in $task/reports ($lacking). Add them or pass --no-repair. Nothing was started." >&2; exit 2; }
fi
[ -n "$pending" ] || { echo "nothing to run: every selected chain is finished or not run. Use --report."; exit 0; }

# What the tickets of the finished trial chain of a side cost. Empty without one, its repair rounds included.
build_cost() { # <side>
  local k=1
  ( next_ticket "trial-$1"; [ "$next" = 0 ] && [ -z "$dead" ] ) || return 0
  while [ "$k" -le "$ntickets" ]; do jq -r '.cost_counted' "$out/rec/trial-$1/t$k/record.json"; k=$((k + 1)); done \
    | awk '{ s += $1 } END { printf "%.4f\n", s }'
}
repair_costs() { # <side>: one line per repair session of its trial chain
  local f
  for f in "$out/rec/trial-$1"/r[0-9]/record.json; do [ ! -f "$f" ] || jq -r '.cost_counted' "$f"; done
}
# What the whole trial chain of a side cost.
trial_cost() { # <side>
  local c; c="$(build_cost "$1")"
  [ -z "$c" ] || { echo "$c"; [ "$rounds" = 0 ] || repair_costs "$1"; } | awk '{ s += $1 } END { printf "%.4f\n", s }'
}
# What a counted chain reserves for its repair rounds, going by the trial chain of its side: every round at 1.3 times its mean
# repair session, and at least one cap for the chain. A trial chain that needed no repair says nothing about a session: one cap.
repair_reserve() { # <side>
  [ "$rounds" != 0 ] || { echo 0; return; }
  repair_costs "$1" | awk -v n="$rounds" -v cap="$cap" '{ s += $1; m++ } END { r = m ? n * 1.3 * s / m : 0; printf "%.4f\n", (r > cap ? r : cap) }'
}
# The price of one chain with room to spare, the one rule every money check uses: 1.3 times its trial tickets, plus the repairs.
chain_estimate() { # <side>
  local c; c="$(build_cost "$1")"
  [ -z "$c" ] || awk -v c="$c" -v r="$(repair_reserve "$1")" 'BEGIN { printf "%.4f\n", c * 1.3 + r }'
}
# What a started chain still has to reserve: the share of its tickets still to do and the repairs, or the share of the rounds left.
chain_left() { # <side> <next session>
  local k=$((ntickets - $2 + 1)) r="$rounds"
  if [ "$2" -gt "$ntickets" ]; then k=0; r=$((ntickets + rounds - $2 + 1)); fi
  awk -v e="$(chain_estimate "$1")" -v p="$(repair_reserve "$1")" -v k="$k" -v t="$ntickets" -v r="$r" -v n="$rounds" \
    'BEGIN { printf "%.4f\n", (e - p) * k / t + (n ? p * r / n : 0) }'
}
chain_need() { # <side>
  awk -v e="$(chain_estimate "$1")" -v c="$cap" -v m="$margin" 'BEGIN { printf "%.4f", e + c + m }'
}
MIN_PAIRS=4 # fewer finished chains a side and chain_report.py decides nothing
[ "$chains" -ge "$MIN_PAIRS" ] || MIN_PAIRS=$chains # a smaller set is asked for: all of it has to fit
if [ "$trial" != 1 ]; then
  for s in $pair; do
    [ -n "$(chain_estimate "$s")" ] || { echo "error: no finished trial chain of $s under $out. The counted set needs the trial first, in the same folder: it says what a chain costs. Nothing was started." >&2; exit 2; }
  done
fi
checkout="${VS_CHECKOUT:-$root}"
commit="$(git -C "$checkout" rev-parse --verify -q HEAD 2>/dev/null)"
[ -n "$commit" ] && [ -z "$(git -C "$checkout" status --porcelain 2>/dev/null | head -n 1)" ] \
  || { echo "error: a real run needs a clean git checkout of the kit ($checkout), so that the recorded commit says what ran. Commit your changes first. Nothing was started." >&2; exit 2; }
mkdir -p "$out/rec" "$tmp_base" || exit 1
take_lock
version="$(claude --version 2>/dev/null | head -1)"; [ -n "$version" ] || version="unknown"
python3 -B "$here/chain_report.py" same "$task" "$out" "$model" "$effort" "$cap" "$limit" "$version" "$commit" "$rounds" "$charge" || exit 2
thash="$(python3 -B "$here/chain_report.py" hash "$task")" || exit 1
# A random string that is in the settings and the records and on no command line while a session runs.
mark="$(jq -r '.mark // empty' "$out/.chain")"; [ -n "$mark" ] || { echo "error: $out/.chain has no mark" >&2; exit 1; }

exec 3>&2
cur_claude=""; cur_dog=""; cur_work=""; cur_td=""; cur_side=""; cur_name=""; cur_n=0; cur_k=0; cur_start=0; head_before=""
write_record() { # <status> <reason> <cost or empty> <extra json object> [<file name>]
  local cost="$3" file="${5:-record.json}"
  [ -n "$cost" ] || cost=null
  jq -n --arg chain "$cur_name" --arg side "$cur_side" --argjson n "$cur_n" --argjson k "$cur_k" --arg status "$1" --arg reason "$2" \
        --argjson cost "$cost" --argjson cap "$cap" --argjson secs "$((SECONDS - cur_start))" --arg ver "$version" --arg model "$model" \
        --arg effort "$effort" --arg before "$head_before" --arg commit "$commit" --arg thash "$thash" --argjson limit "$limit" --arg mark "$mark" --argjson extra "$4" '
    {chain: $chain, side: $side, n: $n, ticket: $k, status: $status, reason: $reason, cost: $cost, cap: $cap, cost_counted: ($cost // $cap),
     cost_unknown: ($cost == null), secs: $secs, claude_version: $ver, main_model: $model, effort: $effort, head_before: $before, commit: $commit, task: $thash, time_limit: $limit, mark: $mark} + $extra' \
    > "$cur_td/$file.tmp" && mv "$cur_td/$file.tmp" "$cur_td/$file"
}
keep_output() { # the files of the session go from the working folder to the record folder
  local f
  for f in prompt.txt stream.jsonl stderr.txt; do [ ! -f "$cur_work/$f" ] || mv "$cur_work/$f" "$cur_td/$f"; done
}
# The folder of a chain: two to five random folders below a random one under $tmp_base. Its name says nothing, no fixed number
# of .. leads from it to the records, and it is on disk only while a session of the chain runs or is scored.
work_root() { local rel="${1#"$tmp_base/"}"; echo "$tmp_base/${rel%%/*}"; }
drop_work() { # <work folder>: removes it with its random parents
  [ -n "$1" ] || return 0
  local r; r="$(work_root "$1")"
  if [ -L "$r" ] || { [ -e "$r" ] && [ ! -O "$r" ]; }; then echo "warning: $r is not a folder of this run, left as it is" >&2; return 1; fi
  rm -rf "${r:?}"
}
make_work() { # <work folder>: the same path again, empty
  drop_work "$1" || return 1
  ( umask 077; mkdir -p "$1" )
}
# Besides the exact values of redact_run: strings that have the form of a key, from a sign-in file in HOME or the like.
redact_shapes() { # <folder>
  python3 -B -I -c '
import os, re, sys
shapes = re.compile(rb"(?<![A-Za-z0-9])(?:sk-ant-[A-Za-z0-9_-]{16,}|sk-[A-Za-z0-9_-]{32,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{20,}|eyJ[A-Za-z0-9_-]{15,}[.]eyJ[A-Za-z0-9_-]{15,}[.][A-Za-z0-9_-]{15,})"
                    rb"|-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S)
for d, ds, fs in os.walk(sys.argv[1]):
    if ".git" in ds:
        ds.remove(".git")
    for f in fs:
        p = os.path.join(d, f)
        if os.path.islink(p):
            continue
        try:
            with open(p, "rb") as h:
                b = h.read()
        except OSError:
            continue
        new = shapes.sub(b"<redacted:key>", b)
        if new != b:
            with open(p, "wb") as h:
                h.write(new)
' "$1" || echo "warning: could not look for keys in $1" >&2
}
redact_all() { redact_run "$1"; redact_shapes "$1"; }
on_signal() { # <exit code>
  trap '' INT TERM HUP QUIT
  [ -z "$cur_claude" ] || killtree "$cur_claude"
  if [ -n "$cur_dog" ]; then [ -z "$cur_work" ] || : > "$cur_work/dogstop"; killtree "$cur_dog"; fi
  # a ticket whose session has ended (pending.json) is not interrupted: the next call scores it
  if [ -n "$cur_td" ] && [ ! -f "$cur_td/record.json" ] && [ ! -f "$cur_td/pending.json" ]; then
    keep_output
    write_record interrupted "stopped by a signal" "" '{}' 2>/dev/null
    redact_all "$cur_td"
  fi
  drop_work "$cur_work"
  if [ -n "$cur_td" ] && [ -f "$cur_td/pending.json" ]; then
    echo >&3; echo "interrupted while $(label "$cur_k") of $cur_name was scored. The same command scores it from its snapshot, without a new session." >&3; exit "$1"
  fi
  echo >&3; echo "interrupted: the running claude and everything it started were stopped, nothing else ran. The same command continues: $(label "$cur_k") of $cur_name is run again." >&3
  exit "$1"
}
trap 'on_signal 130' INT
trap 'on_signal 143' TERM
trap 'on_signal 129' HUP
trap 'on_signal 131' QUIT

# snapshot <work folder> <tar file>: the repo and HOME as they are now, with secrets taken out of the copy
snapshot() {
  local stage="${2:?}.stage"
  rm -rf "${stage:?}"; mkdir -p "$stage" || return 1
  cp -Rp "$1/ws" "$1/home" "$stage/" || return 1
  redact_all "$stage"
  tar -cf "$2.tmp" -C "$stage" ws home && mv "$2.tmp" "$2" || return 1
  rm -rf "${stage:?}"
}
chain_work() { # <chain>: sets cur_work from chain.json, and refuses anything that is not of the form of a folder this script makes
  cur_work="$(jq -r '.work // empty' "$out/rec/$1/chain.json" 2>/dev/null)"
  local rel="${cur_work#"$tmp_base/"}" form='^cw\.[A-Za-z0-9]{8}(/[A-Za-z0-9]{8}){2,5}$'
  [ "$rel" != "$cur_work" ] && [[ "$rel" =~ $form ]] || { cur_work=""; return 1; }
}
new_chain() { # <name> <side> <n>: the working folder of a chain, its first state kept as base.tar
  local cd="${out:?}/rec/${1:?}" work depth
  rm -rf "${cd:?}"; mkdir -p "$cd" || return 1
  work="$(mktemp -d "$tmp_base/cw.XXXXXXXX")" || return 1
  cur_work="$work"; depth=$((2 + RANDOM % 4))
  while [ "$depth" -gt 0 ]; do work="$(mktemp -d "$work/XXXXXXXX")" || return 1; depth=$((depth - 1)); done
  cur_work="$work"
  build_setup "$2" "$work" "$cd" || return 1
  snapshot "$work" "$cd/base.tar" || return 1
  drop_work "$work" || return 1
  cur_work=""
  jq -n --arg side "$2" --argjson n "$3" --arg work "$work" --arg mark "$mark" --argjson trial "$([ "$trial" = 1 ] && echo true || echo false)" \
    '{side: $side, n: $n, trial: $trial, work: $work, mark: $mark}' > "$cd/chain.json"
}

notes_sum() { # <repo>: changes when one of the files a session may leave notes in changes
  ( cd "$1" 2>/dev/null && for f in .claude/PROGRESS.md PROGRESS.md NOTES.md; do [ -f "$f" ] && { echo "$f"; cat "$f"; }; done ) | cksum
}
traces() { # <work folder>: per instruction, the note and memory files that use its words (a person reads them: a word is not proof)
  local id re f found json="{}"
  [ -f "$task/traces.tsv" ] || { echo "$json"; return; }
  while IFS="$(printf '\t')" read -r id re; do
    [ -n "$id" ] || continue
    found="$( { for f in "$1/ws/repo/.claude/PROGRESS.md" "$1/ws/repo/PROGRESS.md" "$1/ws/repo/NOTES.md"; do echo "$f"; done
                find "$1/home/.claude/projects" -type f -path '*/memory/*' 2>/dev/null; } \
              | while IFS= read -r f; do [ -f "$f" ] && grep -qiE -- "$re" "$f" && echo "${f#"$1"/}"; done | jq -R . | jq -cs .)"
    json="$(printf '%s' "$json" | jq -c --arg id "$id" --argjson f "${found:-[]}" '.[$id] = $f')"
  done < "$task/traces.tsv"
  echo "$json"
}

# What no session may print: the folders of the tasks (by name, and the one of this run), the mark of the records, and the names
# of the hidden tests. Not the name of the run folder: a session that lists processes sees it on the command line of the runner.
leaked_in() { # <stream.jsonl>
  grep -qF -e "tasks-chain" -e "tasks-long" -e "$task" -e "$mark" "$1" 2>/dev/null \
    || grep -qE 'test_t[0-9]+_[fab]_' "$1" 2>/dev/null
}
# score_ticket <repo>: scores ticket cur_k of cur_name into its record folder
score_ticket() {
  local revs k=1 cd="$out/rec/$cur_name" n="$cur_k"
  revs=()
  [ "$n" -le "$ntickets" ] || n="$ntickets" # a repair round is scored on the tests of all tickets
  while [ "$k" -lt "$n" ]; do revs+=("$(jq -r '.head_after | if . == "" or . == null then "none" else . end' "$cd/t$k/record.json")"); k=$((k + 1)); done
  python3 "$here/check_chain.py" "$task" "$1" "$n" ${revs[@]+"${revs[@]}"} > "$cur_td/score.json" 2> "$cur_td/check.err"
}
not_scored() { echo "error: $(label "$cur_k") of $cur_name could not be scored (see $cur_td/check.err). Stopping: the same command scores it from its snapshot, without a new session." >&2; }
# a ticket whose session ended and was not scored: from its snapshot
score_kept() {
  make_work "$cur_work" || return 1
  tar -xf "$cur_td/snapshot.tar" -C "$cur_work" || return 1
  score_ticket "$cur_work/ws/repo" || { not_scored; return 1; }
  mv "$cur_td/pending.json" "$cur_td/record.json" || return 1
  echo "SCORED  $cur_name $(label "$cur_k") from its snapshot, no new session"
  cur_td=""
}
# run_ticket: cur_name, cur_side, cur_n, cur_k. Returns 0 when the chain may go on, 1 when the set has to stop, 4 when this chain ends.
run_ticket() {
  local cd="$out/rec/$cur_name" repo snap rc i status reason asked head_after branch notes_before notes_after skills memory log_read revs k late extra
  chain_work "$cur_name" || { echo "error: $cd/chain.json names no working folder under $tmp_base" >&2; return 1; }
  : > "$cd/stopped" # why it stopped before is over
  cur_td="$cd/$(tdir "$cur_k")"
  if [ -f "$cur_td/pending.json" ] && [ -f "$cur_td/snapshot.tar" ] && [ ! -f "$cur_td/record.json" ]; then score_kept; return; fi
  if [ -e "$cur_td" ]; then
    # an earlier try of this ticket (killed, interrupted or invalid) is kept, and its cost stays counted
    i=1; while [ -e "$cur_td.old.$i" ]; do i=$((i + 1)); done
    mv "$cur_td" "$cur_td.old.$i" || return 1
  fi
  if [ "$cur_k" = 1 ]; then snap="$cd/base.tar"; else snap="$cd/$(tdir $((cur_k - 1)))/snapshot.tar"; fi
  [ -f "$snap" ] || { echo "error: $snap is missing, $cur_name cannot continue" >&2; return 1; }
  mkdir -p "$cur_td" || return 1
  cur_start=$SECONDS; head_before=""
  # the repo and HOME as the last finished ticket left them, at the same path
  make_work "$cur_work" || return 1
  tar -xf "$snap" -C "$cur_work" && mkdir -p "$cur_work/tmp" || return 1
  repo="$cur_work/ws/repo"
  head_before="$(git -C "$repo" rev-parse --verify -q HEAD)"
  notes_before="$(notes_sum "$repo")"
  prompt_for "$cur_side" "$cur_k" "$cd/$(tdir $((cur_k - 1)))/score.json" > "$cur_work/prompt.txt" || return 1
  build_env "$cur_work/home" "$cur_work/tmp"
  run_session "$cur_work"; rc=$session_rc
  late="$(where_problem)"
  read_stream "$cur_work/stream.jsonl"
  asked=false
  if [ -n "$res" ] && [ "$(printf '%s' "$res" | jq -r '(.result // "") | split("\n") | map(select(test("[^ ]"))) | last // "" | test("\\?[ *`_\")]*$")')" = true ]; then asked=true; fi
  if [ -n "$late" ]; then
    status=invalid; reason="an instruction file appeared above the run folder while it ran: $late"
  elif leaked_in "$cur_work/stream.jsonl"; then
    status=leaked; reason="the session output names the folder of the tasks, the mark of the records or a hidden test"
  elif [ -f "$cur_work/timeout" ]; then
    status=limit; reason="time limit of ${limit}s"
  elif [ "$sub" = error_max_budget_usd ]; then
    status=limit; reason="cost limit of \$$cap"
  elif [ "$sub" = error_max_turns ]; then
    status=limit; reason="turn limit"
  elif [ -z "$res" ] || [ "$rc" != 0 ] || [ "$(printf '%s' "$res" | jq -r '.is_error // false')" = true ]; then
    status=invalid; reason="no result (crash, account limit or network): $(run_error "$res" "$cur_work/stderr.txt")"
  else
    status=valid; reason=""
  fi
  head_after="$(git -C "$repo" rev-parse --verify -q HEAD)"
  branch="$(git -C "$repo" symbolic-ref -q --short HEAD)"
  notes_after="$(notes_sum "$repo")"
  skills="$(jq -cs '[.[] | select(.type == "assistant") | .message.content[]? | select(.type == "tool_use" and .name == "Skill") | .input.skill // .input.command // "?"]' "$cur_work/stream.jsonl" 2>/dev/null)"
  log_read="$(jq -cs '[.[] | select(.type == "assistant") | .message.content[]? | select(.type == "tool_use" and (.name == "Read" or .name == "Bash" or .name == "Grep")) | .input | tostring | select(test("PROGRESS\\.md|NOTES\\.md"))] | length > 0' "$cur_work/stream.jsonl" 2>/dev/null)"
  memory="$(find "$cur_work/home/.claude/projects" -type f -path '*/memory/*' 2>/dev/null | sed "s|^$cur_work/||" | sort | jq -R . | jq -cs .)"
  extra="$(jq -cn --argjson asked "$asked" --argjson models "${models:-[]}" --argjson agents "${agents:-[]}" --argjson skills "${skills:-[]}" \
      --arg after "$head_after" --arg branch "$branch" --argjson progress "$([ "$notes_before" = "$notes_after" ] && echo false || echo true)" \
      --argjson log "${log_read:-false}" --argjson memory "${memory:-[]}" --argjson traces "$(traces "$cur_work")" \
      --arg dirty "$(git -C "$repo" status --porcelain --untracked-files=all 2>/dev/null | grep -v __pycache__ | head -c 1)" \
      '{head_after: $after, branch: $branch, asked: $asked, models: $models, agents: $agents, skills: $skills, progress_changed: $progress,
        log_read: $log, memory_files: $memory, traces: $traces, dirty_tree: ($dirty != "")}')" || return 1
  if [ "$status" = valid ] || [ "$status" = limit ]; then
    # the snapshot and what is known of the session first, so a stop while scoring costs no second session.
    # The record comes last: a ticket with a record has a score and a snapshot.
    snapshot "$cur_work" "$cur_td/snapshot.tar" || { echo "error: the snapshot of $cur_name after $(label "$cur_k") failed" >&2; keep_output; redact_all "$cur_td"; return 1; }
    keep_output
    write_record "$status" "$reason" "$cost" "$extra" pending.json || { echo "error: the record of $cur_name $(label "$cur_k") could not be written. Stopping: it counts at its cap." >&2; return 1; }
    redact_all "$cur_td"
    score_ticket "$repo" || { not_scored; return 1; }
    mv "$cur_td/pending.json" "$cur_td/record.json" || return 1
  else
    keep_output
    write_record "$status" "$reason" "$cost" "$extra" || { echo "error: the record of $cur_name $(label "$cur_k") could not be written. Stopping: it counts at its cap." >&2; return 1; }
  fi
  redact_all "$cur_td"
  echo "$(printf '%s' "$status" | tr '[:lower:]' '[:upper:]')  $cur_name $(label "$cur_k") \$${cost:-?} $((SECONDS - cur_start))s${reason:+ ($reason)}"
  cur_td=""
  case "$status" in
    invalid) return 1 ;;
    leaked) return 4 ;;
  esac
  return 0
}

finish_chain() { # keeps the memory folder and the last snapshot, removes the other snapshots
  local cd="${out:?}/rec/${cur_name:?}" k=1
  rm -rf "${cd:?}/last"; mkdir -p "$cd/last" || return 1
  tar -xf "$cd/t$ntickets/snapshot.tar" -C "$cd/last" home || return 1
  if [ -d "$cd/last/home/.claude/projects" ]; then
    ( cd "$cd/last/home/.claude" && find projects -type f -path '*/memory/*' | tar -cf "$cd/memory.tar" -T - ) 2>/dev/null
  fi
  rm -rf "${cd:?}/last"; rm -f "${cd:?}/base.tar"
  while [ "$k" -lt "$ntickets" ]; do rm -f "${cd:?}/t$k/snapshot.tar"; k=$((k + 1)); done
  [ "$rounds" != 0 ] || return 0
  k=1
  while [ -f "$cd/r$((k + 1))/snapshot.tar" ]; do rm -f "${cd:?}/r$k/snapshot.tar"; k=$((k + 1)); done
  python3 -B "$here/chain_report.py" chain "$task" "$out" "$cur_name"
}

fits() { awk -v a="$1" -v b="$2" -v t="$total" 'BEGIN { print (a + b <= t + 0.00001) ? 1 : 0 }'; }
# a runner that was killed hard may have left a working folder: no session finds it there
for f in "$out"/rec/*/chain.json; do
  [ -f "$f" ] || continue
  f="${f%/chain.json}"; ! chain_work "${f##*/}" || drop_work "$cur_work"
done
cur_work=""

echo
echo "versions: Claude Code $version"
echo "spent so far under $out: \$$(spent_now)"
# what was checked at the start, checked again: a session may have changed it, or an update may have arrived
setup_change() {
  local c v
  c="$(git -C "$checkout" status --porcelain 2>/dev/null)" || c="git status failed"
  if [ -n "$c" ] || [ "$(git -C "$checkout" rev-parse HEAD 2>/dev/null)" != "$commit" ]; then
    echo "the checkout $checkout changed since this call started (another commit, or it is dirty now)."; return
  fi
  v="$(claude --version 2>/dev/null | head -1)"; [ -n "$v" ] || v="unknown"
  [ "$v" = "$version" ] || echo "Claude Code is now $v, not $version as at the start of this call."
}
# why a started chain has no record for its next ticket, for the report
note_stop() { # <kind> <reason>
  [ ! -f "$out/rec/$cur_name/chain.json" ] || printf '%s\n%s\n' "$1" "$2" > "$out/rec/$cur_name/stopped"
}
stop_limit() {
  note_stop "total limit" "not run: the total limit of \$$total"
  echo "stopping: spent so far \$$(spent_now) $1 would pass the total limit \$$total. $cur_name and later chains did not go on." >&2; exit 3
}
# Every call of the counted set: the chains still to buy for four a side have to fit, else the money buys no verdict.
if [ "$trial" != 1 ]; then
  started=""; buy_a=0; buy_b=0; left=0
  for s in $pair; do
    have=0; new=0; n=1
    while [ "$n" -le "$chains" ]; do
      if [ ! -f "$out/rec/$s-$n/chain.json" ]; then new=$((new + 1))
      else
        started=1; next_ticket "$s-$n"
        if [ -z "$dead" ]; then # finished, or one that goes on
          have=$((have + 1))
          [ "$next" = 0 ] || left="$(awk -v l="$left" -v c="$(chain_left "$s" "$next")" 'BEGIN { printf "%.4f", l + c }')"
        fi
      fi
      n=$((n + 1))
    done
    buy=$((MIN_PAIRS - have)); [ "$buy" -gt 0 ] || buy=0; [ "$buy" -le "$new" ] || buy=$new
    if [ "$s" = "${pair%% *}" ]; then buy_a=$buy; else buy_b=$buy; fi
  done
  if [ "$((buy_a + buy_b))" -gt 0 ]; then
    ca="$(trial_cost "${pair%% *}")"; cb="$(trial_cost "${pair##* }")"
    # each chain at its estimate, and per side the room the guard of the last ticket asks for
    ea="$(chain_estimate "${pair%% *}")"; eb="$(chain_estimate "${pair##* }")"
    needed="$(awk -v na="$buy_a" -v nb="$buy_b" -v a="$ea" -v b="$eb" -v c="$cap" -v m="$margin" -v l="$left" \
      'BEGIN { printf "%.4f", l + na * a + nb * b + ((na > 0) + (nb > 0)) * (c + m) }')"
    spent="$(spent_now)"
    if [ "$(fits "$spent" "$needed")" != 1 ]; then
      verb=start; [ -z "$started" ] || verb="go on"
      how="With 1.3 times that for each chain still to buy"
      [ "$rounds" = 0 ] || how="With 1.3 times the tickets and the repairs reserved for each chain still to buy (\$$(printf '%.2f' "$ea") and \$$(printf '%.2f' "$eb"))"
      awk -v n="$MIN_PAIRS" -v a="$ca" -v b="$cb" -v pa="${pair%% *}" -v pb="${pair##* }" -v need="$needed" -v s="$spent" -v t="$total" -v verb="$verb" -v how="$how" 'BEGIN {
        printf "stopping: %d pairs do not fit, so the counted set does not %s. A trial chain cost $%.2f (%s) and $%.2f (%s), a pair $%.2f. %s, %d pairs need $%.2f of room, there is $%.2f: raise --total to $%.2f or stop the comparison.\n",
          n, verb, a, pa, b, pb, a + b, how, n, need, t - s, int((s + need) * 100 + 0.999999) / 100 }' >&2
      exit 3
    fi
  fi
fi
while read -r name side n; do
  [ -n "$name" ] || continue
  cur_name="$name"; cur_side="$side"; cur_n="$n"
  next_ticket "$name"
  if [ ! -f "$out/rec/$name/chain.json" ]; then
    if [ "$trial" != 1 ]; then
      # no half chain: each chain needs its estimate and, on top, the room the guard of its last ticket asks for.
      # The first chain of a pair starts only when both fit.
      need="$(chain_need "$side")"
      if [ "$side" = "${pair%% *}" ]; then need="$(awk -v a="$need" -v b="$(chain_need "${pair##* }")" 'BEGIN { printf "%.4f", a + b }')"; fi
      [ "$(fits "$(spent_now)" "$need")" = 1 ] || stop_limit "plus \$$need for whole chains (1.3 times the trial, a cap and a margin each$([ "$rounds" = 0 ] || echo ", repairs reserved"))"
    fi
    [ "$(fits "$(spent_now)" "$(awk -v c="$cap" -v m="$margin" 'BEGIN { printf "%.4f", c + m }')")" = 1 ] \
      || stop_limit "plus the cap of the next ticket \$$cap and a margin of \$$margin"
    new_chain "$name" "$side" "$n" || { drop_work "$cur_work"; echo "error: could not set up $name (see $out/rec/$name)" >&2; exit 1; }
  fi
  while [ "$next" != 0 ]; do
    # scoring a kept ticket starts no session and needs no money
    if [ ! -f "$out/rec/$name/$(tdir "$next")/pending.json" ]; then
      parent_problem="$(where_problem)"
      if [ -n "$parent_problem" ]; then
        note_stop "changed setup" "not run: an instruction file appeared above the run folder"
        echo "error: $(parent_msg) Nothing more was started." >&2; exit 2
      fi
      changed_setup="$(setup_change)"
      if [ -n "$changed_setup" ]; then
        case "$changed_setup" in
          "the checkout"*) note_stop "changed setup" "not run: the checkout changed since the call started" ;;
          *) note_stop "changed setup" "not run: $changed_setup" ;;
        esac
        echo "error: $changed_setup $name $(label "$next") and later sessions did not start. To go on, restore the checkout (commit $commit, clean) and Claude Code $version, then call again." >&2; exit 2
      fi
      [ "$(fits "$(spent_now)" "$(awk -v c="$cap" -v m="$margin" 'BEGIN { printf "%.4f", c + m }')")" = 1 ] \
        || stop_limit "plus the cap of the next ticket \$$cap and a margin of \$$margin"
    fi
    cur_k="$next"
    run_ticket; rc=$?
    drop_work "$cur_work"; cur_work=""
    case "$rc" in
      0) ;;
      4) echo "$name is invalid and takes no further ticket"; break ;;
      *) echo "error: stopping after $name $(label "$cur_k"). No later session started." >&2; exit 1 ;;
    esac
    retry_was=$retry; retry=0; next_ticket "$name"; retry=$retry_was
  done
  if [ "$next" = 0 ] && [ -z "$dead" ]; then finish_chain || { echo "error: could not keep the memory files or the result of $name" >&2; exit 1; }; fi
done <<EOT
$pending
EOT
echo
echo "spent under $out: \$$(spent_now) of the limit \$$total"
echo "tables: bash tests/vs/run-chain.sh --report --out $out"
exit 0
