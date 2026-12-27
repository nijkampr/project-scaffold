# Sourced by the test-long-*.sh scripts: the scratch folders, the case helpers and one way to call run-long.sh against the fake
# claude (fake/claude) and the tiny task (fake/task). No network, no tokens.
set -u
root="$(cd "$(dirname "$0")/../../.." && pwd)"
lng="$root/tests/vs/long"
export PYTHONDONTWRITEBYTECODE=1
tmp="$(mktemp -d "${TMPDIR:-/tmp}/vs-long-test.XXXXXX")" || exit 1
trap 'rm -rf "${tmp:?}"' EXIT
dirty_parent() {
  local d f; d="$(cd "$1" && pwd -P)"
  while :; do
    for f in CLAUDE.md CLAUDE.local.md AGENTS.md .claude/CLAUDE.md .claude/CLAUDE.local.md .claude/AGENTS.md .claude/rules; do [ -e "${d%/}/$f" ] && return 0; done
    [ "$d" = / ] && return 1; d="$(dirname "$d")"
  done
}
if dirty_parent "$tmp"; then
  rm -rf "${tmp:?}"; tmp="$(mktemp -d /var/tmp/vs-long-test.XXXXXX)" || exit 1
  dirty_parent "$tmp" && { echo "error: no temp folder without an instruction file in a parent folder" >&2; exit 1; }
fi
tmp="$(cd "$tmp" && pwd -P)"
count=0; failed=0
# shellcheck source=../../lim.sh
. "$root/tests/lim.sh"
# guard <pid> [seconds]: a time limit of its own for a command that a case starts in the background, to signal or kill it
# itself (lim would stand between). unguard ends the watchdog once that command is gone.
guard() { ( exec >/dev/null 2>&1; sleep "${2:-150}" || exit; trap '' TERM; set +e; lim_kill "$1" ) & dog=$!; }
unguard() { { pkill -P "$dog"; kill "$dog"; wait "$dog"; } 2>/dev/null || :; }
t() { count=$((count + 1)); if [ -n "${2-}" ] && ( eval "$2" ); then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1"; [ -z "${VS_LONG_DEBUG:-}" ] || printf '%s\n' "rc=${rc-}" "${o-}"; fi; }
has() { case "$1" in *"$2"*) return 0 ;; esac; return 1; }
not() { ! "$@"; }
summary() { echo; echo "$count cases, $failed failed"; [ "$failed" = 0 ]; }

# the checkout whose commit is recorded
co="$tmp/checkout"; mkdir "$co"
( cd "$co" && git init -q && echo kit > f && git add f && git -c user.name=t -c user.email=t@example.invalid -c commit.gpgsign=false commit -qm c ) || exit 1

# new_case <name>: its own fake claude, task, out folder and session folders
new_case() {
  c="$tmp/$1"; bin="$c/bin"; tk="$c/task"; out="$c/out"; sb="$c/sessions"
  mkdir -p "$bin" "$sb"
  cp "$lng/fake/claude" "$bin/claude"
  # always there, so that no case can reach the container engine of this machine
  cp "$lng/fake/podman" "$bin/podman"; cp "$lng/fake/podman" "$bin/docker"
  cp -R "$lng/fake/task" "$tk"
  printf '#!/bin/sh\necho "$*" >> "%s/caffeinate.args"\n' "$c" > "$bin/caffeinate"; chmod +x "$bin/caffeinate"
  plan '{"default": {"take": 9}}'
}
plan() { printf '%s' "$1" > "$bin/plan.json"; rm -f "$bin/calls.n"; }
conf() { grep -v "^$1=" "$tk/task.conf" > "$tk/task.conf.new"; echo "$1=$2" >> "$tk/task.conf.new"; mv "$tk/task.conf.new" "$tk/task.conf"; }
# (set ENVS_EXEC=exec in a background subshell, so that $! is the runner itself and a signal reaches it)
envs() {
  ${ENVS_EXEC:-} env -u VS_BOX -u VS_BOX_IMAGE -u VS_BOX_CPUS -u VS_BOX_MEMORY -u ANTHROPIC_API_KEY -u CLAUDE_CODE_OAUTH_TOKEN -u CLAUDE_CODE_PROMPT_CACHE_TTL -u VS_KILL_AFTER -u VS_KILL_DELAY PATH="$bin:$PATH" VS_LONG_TASK="$tk" VS_TMP_BASE="$sb" VS_CHECKOUT="$co" VS_NO_AUTH_ENV=1 \
    VS_MACHINE_LOCK="$c/machine.lock" VS_UNBOXED=1 \
    VS_POLL=0.2 VS_LIMIT_MARGIN=0 VS_LIMIT_PAUSE=1 VS_CRASH_PAUSE=0 VS_MODEL=claude-opus-5-6 VS_CAP=20 VS_HOURS=1 VS_TIMEOUT=60 "$@"
}
# run [VAR=value ...] -- <arguments of run-long.sh>: sets o and rc
run() {
  local vars=()
  while [ "$1" != -- ]; do vars+=("$1"); shift; done; shift
  o="$(lim 150 envs VS=1 ${vars[@]+"${vars[@]}"} bash "$lng/run-long.sh" --out "$out" "$@" 2>&1)"; rc=$?
}
trial() { local a=() v=(); for x in ${@+"$@"}; do case "$x" in --*) a+=("$x") ;; *) v+=("$x") ;; esac; done; run VS_SIDES=plain ${v[@]+"${v[@]}"} -- --trial --total 100 ${a[@]+"${a[@]}"}; }
rj() { jq -r "$1" "$out/rec/${2:-trial-plain}/record.json" 2>/dev/null; } # <jq> [run]
argv() { jq -r "$1" "$bin/argv.$2"; }
ncalls() { cat "$bin/calls.n" 2>/dev/null || echo 0; }
