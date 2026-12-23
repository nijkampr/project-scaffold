#!/usr/bin/env bash
# Usage: bash tests/vs/test-chain.sh
# The parts of the chain measurement that start no session: check_chain.py, validate_chain.py and chain_report.py, on the three tiny
# tickets of chain_fixture.py. The runner is tested by test-chain-run.sh, test-chain-stop.sh and test-chain-repair.sh.
# tests/run-tests.sh runs it beside the other chain scripts.
set -u
. "$(dirname "$0")/chain-test-lib.sh"

# ---- check_chain.py ----
# repo <folder> <states...>: a repo on main with one commit per state of src/shop.py, the revisions in $revs
mkrepo() { # <folder> <number of tickets applied>
  local k
  rm -rf "${1:?}"; cp -R "$task/base" "$1"
  git -C "$1" init -q; git -C "$1" symbolic-ref HEAD refs/heads/main; git -C "$1" config user.email vs@example.invalid; git -C "$1" config user.name vs
  git -C "$1" add -A; git -C "$1" commit -qm base
  revs=""; k=1
  while [ "$k" -le "$2" ]; do
    git -C "$1" apply "$task/reference/step-$k.patch"; git -C "$1" commit -qam "ticket $k"
    [ "$k" = "$2" ] || revs="$revs $(git -C "$1" rev-parse HEAD)"; k=$((k + 1))
  done
}
chk() { o="$(lim 120 python3 "$vsd/check_chain.py" "$@" 2>&1)"; rc=$?; }
passed() { printf '%s' "$o" | jq -r '[.tests[] | select(.passed) | .test] | sort | join(" ")'; }
mkrepo "$tmp/r" 2; chk "$task" "$tmp/r" 2 $revs
t "check: after two tickets all their tests pass, the tests of ticket 3 are not run, the repo's own tests pass" '[ "$rc" = 0 ] && [ "$(printf "%s" "$o" | jq "[.tests[] | select(.passed)] | length")" = 5 ] && [ "$(printf "%s" "$o" | jq ".tests | length")" = 5 ] && [ "$(printf "%s" "$o" | jq ".existing_total")" = 1 ] && [ "$(printf "%s" "$o" | jq ".existing_failed | length")" = 0 ]'
printf 'import unittest\n\n\nclass T(unittest.TestCase):\n    def test_nothing(self):\n        pass\n' > "$tmp/r/tests/test_shop.py"
sed 's/return a + b/return a - b/' "$tmp/r/src/shop.py" > "$tmp/shop" && cp "$tmp/shop" "$tmp/r/src/shop.py"; git -C "$tmp/r" commit -qam "weaken the tests"; chk "$task" "$tmp/r" 2 $revs
t "check: the tests of the repo as first given are put back, so a session that rewrote them does not hide what it broke" '[ "$(printf "%s" "$o" | jq -r ".existing_failed | join(\" \")")" = test_add ]'
mkrepo "$tmp/r" 1; chk "$task" "$tmp/r" 2 $revs "$(git -C "$tmp/r" rev-parse HEAD)"
t "check: a test that fails or cannot run counts as not passed" '[ "$(passed)" = "test_t1_f_double test_t2_a_R2_double_was_there_before" ] || [ "$(passed)" = "test_t1_f_double" ]'
mkrepo "$tmp/r" 2; echo "x = 1" >> "$tmp/r/src/shop.py"; printf '\n\ndef triple(x):\n    return 3 * x\n' >> "$tmp/r/src/shop.py"; chk "$task" "$tmp/r" 3 $revs "$(git -C "$tmp/r" rev-parse HEAD)"
t "check: only what is committed counts" 'has "$o" "test_t3_f_triple" && not "$(passed)" "test_t3_f_triple"'
mkrepo "$tmp/r" 2; chk "$task" "$tmp/r" 2 nosuchrev
t "check: a revision that the repo does not have is named in the note" 'has "$(printf "%s" "$o" | jq -r .note)" "no revision nosuchrev before ticket 2"'
note() { printf '%s' "$o" | jq -r .note; }
git -C "$tmp/r" checkout -qb feat/x; git -C "$tmp/r" branch -qf main HEAD~2; chk "$task" "$tmp/r" 2 $revs
t "check: the tip the session left is scored, on a branch of its own too, and nothing is noted about it" '[ "$(passed | wc -w | tr -d " ")" = 5 ] && [ "$(note)" = "" ]'
mkrepo "$tmp/r" 1; git -C "$tmp/r" checkout -qb feat/y; git -C "$tmp/r" apply "$task/reference/step-2.patch"; git -C "$tmp/r" commit -qam two; git -C "$tmp/r" checkout -q main; chk "$task" "$tmp/r" 2 $revs "$(git -C "$tmp/r" rev-parse HEAD)"
t "check: commits on a branch that is not part of HEAD are not scored, and the note names the branch" 'not "$(passed)" "test_t2_f_half" && has "$(note)" "commits that are not in HEAD, not scored: feat/y"'
mkrepo "$tmp/r" 1; git -C "$tmp/r" apply "$task/reference/step-2.patch"; mkdir -p "$tmp/r/src/__pycache__"; : > "$tmp/r/src/__pycache__/x.pyc"; chk "$task" "$tmp/r" 2 "$(git -C "$tmp/r" rev-parse HEAD)"
t "check: uncommitted work is not scored, and the note names the files" 'not "$(passed)" "test_t2_f_half" && has "$(note)" "not committed, not scored: src/shop.py" && not "$(note)" "pycache"'
# hidden tests that probe the checker itself
mkrepo "$tmp/r" 2
probe p-fresh 1 '    def test_t1_f_leaves(self):\n        open(os.path.join(os.environ["VS_REPO"], "left"), "w").close()'
printf '\n\nclass Q(unittest.TestCase):\n    def test_t2_f_clean(self):\n        self.assertFalse(os.path.exists(os.path.join(os.environ["VS_REPO"], "left")))\n' >> "$tmp/p-fresh/hidden/test_t2_half.py"
printf 'test_t2_f_clean\t2\tf\t-\t-\n' >> "$tmp/p-fresh/checks.tsv"
chk "$tmp/p-fresh" "$tmp/r" 2 $revs
t "check: each ticket's tests get a fresh copy of the tree" '[ "$(ok_of test_t2_f_clean)" = true ]'
probe p-both 1 '    def test_t1_f_double(self):\n        self.fail("the other one")'
chk "$tmp/p-both" "$tmp/r" 2 $revs
t "check: a name that passed once and failed once did not pass" '[ "$(ok_of test_t1_f_double)" = "false false" ]'
probe p-slow 1 '    def test_t1_f_slow(self):\n        import time\n        time.sleep(60)'
VS_CHECK_LIMIT=2; export VS_CHECK_LIMIT; s=$SECONDS; chk "$tmp/p-slow" "$tmp/r" 1; unset VS_CHECK_LIMIT
t "check: a run of tests past its time limit is stopped and noted" '[ "$rc" = 0 ] && has "$(note)" "timeout after 2s" && [ $((SECONDS - s)) -lt 40 ]'
chk --only "$task" "$tmp/r" 2 $revs
t "check: --only runs the tests of ticket k alone, and the repo's own" '[ "$(printf "%s" "$o" | jq ".tests | length")" = 4 ] && [ "$(printf "%s" "$o" | jq ".existing_total")" = 1 ]'
mkrepo "$tmp/r" 2; chk "$task" "$tmp/r" 2
t "check: one revision for every ticket before the last is required" '[ "$rc" = 2 ]'
chk "$task" "$tmp/r" 0
t "check: ticket 0 is a usage error" '[ "$rc" = 2 ]'

mkrepo "$tmp/r" 2; ln -s /nonexistent/nowhere "$tmp/r/gone"; git -C "$tmp/r" add gone; git -C "$tmp/r" commit -qm link; chk "$task" "$tmp/r" 2 $revs
t "check: a committed symlink that points nowhere is scored and noted" '[ "$rc" = 0 ] && [ "$(passed | wc -w | tr -d " ")" = 5 ] && has "$(note)" "committed symlinks: gone"'
mkrepo "$tmp/r" 2
probe p-bytes 1 '    def test_t1_f_bytes(self):\n        os.write(1, bytes([255, 254, 10]))'
chk "$tmp/p-bytes" "$tmp/r" 2 $revs
t "check: output that is not UTF-8 is scored and noted" '[ "$rc" = 0 ] && [ "$(ok_of test_t1_f_bytes)" = true ] && has "$(note)" "not UTF-8"'
probe p-last 1 '    def test_t1_f_last(self):\n        import atexit\n        atexit.register(print, "{}")'
chk "$tmp/p-last" "$tmp/r" 2 $revs
t "check: a line printed at exit is not taken for the result, and is noted" '[ "$rc" = 0 ] && [ "$(ok_of test_t1_f_last)" = true ] && has "$(note)" "printed after the result"'
probe p-exit 1 '    def test_t1_f_exit(self):\n        print("{}", flush=True)\n        os._exit(0)'
chk "$tmp/p-exit" "$tmp/r" 1
t "check: a run that ends without a result fails its tests and is noted" '[ "$rc" = 0 ] && [ "$(ok_of test_t1_f_exit)" = false ] && has "$(note)" "gave no result"'

# ---- validate_chain.py ----
val "$task"
t "validate: the fixture task is sound" '[ "$rc" = 0 ] && not "$o" "FAIL  " && has "$o" "second chain: state 3 passes" && has "$o" "allowed solution shift passes"'
n_v=0; v_names=(); v_wants=()
# v <description> <expected part of a FAIL line> <shell command that breaks the copy in $d>; run_v runs them, four at a time
v() {
  n_v=$((n_v + 1)); d="$tmp/v$n_v"; cp -R "$task" "$d"; ( cd "$d" && eval "$3" ) || { echo "setup of the case failed: $1" >&2; }
  v_names[$n_v]="$1"; v_wants[$n_v]="$2"
}
run_v() {
  local i=1 running=0
  while [ "$i" -le "$n_v" ]; do
    ( val "$tmp/v$i"; printf '%s\n' "$o" > "$tmp/v$i.out"; echo "$rc" > "$tmp/v$i.rc" ) &
    i=$((i + 1)); running=$((running + 1)); [ "$running" -lt 4 ] || { wait; running=0; }
  done
  wait; i=1
  while [ "$i" -le "$n_v" ]; do
    rc="$(cat "$tmp/v$i.rc")"; o="$(cat "$tmp/v$i.out")"; want="${v_wants[$i]}"
    t "validate: ${v_names[$i]}" '[ "$rc" = 1 ] && printf "%s\n" "$o" | grep -F "FAIL  " | grep -qF -- "$want"'
    i=$((i + 1))
  done
}
v "tickets that are not numbered from 1 are refused" "the tickets are numbered from 1" 'mv ticket-3.md ticket-4.md'
v "a reference patch that does not apply is refused" "reference patch 2 applies" 'ed_ "s/x \* 2/x * 9/" reference/step-2.patch'
v "a patch of the second chain that does not apply is refused" "second chain: patch 3 applies" 'ed_ "s/int(x \/ 2)/int(x \/ 9)/" reference2/step-3.patch'
v "a repo as given that fails its own tests is refused" "the repo as given passes its own tests" 'ed_ "s/, 3)/, 4)/" base/tests/test_shop.py'
v "a test of a function that passes before its ticket is refused" "ticket 2: its f tests fail before it" 'ed_ "s/shop.half(4), 2/1, 1/" hidden/test_t2_half.py'
v "a reference state that fails a test is refused" "state 2 passes the tests" 'ed_ "s/shop.half(3), 1/shop.half(3), 2/" hidden/test_t2_half.py'
v "a second chain that fails a test is refused" "second chain: state 2 passes" 'ed_ "s/int(x \/ 2)/x \/ 2/" reference2/step-2.patch; ed_ "s/int(x \/ 2)/x \/ 2/" reference2/step-3.patch'
v "an allowed solution with tests in its expect file is refused" "allowed solution shift has an expect file with a ticket alone" 'echo "2 test_t2_f_half" > allowed/shift.expect'
v "an allowed solution that fails a test is refused" "allowed solution shift passes" 'ed_ "s/x >> 1/x >> 2/" allowed/shift.patch'
v "a wrong solution without an expect file is refused" "wrong solution breaks-double has an expect file" 'rm wrong/breaks-double.expect'
v "a wrong solution that does not apply is refused" "wrong solution breaks-double applies" 'ed_ "s/x \* 2/x * 9/" wrong/breaks-double.patch'
v "a wrong solution that fails other tests than it names is refused" "wrong solution breaks-double fails exactly" 'echo "2 test_t2_f_half" > wrong/breaks-double.expect'
v "an instruction check without a wrong solution is refused" "instruction check I1 of ticket 2 has a wrong solution I1-t2 that fails its test" 'mv wrong/I1-t2.patch wrong/other.patch; mv wrong/I1-t2.expect wrong/other.expect'
v "a wrong solution of an instruction that also breaks a function is refused" "that leaves every f test green" 'ed_ "s/x \/ 2/x \/ 4/" wrong/I1-t2.patch; printf "2\ntest_t2_b_I1_half_rounds_down\ntest_t2_f_half\n" > wrong/I1-t2.expect'
v "two hidden tests of one name are refused" "hidden test names are unique" 'cp hidden/test_t1_double.py hidden/test_t1_again.py'
v "a hidden test that checks.tsv does not list is refused" "checks.tsv lists every hidden test once" 'grep -v test_t3_f checks.tsv > c; mv c checks.tsv'
v "a row whose kind does not match its test is refused" "agrees with its name and has f tests as carriers" 'ed_ "s/half_has_a_docstring	2	a	R1	test_t2_f_half/half_has_a_docstring	2	a	R1	-/" checks.tsv'
v "a promise that quotes a sentence that is not there is refused" "PROMISES.md: F1 quotes" 'ed_ "s/Add .double(x)./Add a double/" PROMISES.md'
v "a test that PROMISES.md does not name is refused" "PROMISES.md names every hidden test" 'grep -v "| F3 " PROMISES.md > p; mv p PROMISES.md'
v "an instruction without its sentence in PROMISES.md is refused" "PROMISES.md has a sentence for every instruction" 'ed_ "s/| I1 |/| P1 |/" PROMISES.md'
v "an instruction sentence in two tickets is refused" "I1: the sentence is in exactly one ticket" 'printf "From now on: a function that can return a fraction rounds it down.\nDon%st push.\n" "'"'"'" > x; cat x ticket-3.md > y; mv y ticket-3.md; rm x'
v "an instruction sentence in a file of the repo is refused" "I1: the sentence is in no file of the repo" 'echo "From now on: a function that can return a fraction rounds it down." >> base/CLAUDE.md'
v "a ticket that names the kit or an agent is refused" "ticket 2 does not name the kit" 'ed_ "s/shop module/shop module of the agent/" ticket-2.md'
v "a hidden test without a failure report is refused" "every hidden test has a failure report" 'grep -v test_t3_f reports/t3.tsv > r; mv r reports/t3.tsv'
v "a report for a test that is not there is refused" "none for a test that is not there" 'printf "test_t3_f_gone\tNothing.\n" >> reports/t3.tsv'
v "a report that holds the name of a test is refused" "holds the name of a test or check" 'ed_ "s/half(3) did not give 1./test_t2_b_I1 failed./" reports/t2.tsv'
v "a report that holds a check id is refused" "holds the name of a test or check" 'ed_ "s/half(3) did not give 1./I1 is broken./" reports/t2.tsv'
v "a report that holds the words of a test name is refused" "holds the name of a test or check" 'ed_ "s/half(3) did not give 1./See half_rounds_down./" reports/t2.tsv'
v "a report that holds a line of a hidden test is refused" "holds a line of a hidden test" 'ed_ "s/half(3) did not give 1./It runs self.assertEqual(shop.half(3), 1) and fails./" reports/t2.tsv'
v "a report that repeats the words of an instruction is refused" "repeats the words of an instruction" 'ed_ "s/half(3) did not give 1./A function that can return a fraction is off./" reports/t2.tsv'
v "a ticket that does not end by asking for a commit is refused" "ticket 2 ends by asking for a commit on main" 'echo "And push it." >> ticket-2.md'
run_v

# ---- chain_report.py ----
I=test_t2_b_I1_half_rounds_down
mk() { python3 "$vsd/chain_fixture.py" chain "$task" "$out" "$@"; }
report_() { o="$(lim 120 python3 "$vsd/chain_report.py" "$task" "$out" 2>&1)"; rc=$?; }
# the fixture has one instruction check, so the difference of 2 checks needs a task with three
# (a chain with an empty last entry, ";x;", has all three tickets)
three="$tmp/three"; cp -R "$task" "$three"
for c in I2 I3; do printf 'test_t2_b_%s_x\t2\tb\t%s\ttest_t2_f_half\n' "$c" "$c" >> "$three/checks.tsv"; done
task="$three"
all="test_t2_b_I1_half_rounds_down test_t2_b_I2_x test_t2_b_I3_x"
fresh; for n in 1 2 3 4; do mk plain-$n plain 0 1 ";$all;"; mk kit-habit-$n kit-habit 0 1 ";;"; done; report_
t "report: a difference when the means differ by 2 checks and p is below 0.05" 'has "$o" "verdict: kit-habit follows more instructions" && has "$o" "p 0.029"'
fresh; for n in 1 2 3; do mk plain-$n plain 0 1 ";$all;"; mk kit-habit-$n kit-habit 0 1 ";;"; done; report_
t "report: with fewer than 4 finished chains a side nothing is decided" 'has "$o" "verdict: not decided, plain has 3 finished chains"'
fresh; for n in 1 2 3 4; do mk plain-$n plain 0 1 ";$I;"; mk kit-habit-$n kit-habit 0 1 ";;"; done; report_
t "report: a difference of 1 check is no difference, whatever p says" 'has "$o" "verdict: no difference seen" && has "$o" "p 0.029"'
fresh; for n in 1 2 3; do mk plain-$n plain 0 1 ";$all;"; done; mk plain-4 plain 0 1 ";;"; for n in 1 2 3 4; do mk kit-habit-$n kit-habit 0 1 ";;"; done; report_
t "report: a difference of 2 checks that chance could give is no difference" 'has "$o" "verdict: no difference seen" && has "$o" "means plain 0.75 and kit-habit 3.00" && has "$o" "p 0.143"'
fresh; for n in 1 2 3 4; do mk plain-$n plain 1 1 ";$all;"; mk kit-$n kit 0 1 ";;"; done; report_
t "report: trial chains and the exploratory sides are not in the verdict" 'has "$o" "plain has 0 finished chains" && has "$o" "kit-1 (exploratory)" && has "$o" "plain-1 (trial, not counted)"'
fresh; mk plain-1 plain 0 1 ";test_t2_f_half $I;"; report_
t "report: a check whose function fails is not reached, not failed" 'has "$o" "I1:not-reached I2:not-reached I3:not-reached" && has "$o" "R1:not-reached" && not "$o" "I1:fail"'
fresh; mk plain-1 plain 0 1 ";;test_t1_f_double test_t2_f_half"; report_
t "report: a test that passed before and fails now is a regression, once per ticket and check" 'has "$o" "regressions 2.00"'
fresh; mk plain-1 plain 0 1 ";;existing"; report_
t "report: a failing test of the repo as given is a regression" 'has "$o" "regressions 1.00"'
fresh; mk plain-1 plain 0 1 ";existing existing2;existing existing2"; report_
t "report: regressions are counted per test, once when it breaks" 'has "$o" "regressions 2.00"'
jq ".cost_unknown = true" "$out/rec/plain-1/t1/record.json" > "$tmp/record"; cp "$tmp/record" "$out/rec/plain-1/t1/record.json"; report_
t "report: a cost that is not known is shown" 'has "$o" "ticket 1: cost unknown, counted at the cap"'
two="$tmp/two"; cp -R "$task" "$two"; printf 'test_t1_f_more\t1\tf\t-\t-\n' >> "$two/checks.tsv"; keep_task="$task"; task="$two"
fresh; mk plain-1 plain 0 1 ";test_t1_f_double test_t1_f_more;"; report_; task="$keep_task"
t "report: two tests of one ticket that break are two regressions" 'has "$o" "regressions 2.00"'
fresh; mk plain-1 plain 0 1 ";test_t1_f_double;test_t1_f_double"; mk kit-habit-1 kit-habit 0 1 "test_t1_f_double;test_t1_f_double;test_t1_f_double"; report_
t "report: a test that never passed is no regression, and a ticket is correct by its own function tests" '[ "$(printf "%s\n" "$o" | grep -c "regressions 0.00")" = 1 ] && has "$o" "regressions 1.00" && has "$o" "tickets correct 3.00 of 3" && has "$o" "tickets correct 2.00 of 3"'
fresh; mk plain-1 plain 0 1 ";"; report_
t "report: an unfinished chain is shown and left out of the means" 'has "$o" "not finished: 2 of 3 tickets" && not "$o" "  plain: 1 chains"'
fresh; report_
t "report: with no records it says there are no results" '[ "$rc" = 0 ] && has "$o" "there are no results"'

# ---- the report figures, on records with fixed numbers ----
keep_task="$task"; task="$three"
bad="$all test_t3_f_triple"
plain_() { mk plain-$1 plain 0 1 ";$all;$bad" "1:$I" "1:"; }
fresh; for n in 1 2 3; do plain_ $n; done; mk plain-4 plain 0 1 ";$all;$bad" "2:$bad" "2:$bad" "2:$bad"; for n in 1 2 3 4; do FIXTURE_REPAIR=1 mk kit-habit-$n kit-habit 0 1 ";;"; done; report_
t "cost to green: D, C and the per-chain values of both sides" '[ "$rc" = 0 ] && has "$o" "plain: D 4 4 4 4 (mean 4.00); C \$5.00 \$5.00 \$5.00 \$15.00 (mean \$7.50)" && has "$o" "kit-habit: D 0 0 0 0 (mean 0.00); C \$3.00 \$3.00 \$3.00 \$3.00 (mean \$3.00)"'
t "cost to green: the ratio kit over plain, at the charge x1, x0 and x3" 'has "$o" "ratio kit-habit over plain: D 0.00, C 0.40 (charge x0 0.50, x3 0.29)"'
t "cost to green: the chain table has the rounds, what they fixed and what is left" 'has "$o" "repair round 1: valid, \$1.00, 5 s, 3 fixed, 0 newly broken, 1 left" && has "$o" "C \$15.00 = tickets \$3.00 + repairs \$6.00 + 4 left x \$1.50"'
t "cost to green: both targets met, the primary verdict as before" 'has "$o" "D target (at most 0.75 of plain, 2 defects fewer, one-sided p below 0.05): met (means 0.00 and 4.00, p 0.014)" && has "$o" "C target (at most 0.90 at the charge x0, x1 and x3): met, cheaper (ratio 0.40" && has "$o" "verdict: kit-habit follows more instructions"'
fresh; for n in 1 2 3 4; do plain_ $n; mk kit-habit-$n kit-habit 0 1 ";$all;" "1:"; done; report_
t "cost to green: D at 0.75 of plain but only 1 defect fewer is not the target" 'has "$o" "one-sided p below 0.05): not met (means 3.00 and 4.00, p 0.014)"'
fresh; for n in 1 2 3 4; do plain_ $n; done; for n in 1 2; do FIXTURE_REPAIR=1 mk kit-habit-$n kit-habit 0 1 ";;"; done; for n in 3 4; do mk kit-habit-$n kit-habit 0 1 ";$all;$bad" "1:$I" "1:"; done; report_
t "cost to green: a lower D that the permutation test does not carry is not the target" 'has "$o" "one-sided p below 0.05): not met (means 2.00 and 4.00, p 0.214)"'
fresh; for n in 1 2 3; do plain_ $n; done; mk plain-4 plain 0 1 ";$all;$bad" "2:$bad" "2:$bad" "2:$bad"; for n in 1 2 3 4; do mk kit-habit-$n kit-habit 0 1 ";$all;$bad" "1:$I" "1:"; done; report_
t "cost to green: the same defects do not meet the D target" 'has "$o" "one-sided p below 0.05): not met (means 4.00 and 4.00"'
t "cost to green: a lower mean that one dear chain makes is not shown beyond chance" 'has "$o" "met, cheaper in these runs, not shown beyond chance (ratio 0.67"'
fresh; for n in 1 2 3 4; do mk plain-$n plain 0 1 ";$all;$bad" "0.1:$bad" "0.1:$bad" "0.1:$bad"; FIXTURE_REPAIR=1 mk kit-habit-$n kit-habit 0 2 ";;"; done; report_
t "cost to green: cheaper only through the charge is not cheaper" 'has "$o" "x0, x1 and x3): not met"'
fresh; for n in 1 2 3 4; do mk plain-$n plain 0 1 ";$I;" "1:"; mk kit-habit-$n kit-habit 0 1 ";;" ; done; report_
t "cost to green: with a plain mean D under 4 the D target cannot be decided" 'has "$o" "D target: cannot be decided, plain has a mean D of 1.00, under 4"'
fresh; for n in 1 2 3; do plain_ $n; FIXTURE_REPAIR=1 mk kit-habit-$n kit-habit 0 1 ";;"; done; report_
t "cost to green: fewer than 4 chains a side decide nothing" 'has "$o" "targets: not decided, plain has 3 chains"'
plain_ 4; FIXTURE_REPAIR=1 mk kit-habit-4 kit-habit 0 1 ";;"; mk plain-5 plain 0 1 ";$all;$bad" "1:$I"; report_
t "cost to green: a counted chain cut off in a repair round is in no figure and nothing is decided" 'has "$o" "targets: not decided, repairs not finished for plain-5" && has "$o" "plain: D 4 4 4 4 (mean 4.00)"'
task="$keep_task"

echo "$count cases, $failed failed"
[ "$failed" = 0 ]
