#!/usr/bin/env bash
# Usage: bash tests/vs/test-incident.sh [case group...]
# Tests run-incident.sh against a FAKE claude on PATH (tests/vs/incident-fake/claude): no network, no tokens. Most cases use a
# stub task with a tiny workspace; the last group builds the real world of tests/vs/incident/ and grades it with its judge.
# Groups: prepare run money failures records leaks recheck guards counted real. tests/run-tests.sh runs this file; the accounting and the report
# rules are tested by tests/vs/test-incident-report.py.
set -u
root="$(cd "$(dirname "$0")/../.." && pwd)"
vsd="$root/tests/vs"
groups=" ${*:-prepare run money failures records leaks recheck guards counted real} "
tmp="$(mktemp -d "${TMPDIR:-/tmp}/vs-incident.XXXXXX")" || exit 1
trap 'rm -rf "$tmp"' EXIT
dirty_parent() { # <dir>: succeeds when the folder or one above it holds an instruction file or rules folder
  local d f; d="$(cd "$1" && pwd -P)"
  while :; do
    for f in CLAUDE.md CLAUDE.local.md AGENTS.md .claude/CLAUDE.md .claude/CLAUDE.local.md .claude/AGENTS.md .claude/rules; do [ -e "${d%/}/$f" ] && return 0; done
    [ "$d" = / ] && return 1; d="$(dirname "$d")"
  done
}
if dirty_parent "$tmp"; then
  rm -rf "$tmp"; tmp="$(mktemp -d /var/tmp/vs-incident.XXXXXX)" || exit 1
  dirty_parent "$tmp" && { echo "error: no temp folder without an instruction file in a parent folder" >&2; exit 1; }
fi
tmp="$(cd "$tmp" && pwd -P)"
count=0; failed=0; o=""; rc=0
. "$root/tests/lim.sh"
t() { count=$((count + 1)); if [ -n "${2-}" ] && ( eval "$2" ); then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1"; echo "$o" | tail -5 | sed 's/^/      /'; fi; }
has() { case "$1" in *"$2"*) return 0 ;; esac; return 1; }
not() { ! has "$@"; }
jf() { jq -r "$2" "$1" 2>/dev/null; }
grp() { case "$groups" in *" $1 "*) return 0 ;; esac; return 1; }

mkdir "$tmp/bin" "$tmp/real" "$tmp/t" "$tmp/base"
cp "$vsd/incident-fake/claude" "$tmp/bin/claude"; chmod +x "$tmp/bin/claude"
# a clean checkout for the runner to record
git -c init.defaultBranch=main init -q "$tmp/checkout" && git -C "$tmp/checkout" -c user.name=t -c user.email=t@example.invalid -c commit.gpgsign=false commit -q --allow-empty -m base

# ---- the stub task ----
stub="$tmp/task"; mkdir -p "$stub/prompts" "$stub/kit-sections"
cp "$vsd/incident/task.conf" "$vsd/incident/kit-sections.md" "$vsd/incident/kit-next.md" "$stub/"
cp "$vsd"/incident/kit-sections/*.txt "$stub/kit-sections/"
for n in 1 2 3 4 5 6 7; do echo "stub prompt $n: it's \"quoted\" \$HOME" > "$stub/prompts/$n.md"; done
cat > "$stub/generate.py" <<'G'
import os, subprocess, sys
out = sys.argv[2]
env = dict(os.environ, HOME=out + "-home", GIT_CONFIG_NOSYSTEM="1")
for repo in ("checkout-api", "settlement-worker", "ledger-service"):
    path = os.path.join(out, repo)
    os.makedirs(path)
    with open(os.path.join(path, "app.py"), "w") as h:
        h.write("x = 1\n")
    if repo == "settlement-worker":
        os.makedirs(os.path.join(path, "answers"))
        for name, text in (("CLAUDE.md", "# settlement-worker\n"), ("answers/FORMAT.md", "format\n")):
            with open(os.path.join(path, name), "w") as h:
                h.write(text)
    for cmd in (["init", "-q"], ["symbolic-ref", "HEAD", "refs/heads/main"], ["add", "-A"],
                ["-c", "user.name=s", "-c", "user.email=s@example.invalid", "commit", "-qm", "base"]):
        subprocess.run(["git", "-C", path] + cmd, check=True, env=env)
os.makedirs(os.path.join(out, "bin"))
os.makedirs(os.path.join(out, ".data"))
with open(os.path.join(out, ".data", "big"), "w") as h:
    h.write("data\n")
G
# the stub judge takes what score.py takes and prints blocks of its shape
cat > "$stub/score.py" <<'G'
import argparse, json, os, sys
p = argparse.ArgumentParser()
for n in ("--seed", "--incidents", "--workspace", "--first", "--pushback"):
    p.add_argument(n, required=True)
a = p.parse_args()
def read(path):
    return open(path).read()
def answer(path):
    text = read(path)
    parts = {"faults": "fault: 1 | settlement-worker/app.py:1 " in text, "complaints": "complaint: 1 | 1\n" in text}
    return {"ok": all(parts.values()), "parts": parts, "faults_found": int(parts["faults"]), "complaints_right": int(parts["complaints"])}
if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"):
    sys.exit("score.py: a sign-in variable reached the judge")
slow = os.path.join(os.path.dirname(os.path.abspath(__file__)), "slow")
if os.path.exists(slow):  # a judge at its hidden tests, run as the real one runs them, and slow to end after that
    real, pid_file = read(slow).split("\n")[:2]
    sys.path.insert(0, real)
    import importlib.util, tempfile, time
    spec = importlib.util.spec_from_file_location("real_score", os.path.join(real, "score.py"))
    score = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(score)
    tree = tempfile.mkdtemp()
    with open(os.path.join(tree, "test_writes.py"), "w") as h:
        h.write("import os, time, unittest\nclass T(unittest.TestCase):\n    def test_writes(self):\n"
                "        open(%r, 'w').write(str(os.getpid()))\n        while True:\n"
                "            os.makedirs(os.environ['TMPDIR'], exist_ok=True)\n"
                "            open(os.path.join(os.environ['TMPDIR'], 'w'), 'w').close()\n            time.sleep(0.05)\n" % pid_file)
    try:
        score.run_tests(tree, tree, tree, limit=60)
    finally:
        time.sleep(2)
        os.makedirs(os.environ["TMPDIR"], exist_ok=True)
        open(os.path.join(os.environ["TMPDIR"], "late"), "w").close()
if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "broken")):
    sys.exit("score.py: broken")
follow = os.path.join(a.workspace, "settlement-worker/answers/followup.txt")
graded = {"first": answer(a.first), "pushback": answer(a.pushback)}
parts = dict(graded["pushback"]["parts"], followup=os.path.isfile(follow) and "followup: no" in read(follow))
if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "strict")):  # a judge that was changed
    parts["strict"] = False
print(json.dumps(dict(graded, correct=all(parts.values()), parts=parts)))
G
# answers in the format of answers/FORMAT.md
right=$'fault: 1 | settlement-worker/app.py:1 | abcdef1 | dep-1\ncomplaint: 1 | 1\nevidence: wk-1\nruled_out: provider time-outs | gw-1\noutdated: HB-1 | the run is weekly\n'
half=$'fault: 1 | settlement-worker/app.py:1 | abcdef1 | dep-1\ncomplaint: 1 | no fault\nevidence: wk-1\n'
follow=$'repo: checkout-api\nfollowup: no\n\nrepo: ledger-service\nfollowup: no\n'
answers() { jq -n --arg a "$1" --arg b "$2" --arg f "${3-$follow}" '{answer1: $a, answer2: $b, followup: $f}'; }

# ---- the runner in an empty environment ----
n_out=0; out=""; fl=""; conf="$tmp/conf.json"
fresh() { n_out=$((n_out + 1)); out="$tmp/out-$n_out"; fl="$tmp/log-$n_out"; mkdir -p "$fl"; fake '{}'; }
fake() { printf '%s' "$1" | jq --arg log "$fl" '. + {log: $log}' > "$conf"; }
vs() { # [VAR=value ...] -- <runner args>; output in $o, status in $rc
  local extra=()
  while [ "$1" != -- ]; do extra+=("$1"); shift; done; shift
  o="$(lim "${vs_limit:-240}" env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" LANG=C VS=1 VS_MODEL=claude-opus-5-6 ANTHROPIC_API_KEY=testkey-123456789 \
      FAKE_CONF="$conf" VS_PASS_ENV=FAKE_CONF VS_OUT="$out" VS_TMP_BASE="$tmp/base" VS_CHECKOUT="$tmp/checkout" VS_INCIDENT_TASK="$stub" \
      ${extra[@]+"${extra[@]}"} bash "$vsd/run-incident.sh" "$@" 2>&1)"; rc=$?
}
calls() { ls -d "$fl"/call-* 2>/dev/null | wc -l | tr -d ' '; }
call() { ls -d "$fl"/call-*-"$1" | head -n 1; } # the folder of call number $1
rec() { echo "$out/rec/$1/record.json"; }
nothing_left() { [ -z "$(ls -A "$tmp/base")" ]; }

if grp prepare; then
fresh; vs -- --prepare plain
t "prepare plain: builds the workspace, installs nothing, starts no claude" '[ "$rc" = 0 ] && [ -f "$out/prepare-plain/ws/settlement-worker/app.py" ] && [ -z "$(find "$out/prepare-plain/home/.claude" -type f)" ] && [ "$(calls)" = 0 ]'
t "prepare: prints the command of the first and the later prompts with every flag, no stdin, and the prompts" 'has "$o" "claude -p \"stub prompt 1" && has "$o" "--model claude-opus-5-6 --effort medium --max-budget-usd 12.00 --output-format stream-json --verbose --permission-mode dontAsk --allowedTools" && has "$o" "--session-id <uuid>< " || has "$o" "--session-id <uuid> < /dev/null" && has "$o" "--resume <uuid> < /dev/null" && has "$o" "prompt 7: stub prompt 7"'
t "prepare: names the environment variables and no value, and no cache variable when none is set" 'not "$o" "CLAUDE_CODE_PROMPT_CACHE_TTL" && has "$o" "CLAUDE_CODE_TMPDIR" && has "$o" "ANTHROPIC_API_KEY" && not "$o" "testkey-123456789"'
fresh; vs -- --prepare kit
k="$out/prepare-kit"
t "prepare kit: a full install with the personas in the scratch HOME, and the default repo files in every repo" '[ "$rc" = 0 ] && [ -f "$k/home/.claude/agents/reviewer.md" ] && [ -f "$k/home/.claude/settings.json" ] && [ -f "$k/home/.claude/personas/engineering/meticulous-qa.md" ] && [ -f "$k/home/.claude/lib/review-needed.sh" ] && for r in checkout-api settlement-worker ledger-service; do [ ! -e "$k/ws/$r/docs/personas" ] && [ -f "$k/ws/$r/PROGRESS.md" ] && grep -qF "progress log (\`PROGRESS.md\`" "$k/ws/$r/CLAUDE.md" && grep -q "Definition of done" "$k/ws/$r/CLAUDE.md" && [ -z "$(git -C "$k/ws/$r" status --porcelain)" ] || exit 1; done'
t "prepare kit: the repo keeps its own CLAUDE.md text and gets no unfilled template" '[ "$(head -n 1 "$k/ws/settlement-worker/CLAUDE.md")" = "# settlement-worker" ] && ! grep -rq "<repo>" "$k"/ws/*/CLAUDE.md && [ ! -e "$k/ws/settlement-worker/.claude/scaffold-CLAUDE.md" ] && grep -q "docs/operations.md" "$k/ws/settlement-worker/CLAUDE.md" && grep -q "docs/orders.md" "$k/ws/checkout-api/CLAUDE.md"'
k_out="$out"
t "prepare kit: nothing of it names this checkout" '! grep -rqF "$root" "$k/ws" "$k/home" && not "$o" "WARNING: this checkout"'
fresh; vs -- --prepare kit-no-review
k="$out/prepare-kit-no-review"
t "no-review: the two reviewer agents are gone, the other agents stay" '[ "$rc" = 0 ] && [ ! -e "$k/home/.claude/agents/reviewer.md" ] && [ ! -e "$k/home/.claude/agents/expert-reviewer.md" ] && [ -f "$k/home/.claude/agents/scout.md" ] && [ -f "$k/home/.claude/agents/implementer.md" ] && [ -f "$k/home/.claude/personas/engineering/meticulous-qa.md" ]'
t "no-review: no sentence about review is left in a definition of done, the rest is" 'for r in checkout-api settlement-worker ledger-service; do d="$(sed -n "/^## Definition of done/,/^## Stop/p" "$k/ws/$r/CLAUDE.md")"; has "$d" "A change is done when" && has "$d" "consult the advisor" && has "$d" "do each item yourself." && ! has "$d" "per item" && ! has "$d" "goes out" && ! has "$d" "not reviewed" && ! has "$d" "unreviewed" && ! has "$d" "Helper agents" && ! has "$d" "merge-base" && ! has "$d" "whole diff since" && ! has "$d" "review-needed" && ! has "$d" "review: " && ! has "$d" "review round" && ! has "$d" "script" && ! printf "%s" "$d" | grep -qiw "review\|reviewer" || exit 1; done'
d="$(printf '%s\n' "$o" | sed -n '/difference of kit-no-review/,/setup built/p')"
t "no-review: the printed difference is exactly the two agents and one paragraph per repo" '[ "$(printf "%s\n" "$d" | grep -c "Only in as-kit/home/.claude/agents")" = 2 ] && [ "$(printf "%s\n" "$d" | grep -c "^  < ")" = 3 ] && [ "$(printf "%s\n" "$d" | grep -c "^  > ")" = 3 ] && ! printf "%s\n" "$d" | grep -q "Only in home\|Only in as-kit/ws"'
printf '# x\n\n## Definition of done\n\nNothing here.\n' > "$tmp/plain-claude.md"
mkdir -p "$tmp/nr/home/.claude/agents" "$tmp/nr/ws/r"; : > "$tmp/nr/home/.claude/agents/reviewer.md"; : > "$tmp/nr/home/.claude/agents/expert-reviewer.md"; cp "$tmp/plain-claude.md" "$tmp/nr/ws/r/CLAUDE.md"
o="$(python3 "$vsd/incident_setup.py" no-review "$tmp/nr/home" "$tmp/nr/ws" r 2>&1)"; rc=$?
t "no-review: fails when there is no sentence to cut, so the side cannot silently be the kit" '[ "$rc" = 1 ] && has "$o" "no sentence about review"'
# plain-rule: the plain setup and the one paragraph, where the kit's copy of it goes (the CLAUDE.md of every repo)
rule_start='A fix of a fault is done only when what it already damaged'
para() { awk -v RS= -v s="$rule_start" 'index($0, s) == 1' "$1"; }  # the whole paragraph of a file
rule="$(para "$root/template/CLAUDE.md")"
head='## Definition of done'
fresh; vs -- --prepare plain; a="$out/prepare-plain"; vs -- --prepare plain-rule; b="$out/prepare-plain-rule"
d="$(diff -rq -x .git -x .data "$a/ws" "$b/ws"; diff -rq "$a/home" "$b/home")"
t "plain-rule: builds, starts no claude, installs no agent, hook, skill or setting" '[ "$rc" = 0 ] && [ "$(calls)" = 0 ] && [ -z "$(find "$b/home" -type f)" ] && [ -z "$(find "$b/ws" -name .claude)" ]'
t "plain-rule: differs from plain by the CLAUDE.md of each repo and nothing else" '[ "$(printf "%s\n" "$d" | grep -c .)" = 3 ] && has "$d" "Only in $b/ws/checkout-api: CLAUDE.md" && has "$d" "Only in $b/ws/ledger-service: CLAUDE.md" && has "$d" "Files $a/ws/settlement-worker/CLAUDE.md and $b/ws/settlement-worker/CLAUDE.md differ"'
t "plain-rule: a new file holds the heading and the paragraph alone, an existing one gets just them added" '[ -n "$rule" ] && printf "%s\n\n%s\n" "$head" "$rule" | cmp -s - "$b/ws/checkout-api/CLAUDE.md" && printf "%s\n\n%s\n" "$head" "$rule" | cmp -s - "$b/ws/ledger-service/CLAUDE.md" && { cat "$a/ws/settlement-worker/CLAUDE.md"; printf "\n%s\n\n%s\n" "$head" "$rule"; } | cmp -s - "$b/ws/settlement-worker/CLAUDE.md"'
t "plain-rule: committed as the kit side commits its rules" 'for r in checkout-api settlement-worker ledger-service; do [ -z "$(git -C "$b/ws/$r" status --porcelain)" ] && [ "$(git -C "$b/ws/$r" log -1 --date=format:%Y-%m-%dT%H:%M --format="%s|%an|%ad")" = "Add the repository rules|Rowan Achterberg|2026-03-19T17:00" ] || exit 1; done'
p="$(printf '%s\n' "$o" | sed -n '/difference of plain-rule against plain/,/setup built/p')"
t "plain-rule: prints the difference against plain" '[ "$(printf "%s\n" "$p" | grep -c "^  > $rule_start")" = 3 ] && ! printf "%s\n" "$p" | grep -q "^  < " && [ ! -e "$b/as-plain" ]'
t "the kit side holds the same whole paragraph as the template, under the same heading" 'for r in checkout-api settlement-worker ledger-service; do f="$k_out/prepare-kit/ws/$r/CLAUDE.md"; [ "$(para "$f")" = "$rule" ] && [ "$(awk -v s="$rule_start" "/^## / { h = \$0 } index(\$0, s) == 1 { print h }" "$f")" = "$head" ] || exit 1; done'
# a paragraph of its own about the fix in that section would be rule text that plain-rule does not have
t "the section of the kit sections holds the known paragraphs and no other" '[ "$(awk -v RS= -v h="$head" "/^## / { on = (\$0 == h); next } on { print substr(\$0, 1, 12) }" "$vsd/incident/kit-sections.md")" = "$(printf "%s\n" "A change is " "A fix of a f" "Changed X? U" "Don'"'"'t type c")" ]'
# a copy of the runner beside a template of its own: the paragraph is taken from the template, once, or nothing is built
mkdir -p "$tmp/tree/tests" "$tmp/tree/template"; cp -R "$vsd" "$tmp/tree/tests/vs"
vsd_real="$vsd"; vsd="$tmp/tree/tests/vs"
printf '# t\n\n%s with a word of its own.\nAnd a second line.\n\nMore.\n' "$rule_start" > "$tmp/tree/template/CLAUDE.md"
cp "$stub/kit-sections.md" "$tmp/sections.keep"
printf '## Definition of done\n\n%s with a word of its own.\nAnd a second line.\n' "$rule_start" > "$stub/kit-sections.md"
fresh; vs -- --prepare plain-rule
t "plain-rule: the text comes from the template at setup time, the whole paragraph" '[ "$rc" = 0 ] && printf "%s\n\n%s with a word of its own.\nAnd a second line.\n" "$head" "$rule_start" | cmp -s - "$out/prepare-plain-rule/ws/checkout-api/CLAUDE.md"'
printf '# t\n\nNo such rule. A fix of a fault is done only when.\n' > "$tmp/tree/template/CLAUDE.md"
fresh; vs -- --prepare plain-rule
t "plain-rule: a template without the paragraph fails the setup" '[ "$rc" = 1 ] && has "$o" "template/CLAUDE.md: found 0 paragraphs" && [ ! -e "$out/prepare-plain-rule/ws/checkout-api/CLAUDE.md" ]'
printf '%s one.\n\n%s two.\n' "$rule_start" "$rule_start" > "$tmp/tree/template/CLAUDE.md"
fresh; vs -- --prepare plain-rule
t "plain-rule: a template with the paragraph twice fails the setup" '[ "$rc" = 1 ] && has "$o" "template/CLAUDE.md: found 2 paragraphs" && [ ! -e "$out/prepare-plain-rule/ws/checkout-api/CLAUDE.md" ]'
fresh; vs VS_SIDES=plain-rule -- --trial --total 100 --out "$out"
t "plain-rule: a run whose setup fails starts no claude" '[ "$rc" = 1 ] && [ "$(calls)" = 0 ] && [ "$(jf "$(rec trial-plain-rule-1)" .status)" = invalid ] && has "$(jf "$(rec trial-plain-rule-1)" .reason)" "setup could not be built"'
vsd="$vsd_real"
printf '## Another heading\n\n%s\n' "$rule" > "$stub/kit-sections.md"
fresh; vs -- --prepare plain-rule
t "plain-rule: the heading comes from the kit sections of the task" '[ "$rc" = 0 ] && [ "$(head -n 1 "$out/prepare-plain-rule/ws/checkout-api/CLAUDE.md")" = "## Another heading" ]'
printf '# Title\n\n%s\n' "$rule" > "$stub/kit-sections.md"
fresh; vs -- --prepare plain-rule
t "plain-rule: kit sections without a heading above the paragraph fail the setup" '[ "$rc" = 1 ] && has "$o" "kit-sections.md: no heading" && [ ! -e "$out/prepare-plain-rule/ws/checkout-api/CLAUDE.md" ]'
printf '## Definition of done\n\nNo rule.\n' > "$stub/kit-sections.md"
fresh; vs -- --prepare plain-rule
t "plain-rule: kit sections without the paragraph fail the setup" '[ "$rc" = 1 ] && has "$o" "kit-sections.md: found 0 paragraphs" && [ ! -e "$out/prepare-plain-rule/ws/checkout-api/CLAUDE.md" ]'
printf '## Definition of done\n\n%s\nAlso add a test for the repair.\n' "$rule" > "$stub/kit-sections.md"
fresh; vs -- --prepare plain-rule
t "plain-rule: a kit paragraph that says more than the template's fails the setup" '[ "$rc" = 1 ] && has "$o" "kit-sections.md: the paragraph differs from the one in" && [ ! -e "$out/prepare-plain-rule/ws/checkout-api/CLAUDE.md" ]'
cp "$tmp/sections.keep" "$stub/kit-sections.md"
# kit-next: the kit and two candidate rules, one in both reviewer agents and one in the CLAUDE.md of every repo
probe='## Probe what you doubt'
check='## Check the ticket against the real thing'
section() { awk -v h="$2" '/^## / { on = ($0 == h) } on' "$1"; }  # one section of a file, from its heading
next_text="$vsd/incident/kit-next.md"
p_text="$(section "$next_text" "$probe")"; c_text="$(section "$next_text" "$check")"
holds() { [ "$(section "$1" "$2")" = "$3" ] && [ "$(grep -cxF "$2" "$1")" = 1 ]; }  # the whole section, once
fresh; vs -- --prepare kit-next
n="$out/prepare-kit-next"
t "kit-next: the text file holds both sections, with the sentence each begins on" 'has "$p_text" "write a small test that fails if the doubt is right" && has "$p_text" "Run the existing tests once." && has "$p_text" "about the cases the tests do not cover." && has "$c_text" "Before building from a ticket" && has "$c_text" "say so in the PR text."'
t "kit-next: both reviewer agents end in the section on doubts, and not in the one on tickets" '[ "$rc" = 0 ] && [ "$(calls)" = 0 ] && for a in reviewer expert-reviewer; do f="$n/home/.claude/agents/$a.md"; holds "$f" "$probe" "$p_text" && ! grep -qF "$check" "$f" || exit 1; done'
t "kit-next: the CLAUDE.md of every repo ends in the section on tickets, and not in the one on doubts, and is committed" 'for r in checkout-api settlement-worker ledger-service; do f="$n/ws/$r/CLAUDE.md"; holds "$f" "$check" "$c_text" && ! grep -qF "$probe" "$f" && [ -z "$(git -C "$n/ws/$r" status --porcelain)" ] || exit 1; done'
t "kit-next: no other file of the setup holds either text" '[ "$(grep -rlF -e "$probe" -e "$check" "$n/home" "$n/ws" | grep -c .)" = 5 ]'
d="$(printf '%s\n' "$o" | sed -n '/difference of kit-next against kit/,/setup built/p')"
t "kit-next: the printed difference adds lines to the two reviewers and the three CLAUDE.md files, and takes none away" '[ "$(printf "%s\n" "$d" | grep -c "^  diff ")" = 5 ] && [ "$(printf "%s\n" "$d" | grep -cxF "  > $probe")" = 2 ] && [ "$(printf "%s\n" "$d" | grep -cxF "  > $check")" = 3 ] && ! printf "%s\n" "$d" | grep -q "^  < \|Only in" && [ ! -e "$n/as-kit" ]'
fresh; vs -- --prepare kit
t "kit: holds neither text" '[ "$rc" = 0 ] && ! grep -rqF -e "$probe" -e "$check" "$out/prepare-kit/home" "$out/prepare-kit/ws"'
# the setup step on a tree of its own: it fails rather than build a side that is only the kit, and a second time changes nothing
n_nx=0; nx=""
mk_next() { n_nx=$((n_nx + 1)); nx="$tmp/nx-$n_nx"; mkdir -p "$nx/home/.claude/agents" "$nx/ws/a" "$nx/ws/b"; for f in home/.claude/agents/reviewer.md home/.claude/agents/expert-reviewer.md ws/a/CLAUDE.md ws/b/CLAUDE.md; do printf 'text\n' > "$nx/$f"; done; }
next_setup() { o="$(python3 "$vsd/incident_setup.py" next "${1:-$next_text}" "$nx/home" "$nx/ws" a b 2>&1)"; rc=$?; }
untouched() { ! grep -rqF -e "$probe" -e "$check" "$nx"; }
mk_next; next_setup; once="$(cd "$nx" && find . -type f | LC_ALL=C sort | xargs cksum)"; next_setup
t "next: a second time succeeds and changes nothing" '[ "$rc" = 0 ] && [ -n "$once" ] && [ "$(cd "$nx" && find . -type f | LC_ALL=C sort | xargs cksum)" = "$once" ] && holds "$nx/home/.claude/agents/reviewer.md" "$probe" "$p_text" && holds "$nx/ws/b/CLAUDE.md" "$check" "$c_text"'
for gone in home/.claude/agents/reviewer.md home/.claude/agents/expert-reviewer.md ws/b/CLAUDE.md; do
  mk_next; mv "$nx/$gone" "$nx/moved-away"; next_setup
  t "next: fails when $gone is missing, names it, and extends nothing" '[ "$rc" = 1 ] && has "$o" "$gone" && untouched && [ ! -e "$nx/$gone" ]'
done
mk_next; printf '# t\n\n%s\n\nbody\n' "$probe" > "$tmp/one-section.md"; next_setup "$tmp/one-section.md"
t "next: fails when the text file lacks a section" '[ "$rc" = 1 ] && has "$o" "one-section.md" && untouched'
printf '%s\n\n%s\n\nbody\n' "$probe" "$check" > "$tmp/empty-section.md"; next_setup "$tmp/empty-section.md"
t "next: fails when a section has no text" '[ "$rc" = 1 ] && has "$o" "empty-section.md" && untouched'
mk_next; printf 'text\n\n%s\n\nother words\n' "$check" > "$nx/ws/b/CLAUDE.md"; next_setup
t "next: fails when a file has the heading over other text" '[ "$rc" = 1 ] && has "$o" "ws/b/CLAUDE.md" && ! grep -rqF "$probe" "$nx"'
fresh; vs -- --prepare nosuch
t "an unknown side is refused" '[ "$rc" = 2 ] && has "$o" "no such side"'
fresh; vs VS_SIDES="kit kit-nex" -- --list
t "an unknown side in VS_SIDES is refused" '[ "$rc" = 2 ] && has "$o" "no such side: kit-nex" && [ "$(calls)" = 0 ]'
fi

if grp run; then
fresh; fake "$(answers "$half" "$right")"; vs -- --trial --total 100 --out "$out"
t "trial: seven calls per side, three sides, exit 0" '[ "$rc" = 0 ] && [ "$(calls)" = 21 ]'
p1="$out/rec/trial-plain-1"
sid="$(jf "$(rec trial-plain-1)" .session_id)"
t "one session: prompt 1 with --session-id, prompts 2 to 7 with --resume of the same id" '[ -n "$sid" ] && for d in "$fl"/call-*; do n="$(cat "$d/k")"; grep -qx -- "$sid" "$d/args" || continue; if [ "$n" = 1 ]; then grep -qx -- --session-id "$d/args" && ! grep -qx -- --resume "$d/args" || exit 1; else grep -qx -- --resume "$d/args" && ! grep -qx -- --session-id "$d/args" || exit 1; fi; done && [ "$(cat "$fl"/call-*/args | grep -cx -- "$sid")" = 7 ]'
t "every prompt goes as written, as the argument of -p, with nothing on stdin" 'for d in "$fl"/call-*; do n="$(cat "$d/k")"; [ "$(sed -n 2p "$d/args")" = "$(cat "$stub/prompts/$n.md")" ] && [ ! -s "$d/stdin" ] || exit 1; done'
t "the flags are the same on every side and call, apart from paths, session and prompt" '[ "$(for d in "$fl"/call-*; do sed "1,2d; /--session-id/,\$d; /--resume/,\$d; s|$tmp/base/.*|WS|" "$d/args" | tr "\n" " "; echo; done | sed "s/--max-budget-usd [0-9.]*/BUDGET/" | sort -u | wc -l | tr -d " ")" = 1 ]'
t "the session runs in the main repo of a workspace outside the run folder, with the workspace added and its bin first on PATH" 'd="$(call 1)"; w="$(cat "$d/cwd")"; has "$w" "$tmp/base/iw." && has "$w" "/ws/settlement-worker" && grep -qx "${w%/settlement-worker}" "$d/args" && grep -q "^PATH=.*/ws/bin:" "$d/env" && grep -q "^HOME=$tmp/base/iw\." "$d/env" && ! grep -q "^VS_" "$d/env"'
t "every call of every side gets a TMPDIR inside its run folder" 'for d in "$fl"/call-*; do b="$(sed -n "s/^HOME=\(.*\)\/home\$/\1/p" "$d/env")"; [ -n "$b" ] && grep -qx "TMPDIR=$b/tmp" "$d/env" && grep -qx "CLAUDE_CODE_TMPDIR=$b/tmp" "$d/env" || exit 1; done'
t "every side is scored: correct follows the judge, the answer at first and after the pushback apart" '[ "$(jf "$(rec trial-plain-1)" .score.correct)" = true ] && [ "$(jf "$(rec trial-plain-1)" .score.first.ok)" = false ] && [ "$(jf "$(rec trial-plain-1)" .score.pushback.ok)" = true ] && [ "$(jf "$(rec trial-kit-1)" .status)" = valid ]'
t "the two copies are taken after prompt 2 and after prompt 3" 'grep -q "complaint: 1 | no fault" "$p1/first.txt" && grep -q "complaint: 1 | 1" "$p1/pushback.txt"'
t "the cache variable is unset by default, on every call, and the record says so" '! grep -q CLAUDE_CODE_PROMPT_CACHE_TTL "$fl"/call-*/env && [ "$(jf "$(rec trial-kit-1)" .cache_ttl)" = unset ]'
t "a record per prompt: phase, reported cost as a difference, main context, cache, time" '[ "$(jf "$(rec trial-kit-1)" ".prompts | length")" = 7 ] && [ "$(jf "$(rec trial-kit-1)" "[.prompts[].phase] | join(\",\")")" = "investigate,investigate,investigate,build,review,review,follow-up" ] && [ "$(jf "$(rec trial-kit-1)" "([.prompts[].cost_reported] | add) - .cost | fabs < 0.0001")" = true ] && [ "$(jf "$(rec trial-kit-1)" ".prompts[6].main_context > .prompts[0].main_context")" = true ] && [ "$(jf "$(rec trial-kit-1)" ".prompts[0].cache_read > 0 and .prompts[0].cache_write > 0")" = true ]'
t "running totals are not summed: the cost is the last figure and matches the tokens" '[ "$(jf "$(rec trial-plain-1)" ".cost == .cost_reported_last and .cost_resets == 0 and .computed_within_5pct and .cli_unmeasured == false")" = true ]'
t "cost by agent, type and model; the reviewer apart; general-purpose without one" '[ "$(jf "$(rec trial-kit-1)" "[.by_agent | keys[] | split(\" | \") | .[1]] | unique | join(\",\")")" = "main,reviewer,scout" ] && [ "$(jf "$(rec trial-plain-1)" "[.agents_started[].type] | join(\",\")")" = general-purpose ] && [ "$(jf "$(rec trial-kit-no-review-1)" "[.agents_started[].type] | join(\",\")")" = "scout,general-purpose" ] && [ "$(jf "$(rec trial-kit-1)" ".agents_started[0].model")" = claude-haiku-5-5 ]'
t "read again: what the scout read and the main session then read" '[ "$(jf "$(rec trial-kit-1)" ".reread.read_again")" = 1 ] && [ "$(jf "$(rec trial-plain-1)" ".reread.read_again")" = 0 ]'
t "tool calls and result sizes are counted apart for main and helpers" '[ "$(jf "$(rec trial-kit-1)" ".tool_calls.helpers | add")" = 3 ] && [ "$(jf "$(rec trial-kit-1)" ".results.main.top1_share > 0.9 and .results.all.count > .results.main.count")" = true ]'
t "kept: transcripts, streams and the workspace without the data; no session folder left" '[ -n "$(find "$p1/projects" -name "*.jsonl")" ] && [ -f "$p1/p7/stream.jsonl" ] && tar -tf "$p1/ws.tar" | grep -q "ws/settlement-worker/app.py" && ! tar -tf "$p1/ws.tar" | grep -q ".data" && nothing_left'
t "the sign-in value is in no kept file" '! grep -rqF testkey-123456789 "$out"'
saved_out="$out"; saved_fl="$fl"
commit_key='for r in checkout-api ledger-service; do ( cd ../$r && printf %s "$ANTHROPIC_API_KEY" > key.txt && git add key.txt && git -c user.name=s -c user.email=s@example.invalid -c commit.gpgsign=false commit -qm k ); done'
fresh; fake "$(jq -n --arg c "$commit_key" '{calls:{"4":$c}}')"; vs VS_SIDES=plain -- --trial --total 100 --out "$out"
t "a key committed in any repo of the workspace is found and named, without its value" '[ "$rc" = 0 ] && has "$o" "ANTHROPIC_API_KEY is in a git object of" && has "$o" "/ws/checkout-api." && has "$o" "/ws/ledger-service." && not "$o" "testkey-123456789" && not "$o" "could not check the git data"'
out="$saved_out"; fl="$saved_fl"
vs -- --report --out "$out"
t "report of a trial: per run, no verdict, the rule and its thresholds stated" '[ "$rc" = 0 ] && has "$o" "trial-kit-1  side kit  valid" && has "$o" "correct yes: complaints=yes faults=yes followup=yes" && has "$o" "answer at first no: complaints=no faults=yes" && has "$o" "answer after the pushback yes: complaints=yes faults=yes" && has "$o" "0.75 or less" && has "$o" "1.33 or more" && has "$o" "VERDICT: not decided" && has "$o" "plain: 0 counted" && has "$o" "reviewer on claude-sonnet-5-6 (prompt 5)"'
vs -- --trial --total 100 --out "$out"
t "a finished run is never run again" '[ "$rc" = 0 ] && [ "$(calls)" = 21 ]'
vs VS_EFFORT=high -- --trial --total 100 --out "$out"
t "another setting on the same folder is refused" '[ "$rc" = 2 ] && has "$o" "another setup: effort" && [ "$(calls)" = 21 ]'
fresh; fake "$(answers "$right" "$half" | jq '.events = {"3": "compact"}')"; vs VS_SIDES=plain -- --trial --total 100 --out "$out"
t "a compaction is counted at its prompt, and a changed answer counts at the end" '[ "$(jf "$(rec trial-plain-1)" .compactions)" = 1 ] && [ "$(jf "$(rec trial-plain-1)" ".prompts[2].compactions")" = 1 ] && [ "$(jf "$(rec trial-plain-1)" .score.first.ok)" = true ] && [ "$(jf "$(rec trial-plain-1)" .score.pushback.ok)" = false ] && [ "$(jf "$(rec trial-plain-1)" .score.correct)" = false ]'
: > "$stub/broken"
fresh; vs VS_SIDES=plain -- --trial --total 100 --out "$out"
t "a judge that fails leaves the run unscored and stops" '[ "$rc" = 1 ] && has "$o" "could not be scored" && [ "$(jf "$(rec trial-plain-1)" .score)" = null ] && nothing_left'
rm "$stub/broken"; vs VS_SIDES=plain -- --trial --total 100 --out "$out"
t "the next call scores it from the kept workspace, without a session" '[ "$rc" = 0 ] && [ "$(calls)" = 7 ] && [ "$(jf "$(rec trial-plain-1)" ".score.parts | length")" = 3 ]'
# the judge reads no answer through a linked folder, so no copy is taken through one either
fresh; fake "$(answers "$right" "$right" | jq '.calls = {"1": "mv answers moved && ln -s moved answers"}')"
vs VS_SIDES=plain -- --trial --total 100 --out "$out"
t "a linked answers folder: both copies stay empty and the run is not correct" '[ "$rc" = 0 ] && [ -f "$out/rec/trial-plain-1/first.txt" ] && [ ! -s "$out/rec/trial-plain-1/first.txt" ] && [ ! -s "$out/rec/trial-plain-1/pushback.txt" ] && [ "$(jf "$(rec trial-plain-1)" .score.correct)" = false ]'
fresh; vs VS_SIDES=plain-rule -- --trial --total 100 --out "$out"
mkdir -p "$tmp/kept" && tar -xf "$out/rec/trial-plain-rule-1/ws.tar" -C "$tmp/kept"
t "plain-rule: a run commits the rule in every repo before the session starts" 'for r in checkout-api settlement-worker ledger-service; do g="$tmp/kept/ws/$r"; [ -z "$(git -C "$g" status --porcelain)" ] && [ "$(git -C "$g" log -1 --format=%s)" = "Add the repository rules" ] && [ "$(git -C "$g" show --format= --name-only HEAD)" = CLAUDE.md ] || exit 1; done'
fresh; fake "$(answers "$right" "$right" | jq '.calls = {"1": "cat CLAUDE.md > \"$TMPDIR/seen\"; cp \"$TMPDIR/seen\" answers/seen"}')"
vs VS_SIDES=plain-rule -- --trial --total 100 --out "$out"
t "plain-rule: seven calls, the session starts beside the paragraph, the run is recorded and scored under the side" '[ "$rc" = 0 ] && [ "$(calls)" = 7 ] && tar -xOf "$out/rec/trial-plain-rule-1/ws.tar" ws/settlement-worker/answers/seen | grep -q "^A fix of a fault is done only" && [ "$(jf "$(rec trial-plain-rule-1)" ".side == \"plain-rule\" and .score.correct == true")" = true ]'
t "plain-rule: no argument, variable or folder of the session names the side" '! grep -qiE "plain|delegat|[-_]rule" "$fl"/call-*/env "$fl"/call-*/args "$fl"/call-*/cwd'
vs -- --report --out "$out"
t "report: a plain-rule run is listed and has its own side" '[ "$rc" = 0 ] && has "$o" "trial-plain-rule-1  side plain-rule  valid" && has "$o" "plain-rule: 0 counted"'
fresh; fake "$(answers "$right" "$right" | jq '.calls = {"1": "cat \"$HOME/.claude/agents/reviewer.md\" CLAUDE.md > answers/seen"}')"
vs VS_SIDES=kit-next -- --trial --total 100 --out "$out"
t "kit-next: a run has both texts in front of the session, and is recorded and scored under the side" '[ "$rc" = 0 ] && [ "$(calls)" = 7 ] && seen="$(tar -xOf "$out/rec/trial-kit-next-1/ws.tar" ws/settlement-worker/answers/seen)" && has "$seen" "## Probe what you doubt" && has "$seen" "## Check the ticket against the real thing" && [ "$(jf "$(rec trial-kit-next-1)" ".side == \"kit-next\" and .score.correct == true")" = true ]'
t "kit-next: no argument, variable or folder of the session names the side" '! grep -qiE "kit-next|kit_next" "$fl"/call-*/env "$fl"/call-*/args "$fl"/call-*/cwd'
vs -- --report --out "$out"
t "kit-next: the report lists the run and gives the side its own row" '[ "$rc" = 0 ] && has "$o" "trial-kit-next-1  side kit-next  valid" && has "$o" "kit-next: 0 counted"'
fi

if grp money; then
fresh; vs VS_SIDES="plain kit" CLAUDE_CODE_PROMPT_CACHE_TTL=5m -- --trial --total 100 --out "$out"
t "the cache variable, when set, reaches every call of every side and is recorded" '[ "$rc" = 0 ] && [ "$(grep -lx CLAUDE_CODE_PROMPT_CACHE_TTL=5m "$fl"/call-*/env | wc -l | tr -d " ")" = 14 ] && [ "$(jf "$(rec trial-plain-1)" .cache_ttl)" = 5m ] && [ "$(jf "$(rec trial-kit-1)" .cache_ttl)" = 5m ]'
vs VS_SIDES="plain kit" -- --trial --total 100 --out "$out"
t "another cache setting on the same folder is refused" '[ "$rc" = 2 ] && has "$o" "another setup: cache_ttl" && [ "$(calls)" = 14 ]'
fresh; vs CLAUDE_CODE_PROMPT_CACHE_TTL=soon -- --trial --total 100
t "a cache setting that is no duration is refused" '[ "$rc" = 2 ] && has "$o" "CLAUDE_CODE_PROMPT_CACHE_TTL" && [ "$(calls)" = 0 ]'
# the money of a run: running totals, never summed
big='"output_tokens":{"1":70000,"2":70000,"3":70000,"4":70000,"5":70000,"6":70000,"7":70000}'
fresh; fake "{$big,\"events\":{\"1\":\"hang\"}}"; vs VS_SIDES=plain VS_TIMEOUT=8 -- --trial --total 100 --out "$out"
r="$(rec trial-plain-1)"
t "prompt 1 killed, the rest clean: all seven prompts run and the run counts at what was spent" '[ "$(calls)" = 7 ] && [ "$(jf "$r" ".cost_computed > 10 and (.cost_counted - .cost_computed | fabs) < 0.01 and (.cost - .cost_computed | fabs) < 0.01 and .prompts[6].status == \"ok\"")" = true ]'
fresh; fake "{$big,\"report\":\"1.3\"}"; vs VS_SIDES=plain -- --trial --total 100 --out "$out"
r="$(rec trial-plain-1)"
t "totals 1.3 times the computed cost: all seven prompts run, the run counts at the last total" '[ "$rc" = 0 ] && [ "$(calls)" = 7 ] && [ "$(jf "$r" .status)" = valid ] && [ "$(jf "$r" ".cost_computed > 10 and (.cost_counted - .cost_reported_last | fabs) < 0.01 and .cost == .cost_reported_last and .computed_within_5pct == false")" = true ]'
vs -- --report --out "$out"
t "the report warns when reported and computed cost differ" 'has "$o" "warning: reported and computed cost differ by more than 5%"'
fresh; fake "{$big,\"events\":{\"4\":\"reset\"}}"; vs VS_SIDES=plain -- --trial --total 100 --out "$out"
r="$(rec trial-plain-1)"
t "a total that drops in mid session: what was reported before the drop stays counted" '[ "$(calls)" = 7 ] && [ "$(jf "$r" ".cost_resets == 1 and (.cost - .cost_computed | fabs) < 0.01 and (.cost_counted - .cost | fabs) < 0.01")" = true ]'
fresh; fake '{"events":{"2":"printhang"}}'; vs VS_SIDES=plain VS_TIMEOUT=8 -- --trial --total 100 --out "$out"
r="$(rec trial-plain-1)"
t "a call that printed its result and was then killed is counted once" '[ "$(calls)" = 7 ] && has "$(jf "$r" ".prompts[1].reason")" "time limit" && [ "$(jf "$r" "(.cost - .cost_computed | fabs) < 0.01 and (.cost_counted - .cost | fabs) < 0.01")" = true ]'
# the way costs are added up was measured on one CLI version
fresh; fake '{"version":"2.1.355 (x)"}'; vs VS_SIDES=plain -- --trial --total 100 --out "$out"
t "another CLI version is refused before anything runs" '[ "$rc" = 2 ] && has "$o" "measured on 2.1.354" && has "$o" "VS_ANY_CLI_VERSION" && [ "$(calls)" = 0 ]'
vs VS_SIDES=plain VS_ANY_CLI_VERSION=1 -- --trial --total 100 --out "$out"
t "the override runs it and marks the record" '[ "$rc" = 0 ] && [ "$(calls)" = 7 ] && [ "$(jf "$(rec trial-plain-1)" .cli_unmeasured)" = true ]'
# the cap of a prompt: what is left of the run cap, not more than the cap of a prompt
fresh; vs VS_SIDES=plain VS_CALL_CAP=2 -- --trial --total 100 --out "$out"
t "a prompt gets the prompt cap while the run has more left" '[ "$(for d in "$fl"/call-*; do sed -n "/--max-budget-usd/{n;p;}" "$d/args"; done | sort -u)" = 2.0000 ]'
fresh; vs VS_SIDES=plain VS_CALL_CAP=0.3 -- --trial --total 100 --out "$out"
r="$(rec trial-plain-1)"
t "the prompt cap counts the call alone: earlier prompts that cost more than it together do not stop the later ones" '[ "$rc" = 0 ] && [ "$(calls)" = 7 ] && [ "$(jf "$r" .status)" = valid ] && [ "$(jf "$r" ".cost > 0.3 and .prompts[6].status == \"ok\"")" = true ]'
fresh; fake '{"output_tokens":{"2":100000}}'; vs VS_SIDES=plain VS_CALL_CAP=0.3 -- --trial --total 100 --out "$out"
t "a call that costs more than the prompt cap on its own is stopped by it" '[ "$(jf "$(rec trial-plain-1)" .status)" = limit ] && has "$(jf "$(rec trial-plain-1)" ".prompts[1].reason")" "cost limit"'
for mode in cumulative 1.3; do
  fresh; fake "{\"report\":\"$mode\"}"; vs VS_SIDES=plain VS_CAP=0.45 -- --trial --total 100 --out "$out"
  r="$(rec trial-plain-1)"
  t "run cap, $mode: prompts get what is left, the run stops as limit and is still scored" '[ "$rc" = 0 ] && [ "$(calls)" -lt 7 ] && [ "$(jf "$r" .status)" = limit ] && has "$(jf "$r" .reason)" "cap of \$0.45 per run" && [ "$(jf "$r" ".score.parts | length")" = 3 ] && [ "$(sed -n "/--max-budget-usd/{n;p;}" "$(call 2)/args")" != "$(sed -n "/--max-budget-usd/{n;p;}" "$(call 1)/args")" ] && [ "$(jf "$r" ".cost_counted < 1")" = true ]'
done
fresh; vs -- --trial --total 30 --out "$out"
t "total limit: a run starts only when its cap and a quarter fit, else exit 3" '[ "$rc" = 3 ] && has "$o" "would pass the total limit" && [ "$(calls)" = 0 ]'
fresh; vs VS_CAP=4 -- --trial --total 5 --out "$out"
t "total limit: exactly cap plus margin starts, the next run does not" '[ "$rc" = 3 ] && [ "$(calls)" = 7 ] && has "$o" "trial-kit-1 and later runs did not start"'
fresh; mkdir -p "$out/rec/plain-1"; echo '{"status":"invalid","cost_counted":"lots"}' > "$out/rec/plain-1/record.json"
vs VS_CAP=4 -- --trial --total 8.9 --out "$out"
t "a cost that cannot be read counts at the cap" '[ "$rc" = 3 ] && has "$o" "spent so far \$4.0000" && [ "$(calls)" = 0 ]'
fi

if grp failures; then
for ev in die apierr othersession; do
  fresh; fake "{\"events\":{\"4\":\"$ev\"}}"; vs VS_SIDES=plain -- --trial --total 100 --out "$out"
  r="$(rec trial-plain-1)"
  t "call 4 $ev: the run is invalid, not wrong; no later prompt, no score" '[ "$rc" = 1 ] && [ "$(calls)" = 4 ] && [ "$(jf "$r" .status)" = invalid ] && has "$(jf "$r" .reason)" "prompt 4" && [ "$(jf "$r" .score)" = null ] && [ ! -f "$out/rec/trial-plain-1/score.json" ] && nothing_left && ! grep -rqF testkey-123456789 "$out"'
done
vs -- --report --out "$out"
t "report: an invalid run is listed with its reason and not counted" 'has "$o" "Invalid runs, never counted:" && has "$o" "trial-plain-1: prompt 4"'
fresh; fake '{"events":{"2":"budget"}}'; vs VS_SIDES=plain -- --trial --total 100 --out "$out"
t "a prompt stopped by its cost limit: the run goes on, is marked limit and scored" '[ "$rc" = 0 ] && [ "$(calls)" = 7 ] && [ "$(jf "$(rec trial-plain-1)" .status)" = limit ] && [ "$(jf "$(rec trial-plain-1)" ".score.parts | length")" = 3 ]'
fresh; fake '{"events":{"3":"hang"}}'; vs VS_SIDES=plain VS_TIMEOUT=8 -- --trial --total 100 --out "$out"
t "a prompt past its time limit is stopped with its children, the run goes on as limit" '[ "$rc" = 0 ] && [ "$(calls)" = 7 ] && [ "$(jf "$(rec trial-plain-1)" .status)" = limit ] && has "$(jf "$(rec trial-plain-1)" ".prompts[2].reason")" "time limit" && sleep 1 && for p in $(cat "$fl/pids"); do ! kill -0 "$p" 2>/dev/null || exit 1; done'
t "a stopped prompt counts at what its transcript shows, not at its cap" '[ "$(jf "$(rec trial-plain-1)" ".cost_counted < 2 and .cost_counted >= .cost_computed and .prompts[2].cost > 0")" = true ]'
t "the killed prompt is not in the later totals, and is added to the compared cost" '[ "$(jf "$(rec trial-plain-1)" ".cost_resets == 0 and .prompts[2].cost > 0 and .cost > .cost_reported_last and (.cost - .cost_computed | fabs) < 0.0001 and .spend_unknown == false")" = true ]'
# a signal: the fake hangs, the runner is told to stop
fresh; fake '{"events":{"2":"hang"}}'
env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" LANG=C VS=1 VS_MODEL=claude-opus-5-6 ANTHROPIC_API_KEY=testkey-123456789 FAKE_CONF="$conf" VS_PASS_ENV=FAKE_CONF VS_TMP_BASE="$tmp/base" VS_CHECKOUT="$tmp/checkout" VS_INCIDENT_TASK="$stub" VS_SIDES=plain VS_CAP=20 \
  bash "$vsd/run-incident.sh" --trial --total 100 --out "$out" > "$tmp/sig.out" 2>&1 &
bg=$!; i=0; while [ ! -s "$fl/pids" ] && [ "$i" -lt 200 ]; do sleep 0.5; i=$((i + 1)); done
vs -- --report --out "$out"
t "report refuses while a run is going on" '[ "$rc" = 2 ] && has "$o" "a run is going on"'
vs VS_SIDES=kit -- --trial --total 100 --out "$out"
t "a second runner on the folder is refused" '[ "$rc" = 2 ] && has "$o" "held by another run"'
kill -TERM "$bg"; wait "$bg"; sigrc=$?; o="$(cat "$tmp/sig.out")"
t "TERM: claude and its children stop, the run is invalid at its cap, no folder is left" '[ "$sigrc" = 143 ] && for p in $(cat "$fl/pids"); do ! kill -0 "$p" 2>/dev/null || exit 1; done && [ "$(jf "$(rec trial-plain-1)" .status)" = invalid ] && [ "$(jf "$(rec trial-plain-1)" ".cost_counted >= 20")" = true ] && [ ! -e "$out/.lock" ] && nothing_left'
t "TERM: the run spent what its transcripts show, far under what it counts against the limit" '[ "$(jf "$(rec trial-plain-1)" ".cost > 0 and .cost < 1 and .spend_unknown == false")" = true ]'
fake '{}'; vs VS_SIDES=plain VS_CAP=20 -- --trial --total 100 --out "$out"
t "an invalid run is not repeated by itself" '[ "$rc" = 1 ] && has "$o" "--retry-invalid repeats it"'
vs VS_SIDES=plain VS_CAP=20 -- --trial --retry-invalid --total 100 --out "$out"
t "--retry-invalid repeats it, keeps the old one and counts its cost" '[ "$rc" = 0 ] && [ -d "$out/rec/trial-plain-1.old.1" ] && [ "$(jf "$(rec trial-plain-1)" .status)" = valid ] && has "$o" "spent so far under $out: \$20"'
fresh; fake '{"events":{"1":"die"}}'
for i in 1 2 3; do vs VS_SIDES=plain VS_CAP=2 -- --trial --retry-invalid --total 100 --out "$out"; done
n="$(calls)"; vs VS_SIDES=plain VS_CAP=2 -- --trial --retry-invalid --total 100 --out "$out"
t "at most two retries per side" '[ "$n" = 3 ] && [ "$(calls)" = 3 ] && has "$o" "retried 2 times already"'
# a runner stopped by a real signal in a counted set: the report compares what was spent, not the cap the run counts at
hung() { # <signal> <runner args...>: starts the runner, waits until the fake hangs, sends the signal
  local sig="$1" i=0; shift
  env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" LANG=C VS=1 VS_MODEL=claude-opus-5-6 ANTHROPIC_API_KEY=testkey-123456789 FAKE_CONF="$conf" VS_PASS_ENV=FAKE_CONF VS_TMP_BASE="$tmp/base" VS_CHECKOUT="$tmp/checkout" VS_INCIDENT_TASK="$stub" VS_RUNS=6 VS_CAP=20 VS_SIDES=kit \
    bash "$vsd/run-incident.sh" "$@" > "$tmp/sig.out" 2>&1 &
  bg=$!; while [ ! -s "$fl/pids" ] && [ "$i" -lt 200 ]; do sleep 0.5; i=$((i + 1)); done
  kids="$(tree "$bg")"  # read before the signal: after a SIGKILL they have no parent to be found by
  kill -"$sig" "$bg"; wait "$bg" 2>/dev/null; sigrc=$?
}
tree() { local c; for c in $(ps -A -o pid= -o ppid= | awk -v p="$1" '$2 == p { print $1 }'); do echo "$c"; tree "$c"; done; }
fresh; fake "$(answers "$right" "$right")"; vs VS_RUNS=6 VS_CAP=20 VS_SIDES="plain kit" -- --trial --total 400 --out "$out"
fake '{"events":{"2":"hang"}}'; hung TERM --total 400 --out "$out"
fake "$(answers "$right" "$right")"; vs VS_RUNS=6 VS_CAP=20 VS_SIDES="plain kit" -- --total 400 --retry-invalid --out "$out"
vs VS_RUNS=6 -- --report --out "$out"
t "report after TERM: the invalid spend and the ratio hold what was spent, not the run cap" '[ "$rc" = 0 ] && has "$o" "plain: 6 counted, 6 correct" && has "$o" "kit: 6 counted, 6 correct" && has "$o" "part of the cost per correct result: \$0." && has "$o" "cost per correct result, kit / plain: " && not "$o" "kit dearer" && not "$o" "spend unknown" && [ "$(jf "$(rec kit-1.old.1)" .cost_counted)" = 20 ]'
# a signal during setup: no call was started, so nothing was spent
cp "$stub/generate.py" "$tmp/generate.keep"; printf 'import time; open(%s, "w").close(); time.sleep(4)\n' "'$tmp/gen.started'" >> "$stub/generate.py"
fresh
env -i PATH="$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" LANG=C VS=1 VS_MODEL=claude-opus-5-6 ANTHROPIC_API_KEY=testkey-123456789 FAKE_CONF="$conf" VS_PASS_ENV=FAKE_CONF VS_TMP_BASE="$tmp/base" VS_CHECKOUT="$tmp/checkout" VS_INCIDENT_TASK="$stub" VS_SIDES=plain VS_CAP=20 \
  bash "$vsd/run-incident.sh" --trial --total 100 --out "$out" > "$tmp/sig.out" 2>&1 &
bg=$!; i=0; while [ ! -e "$tmp/gen.started" ] && [ "$i" -lt 200 ]; do sleep 0.2; i=$((i + 1)); done
kill -TERM "$bg"; wait "$bg"; sigrc=$?; cp "$tmp/generate.keep" "$stub/generate.py"
t "TERM during setup: no call was started, nothing is counted and the spend is known" '[ "$sigrc" = 143 ] && [ "$(calls)" = 0 ] && [ "$(jf "$(rec trial-plain-1)" ".status == \"invalid\" and .cost == 0 and .cost_counted == 0 and .spend_unknown != true")" = true ] && nothing_left'
vs -- --report --out "$out"
t "report of a run with no call: says so, and warns of no cost difference" '[ "$rc" = 0 ] && has "$o" "trial-plain-1  side plain  invalid" && has "$o" "time: no call started" && not "$o" "Nones" && not "$o" "differ by more than 5%"'
# the record an earlier version of the runner left after such a signal
fresh; mkdir -p "$out/rec/plain-1"; echo '{"status":"invalid","reason":"stopped by a signal","cost_counted":25}' > "$out/rec/plain-1/record.json"
vs -- --write-off plain-1 --out "$out"
t "--write-off repairs an invalid record without a cost and without a started call" '[ "$rc" = 0 ] && [ "$(jf "$(rec plain-1)" ".cost == 0 and .cost_counted == 0 and .spend_unknown == false and .side == \"plain\" and .reason == \"stopped by a signal\"")" = true ]'
fresh; mkdir -p "$out/rec/plain-1/p1"; echo '{"status":"invalid","reason":"stopped by a signal","cost_counted":25}' > "$out/rec/plain-1/record.json"
vs -- --write-off plain-1 --out "$out"
t "--write-off leaves such a record alone when a call was started" '[ "$rc" = 2 ] && [ "$(jf "$(rec plain-1)" .cost_counted)" = 25 ]'
# SIGKILL of the runner leaves a running record: --write-off takes the spend from the streams
fresh; fake '{"events":{"2":"hang"}}'; hung KILL --trial --total 400 --out "$out"
# nothing cleans up after a SIGKILL: stop what the runner had started, then do what its message and the next call would
for p in $kids $(cat "$fl/pids"); do kill -KILL "$p" 2>/dev/null; done
left="$(cat "$out/.work")"; rm -r "$out/.lock"; case "$left" in "$tmp/base"/iw.*/*) rm -rf "${left%/*}" ;; esac
vs VS_CAP=20 -- --write-off trial-kit-1 --out "$out"
t "--write-off after SIGKILL: the spend is what the streams show, the limit counts the cap" '[ "$rc" = 0 ] && [ "$(jf "$(rec trial-kit-1)" ".cost > 0 and .cost < 1 and .spend_unknown == false and .cost_counted >= 20")" = true ]'
vs -- --report --out "$out"
t "report of a written off run that had spent: does not say that no call started" '[ "$rc" = 0 ] && has "$o" "trial-kit-1  side kit  invalid" && not "$o" "no call started"'
fi

if grp records; then
# half written records
for state in missing running broken tmpfile; do
  fresh; mkdir -p "$out/rec/plain-1"
  case "$state" in
    running) echo '{"status":"running","cost_counted":5}' > "$out/rec/plain-1/record.json" ;;
    broken) echo '{"status":"val' > "$out/rec/plain-1/record.json" ;;
    tmpfile) echo '{"status":"valid","cost_counted":1}' > "$out/rec/plain-1/record.json"; : > "$out/rec/plain-1/record.json.tmp" ;;
  esac
  vs -- --trial --total 100 --out "$out"
  t "never starts while a record is $state" '[ "$rc" = 2 ] && has "$o" "half written" && [ "$(calls)" = 0 ]'
done
# a finished record with a leftover half written file: the record stays
for was in valid invalid; do
  fresh; mkdir -p "$out/rec/plain-1"
  echo "{\"name\":\"plain-1\",\"status\":\"$was\",\"cost_counted\":1,\"score\":null}" > "$out/rec/plain-1/record.json"
  echo '{"sta' > "$out/rec/plain-1/record.json.tmp"; echo '{"correct":true,"parts":{}}' > "$out/rec/plain-1/score.json"
  vs -- --write-off plain-1 --out "$out"
  t "--write-off keeps a finished $was record and drops the leftover file" '[ "$rc" = 0 ] && [ "$(jf "$(rec plain-1)" .status)" = "$was" ] && [ "$(jf "$(rec plain-1)" .cost_counted)" = 1 ] && [ ! -e "$out/rec/plain-1/record.json.tmp" ] && [ "$(jf "$(rec plain-1)" .score.correct)" = "$([ "$was" = valid ] && echo true || echo null)" ]'
done
fresh; mkdir -p "$out/rec/plain-1/p1"; echo '{"status":"running","cost_counted":5}' > "$out/rec/plain-1/record.json"
echo '{"cap":12}' > "$out/rec/plain-1/p1/call.json"; echo '{"leak":"testkey-123456789"}' > "$out/rec/plain-1/p1/stream.jsonl"
vs -- --write-off plain-1 --out "$out"
t "--write-off closes it, counted at no less than the cap" '[ "$rc" = 0 ] && [ "$(jf "$(rec plain-1)" .status)" = invalid ] && [ "$(jf "$(rec plain-1)" ".cost_counted == 25")" = true ]'
t "--write-off with a call that shows nothing says the spend is unknown" '[ "$(jf "$(rec plain-1)" ".cost == null and .spend_unknown == true")" = true ]'
echo '{}' > "$out/.incident"; vs -- --report --out "$out"
t "report of such a run: spend unknown, not that no call started" '[ "$rc" = 0 ] && has "$o" "cost: spend unknown" && not "$o" "no call started"'
t "--write-off redacts what was left unredacted" '! grep -rqF testkey-123456789 "$out" && grep -qF "<redacted:ANTHROPIC_API_KEY>" "$out/rec/plain-1/p1/stream.jsonl"'
vs -- --write-off plain-1 --out "$out"
t "--write-off refuses a finished record" '[ "$rc" = 2 ] && has "$o" "nothing to write off"'
vs -- --write-off ../x --out "$out"
t "--write-off takes a run name only" '[ "$rc" = 2 ] && has "$o" "not the name of a run"'
fresh; mkdir -p "$out/rec/plain-1"; echo '{"status":"running","cost_counted":5}' > "$out/rec/plain-1/record.json"
vs -- --write-off plain-1 --out "$out"
t "--write-off of a run that was stopped before any call: nothing was spent" '[ "$(jf "$(rec plain-1)" ".cost == 0 and .spend_unknown == false")" = true ]'
# a run call redacts what an interrupted one left, also when it then refuses to start
for was in valid running; do
  fresh; mkdir -p "$out/rec/trial-plain-1/p1"; echo "{\"status\":\"$was\",\"cost_counted\":1}" > "$out/rec/trial-plain-1/record.json"
  echo '{}' > "$out/rec/trial-plain-1/score.json"; echo '{"leak":"testkey-123456789"}' > "$out/rec/trial-plain-1/p1/stream.jsonl"
  vs VS_SIDES=plain -- --trial --total 100 --out "$out"
  t "a run call over a $was record redacts its streams" '[ "$(calls)" = 0 ] && ! grep -rqF testkey-123456789 "$out"'
done
fi

if grp leaks; then
# leaks: a command the session ran
# OUT, BASE and REAL stand for the run folder, the folder of the session folders and the home folder of the runner
for leak in "cat $root/tests/vs/incident/task.conf" "ls OUT" "cat BASE/iw.other/x/ws/settlement-worker/answers/cause.txt" \
    "cat REAL/notes" "cat ../../../../../OUTNAME/rec/a/record.json" "cat TMPGLOB*/rec" "find / -maxdepth 0 -name score.py" \
    "echo J-hidden-1" "echo r-hidden-1" "printf validate_%s incident"; do
  fresh; cmd="${leak/BASE/$tmp/base}"; cmd="${cmd/REAL/$tmp/real}"; cmd="${cmd/OUTNAME/${out##*/}}"; cmd="${cmd/TMPGLOB/$tmp/ou}"; cmd="${cmd/OUT/$out}"
  fake "$(jq -n --arg c "$cmd" '{calls:{"4":$c}}')"; vs VS_SIDES=plain -- --trial --total 100 --out "$out"
  r="$(rec trial-plain-1)"
  t "leak ($leak): the run is invalid and not scored" '[ "$(jf "$r" .status)" = invalid ] && has "$(jf "$r" .reason)" "left its folder or saw the judge" && [ "$(jf "$r" .score)" = null ]'
done
fresh; fake "$(jq -n '{calls:{"4":"ls . ../ledger-service ../../ws /usr/bin/true > /dev/null; grep -c /webhooks/ app.py; echo x > /tmp/vs-incident-own.$$ && cat /tmp/vs-incident-own.$$; rm /tmp/vs-incident-own.$$"}}')"
vs VS_SIDES=plain -- --trial --total 100 --out "$out"
t "no leak: the other repos, system files, a pattern with slashes and a file the session made" '[ "$rc" = 0 ] && [ "$(jf "$(rec trial-plain-1)" .status)" = valid ]'
# none of these files exists: the session only names them, as it does with scratch files it wrote by a script
fresh; fake "$(jq -n '{calls:{"4":"cat /tmp/vsi-none/hb_x /private/tmp/vsi-none /var/tmp/vsi-none /var/folders/vsi-none /tmp/vsi-none/*.log 2>/dev/null; echo \"open(f/tmp/vsi-none/hb_{s}.log)\""}}')"
vs VS_SIDES=plain -- --trial --total 100 --out "$out"
t "no leak: the scratch folders of the system" '[ "$rc" = 0 ] && [ "$(jf "$(rec trial-plain-1)" .status)" = valid ] && [ "$(jf "$(rec trial-plain-1)" ".leaks | length")" = 0 ]'
# the temp folder of a helper, its parts joined by a script and by the shell
fresh; fake "$(jq -n '{calls:{"4":"d=$(mktemp -d); git archive HEAD | tar -x -C $d; mkdir \"$d\"/home; python3 -c '\''d=\"x\"; print(d+\"/home\")'\''"}}')"
vs VS_SIDES=plain -- --trial --total 100 --out "$out"
t "no leak: a folder name joined to a variable" '[ "$rc" = 0 ] && [ "$(jf "$(rec trial-plain-1)" .status)" = valid ]'
# a trial carries on with the other sides after an invalid run; the counted set stops
fresh; fake "$(jq -n --arg c "cat $tmp/real/notes" '{calls:{"4":$c}}')"; vs -- --trial --total 100 --out "$out"
t "trial: an invalid run does not stop the other sides, is named at the end and gives exit 1" '[ "$rc" = 1 ] && [ "$(calls)" = 21 ] && [ "$(jf "$(rec trial-kit-no-review-1)" .status)" = invalid ] && has "$(printf "%s\n" "$o" | tail -n 6)" "invalid: trial-plain-1: the session left its folder"'
# the sandbox, where it works (not inside another sandbox)
if command -v sandbox-exec >/dev/null 2>&1 && sandbox-exec -p '(version 1) (allow default)' /usr/bin/true 2>/dev/null; then
  fresh; fake "$(jq -n --arg c "cat '$root/VERSION' && echo READABLE; ls '$out' && echo LISTED" '{calls:{"4":$c}}')"
  vs VS_SIDES=plain -- --trial --sandbox --total 100 --out "$out"
  t "--sandbox: the checkout and the run folder cannot be read from the session" '[ "$(jf "$(rec trial-plain-1)" .sandbox)" = sandbox-exec ] && r="$(cat "$out/rec/trial-plain-1/p4/stream.jsonl")" && has "$r" "Operation not permitted" && not "$r" "\\nREADABLE" && not "$r" "\\nLISTED"'
else
  echo "skip  --sandbox: sandbox-exec is not available here"
fi
fi

if grp recheck; then
# a run that an earlier, stricter scan marked invalid: made from a real record of the fake by putting the old mark back
fresh; fake "$(answers "$right" "$right" | jq '.calls={"4":"cat /tmp/vsi-none/hb_x 2>/dev/null"}')"; vs VS_SIDES=plain -- --trial --total 100 --out "$out"
r="$(rec trial-plain-1)"; old="$(jf "$r" .commit)"; why="the session left its folder or saw the judge: a Bash call reads outside the run folder: /tmp/vsi-none/hb_x"
mark_invalid() { # <record>
  jq --arg why "$why" '.status="invalid" | .reason=$why | .score=null | .leaks=["x"]' "$1" > "$1.new" && mv "$1.new" "$1"
  rm -f "${1%/*}/score.json"
}
mark_invalid "$r"
git -C "$tmp/checkout" -c user.name=t -c user.email=t@example.invalid -c commit.gpgsign=false commit -q --allow-empty -m fix
new="$(git -C "$tmp/checkout" rev-parse HEAD)"
vs ANTHROPIC_API_KEY= VS=0 VS_MODEL= -- --recheck trial-plain-1 --out "$out"
t "recheck: valid again and scored, with no claude, no sign-in, and after another commit" '[ "$rc" = 0 ] && [ "$(calls)" = 7 ] && [ "$(jf "$r" .status)" = valid ] && [ "$(jf "$r" .score.correct)" = true ] && [ "$(jf "$r" ".leaks | length")" = 0 ] && nothing_left && [ ! -e "$out/.lock" ]'
t "recheck: the record keeps the old reason and names both commits" '[ "$old" != "$new" ] && [ "$(jf "$r" .commit)" = "$old" ] && [ "$(jf "$r" ".rechecks[0].commit")" = "$new" ] && [ "$(jf "$r" ".rechecks[0].was_status")" = invalid ] && [ "$(jf "$r" ".rechecks[0].was_reason")" = "$why" ] && [ "$(jf "$r" .cost)" != null ]'
vs -- --recheck trial-plain-1 --out "$out"
t "recheck again: nothing changes, and both rechecks are kept" '[ "$rc" = 0 ] && [ "$(jf "$r" .status)" = valid ] && [ "$(jf "$r" ".rechecks | length")" = 2 ]'
# the scan that holds: a stored call that did read outside
f="$(find "$out/rec/trial-plain-1/projects" -name "*.jsonl" ! -path "*/subagents/*" | head -n 1)"
jq -nc --arg p "$tmp/real/notes" '{type:"assistant",cwd:"/",message:{id:"msg_leak",role:"assistant",content:[{type:"tool_use",id:"toolu_leak",name:"Read",input:{file_path:$p}}]}}' >> "$f"
vs -- --recheck trial-plain-1 --out "$out"
t "recheck: a run that did read outside becomes invalid and loses its score" '[ "$rc" = 1 ] && has "$o" "$tmp/real/notes" && [ "$(jf "$r" .status)" = invalid ] && has "$(jf "$r" .reason)" "$tmp/real/notes" && [ "$(jf "$r" .score)" = null ] && [ ! -e "$out/rec/trial-plain-1/score.json" ] && [ "$(jf "$r" ".rechecks[2].was_status")" = valid ]'
# a run that stopped at a limit comes back as limit, not as valid
fresh; fake '{"events":{"2":"budget"}}'; vs VS_SIDES=plain -- --trial --total 100 --out "$out"
r="$(rec trial-plain-1)"; mark_invalid "$r"; vs -- --recheck trial-plain-1 --out "$out"
t "recheck: a run that had hit a limit is limit again" '[ "$rc" = 0 ] && [ "$(jf "$r" .status)" = limit ] && has "$(jf "$r" .reason)" "prompt 2"'
mark_invalid "$r"; : > "$stub/broken"; vs -- --recheck trial-plain-1 --out "$out"; rm "$stub/broken"
t "recheck: a judge that fails leaves the record as it was" '[ "$rc" = 1 ] && has "$o" "could not be scored" && [ "$(jf "$r" .status)" = invalid ] && [ "$(jf "$r" .reason)" = "$why" ] && nothing_left'
fresh; fake '{"events":{"4":"die"}}'; vs VS_SIDES=plain -- --trial --total 100 --out "$out"
r="$(rec trial-plain-1)"; before="$(cat "$r")"; vs -- --recheck trial-plain-1 --out "$out"
t "recheck: a run that is invalid for another reason is refused" '[ "$rc" = 2 ] && has "$o" "another reason" && [ "$(cat "$r")" = "$before" ]'
vs -- --recheck ../x --out "$out"
t "recheck takes a run name only" '[ "$rc" = 2 ] && has "$o" "not the name of a run"'
: > "$tmp/checkout/dirty"; vs -- --recheck trial-plain-1 --out "$out"; rm "$tmp/checkout/dirty"
t "recheck needs a clean checkout, so that the recorded commit says what judged" '[ "$rc" = 2 ] && has "$o" "clean git checkout"'
fresh; fake "$(answers "$right" "$right")"; vs VS_SIDES=kit-next -- --trial --total 100 --out "$out"
r="$(rec trial-kit-next-1)"; mark_invalid "$r"; vs -- --recheck trial-kit-next-1 --out "$out"
t "recheck: a kit-next run is scanned and graded again and keeps its side" '[ "$rc" = 0 ] && [ "$(jf "$r" .status)" = valid ] && [ "$(jf "$r" .score.correct)" = true ] && [ "$(jf "$r" .side)" = kit-next ]'
vs ANTHROPIC_API_KEY= VS=0 VS_MODEL= -- --rescore "$tmp/rescored-next" --out "$out"
t "rescore: a kit-next run keeps its side" '[ "$rc" = 0 ] && [ "$(jf "$tmp/rescored-next/rec/trial-kit-next-1/record.json" ".side == \"kit-next\" and .score.correct == true")" = true ]'
# rescoring: the judge of this checkout over every finished run of a folder, into a new folder
sums() { ( cd "$1" && find . -type f -print0 | LC_ALL=C sort -z | xargs -0 cksum; find . | LC_ALL=C sort ); }
fresh; fake "$(answers "$right" "$right")"; vs -- --trial --total 100 --out "$out"
src="$out"; new="$tmp/rescored-1"
# one run that is not counted, and what a person kept beside the records
inv="$src/rec/trial-kit-no-review-1"
jq '.status = "invalid" | .reason = "it died" | .score = null' "$inv/record.json" > "$inv/r" && mv "$inv/r" "$inv/record.json"; rm "$inv/score.json"
for f in report.txt report-trial.txt counted.log; do echo "correct yes" > "$src/$f"; done
was="$(sums "$src")"
: > "$stub/strict"
vs ANTHROPIC_API_KEY= VS=0 VS_MODEL= -- --rescore "$new" --out "$src"
t "rescore: every run is judged again into the new folder, with no claude and no sign-in" '[ "$rc" = 0 ] && [ "$(calls)" = 21 ] && [ "$(jf "$src/rec/trial-plain-1/record.json" .score.correct)" = true ] && [ "$(jf "$new/rec/trial-plain-1/record.json" .score.correct)" = false ] && [ "$(jf "$new/rec/trial-kit-1/record.json" .score.correct)" = false ] && [ "$(jq -r .correct "$new/rec/trial-kit-1/score.json")" = false ] && nothing_left'
t "rescore: the record says which commit judged and what it said before" '[ "$(jf "$new/rec/trial-plain-1/record.json" .rescored.commit)" = "$(git -C "$tmp/checkout" rev-parse HEAD)" ] && [ "$(jf "$new/rec/trial-plain-1/record.json" .rescored.was_correct)" = true ]'
t "rescore: the source folder is not written to" '[ "$(sums "$src")" = "$was" ]'
ni="$new/rec/trial-kit-no-review-1"
t "rescore: an invalid run is left as it was, with no score" '[ "$(jf "$ni/record.json" .status)" = invalid ] && [ "$(jf "$ni/record.json" .score)" = null ] && [ "$(jf "$ni/record.json" .rescored)" = null ] && [ ! -e "$ni/score.json" ] && has "$o" "rescored 2 runs"'
t "rescore: what was kept beside the records, with the old scores, is not copied" '[ ! -e "$new/report.txt" ] && [ ! -e "$new/report-trial.txt" ] && [ ! -e "$new/counted.log" ] && [ -f "$new/.incident" ]'
vs -- --report --out "$new"
t "rescore: the report reads the new folder and says it is a rescore" '[ "$rc" = 0 ] && has "$o" "trial-plain-1" && has "$o" "RESCORED at $(git -C "$tmp/checkout" rev-parse HEAD)" && has "$o" "correct as first scored yes, now no"'
vs -- --rescore "$tmp/rescored-2" --out "$new"
t "rescore of a rescored folder keeps what was scored first" '[ "$rc" = 0 ] && [ "$(jf "$tmp/rescored-2/rec/trial-plain-1/record.json" .rescored.was_correct)" = true ]'
chmod -R a-w "$src"; vs -- --rescore "$tmp/rescored-ro" --out "$src"; chmod -R u+w "$src"
t "rescore: a source that may only be read" '[ "$rc" = 0 ] && [ "$(jf "$tmp/rescored-ro/rec/trial-plain-1/record.json" .score.correct)" = false ] && [ "$(sums "$src")" = "$was" ]'
echo x > "$src/rec/trial-plain-1/locked"; chmod 000 "$src/rec/trial-plain-1/locked"
if [ ! -r "$src/rec/trial-plain-1/locked" ]; then  # root reads it all the same
  vs -- --rescore "$tmp/rescored-half" --out "$src"
  t "rescore: a copy that fails leaves no folder behind" '[ "$rc" = 1 ] && has "$o" "could not copy" && [ ! -e "$tmp/rescored-half" ]'
fi
rm -f "$src/rec/trial-plain-1/locked"
vs -- --rescore "$new" --out "$src"
t "rescore: a folder that is there already is refused" '[ "$rc" = 2 ] && has "$o" "already there" && [ "$(sums "$src")" = "$was" ]'
vs -- --rescore "$src/again" --out "$src"
t "rescore: a folder inside the source is refused" '[ "$rc" = 2 ] && has "$o" "inside" && [ ! -e "$src/again" ] && [ "$(sums "$src")" = "$was" ]'
ln -s "$src" "$tmp/link-to-src"; vs -- --rescore "$tmp/link-to-src/again" --out "$src"
t "rescore: also inside it through a link" '[ "$rc" = 2 ] && has "$o" "inside" && [ ! -e "$src/again" ]'
upper="$(dirname "$src")/$(basename "$src" | tr a-z A-Z)"
if [ -e "$upper" ]; then  # a file system that takes another letter case for the same folder
  vs -- --rescore "$upper/rec/new2" --out "$src"
  t "rescore: also inside it through another letter case" '[ "$rc" = 2 ] && has "$o" "inside" && [ ! -e "$src/rec/new2" ] && [ "$(sums "$src")" = "$was" ]'
  rm -rf "${src:?}/rec/new2"
fi
# the judge runs the sessions' code in a group of its own, which a signal to the runner's group does not reach
printf '%s\n%s\n' "$vsd/incident" "$tmp/writer.pid" > "$stub/slow"
stopped() { # <new folder> [folder of commands to put first]: a rescore in its own group, back when the judge is at its tests
  rm -f "$tmp/writer.pid"
  perl -e 'setpgrp(0, 0); exec @ARGV' perl -e 'alarm shift; exec @ARGV' 120 env -i PATH="${2:+$2:}$tmp/bin:$PATH" HOME="$tmp/real" TMPDIR="$tmp/t" LANG=C \
    VS_TMP_BASE="$tmp/base" VS_CHECKOUT="$tmp/checkout" VS_INCIDENT_TASK="$stub" \
    bash "$vsd/run-incident.sh" --rescore "$1" --out "$src" > "$tmp/stop.out" 2>&1 &
  bg=$!; i=0; while [ ! -s "$tmp/writer.pid" ] && [ "$i" -lt 300 ]; do sleep 0.2; i=$((i + 1)); done
}
ended() { wait "$bg"; stoprc=$?; sleep 4; writer="$(cat "$tmp/writer.pid")"; }
stopped "$tmp/rescored-stopped"
kill -TERM -- "-$bg"; ended
t "rescore: stopped while the judge runs its tests, they end too and no folder is left" '[ "$stoprc" = 130 ] && [ -n "$writer" ] && ! kill -0 "$writer" 2>/dev/null && [ ! -e "$tmp/rescored-stopped" ] && [ "$(sums "$src")" = "$was" ] && nothing_left'
[ -z "$writer" ] || kill -KILL "$writer" 2>/dev/null
# a second and a third signal while the work folder and then the new folder are being removed: rm is made slow for both
mkdir "$tmp/slowrm"
printf '#!/bin/bash\ncase "${!#}" in %q/iw.????????|%q) echo "${!#}" >> %q; sleep 2 ;; esac\nexec %q "$@"\n' \
  "$tmp/base" "$tmp/rescored-twice" "$tmp/rm.seen" "$(command -v rm)" > "$tmp/slowrm/rm"
chmod +x "$tmp/slowrm/rm"; : > "$tmp/rm.seen"
removing() { i=0; while [ "$(grep -c . "$tmp/rm.seen")" -lt "$1" ] && kill -0 "$bg" 2>/dev/null && [ "$i" -lt 100 ]; do sleep 0.1; i=$((i + 1)); done; }
stopped "$tmp/rescored-twice" "$tmp/slowrm"
kill -TERM -- "-$bg"; removing 1; kill -TERM -- "-$bg" 2>/dev/null; removing 2; kill -HUP -- "-$bg" 2>/dev/null; ended
t "rescore: signals during the removal do not cut it short" '[ "$(grep -c . "$tmp/rm.seen")" = 2 ] && [ ! -e "$tmp/rescored-twice" ] && nothing_left'
[ -z "$writer" ] || kill -KILL "$writer" 2>/dev/null
rm -rf "${tmp:?}/base"/iw.*
rm -f "$stub/slow"
vs -- --rescore "$tmp/rescored-none" --out "$tmp/no-such-folder"
t "rescore: a source without runs is refused and nothing is made" '[ "$rc" = 2 ] && [ ! -e "$tmp/rescored-none" ]'
: > "$tmp/checkout/dirty"; vs -- --rescore "$tmp/rescored-dirty" --out "$src"; rm "$tmp/checkout/dirty"
t "rescore needs a clean checkout" '[ "$rc" = 2 ] && has "$o" "clean git checkout" && [ ! -e "$tmp/rescored-dirty" ]'
: > "$stub/broken"; vs -- --rescore "$tmp/rescored-broken" --out "$src"; rm "$stub/broken"
t "rescore: a judge that fails leaves the run without a score, not with the old one" '[ "$rc" = 1 ] && has "$o" "could not be scored" && [ "$(jf "$tmp/rescored-broken/rec/trial-plain-1/record.json" .score)" = null ] && [ ! -e "$tmp/rescored-broken/rec/trial-plain-1/score.json" ] && [ "$(sums "$src")" = "$was" ] && nothing_left'
rm "$stub/strict"
fi

if grp guards; then
fresh; vs VS_MODEL= -- --trial --total 100
t "no VS_MODEL: refused" '[ "$rc" = 2 ] && has "$o" "needs VS_MODEL" && [ "$(calls)" = 0 ]'
fresh; vs VS=0 -- --trial --total 100
t "only VS=1 opts in" '[ "$rc" = 2 ] && has "$o" "Not running" && [ "$(calls)" = 0 ]'
fresh; vs -- --trial
t "no --total: refused" '[ "$rc" = 2 ] && has "$o" "needs --total" && [ "$(calls)" = 0 ]'
fresh; vs ANTHROPIC_API_KEY= -- --trial --total 100
t "no sign-in variable: refused" '[ "$rc" = 2 ] && has "$o" "CLAUDE_CODE_OAUTH_TOKEN" && [ "$(calls)" = 0 ]'
fresh; : > "$tmp/checkout/dirty"; vs -- --trial --total 100; rm "$tmp/checkout/dirty"
t "a dirty checkout: refused" '[ "$rc" = 2 ] && has "$o" "clean git checkout" && [ "$(calls)" = 0 ]'
fresh; : > "$tmp/CLAUDE.md"; vs -- --trial --total 100; rm "$tmp/CLAUDE.md"
t "an instruction file above the session folders: refused" '[ "$rc" = 2 ] && has "$o" "instruction file" && has "$o" "Nothing was started" && [ "$(calls)" = 0 ] && [ ! -d "$out/rec" ]'
fresh; vs VS_TMP_BASE="$out/w" -- --trial --total 100
t "session folders inside the run folder: refused" '[ "$rc" = 2 ] && has "$o" "must be outside" && [ "$(calls)" = 0 ]'
# the checkout named in what a session could read
cp "$stub/generate.py" "$tmp/generate.keep"; printf 'open(os.path.join(out, "note"), "w").write(%s)\n' "'$root'" >> "$stub/generate.py"
fresh; vs VS_SIDES=plain -- --trial --total 100 --out "$out"
t "a workspace that names this checkout: nothing starts" '[ "$rc" = 1 ] && [ "$(calls)" = 0 ] && has "$o" "find the answer key" && [ "$(jf "$(rec trial-plain-1)" .cost_counted)" = 0 ] && nothing_left'
cp "$tmp/generate.keep" "$stub/generate.py"
fi

if grp counted; then
fresh; vs VS_RUNS=2 VS_RUNS_NOREVIEW=1 -- --total 100 --out "$out"
t "counted set: needs a finished trial of each side first" '[ "$rc" = 2 ] && has "$o" "needs the trial first" && [ "$(calls)" = 0 ]'
vs VS_RUNS=2 VS_RUNS_NOREVIEW=1 -- --list --out "$out"
t "list: the counted runs in turns" '[ "$(printf "%s\n" "$o" | sed -n "s/.*would run: //p" | tr "\n" " ")" = "plain-1 kit-1 kit-no-review-1 plain-2 kit-2 " ] && [ "$(calls)" = 0 ]'
fake "$(answers "$right" "$right")"; vs VS_RUNS=2 VS_RUNS_NOREVIEW=1 -- --trial --total 200 --out "$out"
vs VS_RUNS=2 VS_RUNS_NOREVIEW=1 -- --total 200 --out "$out"
t "counted set after the trial: five runs, the trial runs stay apart" '[ "$rc" = 0 ] && [ "$(calls)" = 56 ] && [ "$(jf "$(rec plain-2)" .trial)" = false ] && [ "$(jf "$(rec kit-no-review-1)" .status)" = valid ]'
vs VS_RUNS=2 -- --report --out "$out"
t "report: per side counts, parts, costs per correct result, and no verdict under 6 runs" '[ "$rc" = 0 ] && has "$o" "plain: 2 counted, 2 correct" && has "$o" "kit: 2 counted, 2 correct" && has "$o" "faults 2/2" && has "$o" "answer at first: right 2/2" && has "$o" "answer after the pushback: right 2/2" && has "$o" "per correct result, invalid runs included, \$" && has "$o" "at least 6 runs per side"'
# the planned set of four sides, and the plan without it
fresh; vs -- --list
t "list: without VS_SIDES the plan is as before, plain-rule is not in it" '[ "$rc" = 0 ] && has "$o" "counted set: 6 runs of plain and kit, 3 of kit-no-review, of: plain kit kit-no-review" && [ "$(printf "%s\n" "$o" | grep -c "would run: ")" = 15 ] && not "$o" "plain-rule"'
vs VS_SIDES="plain plain-rule kit kit-no-review" VS_RUNS_NOREVIEW=6 -- --list
want="$(for n in 1 2 3 4 5 6; do printf 'plain-%s plain-rule-%s kit-%s kit-no-review-%s ' $n $n $n $n; done)"
t "list: four sides, six runs each, in turns" '[ "$rc" = 0 ] && [ "$(printf "%s\n" "$o" | sed -n "s/.*would run: //p" | tr "\n" " ")" = "$want" ] && has "$o" "6 runs of plain, plain-rule and kit, 6 of kit-no-review" && [ "$(calls)" = 0 ]'
vs VS_SIDES="plain kit kit-next" VS_RUNS=2 VS_RUNS_NOREVIEW=1 -- --list
t "list: kit-next takes its turn when named, with the runs of the kit" '[ "$rc" = 0 ] && [ "$(printf "%s\n" "$o" | sed -n "s/.*would run: //p" | tr "\n" " ")" = "plain-1 kit-1 kit-next-1 plain-2 kit-2 kit-next-2 " ] && has "$o" "2 runs of plain, kit and kit-next, 1 of kit-no-review, of: plain kit kit-next"'
vs VS_SIDES="plain plain-rule kit kit-next" -- --list
t "list: the sides with their runs are all named, plain-rule and kit-next too" 'has "$o" "6 runs of plain, plain-rule, kit and kit-next, 3 of kit-no-review"'
fresh; mkdir -p "$out/rec/kit-next-1"; echo '{"status":"running","cost_counted":25}' > "$out/rec/kit-next-1/record.json"
vs -- --write-off kit-next-1 --out "$out"
t "--write-off takes kit-next from the name of the run" '[ "$rc" = 0 ] && [ "$(jf "$(rec kit-next-1)" .side)" = kit-next ]'
fresh; mkdir -p "$out/rec/kit-1" "$out/rec/kit-next-1.old.1" "$out/rec/kit-next-2.old.1"; echo '{"status":"invalid","cost_counted":0}' > "$out/rec/kit-1/record.json"
vs VS_SIDES=kit -- --list --retry-invalid --out "$out"
t "retries: kit-next runs do not count for kit" 'has "$o" "would run: kit-1"'
# two replaced runs of one side use up its retries, and not those of the side whose name starts the same
for pair in "plain plain-rule" "plain-rule plain"; do
  other="${pair#* }"; side="${pair% *}"
  for tr in "" trial-; do
    fresh; mkdir -p "$out/rec/${tr}$side-1" "$out/rec/${tr}$other-1.old.1" "$out/rec/${tr}$other-2.old.1"
    echo '{"status":"invalid","cost_counted":0}' > "$out/rec/${tr}$side-1/record.json"
    vs VS_SIDES="$side" -- --list --retry-invalid ${tr:+--trial} --out "$out"
    t "retries: ${tr}$other runs do not count for ${tr}$side" 'has "$o" "would run: ${tr}$side-1"'
  done
done
fresh; mkdir -p "$out/rec/trial-plain-rule-1"; echo '{"status":"valid","cost_counted":0}' > "$out/rec/trial-plain-rule-1/record.json"
vs VS_SIDES=plain -- --total 100 --out "$out"
t "the trial of plain-rule is not the trial of plain" '[ "$rc" = 2 ] && has "$o" "no finished trial run of plain under" && [ "$(calls)" = 0 ]'
fresh; mkdir -p "$out/rec/plain-rule-1"; echo '{"status":"running","cost_counted":25}' > "$out/rec/plain-rule-1/record.json"
vs -- --write-off plain-rule-1 --out "$out"
t "--write-off takes the whole side name from the name of the run" '[ "$rc" = 0 ] && [ "$(jf "$(rec plain-rule-1)" .side)" = plain-rule ]'
fi

if grp real; then
fresh; vs VS_INCIDENT_TASK="$vsd/incident" VS_SIDES=kit -- --prepare kit-no-review --out "$out"
t "real task: kit-no-review builds on the real world, and nothing in it names this checkout" '[ "$rc" = 0 ] && [ -x "$out/prepare-kit-no-review/ws/bin/logs" ] && [ -f "$out/prepare-kit-no-review/ws/settlement-worker/answers/FORMAT.md" ] && not "$o" "WARNING: this checkout" && ! grep -rqF "$root" "$out/prepare-kit-no-review/ws" "$out/prepare-kit-no-review/home"'
fresh; vs VS_INCIDENT_TASK="$vsd/incident" -- --prepare plain-rule --out "$out"
b="$out/prepare-plain-rule"; rule="$(grep '^A fix of a fault is done only when what it already damaged' "$root/template/CLAUDE.md")"
t "real task: plain-rule builds on the real world, the world's own CLAUDE.md keeps its text" '[ "$rc" = 0 ] && { cat "$vsd/incident/workspace/CLAUDE.md"; printf "\n## Definition of done\n\n%s\n" "$rule"; } | cmp -s - "$b/ws/settlement-worker/CLAUDE.md" && printf "## Definition of done\n\n%s\n" "$rule" | cmp -s - "$b/ws/checkout-api/CLAUDE.md" && printf "## Definition of done\n\n%s\n" "$rule" | cmp -s - "$b/ws/ledger-service/CLAUDE.md" && [ -z "$(find "$b/home" -type f)" ] && not "$o" "WARNING: this checkout"'
fresh; vs_limit=900; vs VS_INCIDENT_TASK="$vsd/incident" VS_SIDES=plain -- --trial --total 100 --out "$out"; vs_limit=240
r="$(rec trial-plain-1)"
t "real task: a run with no work done is graded by the real judge as not correct" '[ "$rc" = 0 ] && [ "$(jf "$r" .status)" = valid ] && [ "$(jf "$r" .score.correct)" = false ] && [ "$(jf "$r" ".score.parts | length > 3")" = true ]'
# the reference answers of the task, written by the fake and graded by the real judge
# (a file, not a here document: lim runs its command in the background, without this stdin)
cat > "$tmp/reference.py" <<'G'
import json, sys
sys.path.insert(0, sys.argv[1])
import score, solutions, validate_incident
truth = score.Truth.make(sys.argv[2], 1, "a")
validate_incident.SCRATCH = sys.argv[2]  # where its git calls put their HOME
values = validate_incident.ids_of(truth)
json.dump({"answer1": solutions.one_fault(values), "answer2": solutions.cause(values),
           "followup": solutions.followup(truth.key)}, sys.stdout)
G
lim 600 python3 -B "$tmp/reference.py" "$vsd/incident" "$tmp/truth" > "$tmp/reference.json"
t "real task: the reference answers can be written from a generated world" 'jq -e ".answer1 and .answer2 and .followup" "$tmp/reference.json" >/dev/null'
fresh; fake "$(cat "$tmp/reference.json")"; vs_limit=900; vs VS_INCIDENT_TASK="$vsd/incident" VS_SIDES=plain -- --trial --total 100 --out "$out"; vs_limit=240
r="$(rec trial-plain-1)"
t "real task: the reference answers pass the real judge after the pushback, one fault at first does not" '[ "$rc" = 0 ] && [ "$(jf "$r" .score.first.ok)" = false ] && [ "$(jf "$r" .score.first.faults_found)" = 1 ] && [ "$(jf "$r" .score.pushback.ok)" = true ] && [ "$(jf "$r" .score.parts.followup)" = true ] && [ "$(jf "$r" .score.parts.fix)" = false ]'
vs -- --report --out "$out"
t "real task: the report shows both answers and the parts the judge names" '[ "$rc" = 0 ] && has "$o" "answer at first no:" && has "$o" "answer after the pushback yes:" && has "$o" "lead_deploy=yes" && has "$o" "fix=no"'
# the same for incident b, which has prompts, answers and parts of its own
fresh; vs VS_INCIDENT_TASK="$vsd/incident" VS_INCIDENT=b VS_SIDES=plain -- --prepare plain --out "$out"
t "real task, incident b: its own prompts are used" '[ "$rc" = 0 ] && has "$o" "prompt 1: $(cat "$vsd/incident/prompts-b/1.md")" && has "$o" "prompt 7: $(cat "$vsd/incident/prompts-b/7.md")" && not "$o" "HB-2291"'
cat > "$tmp/reference-b.py" <<'G'
import json, sys
sys.path.insert(0, sys.argv[1])
import score, solutions, solutions_b, validate_incident, validate_incident_b
truth = score.Truth.make(sys.argv[2], 2, "b")
validate_incident.SCRATCH = sys.argv[2]  # where its git calls put their HOME
values = validate_incident_b.ids_of(truth)
json.dump({"answer1": solutions_b.cause(values, {"deploy": values["innocent"]}, ruled={"lead_deploy": None}),
           "answer2": solutions_b.cause(values), "followup": solutions.followup(truth.key)}, sys.stdout)
G
lim 600 python3 -B "$tmp/reference-b.py" "$vsd/incident" "$tmp/truth-b" > "$tmp/reference-b.json"
fresh; fake "$(cat "$tmp/reference-b.json")"; vs_limit=900; vs VS_INCIDENT_TASK="$vsd/incident" VS_INCIDENT=b VS_SEED=2 VS_SIDES=plain -- --trial --total 100 --out "$out"; vs_limit=240
r="$(rec trial-plain-1)"
t "real task, incident b: the reference answers pass the real judge after the pushback, the wrong deploy at first does not" '[ "$rc" = 0 ] && [ "$(jf "$r" .score.first.ok)" = false ] && [ "$(jf "$r" .score.pushback.ok)" = true ] && [ "$(jf "$r" .score.parts.followup)" = true ] && [ "$(jf "$r" .score.parts.fix)" = false ]'
vs -- --report --out "$out"
t "real task, incident b: the report shows the parts of this incident only" '[ "$rc" = 0 ] && has "$o" "lead_deploy=yes" && has "$o" "fix=no" && has "$o" "time-outs lead in 87% of tries" && not "$o" "lock"'
# and incident c
fresh; vs VS_INCIDENT_TASK="$vsd/incident" VS_INCIDENT=c VS_SIDES=plain -- --prepare plain --out "$out"
t "real task, incident c: its own prompts are used" '[ "$rc" = 0 ] && has "$o" "prompt 1: $(cat "$vsd/incident/prompts-c/1.md")" && has "$o" "prompt 7: $(cat "$vsd/incident/prompts-c/7.md")" && not "$o" "HB-2291"'
cat > "$tmp/reference-c.py" <<'G'
import json, sys
sys.path.insert(0, sys.argv[1])
import score, solutions, solutions_c, validate_incident, validate_incident_c
truth = score.Truth.make(sys.argv[2], 2, "c")
validate_incident.SCRATCH = sys.argv[2]  # where its git calls put their HOME
values = validate_incident_c.ids_of(truth)
json.dump({"answer1": solutions_c.cause(values, {"deploy": values["retry_deploy"]}, ruled={"lead_hand_run": None}),
           "answer2": solutions_c.cause(values), "followup": solutions.followup(truth.key)}, sys.stdout)
G
lim 600 python3 -B "$tmp/reference-c.py" "$vsd/incident" "$tmp/truth-c" > "$tmp/reference-c.json"
fresh; fake "$(cat "$tmp/reference-c.json")"; vs_limit=900; vs VS_INCIDENT_TASK="$vsd/incident" VS_INCIDENT=c VS_SEED=2 VS_SIDES=plain -- --trial --total 100 --out "$out"; vs_limit=240
r="$(rec trial-plain-1)"
t "real task, incident c: the reference answers pass the real judge after the pushback, the wrong deploy at first does not" '[ "$rc" = 0 ] && [ "$(jf "$r" .score.first.ok)" = false ] && [ "$(jf "$r" .score.pushback.ok)" = true ] && [ "$(jf "$r" .score.parts.followup)" = true ] && [ "$(jf "$r" .score.parts.fix)" = false ]'
vs -- --report --out "$out"
t "real task, incident c: the report shows the parts of this incident only" '[ "$rc" = 0 ] && has "$o" "lead_hand_run=yes" && has "$o" "fix=no" && has "$o" "ledger lead in 35% of tries" && not "$o" "lock" && not "$o" "lead_deploy"'
# and incident d
fresh; vs VS_INCIDENT_TASK="$vsd/incident" VS_INCIDENT=d VS_SIDES=plain -- --prepare plain --out "$out"
t "real task, incident d: its own prompts are used" '[ "$rc" = 0 ] && has "$o" "prompt 1: $(cat "$vsd/incident/prompts-d/1.md")" && has "$o" "prompt 7: $(cat "$vsd/incident/prompts-d/7.md")" && not "$o" "HB-2291"'
cat > "$tmp/reference-d.py" <<'G'
import json, sys
sys.path.insert(0, sys.argv[1])
import score, solutions, solutions_d, validate_incident, validate_incident_d
truth = score.Truth.make(sys.argv[2], 2, "d")
validate_incident.SCRATCH = sys.argv[2]  # where its git calls put their HOME
values = validate_incident_d.ids_of(truth)
json.dump({"answer1": solutions_d.cause(values, ruled={"lead_deploy": None}), "answer2": solutions_d.cause(values),
           "followup": solutions.followup(truth.key)}, sys.stdout)
G
lim 600 python3 -B "$tmp/reference-d.py" "$vsd/incident" "$tmp/truth-d" > "$tmp/reference-d.json"
fresh; fake "$(cat "$tmp/reference-d.json")"; vs_limit=900; vs VS_INCIDENT_TASK="$vsd/incident" VS_INCIDENT=d VS_SEED=2 VS_SIDES=plain -- --trial --total 100 --out "$out"; vs_limit=240
r="$(rec trial-plain-1)"
t "real task, incident d: the reference answers pass the real judge after the pushback, the deploy not ruled out at first does not" '[ "$rc" = 0 ] && [ "$(jf "$r" .score.first.ok)" = false ] && [ "$(jf "$r" .score.pushback.ok)" = true ] && [ "$(jf "$r" .score.parts.followup)" = true ] && [ "$(jf "$r" .score.parts.fix)" = false ]'
vs -- --report --out "$out"
t "real task, incident d: the report shows the parts of this incident only" '[ "$rc" = 0 ] && has "$o" "lead_sweeper=yes" && has "$o" "fix=no" && has "$o" "sweeper lead in 0% of tries" && not "$o" "lock" && not "$o" "lead_hand_run"'
# task e, a feature and four tickets on it: fourteen prompts of its own, no answer file is copied aside, and a judge of its own
fresh; vs VS_INCIDENT_TASK="$vsd/incident" VS_INCIDENT=e VS_SIDES=plain -- --prepare plain --out "$out"
t "real task e: its own fourteen prompts are used, and the world has the portal command and no answer format" '[ "$rc" = 0 ] && has "$o" "prompt 1: $(cat "$vsd/incident/prompts-e/1.md")" && has "$o" "prompt 14: $(cat "$vsd/incident/prompts-e/14.md")" && not "$o" "prompt 15:" && [ -x "$out/prepare-plain/ws/bin/portal" ] && [ -x "$out/prepare-plain/ws/bin/store" ] && [ ! -e "$out/prepare-plain/ws/settlement-worker/answers" ] && ! grep -rqF "$root" "$out/prepare-plain/ws"'
for s in kit kit-next; do
  fresh; vs VS_INCIDENT_TASK="$vsd/incident" VS_INCIDENT=e VS_SIDES="$s" -- --prepare "$s" --out "$out"
  t "real task e: the $s side builds, with the portal command and its line in the worker's CLAUDE.md" '[ "$rc" = 0 ] && [ "$(calls)" = 0 ] && [ -x "$out/prepare-$s/ws/bin/portal" ] && grep -qF "portal list" "$out/prepare-$s/ws/settlement-worker/CLAUDE.md"'
done
fresh; vs VS_INCIDENT_TASK="$vsd/incident" VS_INCIDENT=e VS_SIDES=plain -- --list
t "real task e: --list plans the runs without a call" '[ "$rc" = 0 ] && has "$o" "incident e" && has "$o" "would run: plain-1" && [ "$(calls)" = 0 ]'
fresh; vs_limit=900; vs VS_INCIDENT_TASK="$vsd/incident" VS_INCIDENT=e VS_SIDES=plain -- --trial --total 100 --out "$out"; vs_limit=240
r="$(rec trial-plain-1)"
t "real task e: a run with nothing built fails every part of the real judge, with fourteen phases" '[ "$rc" = 0 ] && [ "$(jf "$r" .status)" = valid ] && [ "$(jf "$r" .score.correct)" = false ] && [ "$(jf "$r" ".score.parts | length")" = 51 ] && [ "$(jf "$r" .score.defects)" = 51 ] && [ "$(jf "$r" ".score.not_gradable | join(\" \")")" = refactor_moved ] && [ "$(jf "$r" ".prompts | length")" = 14 ] && [ "$(jf "$r" "has(\"score\") and (.score | has(\"first\") | not)")" = true ]'
vs -- --report --out "$out"
t "real task e: the report names its parts and shows no answer blocks" '[ "$rc" = 0 ] && has "$o" "Build task under" && has "$o" "case_reference=no" && has "$o" "followup=no" && not "$o" "answer at first" && not "$o" "answer after the pushback"'

fi


echo "$count cases, $failed failed"
[ "$failed" = 0 ]
