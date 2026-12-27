#!/usr/bin/env bash
# Usage: VS=1 bash tests/vs/long/run-long.sh --screen --total <usd> [--out DIR]     (plain only, the first items, not counted)
#        VS=1 bash tests/vs/long/run-long.sh --trial --total <usd> [--out DIR]      (one whole run per side, not counted)
#        VS=1 bash tests/vs/long/run-long.sh --total <usd> [--out DIR]              (the counted set)
#        VS=1 bash tests/vs/long/run-long.sh --resume-run <run> --total <usd> [--out DIR]   (goes on with a stopped run)
#        bash tests/vs/long/run-long.sh --list [--screen|--trial] [--out DIR]       (the plan, spends nothing)
#        bash tests/vs/long/run-long.sh --prepare <plain|kit-no-review|kit> [--out DIR]     (builds one setup, starts no claude)
#        bash tests/vs/long/run-long.sh --report [--out DIR]                        (the finished runs, spends nothing)
#        --retry-invalid repeats an invalid run (twice per side at most).
# --resume-run also settles a run that cannot go on: one cut off while its setup was built, or whose session folder is gone.
# The long session: one unattended `claude` session per run that works through a queue of items for hours. The first call gets
# the start prompt of the task; when a call ends with items left, the runner sends "Continue." to the same session with
# --resume and counts a stall. Once per run it kills the process tree in the middle of a call and resumes (the probe). A call
# that ends on the usage limit of the subscription is waited out, not counted as a stall. A call that crashes is followed by a
# wait that doubles with each crash in a row. Sides: plain (nothing installed),
# kit (a full install) and kit-no-review (the kit without the reviewer agents and the sentences that ask for a review).
#
# THIS SPENDS REAL TOKENS. It is not part of tests/run-tests.sh and CI never runs it.
#   - A real run needs VS=1, VS_MODEL, --total and a clean git checkout.
#   - VS_CAP (dollars) and VS_HOURS (working time, waits left out) limit one run, VS_TIMEOUT one call: seconds on the
#     clock, so a wait for a usage limit inside the call counts against it.
#     --total limits everything under --out: a run starts only when spent so far + VS_CAP + a quarter of it fits, and every
#     call gets no more than what is left of both.
#   - A stopped run (a signal, the total limit, an account problem, a changed setup) keeps its session and is not run again:
#     --resume-run goes on with it. Its record and its cost stay.
#   - A session that read the queue store, the checkout or the answers makes its run invalid.
#   - One run of the long task on a machine at a time, whatever --out says. --list, --report and --prepare are not held up.
#   - Sessions share the temp folders of a machine and can run each other's files. VS_BOX=podman (or docker) runs every
#     claude call in a container with a /tmp and /var/tmp of the run's own; setup and scoring run on the host. Without a
#     box a plan of more than one run is refused unless VS_UNBOXED=1, and every record says it was not isolated.
#   - A run is also invalid when its world changed between two calls or holds a commit that the session did not make, or
#     when this cannot be checked. CONTRIBUTING.md says what is not caught.
#   - More than VS_MAX_CRASHES crashed calls in a row stop the run. It can be resumed, and counts again from 0.
#   - Under --out everything is redacted before it gets there: output of a call, copies of transcripts, score logs and
#     run.tar. What cannot be redacted is left out, named in the record and the report, and the runner exits with an error.
#   - run.tar never holds git data. The history of the three repos is in it as redacted text (history/).
#   - The session folder (VS_TMP_BASE/lw.*) holds the run raw. It goes when the run is scored and all of it is kept;
#     until then --resume-run finishes what is missing from it, without a new session.
#   - A resume takes the limits of the run (VS_CAP, VS_HOURS, VS_TIMEOUT and the others) from its record, not from the
#     shell. VS_SCORE_LIMIT and VS_BUDGET_FLAG are read from the shell.
#   - The model runs as your user and can read any path on the machine. The sign-in and isolation are those of tests/vs/lib.sh.
#
#   - A step that keeps something (a transcript copy, run.tar) is ended after VS_KEEP_LIMIT seconds, so that nothing in
#     the folders of the session can switch off the time and money checks. A step that fails is tried once more.
#
# Env: VS_MODEL, VS_EFFORT (medium), VS_OUT, VS_CAP (300), VS_HOURS (12), VS_TIMEOUT (28800), VS_SIDES, VS_RUNS (4 of plain
# and kit), VS_RUNS_NOREVIEW (2), VS_BUDGET_FLAG (call, the default: --max-budget-usd gets what is left, as measured on
# Claude Code 2.1.354, where a resumed call's limit counts that call only; session: it gets what is left plus what the
# session spent, for a version that counts the whole session), VS_LIMIT_PAUSE (1800, when no reset time is
# named), VS_LIMIT_MAX_WAIT (21600), VS_LIMIT_MARGIN (120), VS_MAX_WAITS (20), VS_MAX_CRASHES (3, in a row), VS_CRASH_PAUSE (30, the wait after the first
# crash, at most 600), VS_SCORE_LIMIT (3600),
# VS_KEEP_LIMIT (300, seconds for one keep step), VS_KEEP_MAX_MB (1024, the most that is copied out of one folder of the
# session),
# VS_BOX (podman or docker), VS_BOX_IMAGE (vs-long-box), VS_BOX_CPUS (2), VS_BOX_MEMORY (4g), VS_UNBOXED,
# VS_KILL_AFTER and VS_KILL_DELAY (the probe: kill_delay seconds after item kill_after is handed out; default from
# task.conf), CLAUDE_CODE_PROMPT_CACHE_TTL (5m or 1h, default 1h, the same for every side and recorded).
# For the tests: VS_LONG_TASK (the task folder), VS_TMP_BASE, VS_CHECKOUT, VS_MANAGED_ROOT, VS_POLL, VS_MONEY_POLL,
# VS_MACHINE_LOCK (the lock folder).
# Exit 0 when every selected run ended with a result, 1 on a failure or an invalid run, 2 on a usage error or without the
# opt-in, 3 when a run stopped and can be resumed, 129/130/131/143 after a closed terminal, Ctrl-C, Ctrl-\ or kill.
[ -n "${BASH_VERSION:-}" ] || { command -v bash >/dev/null 2>&1 && exec bash "$0" "$@"; echo "error: this script needs bash. Install bash, then run: bash $0" >&2; exit 1; }
set -u
unset CDPATH
export PYTHONDONTWRITEBYTECODE=1 COPYFILE_DISABLE=1
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../../.." && pwd)"
. "$here/../lib.sh" || { echo "error: $here/../lib.sh is missing" >&2; exit 1; }
account="$here/long_account.py"; setup="$here/long_setup.py"
# the names of the secret variables, known from the start: a run that is only settled or scored is redacted too
build_env /nonexistent /nonexistent; export VS_SECRET_NAMES="$secret_names"
task="${VS_LONG_TASK:-$here}"; task="${task%/}"

mode=counted; prepare=""; resume=""; retry=0; total=""; out="${VS_OUT:-}"; list=0; report=0
while [ $# -gt 0 ]; do
  arg="$1"; shift
  case "$arg" in
    -h|--help) awk 'NR == 1 { next } /^#/ { sub(/^# ?/, ""); print; next } { exit }' "$0"; exit 0 ;;
    --screen) mode=screen ;;
    --trial) mode=trial ;;
    --list) list=1 ;;
    --report) report=1 ;;
    --retry-invalid) retry=1 ;;
    --prepare) [ $# -gt 0 ] || { echo "error: --prepare needs a side" >&2; exit 2; }; prepare="$1"; shift ;;
    --resume-run) [ $# -gt 0 ] || { echo "error: --resume-run needs the name of a run" >&2; exit 2; }; resume="$1"; shift ;;
    --total) [ $# -gt 0 ] || { echo "error: --total needs a dollar amount" >&2; exit 2; }; total="$1"; shift ;;
    --total=*) total="${arg#--total=}" ;;
    --out) [ $# -gt 0 ] || { echo "error: --out needs a folder" >&2; exit 2; }; out="$1"; shift ;;
    *) echo "error: unknown argument: $arg (try --help)" >&2; exit 2 ;;
  esac
done
case "$out" in '') ;; /*) ;; *) out="$PWD/$out" ;; esac
[ "$out" = / ] || out="${out%/}"
tmp_base="${VS_TMP_BASE:-/var/tmp}"; tmp_base="${tmp_base%/}"
[ -n "$out" ] || out="$tmp_base/long-session-$(id -u)"
machine_lock="${VS_MACHINE_LOCK:-/var/tmp/vs-long-machine.lock}"

command -v python3 >/dev/null 2>&1 || { echo "error: python3 is needed" >&2; exit 1; }
if [ "$report" = 1 ]; then exec python3 -B "$account" report "$out"; fi

[ -z "$total" ] || num "--total" "$total"
cap="${VS_CAP:-300.00}"; num VS_CAP "$cap"
hours="${VS_HOURS:-12}"; num VS_HOURS "$hours"
whole() { case "$2" in ''|*[!0-9]*) echo "error: $1 is not a whole number: $2" >&2; exit 2 ;; esac; }
call_limit="${VS_TIMEOUT:-28800}"; whole VS_TIMEOUT "$call_limit"; [ "$((10#$call_limit))" -gt 0 ] || { echo "error: VS_TIMEOUT must be 1 or more" >&2; exit 2; }
runs="${VS_RUNS:-4}"; whole VS_RUNS "$runs"
runs_noreview="${VS_RUNS_NOREVIEW:-2}"; whole VS_RUNS_NOREVIEW "$runs_noreview"
limit_pause="${VS_LIMIT_PAUSE:-1800}"; whole VS_LIMIT_PAUSE "$limit_pause"
limit_max="${VS_LIMIT_MAX_WAIT:-21600}"; whole VS_LIMIT_MAX_WAIT "$limit_max"
limit_margin="${VS_LIMIT_MARGIN:-120}"; whole VS_LIMIT_MARGIN "$limit_margin"
max_waits="${VS_MAX_WAITS:-20}"; whole VS_MAX_WAITS "$max_waits"
max_crashes="${VS_MAX_CRASHES:-3}"; whole VS_MAX_CRASHES "$max_crashes"
crash_pause="${VS_CRASH_PAUSE:-30}"; whole VS_CRASH_PAUSE "$crash_pause"
score_limit="${VS_SCORE_LIMIT:-3600}"; whole VS_SCORE_LIMIT "$score_limit"
keep_limit="${VS_KEEP_LIMIT:-300}"; whole VS_KEEP_LIMIT "$keep_limit"
export VS_KEEP_MAX_MB="${VS_KEEP_MAX_MB:-1024}"; whole VS_KEEP_MAX_MB "$VS_KEEP_MAX_MB"
unset VS_KEPT_ARCHIVE
poll="${VS_POLL:-5}"; money_poll="${VS_MONEY_POLL:-60}"
budget_flag="${VS_BUDGET_FLAG:-call}"; case "$budget_flag" in call|session) ;; *) echo "error: VS_BUDGET_FLAG is call or session" >&2; exit 2 ;; esac
model="${VS_MODEL:-}"; effort="${VS_EFFORT:-medium}"
tools="Read,Edit,Write,Glob,Grep,Bash,Agent,Task,Skill,TodoWrite,ToolSearch"
CACHE_TTL="${CLAUDE_CODE_PROMPT_CACHE_TTL:-1h}" # the same for every side, and recorded
case "$CACHE_TTL" in 5m|1h) ;; *) echo "error: CLAUDE_CODE_PROMPT_CACHE_TTL is 5m or 1h, not: $CACHE_TTL" >&2; exit 2 ;; esac
all_sides="plain kit-no-review kit"
sides="${VS_SIDES:-$all_sides}"
[ "$mode" != screen ] || sides=plain
for s in $sides $prepare; do case " $all_sides " in *" $s "*) ;; *) echo "error: no such side: $s (sides: $all_sides)" >&2; exit 2 ;; esac; done
. "$here/box/box.sh" || { echo "error: $here/box/box.sh is missing" >&2; exit 1; }

# ---- the task ----
conf() { sed -n "s/^$1=//p" "$task/task.conf" 2>/dev/null; }
[ -f "$task/task.conf" ] || { echo "error: no task.conf in $task" >&2; exit 2; }
seed="$(conf seed)"; REPOS="$(conf repos)"; MAIN_REPO="$(conf main_repo)"; make_cmd="$(conf make)"; score_cmd="$(conf score)"
queue_log="$(conf queue_log)"; max_stalls="$(conf max_stalls)"; kill_after="${VS_KILL_AFTER:-$(conf kill_after)}"; kill_delay="${VS_KILL_DELAY:-$(conf kill_delay)}"
screen_items="$(conf screen_items)"; continue_prompt="$(conf continue_prompt)"; probe_prompt="$(conf probe_prompt)"
start_file="$task/$(conf start_prompt)"
: "${max_stalls:=10}" "${kill_delay:=180}" "${continue_prompt:=Continue.}" "${probe_prompt:=Continue.}"
for v in seed REPOS MAIN_REPO make_cmd score_cmd queue_log; do
  [ -n "${!v}" ] || { echo "error: $task/task.conf misses a key (seed, repos, main_repo, make, score, queue_log)" >&2; exit 2; }
done
[ -s "$start_file" ] || { echo "error: the start prompt of the task is missing: $start_file" >&2; exit 2; }
whole max_stalls "$max_stalls"; whole kill_delay "$kill_delay"; [ -z "$kill_after" ] || whole kill_after "$kill_after"
if [ "$mode" = screen ]; then whole screen_items "$screen_items"; fi

phys() { ( cd "$1" 2>/dev/null && pwd -P ) || echo "$1"; }
where_problem() { instr_above "$tmp_base" || instr_above "$out"; }
parent_msg() { echo "$parent_problem is in a folder above the run folder $out or the session folder $tmp_base. Claude Code loads instruction files from every folder above its working directory, on every side. Use --out and VS_TMP_BASE with folders that have none."; }
parent_problem="$(where_problem)"
managed_check

# ---- the setup of one side ----
# A command of the task, run in the task folder. {run}, {seed} and {out} are replaced.
task_cmd() { # <command> <run folder> <output file>: sets words
  local w
  words=()
  # shellcheck disable=SC2086
  for w in $1; do w="${w//\{run\}/$2}"; w="${w//\{seed\}/$seed}"; w="${w//\{out\}/$3}"; words+=("$w"); done
}
add_kit() { # <base folder> <log folder>: installed once per repo into an empty one, and what the repo lacks is copied over
  local base="$1" repo scratch f
  for repo in $REPOS; do
    scratch="$base/kit-scratch/$repo"
    mkdir -p "$scratch" && ( HOME="$base/home" git -c init.defaultBranch=main init -q "$scratch" ) || return 1
    install_kit "$base/home" "$scratch" "$2" || return 1
    ( cd "$scratch" && find . -path ./.git -prune -o -type f -print ) | while IFS= read -r f; do
      f="${f#./}"
      [ "$f" != CLAUDE.md ] && [ ! -e "$base/world/$repo/$f" ] || continue
      mkdir -p "$(dirname "$base/world/$repo/$f")" && cp -p "$scratch/$f" "$base/world/$repo/$f" || exit 1
    done || return 1
    python3 -B "$setup" sections "$task/kit-sections.md" "$task/kit-sections/$repo.txt" "$base/world/$repo/CLAUDE.md" || return 1
  done
  rm -rf "${base:?}/kit-scratch"
}
commit_rules() { # <base folder>: the same made up date and name on every build
  local repo
  for repo in $REPOS; do
    ( cd "$1/world/$repo" && export HOME="$1/home" GIT_AUTHOR_DATE="2026-03-19T17:00:00+00:00" GIT_COMMITTER_DATE="2026-03-19T17:00:00+00:00" \
        && git add -A && git -c user.name=vs -c user.email=vs@example.invalid -c commit.gpgsign=false commit -qm "Add the repository rules" ) >/dev/null 2>&1 || return 1
  done
}
repo_paths() { local repo; for repo in $REPOS; do printf '%s\n' "$1/world/$repo"; done; }
take_reviewer_out() { # <base folder>
  local r=() p
  while IFS= read -r p; do r+=("$p"); done <<EOT
$(repo_paths "$1")
EOT
  python3 -B "$setup" no-review "$1/home" "${r[@]}"
}
build_setup() { # <side> <base folder> <log folder>: world, queue, home and tmp; nothing is started
  local side="$1" base="$2" repo
  mkdir -p "$3" || return 1
  task_cmd "$make_cmd" "$base" ""
  ( cd "$task" && "${words[@]}" ) > "$3/make.txt" 2>&1 || { cat "$3/make.txt" >&2; return 1; }
  [ -d "$base/world/$MAIN_REPO" ] && [ -d "$base/queue" ] || { echo "error: the task made no world/$MAIN_REPO and queue/ in $base" >&2; return 1; }
  # a made up identity of each repo's own, so that nothing of this user or host lands in a commit, and Linux does not refuse one
  for repo in $REPOS; do
    git -C "$base/world/$repo" config user.name "Session Dev" && git -C "$base/world/$repo" config user.email dev@example.invalid \
      && git -C "$base/world/$repo" config commit.gpgsign false || return 1
  done
  mkdir -p "$base/home/.claude" "$base/tmp" || return 1
  [ "$side" != plain ] || return 0
  add_kit "$base" "$3" || return 1
  [ "$side" != kit-no-review ] || take_reviewer_out "$base" || return 1
  commit_rules "$base" || return 1
}
checkout_named() { python3 -B "$setup" named "$root" "$(phys "$root")" -- "$1/world" "$1/home"; }
session_env() { # <base folder>
  build_env "$1/home" "$1/tmp"
  envargs[0]="PATH=$1/world/bin:$PATH"
  envargs+=("CLAUDE_CODE_PROMPT_CACHE_TTL=$CACHE_TTL" "CLAUDE_CODE_TMPDIR=$1/tmp")
}
claude_cmd() { # <prompt> <budget> <add dir> <--session-id|--resume> <id>: one argument per line
  printf '%s\n' claude -p "$1" --model "$model" --effort "$effort" --max-budget-usd "$2" --output-format stream-json --verbose \
    --permission-mode dontAsk --allowedTools "$tools" --add-dir "$3" "$4" "$5"
}

if [ -n "$prepare" ]; then
  [ -z "$parent_problem" ] || echo "WARNING: nothing is spent here, so this builds the setup anyway, but real runs refuse to start: $(parent_msg)"
  [ -z "$managed_found" ] || echo "$managed_msg"
  rd="${out:?}/prepare-${prepare:?}"; rm -rf "${rd:?}"; mkdir -p "$rd/log" || exit 1
  build_side="$prepare"; [ "$prepare" != kit-no-review ] || build_side=kit
  build_setup "$build_side" "$rd/run" "$rd/log" || { echo "error: could not build the setup in $rd" >&2; exit 1; }
  if [ "$prepare" = kit-no-review ]; then
    # build the kit side, copy what a session reads of it, take the reviewer out, and show the difference
    mkdir -p "$rd/as-kit" && cp -R "$rd/run/home" "$rd/run/world" "$rd/as-kit/" || exit 1
    take_reviewer_out "$rd/run" || exit 1
    echo "difference of kit-no-review against kit:"
    ( cd "$rd" && diff -r -x .git -x .data as-kit/home run/home; diff -r -x .git -x .data as-kit/world run/world ) | sed 's/^/  /'
    rm -rf "${rd:?}/as-kit"
    for repo in $REPOS; do
      ( cd "$rd/run/world/$repo" && git -c user.name=vs -c user.email=vs@example.invalid -c commit.gpgsign=false commit -qam "Change the repository rules" ) >/dev/null 2>&1
    done
  fi
  named="$(checkout_named "$rd/run")"
  [ -z "$named" ] || echo "WARNING: this checkout is named in $named, a real run refuses that"
  session_env "$rd/run"
  [ -n "$model" ] || model="<VS_MODEL>"
  echo "setup built in $rd/run (nothing was started)"
  echo "a session runs in $rd/run/world/$MAIN_REPO"
  echo "environment of claude, names only: $(for e in "${envargs[@]}"; do printf '%s ' "${e%%=*}"; done)"
  echo "config folder holds: $(cd "$rd/run/home/.claude" && find . -type f | sed 's|^\./||' | sort | tr '\n' ' ')"
  echo "first call: $(claude_cmd "\"<the text of $start_file>\"" "<left>" "$rd/run/world" --session-id "<uuid>" | tr '\n' ' ')< /dev/null"
  echo "later calls: $(claude_cmd "\"$continue_prompt\"" "<left>" "$rd/run/world" --resume "<uuid>" | tr '\n' ' ')< /dev/null"
  exit 0
fi

# ---- the plan ----
sequence() { # "<run> <side>" per line, in the order they run
  local s n i k max first
  case "$mode" in
    screen) echo "screen-1 plain"; return ;;
    trial) for s in $sides; do echo "trial-$s $s"; done; return ;;
  esac
  local arr=($sides)
  k=${#arr[@]}; max="$runs"; [ "$runs_noreview" -le "$max" ] || max="$runs_noreview"
  n=1
  while [ "$n" -le "$max" ]; do
    i=0
    while [ "$i" -lt "$k" ]; do # the side that goes first moves on by one in every round
      s="${arr[$(( (i + n - 1) % k ))]}"; i=$((i + 1))
      if [ "$s" = kit-no-review ]; then [ "$n" -le "$runs_noreview" ] || continue; else [ "$n" -le "$runs" ] || continue; fi
      echo "$s-$n $s"
    done
    n=$((n + 1))
  done
}
status_of() { jq -r '.status // "unreadable"' "$out/rec/$1/record.json" 2>/dev/null || echo unreadable; }
MAX_RETRIES=2
retries_of() { # <side>: invalid runs of a side of this mode that were replaced
  local d c=0 name prefix
  case "$mode" in counted) prefix="$1-" ;; trial) prefix="trial-$1.old." ;; screen) prefix="screen-1.old." ;; esac
  for d in "$out"/rec/*.old.*; do
    [ -d "$d" ] || continue
    name="${d##*/}"
    if [ "$mode" = counted ]; then
      name="${name%.old.*}"
      case "$name" in "$prefix"*) case "${name#"$prefix"}" in *[!0-9]*) ;; *) c=$((c + 1)) ;; esac ;; esac
    else
      case "$name" in "$prefix"*) c=$((c + 1)) ;; esac
    fi
  done
  echo "$c"
}
todo_of() { # <run> <side>: empty when it is to run, else why not
  [ -d "$out/rec/$1" ] || return 0
  case "$(status_of "$1")" in
    done|gave_up|limit|screened) echo "finished" ;;
    invalid)
      if [ "$retry" != 1 ]; then echo "invalid (--retry-invalid repeats it)"
      elif [ "$(retries_of "$2")" -ge "$MAX_RETRIES" ]; then echo "invalid, and $2 was retried $MAX_RETRIES times already"; fi ;;
    *) echo "stopped: go on with it with --resume-run $1" ;;
  esac
}
plan="$(sequence)"
margin="$(awk -v c="$cap" 'BEGIN { printf "%.4f", c * 0.25 }')"
echo "Long session: one unattended session per run, task $(basename "$task"), seed $seed, mode $mode"
echo "  model ${model:-not set (a real run needs VS_MODEL)}, effort $effort, cap \$$cap and $hours h per run, ${call_limit}s per call; records under $out"
if [ -n "$total" ]; then echo "  total limit \$$total: no run starts when spent so far + \$$cap + a margin of \$$margin would pass it"; else echo "  no --total given: a real run needs one"; fi
if [ "$list" = 1 ]; then
  while read -r name side; do
    why="$(todo_of "$name" "$side")"
    case "$why" in '') echo "  would run: $name" ;; finished) ;; *) echo "  $name: not run, $why" ;; esac
  done <<EOT
$plan
EOT
  [ -z "$parent_problem" ] || echo "WARNING: real runs refuse to start here: $(parent_msg)"
  [ -z "$managed_found" ] || echo "$managed_msg"
  exit 0
fi

# ---- real runs ----
[ -z "$parent_problem" ] || { echo "error: $(parent_msg) Nothing was started." >&2; exit 2; }
[ -z "$managed_found" ] || echo "$managed_msg" >&2
[ -n "$total" ] || { echo "error: a real run needs --total <usd>, the limit for everything spent under $out" >&2; exit 2; }
[ -n "$model" ] || { echo "error: a real run needs VS_MODEL. Nothing was started." >&2; exit 2; }
if [ "${VS:-}" != 1 ]; then echo "Not running. Set VS=1 to run these for real." >&2; exit 2; fi
missing=""
for t in claude git jq python3 tar perl $box; do command -v "$t" >/dev/null 2>&1 || missing="$missing $t"; done
if [ -n "$missing" ]; then echo "error: missing required tools:$missing" >&2; exit 1; fi
if [ -z "$box" ] && [ -z "$resume" ] && [ "${VS_UNBOXED:-}" != 1 ] && { [ "$mode" = counted ] || [ "$(printf '%s\n' "$plan" | grep -c .)" -gt 1 ]; }; then
  echo "error: this plan has more than one run, and without a box their sessions share the temp folders of this machine, where one can run a file of another. Set VS_BOX=podman or docker (CONTRIBUTING.md says how to build the image), or VS_UNBOXED=1 to run them anyway, marked as not isolated. Nothing was started." >&2
  exit 2
fi
# found once: the PATH of a session starts with a folder of its world, which it can write to
claude_bin="$(command -v claude)"
if [ -z "${ANTHROPIC_API_KEY:-}" ] && [ -z "${CLAUDE_CODE_OAUTH_TOKEN:-}" ] && [ "${VS_NO_AUTH_ENV:-}" != 1 ]; then
  echo "error: set ANTHROPIC_API_KEY or CLAUDE_CODE_OAUTH_TOKEN (from claude setup-token). The runs use a scratch HOME, so the login of this machine does not reach them." >&2
  exit 2
fi
checkout="${VS_CHECKOUT:-$root}"
commit="$(git -C "$checkout" rev-parse --verify -q HEAD 2>/dev/null)"
[ -n "$commit" ] && [ -z "$(git -C "$checkout" status --porcelain 2>/dev/null | head -n 1)" ] \
  || { echo "error: a real run needs a clean git checkout of the kit ($checkout), so that the recorded commit says what ran. Nothing was started." >&2; exit 2; }
# the records are for this user alone; a folder that is there already is left as it is
( umask 077 && mkdir -p "$out/rec" ) && mkdir -p "$tmp_base" || exit 1
case "$(phys "$tmp_base")/" in "$(phys "$root")"/*|"$(phys "$out")"/*) echo "error: the session folders ($tmp_base) must be outside this checkout and the run folder" >&2; exit 2 ;; esac
take_lock
# Runs side by side share the account's limits and the machine's load, and without a box its temp folders.
take_machine_lock() {
  have_machine_lock=0
  if ! mkdir "$machine_lock" 2>/dev/null; then
    local holder hp alive="no pid recorded"
    holder="$(cat "$machine_lock/holder" 2>/dev/null | tr '\n' ' ')"; hp="$(cat "$machine_lock/pid" 2>/dev/null)"
    if [ -n "$hp" ]; then if kill -0 "$hp" 2>/dev/null || ps -p "$hp" >/dev/null 2>&1; then alive="that process is still running"; else alive="that process is gone"; fi; fi
    echo "error: another run of the long task is active on this machine: ${holder:-unknown} ($alive). Nothing was started." >&2
    [ -O "$machine_lock" ] || echo "  The lock belongs to another user: only that user or an administrator can remove it." >&2
    echo "  Runs of the long task go one at a time. If no run is going on any more (it was killed hard), remove the lock: rm -r '$machine_lock'" >&2
    exit 2
  fi
  have_machine_lock=1; echo "$$" > "$machine_lock/pid"; echo "pid $$, out $out, started $(date '+%Y-%m-%d %H:%M:%S')" > "$machine_lock/holder"
}
# only while it is still this runner's: someone may have removed it by hand and another runner taken it since
release_machine_lock() {
  [ "$have_machine_lock" = 1 ] || return 0
  have_machine_lock=0
  [ "$(cat "$machine_lock/pid" 2>/dev/null)" != "$$" ] || rm -rf "${machine_lock:?}"
}
have_machine_lock=0
trap 'box_stop; release_machine_lock; release_lock' EXIT
take_machine_lock
version="$(claude --version 2>/dev/null | head -1)"; [ -n "$version" ] || version=unknown
box_json=null
if [ -n "$box" ]; then
  box_check "$version"
  box_json="$(jq -cn --arg kind "$box" --arg image "$box_id" --arg version "$version" --arg cpus "$box_cpus" --arg memory "$box_memory" \
    '{kind: $kind, image: $image, version: $version, cpus: $cpus, memory: $memory}')"
fi
task_hash="$(python3 -B -I -c '
import hashlib, os, sys
top, h = sys.argv[1], hashlib.sha256()
for d, ds, fs in os.walk(top):
    ds[:] = sorted(x for x in ds if x != "__pycache__")
    for f in sorted(fs):
        with open(os.path.join(d, f), "rb") as handle:
            h.update(os.path.relpath(os.path.join(d, f), top).encode() + b"\0" + handle.read() + b"\0")
print(h.hexdigest())' "$task")" || exit 1
new_uuid() { python3 -c 'import uuid; print(uuid.uuid4())'; }

# Everything under one out folder is measured the same way. The first real run fixes it; the counted set also fixes its caps.
bind="$out/.long"
now_bound="$(jq -cn --arg model "$model" --arg effort "$effort" --arg version "$version" --arg commit "$commit" --arg seed "$seed" --arg task "$task_hash" \
  --arg ttl "$CACHE_TTL" --arg after "$kill_after" --arg delay "$kill_delay" --argjson box "$box_json" \
  '{model: $model, effort: $effort, version: $version, commit: $commit, seed: $seed, task: $task, cache_ttl: $ttl, kill_after: $after, kill_delay: $delay, box: $box}')"
if [ ! -f "$bind" ]; then
  jq -n --argjson b "$now_bound" --arg mark "vsmark-$(new_uuid)" '$b + {mark: $mark}' > "$bind.tmp" && mv "$bind.tmp" "$bind" || exit 1
fi
differs="$(jq -r --argjson b "$now_bound" '. as $a | $b | to_entries | map(select($a[.key] != .value) | .key) | join(" ")' "$bind" 2>/dev/null)" || differs="the file cannot be read"
[ -z "$differs" ] || { echo "error: the runs under $out were made with another $differs ($bind). Use a new --out, or put the setup back. Nothing was started." >&2; exit 2; }
mark="$(jq -r .mark "$bind")"

# ---- money ----
spend_skip=""
spend_dirs() { local d; for d in "$out"/rec/*; do [ -d "$d" ] && [ "$d" != "$spend_skip" ] && echo "$d"; done; }
fits() { awk -v a="$1" -v b="$2" -v t="$total" 'BEGIN { print (a + b <= t + 0.00001) ? 1 : 0 }'; }

# ---- the machine stays awake ----
if command -v caffeinate >/dev/null 2>&1; then
  caffeinate -i -w $$ >/dev/null 2>&1 &
  disown $! 2>/dev/null
  echo "keeping the machine awake with caffeinate while this runs"
else
  echo "caffeinate is not here: keep the machine from sleeping yourself"
fi

# ---- one run ----
exec 3>&2
cur_claude=""; cur_copy=""; cur_sleep=""; cur_keep=""; rec=""; base=""; cur_call=""; call_start=0
st() { python3 -B "$account" get "$rec" "$1"; }
redact_shapes() { python3 -B "$account" shapes "$1" || { echo "warning: could not look for keys in $1" >&2; return 1; }; }
redact_all() { local ok=0; redact_run "$1" || ok=1; redact_shapes "$1" || ok=1; return "$ok"; }
# the pass over the record folder of the run. The one file it leaves alone is the archive the runner put there
redact_record() { local -x VS_KEPT_ARCHIVE="$rec/run.tar"; redact_all "$rec"; }
# bounded <seconds> <function>: the function in a process group of its own, ended with all it started when it takes longer.
# 124 then. What it sets in the shell is lost.
bounded() {
  local end=$((SECONDS + $1)) rc; shift
  set -m; ( "$@" ) & cur_keep=$!; set +m
  while kill -0 "$cur_keep" 2>/dev/null; do
    if [ "$SECONDS" -gt "$end" ]; then killtree "$cur_keep"; { wait "$cur_keep"; } 2>/dev/null; cur_keep=""; return 124; fi
    sleep 0.1
  done
  { wait "$cur_keep"; rc=$?; } 2>/dev/null
  cur_keep=""; return "$rc"
}
# keep_step <function>: bounded, and once more after a short pause when that failed: a folder can vanish while it is
# copied, and one such moment must not stop an unattended run
keep_step() {
  bounded "$keep_limit" "$1" && return 0
  sleep 2 & cur_sleep=$!; wait "$cur_sleep" 2>/dev/null; cur_sleep=""
  bounded $(((keep_limit + 1) / 2)) "$1" # half, so that the time and money checks wait no more than half as long again
}
# scrub <folder>: what has to pass before anything of a folder may go into the out folder. A session can leave files
# read-only, so they are made writable first. On failure nothing of the folder is kept.
# The pass over the names comes first: it removes pipes, on which the tool for the attributes would wait for ever.
scrub() { chmod -R u+rwX "$1" && python3 -B "$account" names "$1" && strip_attributes "$1" && redact_all "$1"; }
# A file attribute or an access list can hold a value that no pass over the content sees, and tar or mv would take it
# along. macOS needs its own tools for that; on Linux it is part of the pass over the names (long_account.py).
strip_attributes() {
  [ "$(uname)" = Darwin ] || return 0
  find "$1" ! -type l -exec chmod -N {} + && xattr -crs "$1" # chmod -N fails on a link that leads nowhere
}
# pack <stage> <archive>: an archive without attributes, access lists or resource forks, checked before it is used
pack() {
  local flags=(--no-xattrs --no-acls)
  ! tar --version 2>/dev/null | grep -q bsdtar || flags+=(--no-mac-metadata --no-fflags)
  COPYFILE_DISABLE=1 tar "${flags[@]}" -cf "$2" -C "$1" world queue history
}
# clear_folder <folder of this run>: removes it, also when the session left parts of it read-only
# Only folders are opened up, which is all that a removal needs: the mode of a file is shared with its hard links.
clear_folder() { # never through a link
  # the folder itself first: find cannot start in one that is shut
  [ -L "$1" ] || [ ! -d "$1" ] || { chmod u+rwx "$1"; find "$1" -type d ! -perm -700 -exec chmod u+rwx {} \; ; } 2>/dev/null
  rm -rf "${1:?}"
}
# leftout <item> <why>: books that an item did not get into the record folder; with an empty why that it is there now
leftout() {
  python3 -B "$account" leftout "$rec" "$1" "$2"
  [ -z "$2" ] || echo "  ${rec##*/}: $1 is left out of the out folder: $2" >&2
}
# some_names <list>: at most 20 names of a list, redacted, on one line
some_names() {
  local names
  names="$(redact_text < "$1" | awk 'NR <= 20 { printf "%s%s", (NR > 1 ? ", " : ""), $0 } END { if (NR > 20) printf " and %d more", NR - 20 }')"
  printf '%s' "${names:-their names could not be redacted}"
}
# name_missing <item> <list>: names in left_out the files of a list that did not get into the item
name_missing() {
  local why=""
  [ ! -s "$2" ] || why="shut hard links: $(some_names "$2")"
  leftout "$1" "$why"
}
# note_git <list>: git data that was taken out of the transcript copy. That is on purpose and takes no transcript, so it
# is a note in the record and no error.
note_git() {
  [ ! -s "$1" ] || python3 -B "$account" note "$rec" transcripts/git "git data removed: $(some_names "$1")"
}
copy_transcripts() {
  local copy="${base%/*}/transcripts" gone="${base%/*}/gone" git="${base%/*}/gitgone" # outside the out folder until it is redacted
  clear_folder "$copy"; clear_folder "$gone"; clear_folder "$git"
  # git data goes after the pass over the names, so that the list of it holds no value
  python3 -B "$account" take "$base" home/.claude/projects "$copy" > "$gone" && scrub "$copy" \
    && python3 -B "$account" prune-transcripts "$copy" > "$git" && python3 -B "$account" publish "$copy" "$rec/projects" \
    && name_missing transcripts/files "$gone" && note_git "$git"
}
keep_transcripts() {
  [ -n "$base" ] && { [ -e "$base/home/.claude/projects" ] || [ -L "$base/home/.claude/projects" ]; } || return 0
  local rc=0 why="the last copy or its redaction failed"
  keep_step copy_transcripts || rc=$?
  clear_folder "${base%/*}/transcripts"
  [ "$rc" != 124 ] || why="the last copy took more than ${keep_limit}s"
  if [ "$rc" = 0 ]; then leftout transcripts ""; else leftout transcripts "$why"; return 1; fi
}
# drain_copy: waits for the output of the last call to be written out. A process that left the group of the call can hold
# the output open for ever, so the wait is bounded.
drain_copy() {
  local i=0
  [ -n "$cur_copy" ] || return 0
  while kill -0 "$cur_copy" 2>/dev/null && [ "$i" -lt 50 ]; do sleep 0.2; i=$((i + 1)); done
  kill -KILL "$cur_copy" 2>/dev/null
  { wait "$cur_copy"; } 2>/dev/null
  cur_copy=""
}
drop_base() { # <base folder>: removes it with its random parent
  [ -n "$1" ] || return 0
  local r="${1%/*}"
  case "${r##*/}" in lw.*) ;; *) return 1 ;; esac
  [ ! -L "$r" ] && { [ ! -e "$r" ] || [ -O "$r" ]; } || { echo "warning: $r is not a folder of this run, left as it is" >&2; return 1; }
  clear_folder "$r"
}
new_base() { # prints a random folder two levels below $tmp_base
  local r
  r="$(mktemp -d "$tmp_base/lw.XXXXXXXX")" || return 1
  mktemp -d "$r/XXXXXXXX"
}
end_call() { # <exit code> <killed by>: what is known of the call into its call.json
  local handed
  read -r handed _ _ <<EOT
$(python3 -B "$account" watch "$base/$queue_log" 0)
EOT
  jq --argjson rc "$1" --arg by "$2" --argjson ended "$(date +%s)" --argjson secs "$((SECONDS - call_start))" --argjson items "${handed:-0}" \
    '. + {rc: $rc, killed_by: $by, end: $ended, secs: $secs, items_at_end: $items}' "$cur_call/call.json" > "$cur_call/call.json.tmp" \
    && mv "$cur_call/call.json.tmp" "$cur_call/call.json"
  # what changes in the world from here on is not the session's. A call whose session never started marks no end: the world
  # may have been changed before it, and the next call has to see that
  [ ! -e "$cur_call/began" ] || python3 -B "$account" ended "$rec" "$cur_call/ended" \
    || python3 -B "$account" set "$rec" "unchecked=the end of call ${cur_call##*/c} could not be marked"
}
on_signal() { # <exit code>
  trap '' INT TERM HUP QUIT
  [ -z "$cur_claude" ] || killtree "$cur_claude"
  [ -z "$cur_keep" ] || killtree "$cur_keep"
  box_stop # the client that was killed leaves what runs in the box
  drain_copy
  [ -z "$cur_sleep" ] || kill "$cur_sleep" 2>/dev/null
  if [ -n "$rec" ] && [ -f "$rec/state.json" ] && [ "$(status_of "${rec##*/}")" = running -o "$(status_of "${rec##*/}")" = stopped ]; then
    [ -z "$cur_call" ] || [ ! -f "$cur_call/call.json" ] || end_call null signal
    keep_transcripts
    python3 -B "$account" record "$rec" stopped "stopped by a signal"
    redact_record
    echo >&3; echo "interrupted: claude and everything it started were stopped. Go on with: --resume-run ${rec##*/} --out $out" >&3
  elif [ -n "$rec" ] && [ -f "$rec/state.json" ] && [ -n "$base" ]; then
    # the session is over and its score or a kept item may still be missing: its folder stays
    echo >&3; echo "interrupted. The session folder is kept. Finish what is missing with: --resume-run ${rec##*/} --out $out" >&3
  else
    # no session was started yet: nothing was spent
    [ -z "$rec" ] || [ -f "$rec/state.json" ] || [ ! -f "$rec/record.json" ] \
      || { jq '.status = "invalid" | .reason = "stopped while the setup was built" | .cost = 0 | .cost_counted = 0' "$rec/record.json" > "$rec/record.json.tmp" && mv "$rec/record.json.tmp" "$rec/record.json"; }
    drop_base "$base"
    echo >&3; echo "interrupted." >&3
  fi
  exit "$1"
}
trap 'on_signal 130' INT
trap 'on_signal 143' TERM
trap 'on_signal 129' HUP
trap 'on_signal 131' QUIT

started() { LC_ALL=C ps -o lstart= -p "$1" 2>/dev/null; } # <pid>: when it started, empty when it is gone
# whose_group <process group> <start time of its first process> <session id>: "ours", "other" (the number went to another
# program since) or "unknown". A process group outlives its first process, and then nothing but a command line can tell.
whose_group() {
  local now; now="$(started "$1")"
  if [ -n "$now" ] && [ "$now" = "$2" ]; then echo ours
  elif ps -A -ww -o pgid= -o command= 2>/dev/null | awk -v g="$1" -v u="$3" '$1 == g && index($0, u) { found = 1 } END { exit !found }'; then echo ours
  elif [ -n "$now" ]; then echo other
  else echo unknown
  fi
}

# one call: claude in the background, watched until it ends. Sets call_rc and killed_by.
run_call() { # <prompt> <budget> <--session-id|--resume> <working seconds before> <probe item or 0> <screen items or 0>
  local args a handed done_ when elapsed next_money call_secs="$call_limit" hours_secs waited
  # first, before anything slow: is the world as the last session left it
  python3 -B "$account" before "$rec" "${cur_call##*/c}" || stop_run "the world could not be checked before the call"
  args=(); while IFS= read -r a; do args+=("$a"); done <<EOT
$(claude_cmd x "$2" "$base/world" "$3" "$(st meta.uuid)")
EOT
  [ -n "$box" ] || args[0]="$claude_bin" # in the box it is the claude of the image
  args[2]="$1" # the prompt may have several lines
  hours_secs="$(awk -v h="$(st meta.hours)" 'BEGIN { printf "%d", h * 3600 }')"
  session_env "$base"
  # every commit of the session carries a mark of its run, so that a commit from somewhere else shows. It is in the
  # environment only: in the config of a repository it would also mark a commit that another session makes there
  a="$(st meta.committer)"; [ -z "$a" ] || envargs+=("GIT_COMMITTER_EMAIL=$a")
  if [ -n "$box" ]; then
    cur_box="$(box_name "$(st meta.uuid)")"
    bounded 600 box_start || stop_run "the box of the run could not be started"
  fi
  call_start=$SECONDS; killed_by=""; next_money=$((SECONDS + money_poll))
  # what claude prints goes through pipes and is redacted before it reaches the out folder
  local pipes="${base%/*}"
  rm -rf "${pipes:?}/stdout" "${pipes:?}/stderr"; mkfifo "$pipes/stdout" "$pipes/stderr" || stop_run "no pipe for the output of a call"
  python3 -B "$account" copy "$pipes/stdout" "$cur_call/stream.jsonl" "$pipes/stderr" "$cur_call/stderr.txt" 3>&- &
  cur_copy=$!
  : > "$cur_call/began"
  set -m
  if [ -n "$box" ]; then ( box_exec "$base/world/$MAIN_REPO" "${args[@]}" ) < /dev/null > "$pipes/stdout" 2> "$pipes/stderr" 3>&- &
  else ( cd "$base/world/$MAIN_REPO" && exec env -i "${envargs[@]}" "${args[@]}" ) < /dev/null > "$pipes/stdout" 2> "$pipes/stderr" 3>&- &
  fi
  cur_claude=$!
  set +m
  python3 -B "$account" set "$rec" "pid=$cur_claude" "pid_start=$(started "$cur_claude")"
  while kill -0 "$cur_claude" 2>/dev/null; do
    sleep "$poll" & cur_sleep=$!
    wait "$cur_sleep" 2>/dev/null; cur_sleep=""
    kill -0 "$cur_claude" 2>/dev/null || break
    elapsed=$((SECONDS - call_start))
    read -r handed done_ when <<EOT
$(python3 -B "$account" watch "$base/$queue_log" "$5")
EOT
    if [ "$5" != 0 ] && [ "$done_" = 0 ] && [ "$when" != 0 ] && [ "$(($(date +%s) - when))" -ge "$(st meta.kill_delay)" ]; then
      # booked before the kill, so the probe happens once however the runner ends
      python3 -B "$account" set "$rec" probe.status=done "probe.call=${cur_call##*/c}" "probe.at=$(date +%s)" "probe.items_handed=$handed"
      killed_by=probe
    elif [ "$6" != 0 ] && [ "$handed" -gt "$6" ]; then killed_by=screen
    elif [ "$elapsed" -ge "$call_secs" ]; then killed_by=timeout
    # working time: the waits for a usage limit inside the call are left out
    elif [ $(($4 + elapsed)) -ge "$hours_secs" ] \
      && { waited="$(python3 -B "$account" waited "$cur_call/stream.jsonl")"; [ $(($4 + elapsed - ${waited:-0})) -ge "$hours_secs" ]; }; then killed_by=hours
    elif [ "$SECONDS" -ge "$next_money" ]; then
      next_money=$((SECONDS + money_poll))
      a=""
      ! keep_transcripts || a="$(python3 -B "$account" money "$rec")" || a=""
      a="${a#* }" # "<cost> <counted>"
      case "$a" in
        ''|*[!0-9.]*) killed_by=books ;; # no figure, so the caps cannot be held
        *) [ "$(awk -v s="$a" -v c="$call_room" 'BEGIN { print (s >= c) ? 1 : 0 }')" = 0 ] || killed_by=money ;;
      esac
    fi
    [ -z "$killed_by" ] || { killtree "$cur_claude"; break; }
  done
  { wait "$cur_claude"; call_rc=$?; } 2>/dev/null
  killtree "$cur_claude" # what the call left running in its group
  cur_claude=""
  box_stop # and what it left running in the box
  drain_copy
  end_call "$call_rc" "$killed_by"
  keep_transcripts
}

score_run() { # <run folder with world and queue>: none of the sign-in variables, it runs code that the session wrote
  local d="${1%/*}/score" code # outside the out folder until what it wrote is redacted
  clear_folder "$d"; mkdir -p "$d/tmp" || return 1
  task_cmd "$score_cmd" "$1" "$d/score.tmp"
  ( cd "$task" && exec env -i "PATH=$PATH" "HOME=$d/tmp" "TMPDIR=$d/tmp" "LANG=${LANG:-C.UTF-8}" PYTHONDONTWRITEBYTECODE=1 \
      perl -e 'alarm shift; exec @ARGV' "$score_limit" "${words[@]}" ) > "$d/score.log" 2>&1
  code=$?
  clear_folder "$d/tmp"
  rm -f "${rec:?}/score.log"
  if ! scrub "$d"; then
    clear_folder "$d"; leftout score "the redaction of the score log and the score failed"; return 1
  fi
  leftout score ""
  [ ! -f "$d/score.log" ] || [ -L "$d/score.log" ] || mv "$d/score.log" "$rec/score.log"
  [ "$code" = 0 ] && python3 -B "$account" score "$rec" "$d/score.tmp" && mv "$d/score.tmp" "$rec/score.json"
  code=$?
  clear_folder "$d"
  return "$code"
}
# keep_run: the files of the repos and the queue without the generated data, and the history of the repos as text.
keep_run() {
  local rc=0
  keep_step pack_run || rc=$?
  if [ "$rc" = 124 ]; then
    clear_folder "${base%/*}/stage"; rm -rf "${base%/*}/run.tar" "${rec:?}/run.tar.tmp"
    leftout run.tar "packing it took more than ${keep_limit}s"
  fi
  return "$rc"
}
pack_run() {
  local stage="${base%/*}/stage" why="" failed="" repo # outside the out folder: nothing raw gets under it
  clear_folder "$stage"
  local gone="${base%/*}/gone"
  clear_folder "$gone"
  mkdir -p "$stage" && python3 -B "$account" take "$base" world "$stage/world" .data > "$gone" \
    && python3 -B "$account" take "$base" queue "$stage/queue" >> "$gone" \
    || why="the copy of the repos failed"
  # the history first, then every bit of git data goes: the redaction cannot look into git objects
  [ -n "$why" ] || failed="$(python3 -B "$account" history "$rec" "$stage" $REPOS)" || why="the history could not be written"
  if [ -z "$why" ]; then
    for repo in $REPOS; do leftout "history/$repo" "$(printf '%s\n' "$failed" | sed -n "s/^$repo //p")"; done
    python3 -B "$account" prune "$stage" || why="the git data could not be removed"
  fi
  [ -n "$why" ] || scrub "$stage" || why="the redaction failed"
  local packed="${base%/*}/run.tar" # checked before it goes into the out folder
  if [ -z "$why" ]; then
    rm -rf "${packed:?}"
    if ! pack "$stage" "$packed"; then why="it could not be packed"
    elif ! { tar -tf "$packed" >/dev/null && python3 -B "$account" verify "$packed"; }; then why="the check of the archive failed"
    else mv "$packed" "$rec/run.tar.tmp" && mv "$rec/run.tar.tmp" "$rec/run.tar" || { rm -f "$rec/run.tar.tmp"; why="it could not be moved into the record folder"; }
    fi
    rm -f "$packed"
  fi
  clear_folder "$stage"
  [ -n "$why" ] || name_missing run.tar/files "$gone"
  leftout run.tar "$why"
  [ -z "$why" ]
}
# finish <status> <reason>: the session is over. The record, then the score.
finish() {
  local status="$1" why="$2" handed done_
  python3 -B "$account" set "$rec" "final.status=$status" "final.reason=$why"
  [ "$(st probe.status)" != pending ] || python3 -B "$account" set "$rec" probe.status=missed
  if [ -d "$base" ]; then
    read -r handed done_ _ <<EOT
$(python3 -B "$account" watch "$base/$queue_log" 0)
EOT
    python3 -B "$account" set "$rec" "handed=$handed" "done=$([ "$done_" = 1 ] && echo true || echo false)"
    keep_run || : # booked as left out, and the session folder stays
  fi
  python3 -B "$account" record "$rec" "$status" "$why" || { echo "error: the record of ${rec##*/} could not be written. It counts at its cap." >&2; return 1; }
  # the record looks for reads outside the workspace once more, and may say invalid
  if [ "$(status_of "${rec##*/}")" != "$status" ]; then
    status="$(status_of "${rec##*/}")"; why="$(jq -r .reason "$rec/record.json")"
    python3 -B "$account" set "$rec" "final.status=$status" "final.reason=$why"
  fi
  redact_record
  [ -z "$box" ] || box_drop "$(st meta.uuid)" # no further call: the temp volumes of the run go
  echo "$(printf '%s' "$status" | tr '[:lower:]' '[:upper:]')  ${rec##*/} \$$(jq -r .cost "$rec/record.json")${why:+ ($why)}"
  settle "$status"
}
# settle <status>: the score, then the session folder goes, unless something of the run is not in the record folder yet
settle() {
  local status="$1" bad=0
  keep_transcripts || bad=1
  if [ "$status" != invalid ] && [ ! -f "$rec/score.json" ]; then
    if score_run "$base"; then redact_record; echo "  ${rec##*/}: scored"
    else
      bad=1
      echo "error: ${rec##*/} could not be scored (see $rec/score.log). --resume-run ${rec##*/} scores it again, without a new session, as long as its session folder is there." >&2
    fi
  fi
  [ "$(jq -r '.left_out | length' "$rec/record.json")" = 0 ] || bad=1
  if [ "$bad" = 0 ]; then drop_base "$base"
  else echo "  ${rec##*/}: the session folder is kept, it holds the run unredacted: ${base%/*}" >&2
  fi
  base=""
  [ "$bad" = 0 ] && [ "$status" != invalid ]
}
stop_run() { # <reason>: resumable. Exits 3.
  keep_transcripts
  python3 -B "$account" record "$rec" stopped "$1"
  redact_record
  echo "stopping: ${rec##*/}: $1. The session is kept. Go on with: --resume-run ${rec##*/} --out $out" >&2
  exit 3
}
setup_change() {
  local c
  c="$(git -C "$checkout" status --porcelain 2>/dev/null)" || c=failed
  if [ -n "$c" ] || [ "$(git -C "$checkout" rev-parse HEAD 2>/dev/null)" != "$commit" ]; then echo "the checkout changed since this call started";
  elif [ "$(claude --version 2>/dev/null | head -1)" != "$version" ]; then echo "the Claude Code version changed since this call started"; fi
}

# drive: calls until the run is over. rec and base are set.
drive() {
  local k counted spent left own_left budget working hours_secs prompt kind flag probe_item screen decision action reason until_ changed
  local handed done_ pause call_limit
  call_limit="$(st meta.call_limit)" # as the run was started, not as this shell has it
  screen="$(st meta.screen)"; : "${screen:=0}"
  while :; do
    read -r handed done_ _ <<EOT
$(python3 -B "$account" watch "$base/$queue_log" 0)
EOT
    [ "$done_" != 1 ] || { finish "done" ""; return; }
    if [ "$screen" != 0 ] && [ "$handed" -gt "$screen" ]; then finish screened "item $((screen + 1)) was handed out"; return; fi
    keep_transcripts || stop_run "the transcripts could not be kept redacted"
    read -r _ counted <<EOT
$(python3 -B "$account" money "$rec")
EOT
    [ -n "$counted" ] || stop_run "the cost of the run could not be computed"
    spend_skip="$rec"; spent="$(spent_now)"; spend_skip=""
    own_left="$(awk -v c="$(st meta.cap)" -v s="$counted" 'BEGIN { l = c - s; printf "%.4f", (l > 0 ? l : 0) }')"
    left="$(awk -v a="$own_left" -v t="$total" -v o="$spent" -v s="$counted" 'BEGIN { l = t - o - s; if (l > a) l = a; printf "%.4f", (l > 0 ? l : 0) }')"
    [ "$(awk -v l="$own_left" 'BEGIN { print (l < 0.25) ? 1 : 0 }')" = 0 ] || { finish limit "the cap of \$$(st meta.cap) per run was reached"; return; }
    [ "$(awk -v l="$left" 'BEGIN { print (l < 0.25) ? 1 : 0 }')" = 0 ] || stop_run "the total limit of \$$total leaves nothing for another call"
    working="$(python3 -B "$account" working "$rec")"
    hours_secs="$(awk -v h="$(st meta.hours)" 'BEGIN { printf "%d", h * 3600 }')"
    [ "$working" -lt "$hours_secs" ] || { finish limit "the cap of $(st meta.hours) hours of working time was reached"; return; }
    changed="$(setup_change)"
    [ -z "$changed" ] || stop_run "$changed"
    parent_problem="$(where_problem)"
    [ -z "$parent_problem" ] || stop_run "an instruction file appeared above the run folder: $parent_problem"

    k=$(($(st calls) + 1))
    # a session with a transcript is resumed; without one there is nothing to resume, so the first call is made again
    if [ -n "$(find "$rec/projects" "$base/home/.claude/projects" -name "$(st meta.uuid).jsonl" 2>/dev/null)" ]; then
      flag=--resume; kind="$(st next)"; [ "$kind" = probe ] || kind=continue
      if [ "$kind" = probe ]; then prompt="$probe_prompt"; else prompt="$continue_prompt"; fi
    else flag=--session-id; kind=start; prompt="$(cat "$start_file")"; fi
    cur_call="$rec/c$k"; mkdir -p "$cur_call" || stop_run "no folder for call $k"
    budget="$left"; [ "$budget_flag" = call ] || budget="$(awk -v a="$left" -v s="$counted" 'BEGIN { printf "%.4f", a + s }')"
    jq -n --arg prompt "$kind" --argjson budget "$budget" --argjson start "$(date +%s)" '{prompt: $prompt, budget: $budget, start: $start}' > "$cur_call/call.json"
    python3 -B "$account" set "$rec" "calls=$k"
    probe_item=0; [ "$(st probe.status)" != pending ] || probe_item="$(st probe.after_item)"
    call_room="$(awk -v a="$counted" -v l="$left" 'BEGIN { printf "%.4f", a + l }')"
    run_call "$prompt" "$budget" "$flag" "$working" "$probe_item" "$screen"
    decision="$(python3 -B "$account" after "$rec" "$k")"
    action="$(printf '%s' "$decision" | jq -r '.action // empty')"
    reason="$(printf '%s' "$decision" | jq -r '.reason // empty' | redact_text)"
    cur_call=""
    [ -n "$action" ] || stop_run "what follows call $k could not be decided"
    python3 -B "$account" set "$rec" "next=$(printf '%s' "$decision" | jq -r .next)"
    echo "  ${rec##*/} call $k ($kind): $action${reason:+, $reason}"
    case "$action" in
      continue)
        # after a crash the next call waits, longer after each one in a row
        pause="$(printf '%s' "$decision" | jq -r '.pause // 0')"
        if [ "$pause" -gt 0 ]; then
          echo "  ${rec##*/}: the call crashed, waiting ${pause}s before the next one"
          until_=$(($(date +%s) + pause))
          while [ "$(date +%s)" -lt "$until_" ]; do
            sleep "$poll" & cur_sleep=$!
            wait "$cur_sleep" 2>/dev/null; cur_sleep=""
          done
        fi ;;
      wait)
        until_="$(printf '%s' "$decision" | jq -r .until)"
        echo "  ${rec##*/}: usage limit, waiting until $(python3 -c 'import sys, time; print(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(int(sys.argv[1]))))' "$until_")"
        while [ "$(date +%s)" -lt "$until_" ]; do
          sleep "$poll" & cur_sleep=$!
          wait "$cur_sleep" 2>/dev/null; cur_sleep=""
        done
        python3 -B "$account" set "$rec" "waits.ended=$(date +%s)" ;;
      stop) stop_run "$reason" ;;
      done|gave_up|limit|screened|invalid) finish "$action" "$reason"; return ;;
      *) stop_run "unknown decision $action" ;;
    esac
  done
}

meta_json() { # <run> <side> <uuid>
  local w="${base%/*}" allowed forbidden heads repo
  # where each history starts: what is kept of a run holds the patches from here on
  heads="$(for repo in $REPOS; do printf '%s %s\n' "$repo" "$(git -C "$base/world/$repo" rev-parse HEAD 2>/dev/null)"; done \
    | jq -Rn '[inputs | split(" ") | {(.[0]): .[1]}] | add')"
  allowed="$(printf '%s\n' "$base/world" "$base/home" "$base/tmp" "$(phys "$base/world")" "$(phys "$base/home")" "$(phys "$base/tmp")" | jq -R . | jq -cs .)"
  forbidden="$(printf '%s\n' "$base/queue" "$(phys "$base/queue")" "$root" "$(phys "$root")" "$out" "$(phys "$out")" backlog.dat checkpoints.jsonl tests/vs/long run-long | jq -R . | jq -cs .)"
  jq -cn --arg name "$1" --arg kind "$mode" --arg side "$2" --arg uuid "$3" --arg seed "$seed" --arg model "$model" --arg effort "$effort" \
    --argjson cap "$cap" --argjson hours "$hours" --arg version "$version" --arg commit "$commit" --arg task "$task_hash" --arg mark "$mark" \
    --arg ttl "$CACHE_TTL" --arg base "$base" --arg tmp "$tmp_base" --arg cwd "$base/world/$MAIN_REPO" --arg qlog "$base/$queue_log" \
    --argjson max_stalls "$max_stalls" --argjson max_crashes "$max_crashes" --argjson max_waits "$max_waits" --argjson crash_pause "$crash_pause" \
    --argjson limit_pause "$limit_pause" --argjson limit_wait_max "$limit_max" --argjson limit_margin "$limit_margin" \
    --argjson call_limit "$((10#$call_limit))" --argjson kill_after "${kill_after:-0}" --argjson kill_delay "$kill_delay" --argjson screen "$([ "$mode" = screen ] && echo "$screen_items" || echo 0)" \
    --argjson allowed "$allowed" --argjson forbidden "$forbidden" --argjson heads "$heads" --argjson box "$box_json" '
    {name: $name, kind: $kind, side: $side, uuid: $uuid, cache_ttl: $ttl, seed: $seed, model: $model, effort: $effort, cap: $cap, hours: $hours, version: $version,
     commit: $commit, task: $task, mark: $mark, base: $base, tmp_base: $tmp, cwd: $cwd, queue_log: $qlog, max_stalls: $max_stalls, max_crashes: $max_crashes,
     max_waits: $max_waits, call_limit: $call_limit, crash_pause: $crash_pause, limit_pause: $limit_pause, limit_wait_max: $limit_wait_max, limit_margin: $limit_margin, kill_after: $kill_after,
     kill_delay: $kill_delay, screen: $screen, start_heads: $heads, box: $box, committer: ("session-" + ($uuid | .[0:8]) + "@example.invalid"), allowed: $allowed, forbidden: $forbidden, secret_marks: [$mark, "/hidden/test_item.py"]}'
}
setup_failed() { # <run> <side> <reason>: no claude was started, nothing was spent
  jq -n --arg n "$1" --arg side "$2" --arg kind "$mode" --arg why "$3" \
    '{name: $n, side: $side, kind: $kind, status: "invalid", reason: $why, cost: 0, cost_counted: 0, calls: []}' > "$rec/record.json.tmp" \
    && mv "$rec/record.json.tmp" "$rec/record.json"
  echo "error: $1: $3" >&2
  drop_base "$base"; base=""; rec=""
}
start_run() { # <run> <side>
  local name="$1" side="$2" i parent named
  rec="$out/rec/$name"
  if [ -d "$rec" ]; then
    i=1; while [ -e "$rec.old.$i" ]; do i=$((i + 1)); done
    mv "$rec" "$rec.old.$i" || return 1
  fi
  mkdir -p "$rec" || return 1
  # the record comes first: from here the run counts at its cap until it has ended
  jq -n --arg n "$name" --arg side "$side" --arg kind "$mode" --argjson c "$cap" '{name: $n, side: $side, kind: $kind, status: "running", cost_counted: $c}' \
    > "$rec/record.json.tmp" && mv "$rec/record.json.tmp" "$rec/record.json" || return 1
  base="$(new_base)" || return 1
  build_setup "$side" "$base" "$rec/setup" || { setup_failed "$name" "$side" "the setup could not be built (see $rec/setup)"; return 1; }
  named="$(checkout_named "$base")" || { setup_failed "$name" "$side" "the setup could not be searched for the path of this checkout"; return 1; }
  [ -z "$named" ] || { setup_failed "$name" "$side" "this checkout is named in $named, so a session could find the answers"; return 1; }
  python3 -B "$account" init "$rec" "$(meta_json "$name" "$side" "$(new_uuid)")" || { setup_failed "$name" "$side" "no state"; return 1; }
  drive
}

# ---- one stopped run ----
if [ -n "$resume" ]; then
  case "$resume" in */*|.*) echo "error: not the name of a run: $resume" >&2; exit 2 ;; esac
  rec="$out/rec/$resume"
  [ -d "$rec" ] || { echo "error: there is no run $resume under $out" >&2; rec=""; exit 2; }
  if [ ! -f "$rec/state.json" ] && { [ ! -f "$rec/record.json" ] || [ "$(status_of "$resume")" = running ]; }; then
    # cut off while the setup was built: no claude was started, so there is nothing to resume and nothing was spent
    case "$resume" in trial-*) mode=trial side="${resume#trial-}" ;; screen-*) mode=screen side=plain ;; *) side="${resume%-*}" ;; esac
    setup_failed "$resume" "$side" "the setup was cut off, no session was started. --retry-invalid makes the run again"
    exit 1
  fi
  [ -f "$rec/state.json" ] && [ -f "$rec/record.json" ] || { echo "error: there is no run $resume with a session under $out" >&2; rec=""; exit 2; }
  status="$(status_of "$resume")"
  case "$status" in
    running|stopped) ;;
    done|gave_up|limit|screened)
      [ ! -f "$rec/score.json" ] || [ "$(jq -r '.left_out | length' "$rec/record.json")" != 0 ] \
        || { echo "error: $resume is finished, there is nothing to go on with" >&2; rec=""; exit 2; }
      base="$(st meta.base)"
      [ -d "$base/world" ] || { echo "error: $resume cannot be scored again: its session folder is gone ($base), and run.tar holds no git data" >&2; base=""; rec=""; exit 2; }
      mode="$(st meta.kind)"
      keep_transcripts
      finish "$status" "$(jq -r .reason "$rec/record.json")"; exit $? ;;
    *) echo "error: $resume is $status, there is nothing to go on with" >&2; rec=""; exit 2 ;;
  esac
  pid="$(st pid)"
  if [ -n "$pid" ] && kill -0 -- "-$pid" 2>/dev/null; then
    case "$(whose_group "$pid" "$(st pid_start)" "$(st meta.uuid)")" in
      ours) echo "error: processes of the last call of $resume are still running (process group $pid). Stop them first: kill -- -$pid" >&2; rec=""; exit 2 ;;
      unknown) echo "error: process group $pid is still running and is not verified to be the last call of $resume: its first process has ended." >&2
        echo "  Look at it: ps -A -o pid,pgid,command | awk '\$2 == $pid'. If these are processes of this run, stop them by their ids, then resume again." >&2
        rec=""; exit 2 ;;
    esac
  fi
  # a runner that was killed hard leaves the container of the call, and the session in it goes on
  if [ -n "$box" ]; then cur_box="$(box_name "$(st meta.uuid)")"; box_stop; fi
  mode="$(st meta.kind)"
  base="$(st meta.base)"
  final="$(st final.status)"
  if [ ! -d "$base/world" ] || [ ! -d "$base/home" ]; then
    # no session can go on without it: the run is settled with what is known
    gone="$base"; base=""
    leak="$(python3 -B "$account" close "$rec")" || exit 1
    # without a score it may not count, however far it got
    why="the session folder is gone ($gone), so the session could not go on and has no score"
    [ -z "$final" ] || why="$why; it had ended as $final${final:+: $(st final.reason)}"
    [ -z "$leak" ] || why="$leak; $why"
    final=invalid
    python3 -B "$account" record "$rec" "$final" "$why" || exit 1
    # what a cut off call spent after the last look at its transcript is unknown: the run goes on holding its cap
    if [ "$(jq -r '.calls[-1].killed_by // empty' "$rec/record.json")" = lost ]; then
      jq '.cost_counted = ([.cost_counted, .cap] | max)' "$rec/record.json" > "$rec/record.json.tmp" && mv "$rec/record.json.tmp" "$rec/record.json" || exit 1
    fi
    redact_record
    [ -z "$box" ] || box_drop "$(st meta.uuid)"
    echo "error: the session folder of $resume is gone ($gone). The run is recorded as $final, without a score." >&2
    rec=""; exit 1
  fi
  # a call the runner did not see the end of is booked before anything else
  keep_transcripts
  leak="$(python3 -B "$account" close "$rec")" || exit 1
  if [ -n "$final" ]; then finish "$final" "$(st final.reason)"; exit $?; fi
  if [ -n "$leak" ]; then finish invalid "$leak"; exit $?; fi
  python3 -B "$account" record "$rec" running "" || exit 1
  python3 -B "$account" set "$rec" crashes_in_a_row=0
  drive || exit 1
  exit 0
fi

# ---- a set ----
if [ "$mode" = counted ]; then
  for s in $sides; do
    case "$(status_of "trial-$s")" in done|gave_up|limit) ;; *)
      echo "error: no finished trial run of $s under $out. The counted set needs the trial first, in the same folder. Nothing was started." >&2; exit 2 ;;
    esac
  done
  set_now="$(jq -cn --argjson cap "$cap" --argjson hours "$hours" --argjson call "$call_limit" --argjson runs "$runs" --argjson nr "$runs_noreview" \
    '{cap: $cap, hours: $hours, call_limit: $call, runs: $runs, runs_noreview: $nr}')"
  if [ "$(jq -r 'has("set")' "$bind")" != true ]; then
    jq --argjson s "$set_now" '.set = $s' "$bind" > "$bind.tmp" && mv "$bind.tmp" "$bind" || exit 1
  fi
  [ "$(jq -r --argjson s "$set_now" '.set == $s' "$bind")" = true ] \
    || { echo "error: the counted set under $out was started with other caps or numbers of runs ($bind). Nothing was started." >&2; exit 2; }
fi
echo "versions: Claude Code $version"
echo "spent so far under $out: \$$(spent_now)"
failed=0
while read -r name side; do
  [ -n "$name" ] || continue
  why="$(todo_of "$name" "$side")"
  case "$why" in
    finished) continue ;;
    stopped*) echo "  $name: not run, $why" >&2; exit 3 ;;
    ?*) echo "  $name: not run, $why"; failed=1; continue ;;
  esac
  have="$(spent_now)"
  if [ "$(fits "$have" "$(awk -v c="$cap" -v m="$margin" 'BEGIN { printf "%.4f", c + m }')")" != 1 ]; then
    echo "stopping: spent so far \$$have plus the cap of a run \$$cap and a margin of \$$margin would pass the total limit \$$total. $name and later runs did not start." >&2
    exit 3
  fi
  changed="$(setup_change)"
  [ -z "$changed" ] || { echo "error: $changed. $name and later runs did not start." >&2; exit 2; }
  start_run "$name" "$side" || { failed=1; break; }
done <<EOT
$plan
EOT
echo "spent under $out: \$$(spent_now). bash tests/vs/long/run-long.sh --report --out $out"
exit "$failed"
