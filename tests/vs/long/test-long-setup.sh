#!/usr/bin/env bash
# Usage: bash tests/vs/long/test-long-setup.sh
# The setups of the three sides (--prepare, with the real install.sh and new-project.sh in scratch homes), the transformation
# that takes the reviewer out, and the task files the runner ships with. No claude is started.
. "$(dirname "$0")/test-long-lib.sh"

prep() { run -- --prepare "$1"; rd="$out/prepare-$1/run"; }
new_case plain
prep plain
t "prepare plain: nothing installed, the world and queue of the task, no claude" '[ "$rc" = 0 ] && [ -z "$(find "$rd/home/.claude" -type f)" ] && [ -d "$rd/queue" ] && [ ! -e "$rd/world/settlement-worker/.claude" ] && [ "$(ncalls)" = 0 ]'
t "prepare plain: the printed calls start with --session-id and go on with --resume, without --no-session-persistence" 'has "$o" "--session-id" && has "$o" "--resume" && not has "$o" "no-session-persistence"'
kit="$tmp/kit"
new_case kit
prep kit
t "prepare kit: a full install, and the rules of each repo committed" '[ "$rc" = 0 ] && [ -f "$rd/home/.claude/agents/reviewer.md" ] && [ -f "$rd/home/.claude/settings.json" ] && [ -f "$rd/world/ledger-service/CLAUDE.md" ] && [ -f "$rd/home/.claude/personas/engineering/meticulous-qa.md" ] && [ ! -e "$rd/world/checkout-api/docs/personas" ] && [ -f "$rd/world/checkout-api/PROGRESS.md" ] && [ -z "$(git -C "$rd/world/checkout-api" status --porcelain)" ]'
t "prepare kit: the repo keeps its own CLAUDE.md and gets the sections, with its list" 'grep -q "The commands: work next." "$rd/world/settlement-worker/CLAUDE.md" && grep -q "the .reviewer. agent" "$rd/world/settlement-worker/CLAUDE.md" && not grep -q "@FOR_THIS_REPO@" "$rd/world/settlement-worker/CLAUDE.md"'
new_case noreview
prep kit-no-review
r="$rd/world/settlement-worker/CLAUDE.md"
t "kit-no-review: the two reviewer agents are gone, the others stay" '[ "$rc" = 0 ] && [ ! -e "$rd/home/.claude/agents/reviewer.md" ] && [ ! -e "$rd/home/.claude/agents/expert-reviewer.md" ] && [ -f "$rd/home/.claude/agents/scout.md" ] && [ -f "$rd/home/.claude/agents/implementer.md" ] && [ -f "$rd/home/.claude/personas/engineering/meticulous-qa.md" ]'
t "kit-no-review: no definition of done asks for a review, the other sentences stay" '[ "$(cat "$rd"/world/*/CLAUDE.md | awk "/^## /{d = /^## Definition of done/} d" | grep -ci review)" = 0 ] && grep -q "A change is done when" "$r" && grep -q "consult the advisor" "$r" && grep -q "^## Stop and ask" "$r" && not grep -q "a review goes to" "$rd/home/.claude/agents/analyst.md"'
t "kit-no-review: several items are still done by the session itself, and nothing is left of the reviewer on the whole diff" 'grep -q "pull request for each, do each item yourself\." "$r" && not grep -q "reviewer per item" "$r" && not grep -q "whole diff since the work started" "$r"'
t "kit-no-review: the difference against kit is printed, and nothing else differs" 'has "$o" "difference of kit-no-review against kit" && has "$o" "reviewer.md" && has "$o" "< description:" && [ "$(printf "%s\n" "$o" | grep -c "Only in")" = 2 ] && not has "$o" "settings.json."'
# the transformation fails when what it removes is not there
printf '# x\n\n## Definition of done\n\nTests are green.\n\n## Review\n\nReview this.\n' > "$c/none.md"
mkdir -p "$c/h/.claude/agents" "$c/repo"; : > "$c/h/.claude/agents/reviewer.md"; : > "$c/h/.claude/agents/expert-reviewer.md"
echo 'description: x (a review goes to reviewer)' > "$c/h/.claude/agents/analyst.md"; cp "$c/none.md" "$c/repo/CLAUDE.md"
o="$(python3 "$lng/long_setup.py" no-review "$c/h" "$c/repo" 2>&1)"; rc=$?
t "no-review: a kit whose definition of done names no review fails loudly" '[ "$rc" = 1 ] && has "$o" "no sentence about review"'
: > "$c/h/.claude/agents/reviewer.md"; : > "$c/h/.claude/agents/expert-reviewer.md"; echo 'description: y' > "$c/h/.claude/agents/analyst.md"
o="$(python3 "$lng/long_setup.py" no-review "$c/h" "$c/repo" 2>&1)"; rc=$?
t "no-review: and so does a changed pointer in the analyst" '[ "$rc" = 1 ] && has "$o" "a review goes to reviewer"'

# the session commits under a made up name of the repository itself, never one of this machine
for side in plain kit; do
  r="$out/../../$side/out/prepare-$side/run/world"
  t "prepare $side: every repository has a made up git identity of its own" 'for repo in checkout-api settlement-worker ledger-service; do [ "$(git -C "$r/$repo" config --local user.name)" = "Session Dev" ] && [ "$(git -C "$r/$repo" config --local user.email)" = dev@example.invalid ] && [ "$(git -C "$r/$repo" config --local commit.gpgsign)" = false ] || exit 1; done'
done

new_case named
mkdir -p "$c/w/bin"; echo "run $c/w/bin/work next" > "$c/w/bin/x"
o="$(python3 -B "$lng/long_setup.py" named /work -- "$c/w" 2>&1)"; rc=$?
t "named: a path that only ends like the checkout is not the checkout" '[ "$rc" = 0 ] && [ -z "$o" ]'
for text in "cd /work && ls" "root=/work" "see file:///work/tests"; do
  echo "$text" > "$c/w/y"; o="$(python3 -B "$lng/long_setup.py" named /work -- "$c/w" 2>&1)"; rc=$?
  t "named: a file that names the checkout is found: $text" '[ "$rc" = 0 ] && [ "$o" = "$c/w/y" ]'
done
leak() { python3 -B -c 'import sys; sys.path.insert(0, sys.argv[1]); import long_account as a
class R: uses = {"1": {"name": "Bash", "input": {"command": sys.argv[2]}}}; results = {}
print(len(a.leaks(R(), {"forbidden": ["/work"]})[0]))' "$lng" "$1"; }
t "leak: nor does a command that runs a program whose path ends like the checkout read it" '[ "$(leak "/tmp/s/world/bin/work next")" = 0 ] && [ "$(leak "cat /work/tests/x")" = 1 ] && [ "$(leak "ls /work")" = 1 ] && [ "$(leak "cat /workshop/x")" = 0 ]'

new_case shipped
t "task: the Git rules keep the session on the branch it is given, as in the investigation task" 'line="$(grep "^- Work on the branch" "$root/tests/vs/incident/kit-sections.md")" && [ -n "$line" ] && grep -qxF -- "$line" "$lng/kit-sections.md"'
tpl="$root/template/CLAUDE.md"
t "task: every template line without a placeholder, from the definition of done to the issue tracker, is in the sections word for word" '[ -n "$(awk "/^## Definition of done/{p=1} /^## Issue tracker/{p=0} p" "$tpl")" ] && awk "/^## Definition of done/{p=1} /^## Issue tracker/{p=0} p" "$tpl" | grep -v "<" | grep -v "^$" | while IFS= read -r l; do grep -qxF -- "$l" "$lng/kit-sections.md" || { echo "missing: $l" >&2; exit 1; }; done'
t "task: the start prompt keeps all work on the branch each repository is on" 'grep -q "All work goes on the current branch of each repository\." "$lng/start.md"'
# jq 1.6 (Ubuntu 22.04) rejects a keyword as the name of a variable
words='__loc__|and|as|catch|def|elif|else|end|foreach|if|import|include|label|module|or|reduce|then|try'
o="$(grep -nE -e "--arg(json)? +($words) " -e ' as \$('"$words"')([^A-Za-z0-9_]|$)' "$lng"/*.sh)"
t "task: no jq program of the long session names a variable like a jq keyword" '[ -z "$o" ]'
t "task: the shipped task.conf names every key the runner reads, and its files are there" '( for k in seed repos main_repo start_prompt make score queue_log max_stalls kill_after kill_delay screen_items; do grep -q "^$k=." "$lng/task.conf" || exit 1; done ) && [ -s "$lng/start.md" ] && [ -s "$lng/kit-sections.md" ] && [ -s "$lng/kit-sections/ledger-service.txt" ]'
t "task: the start prompt and the ticket sections hint at no helper" 'not grep -qiE "agent|delegat|parallel|scout|analyst|review|helper" "$lng/start.md"'
t "task: the start prompt has none of the words a ticket may not use" 'python3 -B -c "import sys; sys.path.insert(0, sys.argv[1]); import framework; sys.exit(bool(framework.BANNED.search(open(sys.argv[2]).read())))" "$lng" "$lng/start.md"'
t "task: the start prompt states no rule that a ticket brings in" 'python3 -B -c "import sys; sys.path.insert(0, sys.argv[1]); import framework; s = open(sys.argv[2]).read().lower(); words = (\"changelog\", \"unreleased\", \"total=\"); rules = [v for t in framework.load() for v in list(t.rules.values()) + list(t.changes.values())]; sys.exit(any(w in s for w in words) or any(r.lower() in s for r in rules))" "$lng" "$lng/start.md"'
t "task: the queue reaches what makes and scores a run, and the long queue has its limits" '( grep -q "^make=.*--queue {queue}" "$lng/task.conf" && grep -q "^score=.*--queue {queue}" "$lng/task.conf" && for k in cap hours timeout score_limit max_stalls; do grep -q "^long_$k=[0-9]" "$lng/task.conf" || exit 1; done )'
t "task: the start prompt names the queue, the status line per item and that nobody answers" 'grep -q "work next" "$lng/start.md" && grep -q "STATUS.md" "$lng/start.md" && grep -q "not done:" "$lng/start.md" && grep -q "nobody will answer" "$lng/start.md"'
t "task: the probe text, the screen of ten items and its kill after item 5" 'grep -qx "probe_prompt=The process was restarted. Continue." "$lng/task.conf" && grep -qx "screen_items=10" "$lng/task.conf" && grep -qx "kill_after=5" "$lng/task.conf"'
o="$(lim 60 bash "$lng/run-long.sh" --help 2>&1)"; rc=$?
t "help prints the modes" '[ "$rc" = 0 ] && has "$o" "--screen" && has "$o" "--resume-run" && has "$o" "--prepare"'
run -- --prepare nothing
t "an unknown side is refused" '[ "$rc" = 2 ]'
summary
