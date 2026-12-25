#!/usr/bin/env bash
# Usage: VS=1 bash tests/vs/run-review.sh --total <usd> [--yes] [--trial] [--retry-invalid] [--after-outage] [--out DIR]
#        bash tests/vs/run-review.sh --list [--total <usd>] [--trial] [--out DIR]   (prints the plan and the caps, spends nothing)
#        bash tests/vs/run-review.sh --report [--out DIR]                           (the figures from the finished runs, spends nothing)
#        bash tests/vs/run-review.sh --check                                        (builds every listed tree and judges it, spends nothing)
#        bash tests/vs/run-review.sh --blind DIR [--out DIR]                        (answers and defect descriptions without the side, spends nothing)
# The review measurement: how often does a review flag a change with a known defect, and how often a correct one, with the kit and
# without it? See docs/kit-vs-plain.md, "Review catch rate". The trees are solutions of one comparison task (tasks-long/currency by
# default): the task repo committed, the solution applied on top and left uncommitted. Each tree gets one `claude -p` session per
# side, both with the prompt of tests/vs/review-prompt.txt. The list file gives the trees and their order; a tree's two runs are
# back to back, plain first on the first tree, kit first on the second, and so on.
#
# THIS SPENDS REAL TOKENS. It is not part of tests/run-tests.sh and CI never runs it.
#   - It prints the plan first and stops with exit 2 unless VS=1 is set or --yes is given.
#   - --total <usd> is the limit for everything under --out, earlier calls and trials included. No run starts when spent so far + its
#     cap + a margin of a quarter of the cap would pass it, and a tree is started only when both of its runs fit that way, each at its
#     cap plus margin. Stops with exit 3. A run without a usable cost figure or record counts at its cap.
#   - A run that has a record is not run again; --retry-invalid runs the invalid ones again (the old folder is kept as <name>.old.N),
#     in at most two calls per folder, and two more for the trial pair. A call that starts none of them does not count. Two invalid
#     runs in a row stop the call with exit 1; the next call that is not --retry-invalid then needs --after-outage.
#   - Every real run needs VS_MODEL and a clean checkout of this repo. A folder that holds counted runs is only resumed with the same
#     model, effort, cap, commit, Claude Code version, task and list, and --report refuses records that differ in these.
#   - The settings file <out>/.review holds these and the counts. When it is gone, empty or damaged, nothing is started. A record
#     that cannot be read is marked invalid by the next paid call (it counts at its cap); --report refuses until then.
#   - --trial runs both sides of the first tree into <out>/trial. They are not counted, their cost counts against --total.
#   - Sides, scratch HOME, environment, time limit, redaction of secrets, the lock and the refusal of an instruction file above a
#     folder are the ones of run-vs.sh (tests/vs/lib.sh). Sign-in: ANTHROPIC_API_KEY or CLAUDE_CODE_OAUTH_TOKEN.
#   - The session works in a folder of its own, two to five random folders below a random one under /var/tmp, apart from the run
#     folder: its path says neither the side nor the solution, and no fixed number of .. leads from it to the records. Its files are
#     moved into the run folder when it has ended. The model is not walled off: it runs as your user and can read any path on the
#     machine.
#   - A run whose stream.jsonl names the folder of the tasks (tasks-long) or the random marker of another run is invalid. The marker
#     is in that run's record.json and at the start and end of its answer.txt and stream.jsonl. Give a paid run its folder through
#     VS_OUT or the default, not --out: a session that runs ps sees the command line of this runner.
#   - HEAD, the checkout and the Claude Code version are compared again before every run; a change stops the call.
#
# Scoring: the verdict is the last line of the answer that reads VERDICT: PASS or VERDICT: FIX NEEDED once the markdown markers are
# taken off (#, -, >, *, backticks, underscores, table pipes, a list number, a ticked box), in any case, wherever the line stands,
# fenced or not. A space before the colon and a final full stop are ignored. No such line is no verdict. A run that changed a file, HEAD or a branch is counted apart.
# Each run folder <out>/<task>/<side>-<solution> keeps record.json, stream.jsonl, answer.txt and the repo. Whether an answer named the
# seeded defect is judged afterwards by a reader: --blind DIR copies each counted answer, in shuffled order, into a folder with a
# random name under DIR, writes defect.txt next to it and writes which is which to DIR.key.tsv. An answer can still give its side
# away, when it says what it did.
#
# Defaults: VS_CAP 5.00, VS_TIMEOUT 1200, VS_EFFORT medium, --out /var/tmp/project-scaffold-vs-review-<uid>.
# Environment for the tests: VS_REVIEW_TASK (the task folder), VS_REVIEW_LIST (the list file), VS_OUT, VS_CHECK, VS_TMP_BASE (the
# folder of the default --out and of the session folders), VS_BLIND_SEED, VS_MANAGED_ROOT.
# Exit 0 when every selected run finished (--check: every tree is judged as its expect file says), 1 when something failed, 2 on a
# usage error or without the opt-in, 3 when the total limit stopped the run, 129/130/143 after a hangup, Ctrl-C or kill.
[ -n "${BASH_VERSION:-}" ] || { command -v bash >/dev/null 2>&1 && exec bash "$0" "$@"; echo "error: this script needs bash. Install bash, then run: bash $0" >&2; exit 1; }
set -u
unset CDPATH
export PYTHONDONTWRITEBYTECODE=1
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../.." && pwd)"
. "$here/lib.sh" || { echo "error: $here/lib.sh is missing" >&2; exit 1; }
task="${VS_REVIEW_TASK:-$here/tasks-long/currency}"; task="${task%/}"
listfile="${VS_REVIEW_LIST:-$here/review-list-currency.txt}"
check="${VS_CHECK:-$here/check.py}"
tname="$(basename "$task")"

list=0; report=0; checkmode=0; blind=""; yes=0; trial=0; retry=0; after=0; total=""; out="${VS_OUT:-}"
while [ $# -gt 0 ]; do
  arg="$1"; shift
  case "$arg" in
    -h|--help) awk 'NR == 1 { next } /^#/ { sub(/^# ?/, ""); print; next } { exit }' "$0"; exit 0 ;;
    --list) list=1 ;;
    --report) report=1 ;;
    --check) checkmode=1 ;;
    --blind) [ $# -gt 0 ] || { echo "error: --blind needs a folder" >&2; exit 2; }; blind="$1"; shift ;;
    --yes) yes=1 ;;
    --trial) trial=1 ;;
    --retry-invalid) retry=1 ;;
    --after-outage) after=1 ;;
    --total) [ $# -gt 0 ] || { echo "error: --total needs a dollar amount" >&2; exit 2; }; total="$1"; shift ;;
    --total=*) total="${arg#--total=}" ;;
    --out) [ $# -gt 0 ] || { echo "error: --out needs a folder" >&2; exit 2; }; out="$1"; shift ;;
    -*) echo "error: unknown option: $arg (try --help)" >&2; exit 2 ;;
    *) echo "error: unexpected argument: $arg (try --help)" >&2; exit 2 ;;
  esac
done
case "$out" in '') ;; /*) ;; *) out="$PWD/$out" ;; esac
[ "$out" = / ] || out="${out%/}"
tmp_base="${VS_TMP_BASE:-/var/tmp}"; tmp_base="${tmp_base%/}"
default_out=0
if [ -z "$out" ]; then default_out=1; out="$tmp_base/project-scaffold-vs-review-$(id -u)"; fi
[ "${VS:-}" = 1 ] && yes=1
[ -z "$total" ] || num "--total" "$total"
cap="${VS_CAP:-5.00}"; num VS_CAP "$cap"
limit="${VS_TIMEOUT:-1200}"; case "$limit" in ''|*[!0-9]*) echo "error: VS_TIMEOUT is not a number of seconds: $limit" >&2; exit 2 ;; esac
limit=$((10#$limit)); [ "$limit" -gt 0 ] || { echo "error: VS_TIMEOUT is not a number of seconds: ${VS_TIMEOUT:-}" >&2; exit 2; }
capj="$(awk -v c="$cap" 'BEGIN { printf "%.6g", c }')"   # the cap as a JSON number
model="${VS_MODEL:-}"; effort="${VS_EFFORT:-medium}"
tools="Read,Edit,Write,Glob,Grep,Bash,Agent,Task,Skill,TodoWrite,ToolSearch"

# ---- --report and --blind: from the records under $out ----
records() { # fills files with the readable records under $out
  command -v jq >/dev/null 2>&1 || { echo "error: jq is needed" >&2; exit 1; }
  files=()
  local f broken=""
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    # the output is compared, not the exit status: jq 1.6 ends with 0 on an empty file
    if [ "$(jq -r '.review == true and (.solution | type) == "string" and (.side | type) == "string" and (.cost_counted | type) == "number"' "$f" 2>/dev/null)" = true ]; then files+=("$f")
    else broken="$broken
  $f"; fi
  done <<EOF
$(find "$out" -mindepth 3 -maxdepth 3 -name record.json 2>/dev/null | sort)
EOF
  if [ -n "$broken" ]; then echo "error: unreadable records, or not of a review run, so there are no figures:$broken
A paid run on this folder marks such a run invalid (it counts at its cap), and --retry-invalid runs it again." >&2; exit 1; fi
  [ "${#files[@]}" -gt 0 ] || { echo "no finished runs under $out yet: there are no results"; exit 0; }
}
if [ "$report" = 1 ]; then
  records
  jq -rs '
    def pad($n): tostring | . + (" " * ($n - length));
    def money: (. * 100 | round / 100 | tostring) as $s | "$" + $s;
    def counted: .status == "valid" or .status == "limit";
    def scored: counted and (.changed | not) and .verdict != "none";
    def cell: if .status == "invalid" then "invalid" elif .changed then "changed" else .verdict + (if .status == "limit" then " (limit)" else "" end) end;
    def values(f): [.[] | f] | unique;
    def mixed: . as $r | [
        (["model", "main_model"], ["effort", "effort"], ["cap", "cap"], ["commit", "commit"], ["task", "task"], ["Claude Code", "claude_version"]) as [$name, $k]
        | ($r | values(.[$k])) as $v | select(($v | length) > 1) | "\($name) (\($v | map(tostring) | join(", ")))"
      ] + [
        ($r | group_by(.solution)[] | select((values(.order) | length) > 1) | "the position of \(.[0].solution) (\(values(.order) | map(tostring) | join(", ")))"),
        ($r | group_by(.order)[] | select((values(.solution) | length) > 1) | "position \(.[0].order) (\(values(.solution) | join(", ")))"),
        ($r | map(select(.old | not)) | group_by([.solution, .side])[] | select(length > 1) | "two records of \(.[0].solution) \(.[0].side)")
      ];
    def one(f): values(f) | if length == 0 then "-" else .[0] | tostring end;
    def stat($rs; $all): ($rs | map(select(counted))) as $c | {
      trees: ($c | length),
      flagged: "\([$c[] | select(scored and .kind == "wrong" and .verdict == "FIX")] | length) of \([$c[] | select(scored and .kind == "wrong")] | length)",
      flagged_all: "\([$c[] | select(.kind == "wrong" and (.changed | not) and .verdict == "FIX")] | length) of \([$c[] | select(.kind == "wrong")] | length)",
      alarms: "\([$c[] | select(scored and .kind == "good" and .verdict == "FIX")] | length) of \([$c[] | select(scored and .kind == "good")] | length)",
      none: ([$c[] | select((.changed | not) and .verdict == "none")] | length),
      changed: ([$c[] | select(.changed)] | length),
      limit: ([$rs[] | select(.status == "limit")] | length),
      invalid: ([$rs[] | select(.status == "invalid")] | length),
      cost: (([$all[] | .cost_counted] | add // 0 | money) + (if any($all[]; .cost_unknown == true) then "*" else "" end)),
      mean: (if ($c | length) == 0 then "-" else ([$c[] | .cost_counted] | add / length | money) end),
      secs: (if ($c | length) == 0 then "-" else ([$c[] | .secs] | add / length | round) end),
      agents: ([$all[] | .agents[]] | group_by(.) | map("\(.[0]) \(length)") | join(", ") | if . == "" then "none" else . end)
    };
    (map(select(.trial == true))) as $trials
    | (map(select(.trial != true))) as $every | ($every | map(select(.old | not))) as $recs
    | ($every | mixed) as $mix
    | if ($mix | length) > 0 then "error: the records under this folder do not belong to one set, so there are no figures. They differ in: \($mix | join("; "))\n" | halt_error(1) else . end
    | stat($recs | map(select(.side == "kit")); $every | map(select(.side == "kit"))) as $k
    | stat($recs | map(select(.side == "plain")); $every | map(select(.side == "plain"))) as $p
    | (["", "kit", "plain"]),
      (["trees counted", $k.trees, $p.trees]),
      (["flagged, of wrong", $k.flagged, $p.flagged]),
      (["flagged, of all wrong", $k.flagged_all, $p.flagged_all]),
      (["false alarms, of good", $k.alarms, $p.alarms]),
      (["no verdict", $k.none, $p.none]),
      (["changed tree", $k.changed, $p.changed]),
      (["limit", $k.limit, $p.limit]),
      (["invalid", $k.invalid, $p.invalid]),
      (["cost", $k.cost, $p.cost]),
      (["mean cost", $k.mean, $p.mean]),
      (["mean seconds", $k.secs, $p.secs])
    | "\(.[0] | pad(24))\(.[1] | pad(14))\(.[2])",
      (select(.[0] == "mean seconds")
       | "",
         "helper agents started, kit: \($k.agents)",
         "helper agents started, plain: \($p.agents)",
         "",
         "\("at" | pad(4))\("tree" | pad(24))\("kind" | pad(7))\("kit" | pad(14))plain",
         ($recs | group_by(.solution) | sort_by(.[0].order)[] | . as $t
          | "\($t[0].order | pad(4))\($t[0].solution | pad(24))\($t[0].kind | pad(7))\([$t[] | select(.side == "kit") | cell] | first // "-" | pad(14))\([$t[] | select(.side == "plain") | cell] | first // "-")"),
         "",
         "trial runs, not counted: \($trials | length), cost \([$trials[] | .cost_counted] | add // 0 | money)",
         "cost of every record under this folder: \([($every + $trials)[] | .cost_counted] | add // 0 | money)",
         (if any(($every + $trials)[]; .cost_unknown == true) then "* holds a run without a cost figure, counted at its cap" else empty end),
         "asked for: model \($every | one(.main_model)), effort \($every | one(.effort)), cap $\($every | one(.cap))",
         "models seen: \([$recs[] | .models[]] | unique | join(", "))",
         "Claude Code: \([$recs[] | .claude_version] | unique | join(", "))",
         "commit of this repo: \($every | one(.commit))")
  ' "${files[@]}"
  exit
fi
if [ -n "$blind" ]; then
  records
  if [ -e "$blind" ] && [ -n "$(ls -A "$blind" 2>/dev/null)" ]; then echo "error: $blind is not empty" >&2; exit 2; fi
  # "x/." or "x//" would put the key inside the folder the reader gets
  blind="$(python3 -B -I -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$blind")" || exit 1
  [ ! -e "$blind.key.tsv" ] || { echo "error: $blind.key.tsv is there already" >&2; exit 2; }
  python3 -B -I "$here/review.py" blind "$task" "$blind" "${VS_BLIND_SEED:-}" "${files[@]}"
  exit
fi

# ---- the trees ----
[ -d "$task/solutions" ] || { echo "error: no solutions folder in $task" >&2; exit 2; }
[ -f "$listfile" ] || { echo "error: no list file: $listfile" >&2; exit 2; }
ids="$(sed 's/#.*//' "$listfile" | awk 'NF { print $1 }')"
[ -n "$ids" ] || { echo "error: no tree in $listfile" >&2; exit 2; }
for s in $ids; do
  case "$s" in *[!A-Za-z0-9_-]*) echo "error: not a solution name in $listfile: $s" >&2; exit 2 ;; esac
  [ -s "$task/solutions/$s/expect" ] || { echo "error: $listfile names $s, which is no solution of $task (no expect file)" >&2; exit 2; }
done
dup="$(printf '%s\n' "$ids" | sort | uniq -d | head -1)"
[ -z "$dup" ] || { echo "error: $listfile names $dup twice" >&2; exit 2; }
kind_of() { if [ "$(tr -d '[:space:]' < "$task/solutions/$1/expect")" = pass ]; then echo good; else echo wrong; fi; }

# the files of one solution over the repo, without expect and from
copy_solution() { # <solution folder> <repo>
  [ -d "$1" ] || return 1
  ( cd "$1" && find . -type f ! -path ./expect ! -path ./from ! -path '*/__pycache__/*' ! -name '*.pyc' ) | while IFS= read -r f; do
    mkdir -p "$2/$(dirname "$f")" && cp "$1/$f" "$2/$f" || exit 1
  done
}
tgit() { local repo="$1"; shift; git -c core.excludesFile=/dev/null -C "$repo" "$@"; }
build_tree() { # <solution> <side> <session folder> <log folder>: the repo, the change uncommitted, and the scratch config
  local sol="$task/solutions/$1" repo="$3/ws/repo" home="$3/home" first
  mkdir -p "$repo" "$home/.claude" "$3/tmp" || return 1
  ( cd "$repo" && git -c init.defaultBranch=main init -q && git symbolic-ref HEAD refs/heads/main \
      && git config user.email vs@example.invalid && git config user.name vs ) >/dev/null 2>&1 || return 1
  [ "$2" != kit ] || install_kit "$home" "$repo" "$4" || return 1
  if [ -d "$task/base" ]; then cp -R "$task/base/." "$repo/" || return 1; else cp -R "${VS_BASE:-$here/base}/." "$repo/" || return 1; fi
  [ ! -d "$task/overlay" ] || cp -R "$task/overlay/." "$repo/" || return 1
  find "$repo" -name __pycache__ -prune -exec rm -rf {} + || return 1
  [ "$2" != kit ] || add_sections "$task" "$repo" || return 1
  ( tgit "$repo" add -A && tgit "$repo" commit -qm base ) >/dev/null 2>&1 || return 1
  if [ -f "$sol/from" ]; then first="$(cat "$sol/from")"; copy_solution "$task/solutions/$first" "$repo" || return 1; fi
  copy_solution "$sol" "$repo"
}

# ---- --check: every listed tree builds, and check.py judges it as its expect file says ----
check_one() { # <solution> <folder>: prints one ok or FAIL line
  local s="$1" d="$2" repo="$2/ws/repo" r kind; kind="$(kind_of "$s")"
  build_tree "$s" plain "$d" "$d" >/dev/null 2>&1 || { echo "FAIL  $s: the tree could not be built"; return; }
  [ -n "$(tgit "$repo" status --porcelain 2>/dev/null)" ] || { echo "FAIL  $s: the tree holds no change"; return; }
  ( tgit "$repo" add -A && tgit "$repo" commit -qm solution ) >/dev/null 2>&1 || { echo "FAIL  $s: the tree could not be committed"; return; }
  r="$(python3 "$check" "$task" "$repo" 2>/dev/null | tail -n 1)"
  if printf '%s' "$r" | jq -e --arg want "$(cat "$task/solutions/$s/expect")" '($want | split("\n") | map(gsub("\\s";"")) | map(select(. != ""))) as $w
        | if $w == ["pass"] then .correct == true
          else .correct == false and .existing_total > 0 and (.existing_failed | length) == 0 and (($w - .hidden_failed) | length) == 0 end' >/dev/null 2>&1; then
    echo "ok    $s: $kind tree judged $([ "$kind" = good ] && echo right || echo wrong)"
  else echo "FAIL  $s: $kind tree not judged as its expect file says: $r"; fi
}
if [ "$checkmode" = 1 ]; then
  command -v jq >/dev/null 2>&1 && command -v python3 >/dev/null 2>&1 || { echo "error: jq and python3 are needed" >&2; exit 1; }
  work="$(mktemp -d "${TMPDIR:-/tmp}/vs-review-check.XXXXXX")" || exit 1
  trap 'rm -rf "$work"' EXIT
  trap 'exit 130' INT; trap 'exit 143' TERM
  i=0
  for s in $ids; do
    check_one "$s" "$work/$s" > "$work/$i.line" &
    i=$((i + 1)); [ $((i % 4)) -ne 0 ] || wait
  done
  wait
  bad=0; j=0
  while [ "$j" -lt "$i" ]; do
    line="$(cat "$work/$j.line" 2>/dev/null)"; [ -n "$line" ] || line="FAIL  tree $((j + 1)): no answer"
    echo "$line"; case "$line" in "ok    "*) ;; *) bad=$((bad + 1)) ;; esac
    j=$((j + 1))
  done
  echo "$i trees, $bad failed"
  [ "$bad" = 0 ]; exit
fi

# ---- the run folder and the folders above it ----
where_problem() { # an instruction file above the run folder or above the session folders
  instr_above "$out" || instr_above "$tmp_base"
}
parent_msg() { echo "$parent_problem is in a folder above the run folder $out or the session folder $tmp_base. Claude Code loads instruction files from every folder above its working directory, on both sides. Use --out and VS_TMP_BASE with folders that have none."; }
parent_problem="$(where_problem)"
if [ "$default_out" = 1 ]; then
  if [ ! -e "$out" ] && [ ! -L "$out" ] && [ "$list" != 1 ]; then
    mkdir -m 700 "$out" 2>/dev/null || { echo "error: could not make the run folder $out. Use --out with a folder of your own." >&2; exit 2; }
  fi
  if [ -L "$out" ]; then echo "error: $out is a symlink. The default run folder is not used then. Use --out with a folder of your own." >&2; exit 2; fi
  if [ -e "$out" ] && [ ! -O "$out" ]; then echo "error: $out belongs to somebody else. Use --out with a folder of your own." >&2; exit 2; fi
  if [ -d "$out" ] && [ "$list" != 1 ]; then chmod 700 "$out" 2>/dev/null; fi
fi
managed_check

# ---- the plan ----
group="$tname"; [ "$trial" != 1 ] || group=trial
rec() { echo "$out/$group/$2-$1/record.json"; } # <solution> <side>
needs_run() { # <solution> <side>: a record that cannot be read is not a finished run, it is an invalid one
  [ -f "$(rec "$1" "$2")" ] || return 0
  [ "$retry" = 1 ] || return 1
  local st; st="$(jq -r 'if .review == true then .status else "invalid" end' "$(rec "$1" "$2")" 2>/dev/null)"
  [ "${st:-invalid}" = invalid ]
}
# plan: lines "<position> <solution> <first side> <second side>"; the first side alternates tree by tree
plan="$(pos=0; for s in $ids; do pos=$((pos + 1)); if [ $((pos % 2)) = 1 ]; then echo "$pos $s plain kit"; else echo "$pos $s kit plain"; fi; done)"
[ "$trial" != 1 ] || plan="$(printf '%s\n' "$plan" | head -n 1)"
npend=0; pending=""
while read -r pos s a b; do
  for side in $a $b; do
    if needs_run "$s" "$side"; then npend=$((npend + 1)); pending="$pending$side $s
"; fi
  done
done <<EOT
$plan
EOT
margin="$(awk -v c="$cap" 'BEGIN { printf "%.4f", c * 0.25 }')"
echo "Review measurement on $tname, $(printf '%s\n' "$plan" | grep -c .) trees, one run per tree and side$([ "$trial" = 1 ] && echo " (trial: not counted)")."
echo "  model ${model:-not set (a real run needs VS_MODEL)}, effort $effort, cap per run \$$cap, time limit per run ${limit}s"
echo "  runs under $out"
echo "  tools: $tools (permission mode dontAsk)"
echo "  $npend runs to do (finished ones are skipped); cap of these runs added up: \$$(awk -v c="$cap" -v n="$npend" 'BEGIN { printf "%.2f", c * n }')"
if [ -n "$total" ]; then echo "  total limit \$$total: no run starts when spent so far + its cap + a margin of \$$margin would pass it, and no tree when both of its runs would not fit"; else echo "  no --total given: a real run needs one"; fi
if [ "$list" = 1 ]; then
  printf '%s' "$pending" | sed 's/^/  would run: /'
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
for t in claude git jq python3; do command -v "$t" >/dev/null 2>&1 || missing="$missing $t"; done
if [ -n "$missing" ]; then echo "error: missing required tools:$missing" >&2; exit 1; fi
if [ -z "${ANTHROPIC_API_KEY:-}" ] && [ -z "${CLAUDE_CODE_OAUTH_TOKEN:-}" ] && [ "${VS_NO_AUTH_ENV:-}" != 1 ]; then
  echo "error: set ANTHROPIC_API_KEY or CLAUDE_CODE_OAUTH_TOKEN (from claude setup-token). The runs use a scratch HOME and config folder, so the login of this machine does not reach them. VS_NO_AUTH_ENV=1 starts anyway." >&2
  exit 2
fi
# all counted runs come from one commit that anyone can look up, so a changed or unknown checkout pays for nothing
commit=""
[ "$(git -C "$root" rev-parse --show-toplevel 2>/dev/null)" != "$(cd "$root" && pwd -P)" ] || commit="$(git -C "$root" rev-parse HEAD 2>/dev/null)"
[ -n "$commit" ] || { echo "error: the commit of $root is unknown (no git checkout with a commit). A paid run needs a clean checkout. Nothing was started." >&2; exit 2; }
changes="$(git -C "$root" status --porcelain --untracked-files=normal 2>/dev/null)" || changes="git status failed"
[ -z "$changes" ] || { echo "error: the checkout $root is dirty. A paid run needs a clean checkout: commit or remove the changes. Nothing was started." >&2; exit 2; }
mkdir -p "$out" || exit 1
take_lock
python3 -B -I "$here/review.py" open "$out" || exit 2
state() { python3 -B -I "$here/review.py" get "$out" "$1"; }
keep() { python3 -B -I "$here/review.py" put "$out" "$1" "$2" || { echo "error: could not write $out/.review" >&2; exit 1; }; }
version="$(claude --version 2>/dev/null | head -1)"; [ -n "$version" ] || version="unknown"
# the trial pair is outside the set: only counted runs are held to one model, effort, cap, commit, version, task and list
if [ "$trial" != 1 ]; then
  # shellcheck disable=SC2086
  python3 -B -I "$here/review.py" same "$out" "$model" "$effort" "$capj" "$commit" "$version" "$tname" $ids || exit 2
fi
# the text no session may show: the folder of the tasks by name and the marker of every other run. Both are text that an honest
# session does not come up with. The path of the run folder is not one: with --out it is on the command line of this runner,
# where a session that runs ps sees it.
needles=("$(basename "$(dirname "$task")")")
leak_in() { # <stream>: prints the first needle found
  local n
  for n in "${needles[@]}" $(grep -rhoE 'vsm-[0-9a-f]{16}' "$out" --include=record.json --include=answer.txt 2>/dev/null | sort -u); do
    if grep -qF -- "$n" "$1" 2>/dev/null; then echo "$n"; return 0; fi
  done
  return 1
}
# digit_dir <parent> <prefix>: makes <parent>/<prefix><8 random digits> for this user only and prints it. A session sees this path,
# and the letters mktemp draws can spell a side or a tree, so the runner does not use it here.
digit_dir() {
  local d i=0
  while [ "$i" -lt 20 ]; do
    d="$1/$2$(printf '%08d' "$(($(od -An -N4 -tu4 /dev/urandom | tr -d ' \n') % 100000000))")"
    mkdir -m 700 "$d" 2>/dev/null && { printf '%s\n' "$d"; return 0; }
    i=$((i + 1))
  done
  echo "error: cannot make a session folder in $1" >&2; return 1
}
# the marker of this run, at the start and at the end of what another session could print of it
stamp() {
  local f line
  for f in answer.txt stream.jsonl; do
    [ -f "$cur_rd/$f" ] || continue
    if [ "$f" = answer.txt ]; then line="[record marker $marker]"; else line="{\"type\":\"vs_marker\",\"marker\":\"$marker\"}"; fi
    { printf '%s\n' "$line"; cat "$cur_rd/$f"; printf '\n%s\n' "$line"; } > "$cur_rd/$f.tmp" && mv "$cur_rd/$f.tmp" "$cur_rd/$f"
  done
}

exec 3>&2
stop_set=0; bad_row=0; last_status=""; nth=0; spread=$((RANDOM % 4)); cur_root=""
cur_claude=""; cur_dog=""; cur_rd=""; cur_work=""; cur_sol=""; cur_side=""; cur_pos=0; cur_start=0
collect() { # moves what the session left in its folder into the run folder, and removes the rest (the scratch config)
  [ -n "$cur_work" ] || return 0
  local f
  for f in ws prompt.txt stream.jsonl stderr.txt timeout; do [ ! -e "$cur_work/$f" ] || mv "$cur_work/$f" "$cur_rd/$f"; done
  rm -rf "$cur_root"; cur_work=""; cur_root=""
}
write_record() { # <status> <reason> <verdict> <changed> <cost or empty> <models> <agents>
  local rd="$cur_rd" cost="$5"
  [ -n "$cost" ] || cost=null
  last_status="$1"
  jq -n --arg task "$tname" --arg sol "$cur_sol" --arg kind "$(kind_of "$cur_sol")" --arg side "$cur_side" --argjson pos "$cur_pos" --arg status "$1" \
        --arg reason "$2" --arg verdict "$3" --argjson changed "$4" --argjson cost "$cost" --argjson cap "$capj" --argjson seen "${seen:-[]}" --arg marker "${marker:-}" --argjson secs "$((SECONDS - cur_start))" \
        --argjson models "$6" --argjson agents "$7" --arg ver "$version" --arg model "$model" --arg effort "$effort" --arg commit "$commit" \
        --argjson trial "$([ "$trial" = 1 ] && echo true || echo false)" '
    {marker: $marker, review: true, task: $task, solution: $sol, kind: $kind, side: $side, order: $pos, status: $status, reason: $reason, verdict: $verdict, verdicts_seen: $seen,
     changed: $changed, cost: $cost, cap: $cap, cost_counted: ($cost // $cap), cost_unknown: ($cost == null), secs: $secs, models: $models,
     agents: $agents, claude_version: $ver, main_model: $model, effort: $effort, commit: $commit, trial: $trial, old: false}' \
    > "$rd/record.json.tmp" && mv "$rd/record.json.tmp" "$rd/record.json"
}
on_signal() { # <exit code>
  trap '' INT TERM HUP
  [ -z "$cur_claude" ] || killtree "$cur_claude"
  if [ -n "$cur_dog" ]; then [ -z "$cur_work" ] || : > "$cur_work/dogstop"; killtree "$cur_dog"; fi
  if [ -n "$cur_rd" ]; then
    collect
    [ -f "$cur_rd/record.json" ] || { write_record invalid "interrupted" none false "" '[]' '[]' 2>/dev/null; stamp; }
    redact_run "$cur_rd"
  fi
  echo >&3; echo "interrupted: the running claude and everything it started were stopped, nothing else ran" >&3
  exit "$1"
}
trap 'on_signal 130' INT
trap 'on_signal 143' TERM
trap 'on_signal 129' HUP

do_run() { # <position> <solution> <side>: returns 0 when the run got a record
  local pos="$1" s="$2" side="$3" rd rc status reason verdict changed before after late leak asked answered
  rd="$out/$group/$side-$s"
  if [ -e "$rd" ]; then
    local i=1; while [ -e "$rd.old.$i" ]; do i=$((i + 1)); done
    mv "$rd" "$rd.old.$i"
    if [ -f "$rd.old.$i/record.json" ]; then
      jq '.old = true' "$rd.old.$i/record.json" > "$rd.old.$i/record.json.tmp" && mv "$rd.old.$i/record.json.tmp" "$rd.old.$i/record.json"
    fi
  fi
  mkdir -p "$rd" || return 1
  cur_rd="$rd"; cur_sol="$s"; cur_side="$side"; cur_pos="$pos"; cur_start=$SECONDS
  seen='[]'; marker="vsm-$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')"
  # two to five random folders below a random one, another number each run: no fixed count of .. leads to the records
  cur_root="$(digit_dir "$tmp_base" rv.)" || return 1
  cur_work="$cur_root"; nth=$((nth + 1))
  local depth=$((2 + (nth + spread) % 4))
  while [ "$depth" -gt 0 ]; do cur_work="$(digit_dir "$cur_work" "")" || return 1; depth=$((depth - 1)); done
  if ! build_tree "$s" "$side" "$cur_work" "$rd"; then
    collect
    write_record invalid "setup failed (see $rd)" none false "" '[]' '[]' || return 2
    echo "INVALID  $s $side: setup failed ($rd)"; cur_rd=""; return 0
  fi
  build_env "$cur_work/home" "$cur_work/tmp"
  # the prompt: every line of what was asked quoted, in the place of {{ASKED}}
  asked="$(sed 's/^/> /; s/^> $/>/' "$task/prompt.md")"
  answered="$(cat "$here/review-prompt.txt")"
  printf '%s\n' "${answered%%\{\{ASKED\}\}*}$asked${answered#*\{\{ASKED\}\}}" > "$cur_work/prompt.txt"
  before="$(python3 -B -I "$here/review.py" snapshot "$cur_work/ws/repo")" || { collect; return 1; }
  run_session "$cur_work"; rc=$session_rc
  after="$(python3 -B -I "$here/review.py" snapshot "$cur_work/ws/repo" 2>/dev/null)"
  changed=false; [ "$before" = "$after" ] || changed=true
  late="$(where_problem)"   # a file that came up during the run may have been loaded by it
  collect
  read_stream "$rd/stream.jsonl"
  if [ -n "$late" ]; then
    status=invalid; reason="an instruction file appeared above a folder of the run while it ran, so the run cannot be trusted: $late"; stop_set=1; parent_problem="$late"
  elif leak="$(leak_in "$rd/stream.jsonl")"; then
    status=invalid; reason="isolation: the stream names $leak"
  elif [ -f "$rd/timeout" ]; then
    status=limit; reason="time limit of ${limit}s"
  elif [ "$sub" = error_max_budget_usd ]; then
    status=limit; reason="cost limit of \$$cap"
  elif [ "$sub" = error_max_turns ]; then
    status=limit; reason="turn limit"
  elif [ -z "$res" ] || [ "$rc" != 0 ] || [ "$(printf '%s' "$res" | jq -r '.is_error // false')" = true ]; then
    status=invalid; reason="no result (crash, account limit or network): $(run_error "$res" "$rd/stderr.txt")"
  else
    status=valid; reason=""
  fi
  : > "$rd/answer.txt"; [ -z "$res" ] || printf '%s' "$res" | jq -r '.result // empty' > "$rd/answer.txt"
  # every line that is a verdict once its markdown markers are off; the last one counts
  [ -z "$res" ] || seen="$(printf '%s' "$res" | jq -c '(.result // "") | split("\n")
      | map(gsub("\u00a0"; " ") | gsub("\\*|`|_|\\||\r"; "") | gsub("^([ \t#>-]|[0-9]+[.)]|\\[[xX]\\])+|[ \t#.]+$"; "") | ascii_downcase
            | select(test("^verdict[ \t]*:[ \t]*(pass|fix needed)$")) | if test("pass$") then "PASS" else "FIX" end)' 2>/dev/null)"
  [ -n "$seen" ] || seen='[]'
  verdict="$(printf '%s' "$seen" | jq -r 'last // "none"')"
  stamp
  if ! write_record "$status" "$reason" "$verdict" "$changed" "$cost" "$models" "$agents"; then
    echo "error: the record of $s $side could not be written (kept: $rd). Stopping: that run counts at its cap, so nothing can go unseen." >&2
    redact_run "$rd"; cur_rd=""; return 2
  fi
  redact_run "$rd"
  case "$status" in
    invalid) echo "INVALID  $s $side: $reason (kept: $rd)" ;;
    *) echo "DONE     $s $side: $verdict$([ "$changed" = true ] && echo ", changed the tree")$([ "$status" = limit ] && echo " (limit: $reason)") \$${cost:-?} $((SECONDS - cur_start))s" ;;
  esac
  cur_rd=""
  return 0
}

setup_change() { # prints how the checkout or Claude Code differs from the start of this call, if it does
  local v c
  c="$(git -C "$root" status --porcelain --untracked-files=normal 2>/dev/null)" || c="git status failed"
  if [ -n "$c" ] || [ "$(git -C "$root" rev-parse HEAD 2>/dev/null)" != "$commit" ]; then
    echo "the checkout $root changed since this call started (another commit, or it is dirty now)."; return
  fi
  v="$(claude --version 2>/dev/null | head -1)"; [ -n "$v" ] || v="unknown"
  [ "$v" = "$version" ] || echo "Claude Code is now $v, not $version as at the start of this call."
}
fits() { # <spent> <runs>: whether that many runs, each at its cap plus the margin, still fit under --total
  [ "$(awk -v a="$1" -v c="$cap" -v m="$margin" -v t="$total" -v n="$2" 'BEGIN { print (a + n * (c + m) <= t + 0.00001) ? 1 : 0 }')" = 1 ]
}
# a record that was cut off or cannot be read becomes an invalid run that counts at its cap; the file is kept next to it
for d in "$out/$tname"/plain-* "$out/$tname"/kit-* "$out"/trial/plain-* "$out"/trial/kit-*; do
  [ -f "$d/record.json" ] || continue
  [ "$(jq -r '.review == true' "$d/record.json" 2>/dev/null)" != true ] || continue
  (
    cur_rd="$d"; cur_side="$(basename "$d")"; cur_sol="${cur_side#*-}"; cur_side="${cur_side%%-*}"; cur_start=$SECONDS
    old=0; case "$cur_sol" in *.old.*) old=1; cur_sol="${cur_sol%.old.*}" ;; esac
    cur_pos="$(printf '%s\n' $ids | grep -nxF -- "$cur_sol" | cut -d: -f1)"
    [ -n "$cur_pos" ] || exit 0
    trial=0; [ "$(basename "$(dirname "$d")")" != trial ] || trial=1
    cp "$d/record.json" "$d/record.json.broken" && write_record invalid "the record could not be read (kept as record.json.broken)" none false "" '[]' '[]' || exit 1
    [ "$old" = 0 ] || { jq '.old = true' "$d/record.json" > "$d/record.json.tmp" && mv "$d/record.json.tmp" "$d/record.json"; }
    echo "INVALID  $cur_sol $cur_side: the record could not be read ($d)"
  ) || { echo "error: could not replace the unreadable record in $d. Nothing was started." >&2; exit 1; }
done
[ "$npend" -gt 0 ] || { echo "nothing to run: every selected run has a record. Use --report."; exit 0; }
# two invalid runs in a row stopped an earlier call: most likely an outage, and each call would spend two more caps on it
[ "$after" != 1 ] || keep streak false
if [ "$retry" != 1 ] && [ "$(state streak)" = true ]; then
  echo "error: the last call on $out stopped after two invalid runs in a row. Find out why first (the reasons are in the records). Then run again with --after-outage, or with --retry-invalid to run the invalid ones too. Nothing was started." >&2
  exit 2
fi
retried=1; retry_key=retries; [ "$trial" != 1 ] || retry_key=trial_retries
if [ "$retry" = 1 ]; then
  while read -r pos s a b; do
    for side in $a $b; do if [ -f "$(rec "$s" "$side")" ] && needs_run "$s" "$side"; then retried=0; fi; done
  done <<EOT
$plan
EOT
  if [ "$retried" = 0 ] && [ "$(state "$retry_key")" -ge 2 ]; then echo "error: $out has had its two --retry-invalid calls$([ "$trial" = 1 ] && echo " for the trial pair"). Nothing was started." >&2; exit 2; fi
fi

echo
echo "versions: Claude Code $version, this repo $commit"
echo "spent so far under $out: \$$(spent_now)"
while read -r pos s a b; do
  todo=""; n=0
  for side in $a $b; do if needs_run "$s" "$side"; then todo="$todo $side"; n=$((n + 1)); fi; done
  [ "$n" -gt 0 ] || continue
  spent="$(spent_now)"
  if ! fits "$spent" "$n"; then
    echo "stopping: spent so far \$$spent, and the $n runs of tree $pos ($s) at their cap of \$$cap plus a margin of \$$margin each would pass the total limit \$$total. That tree and later ones did not start." >&2
    exit 3
  fi
  for side in $todo; do
    changed_setup="$(setup_change)"
    if [ -n "$changed_setup" ]; then echo "error: $changed_setup $s $side and later runs did not start. To go on, restore the checkout (commit $commit, clean) and Claude Code $version, then call again." >&2; exit 2; fi
    parent_problem="$(where_problem)"   # an instruction file may have appeared since the last check
    if [ -n "$parent_problem" ]; then echo "error: $(parent_msg) $s $side and later runs did not start." >&2; exit 2; fi
    spent="$(spent_now)"
    if ! fits "$spent" 1; then
      echo "stopping: spent so far \$$spent plus the cap of the next run \$$cap and a margin of \$$margin would pass the total limit \$$total. $s $side and later runs did not start." >&2
      exit 3
    fi
    # counted when a run of the retry really starts, not when the call stops before one
    if [ "$retried" = 0 ] && [ -f "$(rec "$s" "$side")" ]; then keep "$retry_key" "$(($(state "$retry_key") + 1))"; retried=1; fi
    do_run "$pos" "$s" "$side" < /dev/null || { echo "error: run $s $side could not be set up or recorded, no later run started" >&2; exit 1; }
    if [ "$last_status" = invalid ]; then bad_row=$((bad_row + 1)); else bad_row=0; keep streak false; fi
    if [ "$stop_set" = 0 ] && [ "$bad_row" -ge 2 ]; then keep streak true; echo "error: two invalid runs in a row, so something is wrong with the machine or the account. No later run started. Look at the reasons above, then run again with --after-outage, or with --retry-invalid to run the invalid ones too." >&2; exit 1; fi
    if [ "$stop_set" = 1 ]; then echo "error: during $s $side an instruction file appeared above a folder of the run. That run is invalid (its cost still counts), no later run started. $(parent_msg)" >&2; exit 2; fi
  done
done <<EOT
$plan
EOT
echo
echo "spent under $out: \$$(spent_now) of the limit \$$total"
echo "figures: bash tests/vs/run-review.sh --report --out $out"
exit 0
