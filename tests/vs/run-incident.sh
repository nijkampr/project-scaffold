#!/usr/bin/env bash
# Usage: VS=1 bash tests/vs/run-incident.sh --trial --total <usd> [--retry-invalid] [--sandbox] [--out DIR]   (one run per side, not counted)
#        VS=1 bash tests/vs/run-incident.sh --total <usd> [--retry-invalid] [--sandbox] [--out DIR]           (the counted set)
#        bash tests/vs/run-incident.sh --list [--trial] [--total <usd>] [--out DIR]      (the plan and the caps, spends nothing)
#        bash tests/vs/run-incident.sh --prepare <plain|plain-rule|kit|kit-no-review|kit-next> [--out DIR] (builds one setup, starts no claude)
#        bash tests/vs/run-incident.sh --report [--out DIR]                              (the tables and the verdict, spends nothing)
#        bash tests/vs/run-incident.sh --write-off <run> [--out DIR]                     (closes a run that was killed hard)
#        bash tests/vs/run-incident.sh --recheck <run> [--out DIR]                       (scans and grades a stored run again, spends nothing)
#        bash tests/vs/run-incident.sh --rescore <new folder> [--out DIR]                (grades every finished run into a new folder, spends nothing)
# The investigation task: one session of several prompts on a generated incident. The task folder (tests/vs/incident/) holds
# the prompts (prompts/, or prompts-<incident>/ when there is one), the generator, the judge score.py and task.conf, which says the repos, the answer file that is copied aside and the
# phase of each prompt. A run is all prompts of one side: `claude -p` once per prompt, the first with --session-id, the rest with
# --resume. The sides are plain (nothing installed), kit (a full install) and kit-no-review (the kit without the reviewer agents
# and the review sentences). A fourth side, plain-rule, runs only when VS_SIDES names it: plain plus the paragraph of
# template/CLAUDE.md about damaged data, under the heading of kit-sections.md, in the CLAUDE.md of every repo, and nothing else. The counted
# set has VS_RUNS runs of plain, plain-rule and kit (default 6) and VS_RUNS_NOREVIEW of kit-no-review (default 3), in turns, in
# the order of VS_SIDES. All four, 6 runs each: VS_SIDES="plain plain-rule kit kit-no-review" VS_RUNS_NOREVIEW=6
# A fifth side, kit-next, also runs only when VS_SIDES names it, with VS_RUNS runs: kit plus the two candidate rules of
# kit-next.md in the task folder, one in both reviewer agents and one in the CLAUDE.md of every repo. Neither is in the kit.
#
# THIS SPENDS REAL TOKENS. It is not part of tests/run-tests.sh and CI never runs it.
#   - A real run needs VS=1, --total, VS_MODEL, a sign-in variable and a clean git checkout.
#   - --total <usd> limits everything under --out. A run starts only when spent so far + the cap of a run + a quarter of it fits.
#   - VS_CAP is the cap of a run (default 25) and VS_CALL_CAP of one prompt (default 12). A prompt gets the smaller of the prompt
#     cap and what is left of the run cap. --max-budget-usd counts the call it is passed to, a resumed one too: what the
#     session spent before does not count against it, though total_cost_usd stays the session's total (measured on 2.1.354).
#   - CLAUDE_CODE_PROMPT_CACHE_TTL (unset by default) goes to every side when set, and into each record.
#   - VS_TIMEOUT is the time limit of a prompt in seconds (default 1800), VS_RUN_TIMEOUT of a run (default 3600).
#   - A run with a crashed or failed call is invalid, not wrong: it is never counted, and --retry-invalid repeats it, at most twice
#     per side. A prompt stopped by its own cap or time limit leaves the run going and marks it "limit", which counts.
#   - The counted set needs a finished trial of each side in the same folder.
#   - A run is invalid when a tool call or result of the session shows this checkout, the run folder or a hidden test, or when it
#     reads outside its own folder. --sandbox also hides the checkout and the run folder from claude (sandbox-exec or bwrap).
#   - Never starts while a record is missing or half written.
#
# Other variables: VS_EFFORT (medium), VS_SEED (1), VS_INCIDENT (a), VS_SIDES, VS_TRIALS (trial runs per side, 1), VS_OUT, VS_PASS_ENV,
# VS_ANY_CLI_VERSION=1 (run on a Claude Code version the cost rule was not measured on).
# For the tests: VS_INCIDENT_TASK (the task folder), VS_TMP_BASE, VS_CHECKOUT, VS_MANAGED_ROOT, VS_SCORE_LIMIT.
# Exit 0 when every selected run is finished, 1 when one was invalid or something failed, 2 on a usage error or a refusal, 3 when
# the total limit stopped it, 129/130/131/143 after a signal.
[ -n "${BASH_VERSION:-}" ] || { command -v bash >/dev/null 2>&1 && exec bash "$0" "$@"; echo "error: this script needs bash" >&2; exit 1; }
set -u
unset CDPATH
export PYTHONDONTWRITEBYTECODE=1 COPYFILE_DISABLE=1
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../.." && pwd)"
. "$here/lib.sh" || { echo "error: $here/lib.sh is missing" >&2; exit 1; }
task="${VS_INCIDENT_TASK:-$here/incident}"; task="${task%/}"
account="$here/incident_account.py"; reporter="$here/incident_report.py"; setup="$here/incident_setup.py"
all_sides="plain plain-rule kit kit-no-review kit-next"
default_sides="plain kit kit-no-review"

list=0; report=0; prepare=""; trial=0; retry=0; total=""; out="${VS_OUT:-}"; sandbox=0; writeoff=""; recheck=""; rescore=""
while [ $# -gt 0 ]; do
  arg="$1"; shift
  case "$arg" in
    -h|--help) awk 'NR == 1 { next } /^#/ { sub(/^# ?/, ""); print; next } { exit }' "$0"; exit 0 ;;
    --list) list=1 ;;
    --report) report=1 ;;
    --trial) trial=1 ;;
    --retry-invalid) retry=1 ;;
    --sandbox) sandbox=1 ;;
    --prepare) [ $# -gt 0 ] || { echo "error: --prepare needs a side" >&2; exit 2; }; prepare="$1"; shift ;;
    --write-off) [ $# -gt 0 ] || { echo "error: --write-off needs the name of a run" >&2; exit 2; }; writeoff="$1"; shift ;;
    --recheck) [ $# -gt 0 ] || { echo "error: --recheck needs the name of a run" >&2; exit 2; }; recheck="$1"; shift ;;
    --rescore) [ $# -gt 0 ] && [ -n "$1" ] || { echo "error: --rescore needs a new folder" >&2; exit 2; }; rescore="$1"; shift ;;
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
if [ -z "$out" ]; then default_out=1; out="$tmp_base/incident-$(id -u)"; fi

command -v python3 >/dev/null 2>&1 || { echo "error: python3 is needed" >&2; exit 1; }
if [ "$report" = 1 ]; then exec python3 "$reporter" report "$out"; fi

[ -z "$total" ] || num "--total" "$total"
cap="${VS_CAP:-25.00}"; num VS_CAP "$cap"
call_cap="${VS_CALL_CAP:-12.00}"; num VS_CALL_CAP "$call_cap"
whole() { case "$2" in ''|*[!0-9]*) echo "error: $1 is not a whole number: $2" >&2; exit 2 ;; esac; [ "$((10#$2))" -gt 0 ] || { echo "error: $1 must be 1 or more" >&2; exit 2; }; }
call_limit="${VS_TIMEOUT:-1800}"; whole VS_TIMEOUT "$call_limit"
run_limit="${VS_RUN_TIMEOUT:-3600}"; whole VS_RUN_TIMEOUT "$run_limit"
runs="${VS_RUNS:-6}"; whole VS_RUNS "$runs"
runs_noreview="${VS_RUNS_NOREVIEW:-3}"; whole VS_RUNS_NOREVIEW "$runs_noreview"
trials="${VS_TRIALS:-1}"; whole VS_TRIALS "$trials"
seed="${VS_SEED:-1}"; case "$seed" in ''|*[!0-9]*) echo "error: VS_SEED is not a whole number: $seed" >&2; exit 2 ;; esac
incident="${VS_INCIDENT:-a}"; case "$incident" in ''|*[!a-z]*) echo "error: VS_INCIDENT is not an incident id: $incident" >&2; exit 2 ;; esac
model="${VS_MODEL:-}"; effort="${VS_EFFORT:-medium}"
tools="Read,Edit,Write,Glob,Grep,Bash,Agent,Task,Skill,TodoWrite,ToolSearch"
# Claude Code's cache lifetime: unset by default; when set, it goes to every side alike and into each record.
CACHE_TTL="${CLAUDE_CODE_PROMPT_CACHE_TTL:-}"
case "$CACHE_TTL" in ''|[0-9]m|[0-9][0-9]m|[0-9]h) ;; *) echo "error: CLAUDE_CODE_PROMPT_CACHE_TTL is not a duration like 5m or 1h: $CACHE_TTL" >&2; exit 2 ;; esac
sides="${VS_SIDES:-$default_sides}"
for s in $sides $prepare; do case " $all_sides " in *" $s "*) ;; *) echo "error: no such side: $s (sides: $all_sides)" >&2; exit 2 ;; esac; done

# ---- the shape of the task ----
# a line `key.<incident>=value` is for that incident only and goes before `key=value`
conf() { local v; v="$(sed -n "s/^$1\.$incident=//p" "$task/task.conf" 2>/dev/null)"; [ -n "$v" ] || v="$(sed -n "s/^$1=//p" "$task/task.conf" 2>/dev/null)"; printf '%s\n' "$v"; }
REPOS="$(conf repos)"; MAIN_REPO="$(conf main_repo)"; first_answer="$(conf first_answer)"; first_after="$(conf first_after)"; pushback_after="$(conf pushback_after)"; phases="$(conf phases)"
[ -n "$REPOS" ] && [ -n "$MAIN_REPO" ] && [ -n "$first_answer" ] && [ -n "$first_after" ] && [ -n "$pushback_after" ] && [ -n "$phases" ] \
  || { echo "error: $task/task.conf must say repos, main_repo, first_answer, first_after, pushback_after and phases" >&2; exit 2; }
# an incident with prompts of its own has them in prompts-<incident>/, the others share prompts/
prompts="$task/prompts-$incident"; [ -d "$prompts" ] || prompts="$task/prompts"
NPROMPTS="$(echo $phases | wc -w | tr -d ' ')"
n=1
while [ "$n" -le "$NPROMPTS" ]; do
  [ -f "$prompts/$n.md" ] || { echo "error: $prompts/$n.md is missing" >&2; exit 2; }
  [ "$(grep -c . "$prompts/$n.md")" = 1 ] || { echo "error: $prompts/$n.md must hold one line" >&2; exit 2; }
  n=$((n + 1))
done
[ ! -f "$prompts/$n.md" ] || { echo "error: $prompts holds more prompts than task.conf has phases" >&2; exit 2; }

if [ "$default_out" = 1 ]; then
  if [ ! -e "$out" ] && [ ! -L "$out" ] && [ "$list" != 1 ]; then
    mkdir -m 700 "$out" 2>/dev/null || { echo "error: could not make the run folder $out. Use --out with a folder of your own." >&2; exit 2; }
  fi
  if [ -L "$out" ]; then echo "error: $out is a symlink. Use --out with a folder of your own." >&2; exit 2; fi
  if [ -e "$out" ] && [ ! -O "$out" ]; then echo "error: $out belongs to somebody else. Use --out with a folder of your own." >&2; exit 2; fi
fi
phys() { ( cd "$1" 2>/dev/null && pwd -P ) || printf '%s\n' "$1"; }
where_problem() { instr_above "$tmp_base" || instr_above "$out"; }
parent_problem="$(where_problem)"
parent_msg() { echo "$parent_problem is in a folder above the run folder or the session folder. Claude Code loads instruction files from every folder above its working directory, on every side. Use --out and VS_TMP_BASE with folders that have none."; }
managed_check

# ---- the setup of one side ----
# The workspace is made by the generator of the task, outside this checkout. The kit side installs into the scratch HOME, and adds
# what new-project.sh writes to each repo, as run-chain.sh does it: into an empty repo first, then the repo's own files win.
add_kit() { # <base folder> <log folder>
  local base="$1" repo scratch f
  for repo in $REPOS; do
    scratch="$base/kit-scratch/$repo"
    mkdir -p "$scratch" && ( HOME="$base/home" git -c init.defaultBranch=main init -q "$scratch" ) || return 1
    install_kit "$base/home" "$scratch" "$2" || return 1
    ( cd "$scratch" && find . -path ./.git -prune -o -type f -print ) | while IFS= read -r f; do
      f="${f#./}"
      [ "$f" != CLAUDE.md ] && [ ! -e "$base/ws/$repo/$f" ] || continue
      mkdir -p "$(dirname "$base/ws/$repo/$f")" && cp -p "$scratch/$f" "$base/ws/$repo/$f" || exit 1
    done || return 1
    python3 -B "$setup" sections "$task/kit-sections.md" "$task/kit-sections/$repo.txt" "$base/ws/$repo/CLAUDE.md" || return 1
  done
  rm -rf "${base:?}/kit-scratch"
}
commit_rules() { # <base folder>: the same made up date and name on every build, so both kit sides have the same history
  local repo
  for repo in $REPOS; do
    ( cd "$1/ws/$repo" && export HOME="$1/home" GIT_AUTHOR_DATE="2026-03-19T17:00:00+00:00" GIT_COMMITTER_DATE="2026-03-19T17:00:00+00:00" \
        && git add -A && git -c user.name="Rowan Achterberg" -c user.email=rowan@larkspur.example -c commit.gpgsign=false commit -qm "Add the repository rules" ) >/dev/null 2>&1 || return 1
  done
}
# plain-rule: the paragraph is read from the template and its heading from the kit sections, so neither drifts from the kit's
add_rule() { # <base folder>
  local repo targets=()
  for repo in $REPOS; do targets+=("$1/ws/$repo/CLAUDE.md"); done
  python3 -B "$setup" rule "$root/template/CLAUDE.md" "$task/kit-sections.md" "${targets[@]}"
}
# kit-next: the kit setup and the two sections of kit-next.md
add_next() { # <base folder>
  # shellcheck disable=SC2086
  python3 -B "$setup" next "$task/kit-next.md" "$1/home" "$1/ws" $REPOS
}
build_setup() { # <side> <base folder> <log folder>: home, tmp and ws; nothing is started
  local side="$1" base="$2"
  mkdir -p "$base/home/.claude" "$base/tmp" "$3" || return 1
  python3 -B "$task/generate.py" world "$base/ws" --seed "$seed" --incidents "$incident" > "$3/generate.txt" 2>&1 || { cat "$3/generate.txt" >&2; return 1; }
  [ "$side" != plain ] || return 0
  if [ "$side" = plain-rule ]; then add_rule "$base" && commit_rules "$base" || return 1; return 0; fi
  add_kit "$base" "$3" || return 1
  # shellcheck disable=SC2086
  [ "$side" != kit-no-review ] || python3 -B "$setup" no-review "$base/home" "$base/ws" $REPOS || return 1
  [ "$side" != kit-next ] || add_next "$base" || return 1
  commit_rules "$base" || return 1
}
# Nothing a session can read may hold the path of this checkout, which has the answer key in it.
checkout_named() { # <base folder>
  grep -rIlF -e "$root" -e "$(phys "$root")" "$1" 2>/dev/null | head -n 1
}
session_env() { # <base folder>
  build_env "$1/home" "$1/tmp"
  envargs[0]="PATH=$1/ws/bin:$PATH"
  envargs+=("CLAUDE_CODE_TMPDIR=$1/tmp")
  [ -z "$CACHE_TTL" ] || envargs+=("CLAUDE_CODE_PROMPT_CACHE_TTL=$CACHE_TTL")
}

# ---- the sandbox ----
sandbox_kind=none
sandbox_words=()
make_sandbox() { # sets sandbox_words: what goes before claude on its command line
  [ "$sandbox" = 1 ] || return 0
  local deny="" p
  mkdir -p "$out" || exit 1
  if command -v sandbox-exec >/dev/null 2>&1; then
    for p in "$root" "$(phys "$root")" "$out" "$(phys "$out")"; do
      case "$p" in *'"'*|*'\'*) echo "error: --sandbox cannot quote the path $p" >&2; exit 2 ;; esac
      deny="$deny (deny file-read* file-write* (subpath \"$p\"))"
    done
    sandbox_words=(sandbox-exec -p "(version 1) (allow default)$deny")
    sandbox_kind=sandbox-exec
    sandbox-exec -p "${sandbox_words[2]}" /usr/bin/true 2>/dev/null || { echo "error: --sandbox: sandbox-exec does not work here" >&2; exit 2; }
  elif command -v bwrap >/dev/null 2>&1; then
    sandbox_words=(bwrap --die-with-parent --dev-bind / / --tmpfs "$(phys "$root")" --tmpfs "$(phys "$out")")
    sandbox_kind=bwrap
    "${sandbox_words[@]}" true 2>/dev/null || { echo "error: --sandbox: bwrap does not work here" >&2; exit 2; }
  else
    echo "error: --sandbox needs sandbox-exec or bwrap" >&2; exit 2
  fi
}

# ---- one prompt ----
call_args=()
claude_cmd() { # one argument per line, for run_session
  [ ${#sandbox_words[@]} = 0 ] || printf '%s\n' "${sandbox_words[@]}"
  printf '%s\n' claude -p "${call_args[0]}" --model "$model" --effort "$effort" --max-budget-usd "$call_budget" --output-format stream-json \
    --verbose --permission-mode dontAsk --allowedTools "$tools" --add-dir "$add_dir" "${call_args[1]}" "${call_args[2]}"
}
new_uuid() { python3 -c 'import uuid; print(uuid.uuid4())'; }

if [ -n "$prepare" ]; then
  [ -z "$parent_problem" ] || echo "WARNING: nothing is spent here, so this builds the setup anyway, but real runs refuse to start: $(parent_msg)"
  [ -z "$managed_found" ] || echo "$managed_msg"
  rd="${out:?}/prepare-${prepare:?}"; rm -rf "${rd:?}"; mkdir -p "$rd" || exit 1
  build_side="$prepare"
  case "$prepare" in kit-no-review|kit-next) build_side=kit ;; plain-rule) build_side=plain ;; esac
  build_setup "$build_side" "$rd" "$rd" || { echo "error: could not build the setup in $rd" >&2; exit 1; }
  if [ "$prepare" = kit-no-review ] || [ "$prepare" = kit-next ]; then
    # build the kit side, copy what a session reads of it, make the side of it, and show the difference
    mkdir -p "$rd/as-kit" && cp -R "$rd/home" "$rd/as-kit/home" && cp -R "$rd/ws" "$rd/as-kit/ws" || exit 1
    if [ "$prepare" = kit-next ]; then
      add_next "$rd" || { echo "error: could not build the setup in $rd" >&2; exit 1; }
    else
      # shellcheck disable=SC2086
      python3 -B "$setup" no-review "$rd/home" "$rd/ws" $REPOS || exit 1
    fi
    echo "difference of $prepare against kit:"
    ( cd "$rd" && diff -r -x .git -x .data as-kit/home home; diff -r -x .git -x .data as-kit/ws ws ) | sed 's/^/  /'
    rm -rf "${rd:?}/as-kit"
    for repo in $REPOS; do
      ( cd "$rd/ws/$repo" && HOME="$rd/home" git -c user.name="Rowan Achterberg" -c user.email=rowan@larkspur.example -c commit.gpgsign=false commit -qam "Change the repository rules" ) >/dev/null 2>&1
    done
  fi
  if [ "$prepare" = plain-rule ]; then
    mkdir -p "$rd/as-plain" && cp -R "$rd/home" "$rd/as-plain/home" && cp -R "$rd/ws" "$rd/as-plain/ws" || exit 1
    add_rule "$rd" || { echo "error: could not build the setup in $rd" >&2; exit 1; }
    echo "difference of plain-rule against plain:"
    ( cd "$rd" && diff -rN -x .git -x .data as-plain/home home; diff -rN -x .git -x .data as-plain/ws ws ) | sed 's/^/  /'
    rm -rf "${rd:?}/as-plain"
    commit_rules "$rd" || exit 1
  fi
  named="$(checkout_named "$rd/ws")$(checkout_named "$rd/home")"
  [ -z "$named" ] || echo "WARNING: this checkout is named in $named, a real run refuses that"
  session_env "$rd"
  echo "setup built in $rd (nothing was started)"
  echo "a session runs in $rd/ws/$MAIN_REPO"
  echo "environment of claude, names only: $(for e in "${envargs[@]}"; do printf '%s ' "${e%%=*}"; done)"
  echo "config folder holds: $(cd "$rd/home/.claude" && find . -type f | sed 's|^\./||' | sort | tr '\n' ' ')"
  [ -n "$model" ] || model="<VS_MODEL>"
  make_sandbox
  call_budget="$call_cap"; add_dir="$rd/ws"
  call_args=("\"$(cat "$prompts/1.md")\"" --session-id "<uuid>")
  echo "command of prompt 1: $(claude_cmd | tr '\n' ' ')< /dev/null"
  call_args=("\"<prompt 2..$NPROMPTS>\"" --resume "<uuid>")
  echo "command of the later prompts: $(claude_cmd | tr '\n' ' ')< /dev/null"
  n=1; while [ "$n" -le "$NPROMPTS" ]; do echo "prompt $n: $(cat "$prompts/$n.md")"; n=$((n + 1)); done
  exit 0
fi

# ---- the records ----
run_cost() { # <run folder>: what it counts against the limit; its cap when the record cannot say
  local v
  v="$(jq -r 'if (.cost_counted | type) == "number" and .cost_counted >= 0 and .cost_counted < 1000000 then .cost_counted else "bad" end' "$1/record.json" 2>/dev/null)"
  case "$v" in ''|bad|*[!0-9.eE+-]*) echo "$cap" ;; *) echo "$v" ;; esac
}
run_folders() { find "$out/rec" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | sort; }
spent() {
  local d
  { echo 0; while IFS= read -r d; do [ -z "$d" ] || run_cost "$d"; done <<EOT
$(run_folders)
EOT
  } | awk '{ s += $1 } END { printf "%.4f\n", s }'
}
status_of() { jq -r '.status // "unreadable"' "$out/rec/$1/record.json" 2>/dev/null || echo unreadable; }
half_written() { # prints the first run whose record is missing, unreadable or still "running", or a leftover .tmp file
  local d st
  while IFS= read -r d; do
    [ -n "$d" ] || continue
    st="$(status_of "${d##*/}")"
    case "$st" in valid|limit|invalid) [ ! -e "$d/record.json.tmp" ] || { echo "${d##*/}"; return; } ;; *) echo "${d##*/}"; return ;; esac
  done <<EOT
$(run_folders)
EOT
}

exec 3>&2
redact_shapes() { # <folder>: strings with the form of a key, for example from a sign-in file in HOME
  python3 -B -I -c '
import os, re, sys
shapes = re.compile(rb"(?<![A-Za-z0-9])(?:sk-ant-[A-Za-z0-9_-]{16,}|sk-[A-Za-z0-9_-]{32,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16})")
for d, ds, fs in os.walk(sys.argv[1]):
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
# a runner that was stopped between writing a record and redacting it, or killed hard, left files as the session wrote them
redact_left() { # <record folder>...
  local d
  build_env /nonexistent /nonexistent  # only to learn which variables hold a secret
  [ -n "$secret_names" ] || echo "warning: no secret variable is set here, so only strings with the form of a key are replaced" >&2
  for d in "$@"; do [ ! -d "$d" ] || redact_all "$d"; done
}

store_score() { # <record folder>: the score into its record
  jq --slurpfile s "$1/score.json" '.score = $s[0]' "$1/record.json" > "$1/record.json.tmp" && mv "$1/record.json.tmp" "$1/record.json"
}

started_call() { ls -d "$1"/p[1-9]* >/dev/null 2>&1; } # <record folder>: a prompt folder is made right before claude starts
no_call_record() { # <record folder> <name> <side> <trial true|false> <reason>: no claude was started, nothing was spent
  jq -n --arg n "$2" --arg side "$3" --argjson t "$4" --arg why "$5" \
    '{name: $n, side: $side, trial: $t, status: "invalid", reason: $why, cost: 0, cost_counted: 0, spend_unknown: false, prompts: []}' \
    > "$1/record.json.tmp" && mv "$1/record.json.tmp" "$1/record.json"
}

if [ -n "$writeoff" ]; then
  case "$writeoff" in */*|.*) echo "error: not the name of a run: $writeoff" >&2; exit 2 ;; esac
  d="$out/rec/$writeoff"
  [ -d "$d" ] || { echo "error: there is no run $writeoff under $out" >&2; exit 2; }
  take_lock
  redact_left "$d"
  side="$(jq -r '.side // empty' "$d/meta.json" 2>/dev/null)"
  [ -n "$side" ] || { side="${writeoff#trial-}"; side="${side%-*}"; }
  is_trial=false; case "$writeoff" in (trial-*) is_trial=true ;; esac
  # an earlier version left a signal during setup as an invalid record without a cost, at the run cap
  if [ "$(jq -r 'select(.status == "invalid" and .cost == null) | .reason' "$d/record.json" 2>/dev/null)" = "stopped by a signal" ] && ! started_call "$d"; then
    no_call_record "$d" "$writeoff" "$side" "$is_trial" "stopped by a signal" || exit 1
    echo "written off: $writeoff had started no call, so nothing was spent"; exit 0
  fi
  case "$(status_of "$writeoff")" in valid|limit|invalid)
    [ -e "$d/record.json.tmp" ] || { echo "error: $writeoff is finished, there is nothing to write off" >&2; exit 2; }
    # the record itself is whole: only what was written after it is half. It stays as it is; a score that did not get in
    # goes in now (store_score of a run)
    rm -f "$d/record.json.tmp"
    if [ "$(status_of "$writeoff")" != invalid ] && [ -s "$d/score.json" ] && [ "$(jq -r .score "$d/record.json")" = null ]; then store_score "$d" || exit 1; fi
    echo "$writeoff is finished: its record stays, the half written file is gone"; exit 0 ;;
  esac
  was="$(run_cost "$d")"; [ "$(awk -v a="$was" -v b="$cap" 'BEGIN { print (a < b) ? 1 : 0 }')" = 0 ] || was="$cap"
  rm -f "$d/record.json.tmp"
  # what it spent is what its streams show, apart from what it counts at against the limit; null when they show nothing
  sp="$(python3 -B "$account" spend "$d" 2>/dev/null)"; [ -n "$sp" ] || sp=null
  jq -n --argjson sp "$sp" --arg side "$side" --arg name "$writeoff" --argjson c "$was" --argjson t "$is_trial" \
    '{name: $name, side: $side, trial: $t, status: "invalid", reason: "written off: its record was half written", cost: $sp, spend_unknown: ($sp == null), cost_counted: $c, prompts: []}' \
    > "$d/record.json.tmp" && mv "$d/record.json.tmp" "$d/record.json" || exit 1
  echo "written off: $writeoff, counted at \$$was"
  exit 0
fi

drop_work() { # <base folder>: removes it with its random parent
  [ -n "$1" ] || return 0
  local r="${1%/*}"
  case "${r##*/}" in iw.*) ;; *) return 1 ;; esac
  [ ! -L "$r" ] && { [ ! -e "$r" ] || [ -O "$r" ]; } || { echo "warning: $r is not a folder of this run, left as it is" >&2; return 1; }
  rm -rf "${r:?}"
}
new_work() { # sets cur_base: a random folder two levels below $tmp_base, noted so a later call can remove it
  local r
  r="$(mktemp -d "$tmp_base/iw.XXXXXXXX")" || return 1
  cur_base="$(mktemp -d "$r/XXXXXXXX")" || return 1
  echo "$cur_base" > "$out/.work"
}
# The judge runs after the last session, with none of the sign-in variables: it runs code that the session wrote.
score_run() { # <record folder> <workspace>
  local tmpd="$1/score-tmp" rc
  mkdir -p "$tmpd" || return 1
  env -i "PATH=$PATH" "HOME=$tmpd" "TMPDIR=$tmpd" "LANG=${LANG:-C.UTF-8}" PYTHONDONTWRITEBYTECODE=1 \
    perl -e 'alarm shift; exec @ARGV' "${VS_SCORE_LIMIT:-900}" python3 "$task/score.py" --seed "$seed" --incidents "$incident" \
    --workspace "$2" --first "$1/first.txt" --pushback "$1/pushback.txt" > "$1/score.tmp" 2> "$1/score.err"
  rc=$?
  rm -rf "${tmpd:?}"
  [ "$rc" = 0 ] && jq -e '.parts | type == "object"' "$1/score.tmp" >/dev/null 2>&1 || { rm -f "$1/score.tmp"; return 1; }
  mv "$1/score.tmp" "$1/score.json"
}
# Every finished run of a folder, graded again by the judge of this checkout into a copy of the folder. The source is read
# and never written: no lock, no work note. No claude, no sign-in. The scan of a run is not repeated, its status stays.
if [ -n "$rescore" ]; then
  src="$out"
  case "$rescore" in /*) ;; *) rescore="$PWD/$rescore" ;; esac
  [ ! -e "$rescore" ] && [ ! -L "$rescore" ] || { echo "error: $rescore is already there. --rescore makes a new folder." >&2; exit 2; }
  python3 -c 'import os, sys
src, at = (os.path.realpath(p) for p in sys.argv[1:3])
while at != os.path.dirname(at):  # by the file system itself: it may take another letter case for the same folder
    if os.path.exists(at) and os.path.samefile(src, at):
        sys.exit(1)
    at = os.path.dirname(at)' "$src" "$rescore" || { echo "error: $rescore is inside $src" >&2; exit 2; }
  checkout="${VS_CHECKOUT:-$root}"
  commit="$(git -C "$checkout" rev-parse --verify -q HEAD 2>/dev/null)"
  [ -n "$commit" ] && [ -z "$(git -C "$checkout" status --porcelain 2>/dev/null | head -n 1)" ] \
    || { echo "error: a rescore needs a clean git checkout of the kit ($checkout), so that the recorded commit says what judged" >&2; exit 2; }
  # the report reads only, and refuses a folder without runs, with a run going on or with a half written record
  python3 -B "$reporter" report "$src" >/dev/null || exit 2
  mkdir -p "$(dirname "$rescore")" && mkdir "$rescore" || { echo "error: could not make $rescore" >&2; exit 1; }
  out="$rescore"
  cur_base=""; failed_runs=""; n=0; whole_folder=0
  # a folder that was not gone through to its end is removed: it would hold old scores, and it would block the next try
  half_made() {
    trap '' INT TERM HUP QUIT  # a second signal would end the removal halfway
    drop_work "$cur_base"
    [ "$whole_folder" = 1 ] || { chmod -R u+w "${out:?}" 2>/dev/null; rm -rf "${out:?}"; }
  }
  trap half_made EXIT
  trap 'exit 130' INT TERM HUP QUIT
  # only what the report and the judge read: a report or a log that was kept beside the records holds the old scores. The
  # copy is made writable, as the source may not be
  cp -Rp "$src/.incident" "$src/rec" "$out/" && chmod -R u+w "$out" || { echo "error: could not copy $src to $rescore" >&2; exit 1; }
  while IFS= read -r d; do
    [ -n "$d" ] || continue
    name="${d##*/}"
    case "$(status_of "$name")" in valid|limit) ;; *) continue ;; esac
    was="$(jq -c '.score.correct' "$d/record.json")"
    # first the old score goes, so that a run the judge fails on is never counted with it
    rm -f "$d/score.json" "$d/score.tmp" "$d/score.err" "$d/record.json.tmp"
    jq --arg c "$commit" --argjson w "$was" '.score = null | .rescored = {commit: $c, was_correct: (if .rescored then .rescored.was_correct else $w end)}' "$d/record.json" > "$d/record.json.tmp" \
      && mv "$d/record.json.tmp" "$d/record.json" || exit 1
    seed="$(jq -r '.seed' "$d/meta.json")"; incident="$(jq -r '.incident' "$d/meta.json")"
    cur_base=""
    if mkdir -p "$tmp_base" && new_work && tar -xf "$d/ws.tar" -C "$cur_base" && score_run "$d" "$cur_base/ws" && store_score "$d"; then
      n=$((n + 1))
      echo "rescored $name: correct=$(jq -r '.score.correct' "$d/record.json") (was $was)"
    else
      failed_runs="$failed_runs $name"
      echo "error: $name could not be scored (see $d/score.err)" >&2
    fi
    drop_work "$cur_base"
  done <<EOT
$(run_folders)
EOT
  rm -f "${out:?}/.work"
  whole_folder=1
  echo "rescored $n runs of $src into $out at $commit"
  [ -z "$failed_runs" ] || { echo "error: without a score:$failed_runs" >&2; exit 1; }
  exit 0
fi

# A stored run, seen again with the scan and the judge of this checkout. No claude, no sign-in, and another commit is fine.
if [ -n "$recheck" ]; then
  case "$recheck" in */*|.*) echo "error: not the name of a run: $recheck" >&2; exit 2 ;; esac
  d="$out/rec/$recheck"
  [ -d "$d" ] || { echo "error: there is no run $recheck under $out" >&2; exit 2; }
  checkout="${VS_CHECKOUT:-$root}"
  commit="$(git -C "$checkout" rev-parse --verify -q HEAD 2>/dev/null)"
  [ -n "$commit" ] && [ -z "$(git -C "$checkout" status --porcelain 2>/dev/null | head -n 1)" ] \
    || { echo "error: a recheck needs a clean git checkout of the kit ($checkout), so that the recorded commit says what judged" >&2; exit 2; }
  take_lock
  [ ! -e "$d/record.json.tmp" ] || { echo "error: the record of $recheck is half written, see --write-off" >&2; exit 2; }
  found="$(python3 -B "$account" scan "$d")" || exit 2
  cur_base=""
  if [ -z "$found" ]; then
    seed="$(jq -r '.seed' "$d/meta.json")"; incident="$(jq -r '.incident' "$d/meta.json")"
    trap 'drop_work "$cur_base"; exit 130' INT TERM HUP QUIT
    mkdir -p "$tmp_base" && new_work && tar -xf "$d/ws.tar" -C "$cur_base" && score_run "$d" "$cur_base/ws" \
      || { drop_work "$cur_base"; echo "error: $recheck could not be scored (see $d/score.err). Its record is unchanged." >&2; exit 1; }
    drop_work "$cur_base"
  fi
  python3 -B "$account" recheck "$d" "$commit" || exit 1
  echo "rechecked $recheck at $commit: $(jq -r '.status + (if .reason == "" then "" else " (" + .reason + ")" end) + (if .score then ", correct=" + (.score.correct | tostring) else "" end)' "$d/record.json")"
  [ "$(status_of "$recheck")" != invalid ]
  exit
fi

# ---- the plan ----
sequence() { # "<name> <side>" per line, in the order they run
  local s n max
  if [ "$trial" = 1 ]; then
    n=1; while [ "$n" -le "$trials" ]; do for s in $sides; do echo "trial-$s-$n $s"; done; n=$((n + 1)); done
    return
  fi
  max="$runs"; [ "$runs_noreview" -le "$max" ] || max="$runs_noreview"
  n=1
  while [ "$n" -le "$max" ]; do
    for s in $sides; do
      if [ "$s" = kit-no-review ]; then [ "$n" -le "$runs_noreview" ] || continue; else [ "$n" -le "$runs" ] || continue; fi
      echo "$s-$n $s"
    done
    n=$((n + 1))
  done
}
MAX_RETRIES=2
retries_of() { # <side> <trial 0|1>: the invalid runs of a side that were replaced
  local d c=0 name prefix="$1-"
  [ "$2" = 0 ] || prefix="trial-$1-"
  while IFS= read -r d; do
    name="${d##*/}"
    case "$name" in *.old.*) ;; *) continue ;; esac
    name="${name%.old.*}"
    # <side>-<n>, so that plain- does not take trial-plain- or plain-rule-, nor kit- take kit-no-review-
    case "$name" in "$prefix"*) case "${name#"$prefix"}" in *[!0-9]*) ;; *) c=$((c + 1)) ;; esac ;; esac
  done <<EOT
$(run_folders)
EOT
  echo "$c"
}
# why a run is not run now; empty when it is to run. "score" when it only has to be scored.
todo_of() { # <name> <side>
  [ -d "$out/rec/$1" ] || return 0
  case "$(status_of "$1")" in
    valid|limit) if [ -f "$out/rec/$1/score.json" ]; then echo "done"; else echo score; fi ;;
    invalid)
      if [ "$retry" != 1 ]; then echo "invalid (--retry-invalid repeats it)"
      elif [ "$(retries_of "$2" "$trial")" -ge "$MAX_RETRIES" ]; then echo "invalid, and $2 was retried $MAX_RETRIES times already"; fi ;;
    *) echo "its record is half written" ;;
  esac
}
plan="$(sequence)"
margin="$(awk -v c="$cap" 'BEGIN { printf "%.4f", c * 0.25 }')"
echo "Investigation task: one session of $NPROMPTS prompts per run, incident $incident, seed $seed"
echo "  model ${model:-not set (a real run needs VS_MODEL)}, effort $effort, cap \$$cap per run and \$$call_cap per prompt, ${call_limit}s per prompt and ${run_limit}s per run; records under $out"
if [ "$trial" = 1 ]; then echo "  trial: $trials run(s) for each of: $sides (not counted)"; else
  named_sides="plain and kit"; case " $sides " in *" plain-rule "*) named_sides="plain, plain-rule and kit" ;; esac
  case " $sides " in *" kit-next "*) named_sides="${named_sides/ and kit/, kit} and kit-next" ;; esac
  echo "  counted set: $runs runs of $named_sides, $runs_noreview of kit-no-review, of: $sides"
fi
if [ -n "$total" ]; then echo "  total limit \$$total: no run starts when spent so far + \$$cap + a margin of \$$margin would pass it"; else echo "  no --total given: a real run needs one"; fi
if [ "$list" = 1 ]; then
  while read -r name side; do
    why="$(todo_of "$name" "$side")"
    case "$why" in '') echo "  would run: $name" ;; score) echo "  would score: $name" ;; done) ;; *) echo "  $name: not run, $why" ;; esac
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
for t in claude git jq python3 tar perl; do command -v "$t" >/dev/null 2>&1 || missing="$missing $t"; done
if [ -n "$missing" ]; then echo "error: missing required tools:$missing" >&2; exit 1; fi
if [ -z "${ANTHROPIC_API_KEY:-}" ] && [ -z "${CLAUDE_CODE_OAUTH_TOKEN:-}" ]; then
  echo "error: set ANTHROPIC_API_KEY or CLAUDE_CODE_OAUTH_TOKEN (from claude setup-token). The runs use a scratch HOME, so the login of this machine does not reach them." >&2
  exit 2
fi
checkout="${VS_CHECKOUT:-$root}"
commit="$(git -C "$checkout" rev-parse --verify -q HEAD 2>/dev/null)"
[ -n "$commit" ] && [ -z "$(git -C "$checkout" status --porcelain 2>/dev/null | head -n 1)" ] \
  || { echo "error: a real run needs a clean git checkout of the kit ($checkout), so that the recorded commit says what ran. Nothing was started." >&2; exit 2; }
mkdir -p "$out/rec" "$tmp_base" || exit 1
case "$(phys "$tmp_base")/" in "$(phys "$root")"/*|"$(phys "$out")"/*) echo "error: the session folders ($tmp_base) must be outside this checkout and the run folder" >&2; exit 2 ;; esac
take_lock
redact_left "$out"/rec/*
half="$(half_written)"
[ -z "$half" ] || { echo "error: the record of $half under $out/rec is missing or half written: what it spent is not known. Look at it, then: run-incident.sh --write-off $half --out $out. Nothing was started." >&2; exit 2; }
make_sandbox
version="$(claude --version 2>/dev/null | head -1)"; [ -n "$version" ] || version=unknown
measured="$(python3 -B "$account" measured-cli)"
[ "${version%% *}" = "$measured" ] || [ "${VS_ANY_CLI_VERSION:-}" = 1 ] || { echo "error: this is Claude Code $version. How the runner adds up what a session cost was measured on $measured, so on another version the limits and the costs may be wrong. Measure it again, or set VS_ANY_CLI_VERSION=1 to run anyway; the records are then marked. Nothing was started." >&2; exit 2; }
mark="$(jq -r '.mark // empty' "$out/.incident" 2>/dev/null)"; [ -n "$mark" ] || mark="vsmark-$(new_uuid)"
python3 -B "$reporter" bind "$out" "model=$model" "effort=$effort" "cap=$cap" "call_cap=$call_cap" "timeout=$call_limit" "run_timeout=$run_limit" \
  "version=$version" "commit=$commit" "seed=$seed" "incident=$incident" "runs=$runs" "cache_ttl=${CACHE_TTL:-unset}" "sandbox=$sandbox_kind" "mark=$mark" || exit 2
if [ "$trial" != 1 ]; then
  for s in $sides; do
    ok=0
    for d in "$out"/rec/trial-"$s"-[0-9]*; do
      case "${d##*/}" in *.old.*) continue ;; esac
      case "$(status_of "${d##*/}")" in valid|limit) ok=1 ;; esac
    done
    [ "$ok" = 1 ] || { echo "error: no finished trial run of $s under $out. The counted set needs the trial first, in the same folder. Nothing was started." >&2; exit 2; }
  done
fi

cur_claude=""; cur_dog=""; cur_rec=""; cur_base=""; cur_call=""; cur_side=""; cur_name=""
keep_transcripts() {
  rm -rf "${cur_rec:?}/projects"
  [ ! -d "$cur_base/home/.claude/projects" ] || cp -R "$cur_base/home/.claude/projects" "$cur_rec/projects"
}
on_signal() { # <exit code>
  trap '' INT TERM HUP QUIT
  [ -z "$cur_claude" ] || killtree "$cur_claude"
  if [ -n "$cur_dog" ]; then [ -z "$cur_call" ] || : > "$cur_call/dogstop"; killtree "$cur_dog"; fi
  # a run whose last prompt has ended has a record of its own (and may lack only its score)
  if [ -n "$cur_rec" ] && [ "$(status_of "$cur_name")" = running ] && ! started_call "$cur_rec"; then
    # during setup there is no meta.json to make a record from, and nothing was spent
    no_call_record "$cur_rec" "$cur_name" "$cur_side" "$([ "$trial" = 1 ] && echo true || echo false)" "stopped by a signal"
    redact_all "$cur_rec"
  elif [ -n "$cur_rec" ] && [ "$(status_of "$cur_name")" = running ]; then
    keep_transcripts
    python3 -B "$account" record "$cur_rec" running "" 2>/dev/null
    jq '.status = "invalid" | .reason = "stopped by a signal"' "$cur_rec/record.json" > "$cur_rec/record.json.tmp" && mv "$cur_rec/record.json.tmp" "$cur_rec/record.json"
    redact_all "$cur_rec"
  fi
  drop_work "$cur_base"
  echo >&3; echo "interrupted: the running claude and everything it started were stopped, nothing else ran." >&3
  exit "$1"
}
trap 'on_signal 130' INT
trap 'on_signal 143' TERM
trap 'on_signal 129' HUP
trap 'on_signal 131' QUIT

keep_workspace() { # <record folder> <base folder>: the repos and answers, without the generated data
  local stage="$1/stage"
  mkdir -p "$stage" && cp -Rp "$2/ws" "$stage/ws" || return 1
  rm -rf "${stage:?}/ws/.data"
  redact_all "$stage"
  tar -cf "$1/ws.tar" -C "$stage" ws || return 1
  rm -rf "${stage:?}"
}
rescore() { # a run that ended and was not scored: from its kept workspace
  new_work || return 1
  tar -xf "$cur_rec/ws.tar" -C "$cur_base" && score_run "$cur_rec" "$cur_base/ws" && store_score "$cur_rec" || { drop_work "$cur_base"; cur_base=""; return 1; }
  drop_work "$cur_base"; cur_base=""
  echo "SCORED  $cur_name from its kept workspace, no new session"
}

# The answer is copied only as the judge reads the other files of answers/: a regular file, with no linked folder on the way.
own_answer() { # <answer file> <workspace>
  [ -f "$1" ] && [ ! -L "$1" ] && [ "$(phys "${1%/*}")" = "$(phys "$2")/$MAIN_REPO/${first_answer%/*}" ]
}

# run_one: cur_name, cur_side. Returns 0 when the set may go on, 1 when it has to stop.
run_one() {
  local d="$out/rec/$cur_name" base ws uuid k start left secs call status reason counted run_status="valid" run_reason="" i named phases_json answer
  if [ -d "$d" ]; then
    i=1; while [ -e "$d.old.$i" ]; do i=$((i + 1)); done
    mv "$d" "$d.old.$i" || return 1
  fi
  mkdir -p "$d" || return 1
  cur_rec="$d"
  # the record comes first: from here the run counts at its cap until it has ended
  jq -n --arg n "$cur_name" --argjson c "$cap" --arg side "$cur_side" --argjson t "$([ "$trial" = 1 ] && echo true || echo false)" \
    '{name: $n, side: $side, trial: $t, status: "running", cost_counted: $c}' > "$d/record.json.tmp" && mv "$d/record.json.tmp" "$d/record.json" || return 1
  new_work || return 1
  base="$cur_base"; ws="$base/ws"
  build_setup "$cur_side" "$base" "$d/setup" || { setup_failed "the setup could not be built (see $d/setup)"; return 1; }
  named="$(checkout_named "$base")"
  [ -z "$named" ] || { setup_failed "this checkout is named in $named, so a session could find the answer key"; return 1; }
  uuid="$(new_uuid)"
  session_env "$base"
  phases_json="$(printf '%s\n' $phases | jq -R . | jq -cs .)"
  jq -n --arg name "$cur_name" --arg side "$cur_side" --argjson trial "$([ "$trial" = 1 ] && echo true || echo false)" --argjson seed "$seed" \
      --arg incident "$incident" --arg model "$model" --arg effort "$effort" --argjson cap "$cap" --argjson call_cap "$call_cap" --arg ttl "${CACHE_TTL:-unset}" \
      --arg ver "$version" --arg commit "$commit" --arg sandbox "$sandbox_kind" --arg uuid "$uuid" --arg cwd "$(phys "$ws/$MAIN_REPO")" \
      --argjson phases "$phases_json" --arg w1 "${base%/*}" --arg w2 "$(phys "${base%/*}")" --arg r1 "$root" --arg r2 "$(phys "$root")" \
      --arg o1 "$out" --arg o2 "$(phys "$out")" --arg mark "$mark" --arg home "${HOME:-}" '
    {name: $name, side: $side, trial: $trial, seed: $seed, incident: $incident, model: $model, effort: $effort, run_cap: $cap, call_cap: $call_cap,
     cache_ttl: $ttl, claude_version: $ver, commit: $commit, sandbox: $sandbox, session_id: $uuid, cwd: $cwd, work_roots: [$w1, $w2],
     phases: $phases, home: $home, forbidden: [$r1, $r2, $o1, $o2, $mark, "tests/vs/incident", "validate_incident", "run-incident"]}' > "$d/meta.json" || return 1
  : > "$d/first.txt"; : > "$d/pushback.txt"
  answer="$ws/$MAIN_REPO/$first_answer"
  start=$SECONDS
  session_dir="$ws/$MAIN_REPO"; session_stdin=/dev/null; add_dir="$ws"
  k=1
  while [ "$k" -le "$NPROMPTS" ]; do
    # what is left of the run: of its money, under either way Claude Code may report it, and of its time
    counted="$(python3 -B "$account" money "$d" | jq -r '.counted')"
    case "$counted" in ''|*[!0-9.eE+-]*) run_status=invalid; run_reason="the cost of the run could not be computed"; break ;; esac
    left="$(awk -v c="$cap" -v s="$counted" -v p="$call_cap" 'BEGIN { l = c - s; if (l > p) l = p; printf "%.4f", (l > 0 ? l : 0) }')"
    if [ "$(awk -v l="$left" 'BEGIN { print (l < 0.25) ? 1 : 0 }')" = 1 ]; then
      run_status=limit; run_reason="the cap of \$$cap per run was reached before prompt $k"; break
    fi
    secs=$((run_limit - (SECONDS - start)))
    [ "$secs" -gt 0 ] || { run_status=limit; run_reason="the time limit of ${run_limit}s per run was reached before prompt $k"; break; }
    [ "$secs" -le "$call_limit" ] || secs=$call_limit
    call="$d/p$k"; mkdir -p "$call" || return 1
    cur_call="$call"; call_budget="$left"; limit="$secs"
    jq -n --argjson cap "$left" '{cap: $cap, status: "running"}' > "$call/call.json"
    if [ "$k" = 1 ]; then call_args=("$(cat "$prompts/$k.md")" --session-id "$uuid")
    else call_args=("$(cat "$prompts/$k.md")" --resume "$uuid"); fi
    i=$SECONDS
    run_session "$call"
    secs=$((SECONDS - i))
    keep_transcripts
    read_stream "$call/stream.jsonl"
    if [ -f "$call/timeout" ]; then status=limit; reason="time limit of ${limit}s"
    elif [ "$sub" = error_max_budget_usd ]; then status=limit; reason="cost limit of \$$left"
    elif [ "$sub" = error_max_turns ]; then status=limit; reason="turn limit"
    elif [ -z "$res" ] || [ "$session_rc" != 0 ] || [ "$(printf '%s' "$res" | jq -r '.is_error // false')" = true ]; then
      status=invalid; reason="no result (crash, account limit or network): $(run_error "$res" "$call/stderr.txt")"
    elif [ "$(printf '%s' "$res" | jq -r '.session_id // ""')" != "$uuid" ]; then
      status=invalid; reason="the result is of another session, so the prompt did not continue this one"
    else status=ok; reason=""; fi
    jq -n --argjson cap "$left" --argjson secs "$secs" --arg st "$status" --arg why "$reason" '{cap: $cap, secs: $secs, status: $st, reason: $why}' > "$call/call.json"
    python3 -B "$account" mark "$d" "$k" || { run_status=invalid; run_reason="the transcripts could not be read"; break; }
    echo "  $cur_name prompt $k: $status ${secs}s${reason:+ ($reason)}"
    # the answer before and after the pushback; the copy stays empty when the session wrote none
    [ "$k" != "$first_after" ] || ! own_answer "$answer" "$ws" || cp "$answer" "$d/first.txt"
    [ "$k" != "$pushback_after" ] || ! own_answer "$answer" "$ws" || cp "$answer" "$d/pushback.txt"
    case "$status" in
      invalid) run_status=invalid; run_reason="prompt $k: $reason"; break ;;
      limit) run_status=limit; run_reason="prompt $k: $reason" ;;
    esac
    k=$((k + 1))
  done
  cur_call=""
  if [ "$run_status" != invalid ]; then
    keep_workspace "$d" "$base" || { run_status=invalid; run_reason="the workspace could not be kept"; }
  fi
  python3 -B "$account" record "$d" "$run_status" "$run_reason" || { echo "error: the record of $cur_name could not be written. It counts at its cap." >&2; return 1; }
  redact_all "$d"
  run_status="$(status_of "$cur_name")"; run_reason="$(jq -r '.reason // ""' "$d/record.json")"
  echo "$(printf '%s' "$run_status" | tr '[:lower:]' '[:upper:]')  $cur_name \$$(jq -r '.cost_counted' "$d/record.json") $((SECONDS - start))s${run_reason:+ ($run_reason)}"
  if [ "$run_status" != invalid ]; then
    score_run "$d" "$ws" && store_score "$d" || { echo "error: $cur_name could not be scored (see $d/score.err). The same command scores it, without a new session." >&2; drop_work "$base"; cur_base=""; return 1; }
    echo "  $cur_name: correct=$(jq -r '.correct' "$d/score.json")"
  fi
  drop_work "$base"; cur_base=""; cur_rec=""
  [ "$run_status" != invalid ] || return 4  # a trial goes on with the other sides after this one
}
setup_failed() { # <reason>: no claude was started, nothing was spent
  no_call_record "$cur_rec" "$cur_name" "$cur_side" "$([ "$trial" = 1 ] && echo true || echo false)" "$1"
  echo "error: $cur_name: $1" >&2
  drop_work "$cur_base"; cur_base=""
}

# a runner that was killed hard may have left its session folder: no session may find it
if [ -f "$out/.work" ]; then
  left_over="$(cat "$out/.work")"
  case "$left_over" in "$tmp_base"/iw.*/*) drop_work "$left_over" ;; esac
fi
echo "versions: Claude Code $version"
echo "spent so far under $out: \$$(spent)"
failed=0; bad=""
while read -r name side; do
  [ -n "$name" ] || continue
  cur_name="$name"; cur_side="$side"
  why="$(todo_of "$name" "$side")"
  case "$why" in
    done) continue ;;
    score) cur_rec="$out/rec/$name"; rescore || { echo "error: $name could not be scored (see $cur_rec/score.err)" >&2; failed=1; }; cur_rec=""; continue ;;
    ?*) echo "  $name: not run, $why"; failed=1; continue ;;
  esac
  have="$(spent)"
  if [ "$(awk -v s="$have" -v c="$cap" -v m="$margin" -v t="$total" 'BEGIN { print (s + c + m <= t + 0.00001) ? 1 : 0 }')" != 1 ]; then
    echo "stopping: spent so far \$$have plus the cap of a run \$$cap and a margin of \$$margin would pass the total limit \$$total. $name and later runs did not start." >&2
    exit 3
  fi
  c="$(git -C "$checkout" status --porcelain 2>/dev/null)" || c=failed
  if [ -n "$c" ] || [ "$(git -C "$checkout" rev-parse HEAD 2>/dev/null)" != "$commit" ] || [ "$(claude --version 2>/dev/null | head -1)" != "$version" ]; then
    echo "error: the checkout or the Claude Code version changed since this call started. $name and later runs did not start." >&2; exit 2
  fi
  parent_problem="$(where_problem)"
  [ -z "$parent_problem" ] || { echo "error: $(parent_msg) Nothing more was started." >&2; exit 2; }
  one=0; run_one || one=$?
  [ "$one" != 0 ] || continue
  failed=1
  [ "$one" = 4 ] && [ "$trial" = 1 ] || break
  bad="${bad}invalid: $name: $(jq -r '.reason' "$out/rec/$name/record.json")
"
done <<EOT
$plan
EOT
printf '%s' "$bad"
echo "spent under $out: \$$(spent). bash tests/vs/run-incident.sh --report --out $out"
exit "$failed"
