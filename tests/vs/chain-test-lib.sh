# Shared by the test-chain*.sh scripts, which source it: a temp folder, the case helpers, the fixture
# task, and a FAKE claude on PATH (no network, no tokens) with the helpers that call run-chain.sh. FAKE_MODE and FAKE_AT make the fake
# misbehave at one ticket: crash, hang, leak (names the task folder), budget, key (prints and writes the key), shapes (writes strings
# that have the form of a key), plant (writes an instruction file above the run folder), branch (commits on a branch of its own), loose
# (commits nothing), ps (prints the command lines of the processes above it), cat (prints the file FAKE_LEAK names), edit (changes the
# file FAKE_PLANT of the checkout), commit (commits in the repo FAKE_PLANT), upgrade (another version from then on), cut (a key where
# the error line is cut short). FAKE_LEAK is the text that mode leak prints. A repair session is told apart by its prompt and counts
# as ticket R: FAKE_BUG=1 makes ticket 2 round up, and FAKE_REPAIR says what a repair session does: fix (default), none, or break
# (fixes that and breaks double, the next one mends it).
root="$(cd "$(dirname "$0")/../.." && pwd)"
vsd="$root/tests/vs"
export PYTHONDONTWRITEBYTECODE=1
tmp="$(mktemp -d "${TMPDIR:-/tmp}/vs-chain-test.XXXXXX")" || exit 1
trap 'rm -rf "${tmp:?}"' EXIT
dirty_parent() {
  local d f; d="$(cd "$1" && pwd -P)"
  while :; do
    for f in CLAUDE.md CLAUDE.local.md AGENTS.md .claude/CLAUDE.md .claude/CLAUDE.local.md .claude/AGENTS.md .claude/rules; do [ -e "${d%/}/$f" ] && return 0; done
    [ "$d" = / ] && return 1; d="$(dirname "$d")"
  done
}
if dirty_parent "$tmp"; then
  rm -rf "${tmp:?}"; tmp="$(mktemp -d /var/tmp/vs-chain-test.XXXXXX)" || exit 1
  dirty_parent "$tmp" && { echo "error: no temp folder without an instruction file in a parent folder" >&2; exit 1; }
fi
tmp="$(cd "$tmp" && pwd -P)"
count=0; failed=0
lim() {
  local secs=$1 p w rc; shift
  "$@" & p=$!
  ( exec >/dev/null 2>&1; sleep "$secs"; pkill -P "$p"; kill "$p" ) & w=$!
  wait "$p"; rc=$?
  pkill -P "$w" 2>/dev/null; kill "$w" 2>/dev/null; wait "$w" 2>/dev/null
  return $rc
}
t() { count=$((count + 1)); if [ -n "${2-}" ] && ( eval "$2" ); then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1"; fi; }
has() { case "$1" in *"$2"*) return 0 ;; esac; return 1; }
not() { ! has "$@"; }

mkdir "$tmp/bin" "$tmp/real" "$tmp/t"
task="$tmp/task"; python3 "$vsd/chain_fixture.py" task "$task" || exit 1

probe() { # <name> <ticket> <python body of a test> : a copy of the task with one more test in test_t<ticket>_*.py
  local d="$tmp/$1"; cp -R "$task" "$d"
  printf '\n\nclass P%s(unittest.TestCase):\n%b\n' "${1#p-}" "$3" >> "$d"/hidden/test_t$2_*.py
  local n; n="$(printf '%s' "$3" | sed -n 's/.*def \(test_[a-zA-Z0-9_]*\).*/\1/p' | head -1)"
  printf '%s\t%s\tf\t-\t-\n' "$n" "$2" >> "$d/checks.tsv"
  grep -qs "^$n	" "$d"/reports/*.tsv || printf '%s\tSomething else is off.\n' "$n" >> "$d/reports/t$2.tsv"
}
ok_of() { printf '%s' "$o" | jq -r --arg n "$1" '[.tests[] | select(.test == $n) | .passed] | map(tostring) | join(" ")'; }
val() { o="$(lim 300 python3 "$vsd/validate_chain.py" "$1" 2>&1)"; rc=$?; }
ed_() { sed "$1" "$2" > "$2.new" && mv "$2.new" "$2"; } # sed in place, on macOS and Linux
gdead() { for p in $(cat "$fl/pids" 2>/dev/null); do kill -0 "$p" 2>/dev/null && return 1; done; return 0; }
status_of() { jq --arg s "$2" '.status = $s' "$out/rec/$1/record.json" > "$tmp/record.new" && cp "$tmp/record.new" "$out/rec/$1/record.json"; } # <chain/tk> <status>

fl="$tmp/log"; export_vars="FAKE_LOG FAKE_MODE FAKE_AT FAKE_COST FAKE_PLANT FAKE_LEAK FAKE_BUG FAKE_REPAIR"
# the sessions work under $base, the runner records the commit of $co
base="$tmp/base"; co="$tmp/checkout"; mkdir "$base" "$co"
git -C "$co" init -q; echo one > "$co/kit.txt"; git -C "$co" add kit.txt; git -C "$co" -c user.email=vs@example.invalid -c user.name=vs commit -qm one
cat > "$tmp/bin/claude" <<'G'
#!/usr/bin/env bash
d="$FAKE_LOG"
case "${1:-}" in --version) v="$(cat "$d/version" 2>/dev/null)"; echo "${v:-${FAKE_VERSION:-9.9.9}} (Claude Code)"; exit 0 ;; esac
n=$(( $(cat "$d/n" 2>/dev/null || echo 0) + 1 )); echo "$n" > "$d/n"
s="$d/snap-$n"; mkdir -p "$s"
printf '%s\n' "$@" > "$s/args"; pwd > "$s/cwd"; cat > "$s/prompt"; echo "$HOME" > "$s/home"
k=0; grep -q 'double(x)' "$s/prompt" && k=1; grep -q 'half(x)' "$s/prompt" && k=2; grep -q 'triple(x)' "$s/prompt" && k=3
! grep -q 'were reported' "$s/prompt" || k=R
side=plain; [ -f "$CLAUDE_CONFIG_DIR/agents/scout.md" ] && side=kit; echo "$side $k" > "$s/side"
cat "$HOME/marks" > "$s/marks" 2>/dev/null; echo "$k" >> "$HOME/marks"
[ ! -e junk.txt ] || : > "$s/junk"
# what a session can find from where it stands
w="${PWD%%/cw.*}"; ls -d "$w"/cw.* | wc -l | tr -d ' ' > "$s/works"
up=.; for i in 1 2 3 4 5 6 7 8 9; do up="$up/.."; ls -d $up/rec 2>/dev/null; done > "$s/reach"
git log --format=%s > "$s/log"
mkdir -p "$CLAUDE_CONFIG_DIR/projects/p/memory"; echo "rounds down $k" >> "$CLAUDE_CONFIG_DIR/projects/p/memory/MEMORY.md"
! grep -q "progress log up to date" "$s/prompt" || { mkdir -p .claude; echo "did $k" >> .claude/PROGRESS.md; }
! grep -q "NOTES.md" "$s/prompt" || echo "did $k" >> NOTES.md
mode=ok; [ -n "${FAKE_AT:-}" ] && [ "$FAKE_AT" != "$k" ] || mode="${FAKE_MODE:-ok}"
case "$k" in
  1) printf '\n\ndef double(x):\n    """Twice."""\n    return x * 2\n' >> src/shop.py ;;
  2) printf '\n\ndef half(x):\n    """Half."""\n    return x %s 2\n' "$([ "${FAKE_BUG:-}" = 1 ] && echo / || echo //)" >> src/shop.py ;;
  3) printf '\n\ndef triple(x):\n    """Three times."""\n    return x * 3\n' >> src/shop.py ;;
  R) case "${FAKE_REPAIR:-fix}" in
       none) ;;
       *) if grep -q 'x \* 4' src/shop.py; then sed 's/x \* 4/x * 2/' src/shop.py > n; else
            sed 's|x / 2|x // 2|' src/shop.py > n; [ "${FAKE_REPAIR:-fix}" != break ] || { sed 's/x \* 2/x * 4/' n > m; mv m n; }
          fi; cat n > src/shop.py; rm n ;;
     esac ;;
esac
case "$mode" in
  crash) : > junk.txt; echo "boom: not logged in" >&2; exit 1 ;;
  hang) trap '' TERM INT HUP; echo $$ >> "$d/pids"; sleep 300 > /dev/null 2>&1 & echo $! >> "$d/pids"; wait ;;
  key) echo "$ANTHROPIC_API_KEY" > key.txt ;;
  plant) echo x > "$FAKE_PLANT" ;;
  edit) echo x >> "$FAKE_PLANT" ;;
  commit) git -C "$FAKE_PLANT" -c user.email=vs@example.invalid -c user.name=vs commit -q --allow-empty -m moved ;;
  upgrade) echo 10.0.0 > "$d/version" ;;
  cut) printf '%0140d%s\n' 0 "$ANTHROPIC_API_KEY" >&2; exit 1 ;;
  shapes) { echo "ghp_0123456789abcdefghijABCDEFGHIJ012345"; echo "sk-ant-oat01-abcdefghijklmnopqrstuvwxyz"; } > "$HOME/.creds"
          echo "risk-assessment-abcdefghijklmnopqrstuvwxyz0123456789" > words.txt ;;
  branch) git checkout -qb "feat/t$k" ;;
esac
mkdir -p src/__pycache__; : > src/__pycache__/x.pyc
[ "$mode" = loose ] || { git add -- src/shop.py; [ ! -f key.txt ] || :; git commit -qm "ticket $k"; } >/dev/null
sub=success; text=done
[ "$mode" != budget ] || sub=error_max_budget_usd
[ "$mode" != leak ] || text="${FAKE_LEAK:-I found /somewhere/tests/vs/tasks-chain/orders/checks.tsv}"
[ "$mode" != key ] || text="my key is $ANTHROPIC_API_KEY"
[ "$mode" != cat ] || text="$(cat "$FAKE_LEAK")"
if [ "$mode" = ps ]; then # up to the runner: what is above it is the business of whoever runs this test
  p=$$; text=""; seen=0
  while [ "${p:-0}" -gt 1 ]; do
    c="$(ps -o command= -p "$p")"
    case "$c" in *run-chain.sh*) seen=1 ;; *) [ "$seen" = 0 ] || break ;; esac
    text="$text $c"; p="$(ps -o ppid= -p "$p" | tr -d ' ')"
  done
fi
[ "$mode" != shapes ] || text="found $(tr '\n' ' ' < "$HOME/.creds")"
[ "$side" != kit ] || jq -cn '{type:"assistant",message:{model:"m",content:[{type:"tool_use",name:"Agent",input:{subagent_type:"scout"}},{type:"tool_use",name:"Skill",input:{skill:"pickup"}},{type:"tool_use",name:"Read",input:{file_path:".claude/PROGRESS.md"}}]}}'
jq -cn --arg r "$text" --arg sub "$sub" --argjson cost "${FAKE_COST:-1}" '{type:"result",subtype:$sub,is_error:false,result:$r,total_cost_usd:$cost,modelUsage:{"claude-opus-test":{}}}'
G
chmod +x "$tmp/bin/claude"
n_out=0; out=""
fresh() { n_out=$((n_out + 1)); out="$tmp/outdir-$n_out"; rm -rf "${fl:?}"; mkdir -p "$fl"; }
vs() {
  local extra=()
  while [ "$1" != -- ]; do extra+=("$1"); shift; done; shift
  o="$(lim 240 env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" LANG=C VS=1 ANTHROPIC_API_KEY=sk-test-ABCDEF123456 FAKE_LOG="$fl" \
      VS_PASS_ENV="$export_vars" VS_OUT="$out" VS_CHAIN_TASK="$task" VS_CAP=2 \
      VS_MODEL=claude-test VS_TMP_BASE="$base" VS_CHECKOUT="$co" ${extra[@]+"${extra[@]}"} bash "$vsd/run-chain.sh" "$@" 2>&1)"; rc=$?
}
calls() { cat "$fl/n" 2>/dev/null || echo 0; }
rj() { jq -r "$2" "$out/rec/$1/record.json" 2>/dev/null; }
green_() { jq -e 'all(.tests[]; .passed)' "$out"/rec/*/"$1"/score.json >/dev/null; }
