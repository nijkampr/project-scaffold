# Sourced by run-vs.sh, run-review.sh, run-chain.sh and run-incident.sh, not run by itself: the scratch setup, the isolation checks, the spend count, the lock and
# one limited claude session. The callers set root, here, out, cap and limit, and model, effort and tools for claude_cmd.

num() { case "$2" in ''|*[!0-9.]*|*.*.*|.) echo "error: $1 is not a number: $2" >&2; exit 2 ;; esac; }

# ---- instruction files above a folder ----
# Claude Code loads CLAUDE.md and CLAUDE.local.md from the working directory and every folder above it (memory page), and AGENTS.md when
# no CLAUDE.md is there. That reaches a run folder under a home folder with a ~/.claude/CLAUDE.md, on both sides, whatever HOME says.
# So the run folder must have no instruction file in any folder above it. Settings, sub-agents, skills and .mcp.json are not checked:
# settings and .mcp.json are read from the working directory, and agents and skills are looked up only as far as the repository root,
# which is the scratch repo itself (docs: settings, sub-agents, skills, mcp pages).
instr_in() { # <dir>: prints the first instruction file or rules folder in <dir> (or its .claude folder)
  local b="${1%/}" f
  for f in CLAUDE.md CLAUDE.local.md AGENTS.md .claude/CLAUDE.md .claude/CLAUDE.local.md .claude/AGENTS.md .claude/rules; do
    if [ -e "$b/$f" ] || [ -L "$b/$f" ]; then echo "$b/$f"; return 0; fi
  done
  return 1
}
instr_above() { # <path>: the first instruction file in the path or a folder above it, as given and with symlinks resolved
  local given="$1" d phys f
  case "$given" in /*) ;; *) given="$PWD/$given" ;; esac
  given="${given%/}"; [ -n "$given" ] || given=/
  d="$given"
  while :; do instr_in "$d" && return 0; [ "$d" = / ] && break; d="$(dirname "$d")"; done
  d="$given"; while [ ! -d "$d" ] && [ "$d" != / ]; do d="$(dirname "$d")"; done
  d="$(cd "$d" 2>/dev/null && pwd -P)" || return 1
  while :; do instr_in "$d" && return 0; [ "$d" = / ] && break; d="$(dirname "$d")"; done
  return 1
}
# Managed policy (a managed CLAUDE.md, managed-settings.json) is applied to both sides and cannot be removed: a warning, not a refusal.
# VS_MANAGED_ROOT is a prefix for these paths, for the tests.
managed_check() { # sets managed_found and managed_msg
  managed_found=""
  local f
  for f in "${VS_MANAGED_ROOT:-}/Library/Application Support/ClaudeCode/CLAUDE.md" "${VS_MANAGED_ROOT:-}/Library/Application Support/ClaudeCode/managed-settings.json" \
           "${VS_MANAGED_ROOT:-}/etc/claude-code/CLAUDE.md" "${VS_MANAGED_ROOT:-}/etc/claude-code/managed-settings.json"; do
    [ -e "$f" ] && managed_found="$managed_found
    $f"
  done
  managed_msg="WARNING: managed policy found, it applies to both sides and cannot be switched off here:$managed_found"
}

# ---- the scratch setup of one run ----
passed_env=""; secret_names=""
build_env() { # sets envargs: only these reach claude
  envargs=("PATH=$PATH" "HOME=$1" "CLAUDE_CONFIG_DIR=$1/.claude" "TMPDIR=$2" "TERM=dumb" "LANG=${LANG:-C.UTF-8}")
  passed_env=""; secret_names=""
  local v
  # the fixed names are secrets when the name says so; every name in VS_PASS_ENV is treated as a secret, whatever it is called
  for v in ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN ANTHROPIC_BASE_URL CLAUDE_CODE_OAUTH_TOKEN HTTPS_PROXY HTTP_PROXY NO_PROXY ALL_PROXY \
           https_proxy http_proxy no_proxy all_proxy SSL_CERT_FILE NODE_EXTRA_CA_CERTS ${VS_PASS_ENV:-}; do
    if [ -n "${!v:-}" ]; then envargs+=("$v=${!v}"); passed_env="$passed_env $v"
      case "$v" in *KEY*|*TOKEN*|*SECRET*|*PASS*|*AUTH*|*PROXY*|*proxy*|*CREDENTIAL*) secret_names="$secret_names $v" ;; esac
    fi
  done
  for v in ${VS_PASS_ENV:-}; do
    case " $secret_names " in *" $v "*) ;; *) [ -z "${!v:-}" ] || secret_names="$secret_names $v" ;; esac
  done
}
# The kit side of a run is what a user gets by default: a full install in the scratch HOME (the personas land in its .claude) and
# new-project.sh with no options, so no personas in the repo.
install_kit() { # <home> <repo> <folder for the install logs>
  ( HOME="$1" bash "$root/install.sh" ) > "$3/install.txt" 2>&1 || return 1
  ( HOME="$1" bash "$root/new-project.sh" "$2" ) > "$3/new-project.txt" 2>&1 || return 1
}
# A task with a repo of its own has its own copy, with the "For this repo" list filled in for that repo, as a user would.
add_sections() { # <task folder> <repo>
  local sections="$here/kit-sections.md"; [ ! -f "$1/kit-sections.md" ] || sections="$1/kit-sections.md"
  { echo; cat "$sections"; } >> "$2/CLAUDE.md"
}

# ---- one session ----
# run_session <folder>: claude in <folder>/ws/repo with prompt.txt on stdin, into stream.jsonl and stderr.txt, all in <folder>. Uses
# envargs (build_env) and limit; a caller may set session_dir (where claude runs) and session_stdin. Sets session_rc; cur_claude and cur_dog are set while it runs, for the signal handler. fd 3 must be
# open. A file <folder>/timeout says the time limit stopped it.
session_rc=0
run_session() {
  local d="$1" a end base_args
  base_args=(); while IFS= read -r a; do base_args+=("$a"); done <<EOT
$(claude_cmd "$d")
EOT
  set -m   # each background job below gets a process group of its own
  ( cd "${session_dir:-$d/ws/repo}" && exec env -i "${envargs[@]}" "${base_args[@]}" ) < "${session_stdin:-$d/prompt.txt}" > "$d/stream.jsonl" 2> "$d/stderr.txt" 3>&- &
  cur_claude=$!
  # the watchdog: sleeps until the limit, then stops claude and its children. Whoever stops it writes dogstop first.
  ( end=$((SECONDS + limit)); while [ "$SECONDS" -lt "$end" ] && [ ! -e "$d/dogstop" ]; do sleep $((end - SECONDS)); done
    [ -e "$d/dogstop" ] || { : > "$d/timeout"; killtree "$cur_claude"; } ) >/dev/null 2>&1 3>&- &
  cur_dog=$!; disown "$cur_dog" 2>/dev/null
  set +m
  { wait "$cur_claude"; session_rc=$?; } 2>/dev/null
  : > "$d/dogstop"; killtree "$cur_dog"; cur_claude=""; cur_dog=""
}
# read_stream <stream.jsonl>: sets res (the result line), models, agents (JSON lists), cost (empty when unusable) and sub.
read_stream() {
  res="$(jq -cs '[.[] | select(.type == "result")] | last // empty' "$1" 2>/dev/null)"
  models="$(jq -cs '([.[] | select(.type == "assistant") | .message.model // empty] + ([.[] | select(.type == "result") | .modelUsage // {} | keys[]])) | unique | map(select(. != "<synthetic>"))' "$1" 2>/dev/null)"; [ -n "$models" ] || models='[]'
  agents="$(jq -cs '[.[] | select(.type == "assistant") | .message.content[]? | select(.type == "tool_use" and (.name == "Agent" or .name == "Task")) | .input.subagent_type // "general-purpose"]' "$1" 2>/dev/null)"; [ -n "$agents" ] || agents='[]'
  cost=""; [ -z "$res" ] || cost="$(printf '%s' "$res" | jq -r '.total_cost_usd | if type == "number" and . >= 0 and . < 1000000 then . else empty end' 2>/dev/null)"
  sub=""; [ -z "$res" ] || sub="$(printf '%s' "$res" | jq -r '.subtype // ""')"
}

claude_cmd() { # prints the claude command line, one argument per line
  printf '%s\n' claude -p --model "$model" --effort "$effort" --max-budget-usd "$cap" --output-format stream-json --verbose \
    --permission-mode dontAsk --allowedTools "$tools" --no-session-persistence --add-dir "$1/ws"
}

descendants() { local c; for c in $(ps -A -o pid= -o ppid= 2>/dev/null | awk -v p="$1" '$2 == p { print $1 }'); do echo "$c"; descendants "$c"; done; }
# claude and the watchdog each start in a process group of their own (set -m around the start), so the group is killed as a whole.
# The ppid chain is followed as well, for a child that left the group but still has a parent. A process that left the group and was
# orphaned (setsid, then the parent exits) cannot be found from here.
killtree() { local p l; l="$(descendants "$1")"; kill -KILL -- "-$1" 2>/dev/null; for p in $l "$1"; do kill -KILL "$p" 2>/dev/null; done; return 0; }
# The key or token is in the environment of the model's shell, so it can end up in what claude printed or wrote. After a run the
# exact value of every secret variable passed on (every name in VS_PASS_ENV counts) is replaced in all files of the run folder, by
# <redacted:NAME>. Not in .git: a key that was committed stays readable there, so the runner looks for it (objects, config, COMMIT_EDITMSG, logs of every repo under ws/) and warns by name, or warns that it could not look. A value
# under 8 characters is not replaced (it would mangle other text): the runner says so by name. Values are never printed.
# The values are read from the environment, never from a command line.
redact_run() { # <rundir>
  [ -n "$secret_names" ] || return 0
  # shellcheck disable=SC2086
  python3 -B -I -c '
import json, os, stat, subprocess, sys
vals = []
for n in sys.argv[2:]:
    v = os.environ.get(n, "")
    if v and len(v) < 8:
        sys.stderr.write("warning: %s is too short (under 8 characters) to be replaced safely, it stays in the kept files of %s\n" % (n, sys.argv[1]))
    if len(v) >= 8:
        for form in {v, json.dumps(v)[1:-1]}:
            vals.append((form.encode(), n))
# a file that cannot be read or written does not stop the pass over the others, and the status says that it failed
failed = []
for d, ds, fs in os.walk(sys.argv[1], onerror=failed.append):
    if ".git" in ds:
        ds.remove(".git")
    for f in fs:
        p = os.path.join(d, f)
        # an archive that the caller made and checked: a replacement inside it would damage it. Named by the caller, because
        # a session can give a file of its own any name
        if p == os.environ.get("VS_KEPT_ARCHIVE"):
            continue
        try:
            # a link has no content of its own, and reading a pipe would never end
            if not stat.S_ISREG(os.lstat(p).st_mode):
                continue
            b = open(p, "rb").read()
            o = b
            for v, r in vals:
                o = o.replace(v, ("<redacted:%s>" % r).encode())
            if o != b:
                open(p, "wb").write(o)
        except OSError as e:
            failed.append(e)
# a key that the model committed is in the objects of the kept repo, and one can sit in the other files of .git (config,
# COMMIT_EDITMSG, logs): look in both, and say which variable (and which file), never the value. When the objects cannot be read
# (git fails, or runs past VS_SCAN_TIMEOUT seconds, 60 by default), say that the repo could not be checked.
def check(repo):
    gitdir = os.path.join(repo, ".git")
    if not (vals and os.path.isdir(gitdir)):
        return
    try:
        secs = int(os.environ.get("VS_SCAN_TIMEOUT", "60"))
    except ValueError:
        secs = 60
    objs, ok = b"", True
    try:
        p = subprocess.run(["git", "-C", repo, "cat-file", "--batch-all-objects", "--batch"], capture_output=True, timeout=max(secs, 1))
        if p.returncode != 0:
            ok = False
        objs = p.stdout
    except Exception:
        ok = False
    files = {}
    def unreadable(e):
        nonlocal ok
        ok = False
    for d, ds, fs in os.walk(gitdir, onerror=unreadable):
        if d == gitdir and "objects" in ds:
            ds.remove("objects")
        for f in fs:
            fp = os.path.join(d, f)
            if os.path.islink(fp):
                continue
            try:
                files[os.path.relpath(fp, repo)] = open(fp, "rb").read()
            except OSError:
                ok = False
    for n in sorted({r for _, r in vals}):
        mine = [v for v, r in vals if r == n]
        if any(v in objs for v in mine):
            sys.stderr.write("warning: the value of %s is in a git object of %s. Look there before you share this run folder\n" % (n, repo))
        for fn in sorted(files):
            if any(v in files[fn] for v in mine):
                sys.stderr.write("warning: the value of %s is in %s of %s. Look there before you share this run folder\n" % (n, fn, repo))
    if not ok:
        sys.stderr.write("warning: could not check the git data of %s for a leaked key (git failed, ran out of time, or a file could not be read). Look there before you share this run folder\n" % repo)
# every repo of the workspace: most runners have ws/repo, one has several under other names
ws = os.path.join(sys.argv[1], "ws")
for name in sorted(os.listdir(ws)) if os.path.isdir(ws) else []:
    check(os.path.join(ws, name))
sys.exit(1 if failed else 0)
' "$1" $secret_names 2>&3 || { echo "warning: could not remove the secrets from $1" >&3; return 1; }
}

# What goes to the console or into a record is redacted BEFORE it is cut short: a key cut in two no longer matches its value.
redact_text() { # stdin to stdout, every secret value replaced as in redact_run; nothing comes out when that fails
  [ -n "$secret_names" ] || { cat; return; }
  # shellcheck disable=SC2086
  python3 -B -I -c '
import json, os, sys
b = sys.stdin.buffer.read()
for n in sys.argv[1:]:
    v = os.environ.get(n, "")
    if len(v) >= 8:
        for form in {v, json.dumps(v)[1:-1]}:
            b = b.replace(form.encode(), ("<redacted:%s>" % n).encode())
sys.stdout.buffer.write(b)
' $secret_names
}
# run_error <result line> <stderr file>: one short redacted line on why a run gave no result
run_error() {
  printf '%s %s' "$(printf '%s' "$1" | jq -r '.result // empty' 2>/dev/null | redact_text | head -c 150)" "$(redact_text < "$2" | head -c 150)" | tr '\n' ' '
}

# ---- money ----
# One number per run folder: the cost counted in its record, and the cap for a folder whose record is missing, unreadable or holds
# anything but a finite number of 0 or more (a run that is gone without a record may have spent money, so it never counts as 0).
# The run folders that count. A runner with another layout defines its own after sourcing this file (run-chain.sh).
spend_dirs() { find "$out" -mindepth 2 -maxdepth 2 -type d \( -name 'plain-*' -o -name 'kit-*' \) 2>/dev/null; }
spent_now() { # spent under $out so far
  local d v
  {
    echo 0
    while IFS= read -r d; do
      [ -n "$d" ] || continue
      v="$(jq -r 'if (.cost_counted | type) == "number" and .cost_counted >= 0 and .cost_counted < 1000000 then .cost_counted else "bad" end' "$d/record.json" 2>/dev/null)"
      case "$v" in ''|bad|*[!0-9.eE+-]*) echo "$cap" ;; *) echo "$v" ;; esac
    done <<EOD
$(spend_dirs)
EOD
  } | awk '{ s += $1 } END { printf "%.4f\n", s }'
}

# ---- the lock ----
# One runner per out folder: two of them would each read the spend before the other has written its run, and together pass --total.
# mkdir is atomic. A lock left behind by a runner that was killed hard is never taken over: the message says what holds it.
take_lock() {
  lockd="$out/.lock"; have_lock=0
  if ! mkdir "$lockd" 2>/dev/null; then
    holder="$(cat "$lockd/holder" 2>/dev/null | tr '\n' ' ')"; hp="$(cat "$lockd/pid" 2>/dev/null)"; alive="no pid recorded"
    if [ -n "$hp" ]; then if kill -0 "$hp" 2>/dev/null; then alive="that process is still running"; else alive="that process is gone"; fi; fi
    echo "error: $lockd is held by another run: ${holder:-unknown} ($alive). Nothing was started." >&2
    echo "  Two runners on one folder could together pass --total. If no run is going on any more (it was killed hard), remove the lock: rm -r '$lockd'" >&2
    exit 2
  fi
  have_lock=1; echo "$$" > "$lockd/pid"; echo "pid $$, started $(date '+%Y-%m-%d %H:%M:%S')" > "$lockd/holder"
  release_lock() { if [ "$have_lock" = 1 ]; then have_lock=0; rm -rf "$lockd"; fi; }
  trap release_lock EXIT
}
