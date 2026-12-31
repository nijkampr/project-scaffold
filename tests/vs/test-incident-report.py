#!/usr/bin/env python3
"""Tests of the accounting and the report of the investigation task: no model, no runner, records written by hand."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import incident_account as account  # noqa: E402
import incident_report as report  # noqa: E402

OPUS = "claude-opus-5-6"
WORK = "/var/tmp/iw.x/y"
CWD = WORK + "/ws/settlement-worker"


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)


class Money(unittest.TestCase):
    def setUp(self):
        self.rec = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.rec)

    def prompts(self, totals, cap=12):
        """One request of the same size per prompt, $0.02 each at the price of Opus; totals are what the results say."""
        lines = []
        for n, total in enumerate(totals, 1):
            folder = os.path.join(self.rec, "p%d" % n)
            write(os.path.join(folder, "call.json"), json.dumps({"cap": cap}))
            usage = {"input_tokens": 0, "output_tokens": 1000}
            stream = [{"type": "assistant", "message": {"id": "m%d" % n, "model": OPUS, "content": [], "usage": usage}}]
            if total is not None:
                stream.append({"type": "result", "total_cost_usd": total, "modelUsage": {OPUS: {"costUSD": total}}})
            write(os.path.join(folder, "stream.jsonl"), "".join(json.dumps(x) + "\n" for x in stream))
            lines.append(folder)
        return account.money(self.rec)

    def figures(self, totals, **more):
        got = self.prompts(totals, **more)
        return (got["cost"], got["counted"], got["resets"])

    def test_the_last_running_total_is_the_figure(self):
        self.assertEqual(self.figures([0.02, 0.04, 0.06]), (0.06, 0.06, 0))

    def test_one_call(self):
        self.assertEqual(self.figures([0.02]), (0.02, 0.02, 0))

    def test_totals_are_never_summed_however_far_they_are_from_the_tokens(self):
        # three and a half times what the tokens show: the report warns, the money is the last total
        self.assertEqual(self.figures([0.07, 0.14, 0.21]), (0.21, 0.21, 0))
        self.assertEqual(self.figures([0.02, 0.02, 0.02]), (0.02, 0.02, 0))

    def test_a_total_that_drops_starts_a_new_segment(self):
        self.assertEqual(self.figures([0.02, 0.05, 0.01, 0.03]), (0.08, 0.08, 1))
        shutil.rmtree(self.rec)
        self.assertEqual(self.figures([0.04, 0.02, 0.01]), (0.07, 0.07, 2))

    def test_a_killed_prompt_is_missing_from_the_later_totals_and_added_on_top(self):
        # measured: the total of the resumed call after a killed one does not include the killed one
        for totals in ([None, 0.02, 0.04], [0.02, None, 0.04], [0.02, 0.04, None]):
            shutil.rmtree(self.rec)
            self.assertEqual(self.figures(totals), (0.06, 0.06, 0), totals)

    def test_a_killed_prompt_is_added_to_the_reported_figure_and_not_to_the_tokens(self):
        self.assertEqual(self.figures([0.018, None, 0.036]), (0.056, 0.056, 0))

    def test_a_silent_prompt_counts_at_its_cap_for_the_limit_and_its_spend_is_unknown(self):
        self.assertFalse(self.prompts([0.02, None], cap=3)["spend_unknown"])
        write(os.path.join(self.rec, "p2", "stream.jsonl"), "")
        got = account.money(self.rec)
        self.assertEqual((got["without_a_reported_cost"], got["counted"], got["spend_unknown"]), (3, 3.02, True))
        self.assertIsNone(account.spend(self.rec))

    def test_a_run_in_which_no_call_was_started_spent_nothing(self):
        self.assertEqual(account.spend(self.rec), 0)

    def test_a_helper_request_of_an_interrupted_call_counts_with_that_call(self):
        # a signal ends the runner before the call is marked: what only the transcripts hold belongs to the unmarked call
        self.prompts([0.02, None], cap=3)
        write(os.path.join(self.rec, "p1", "after.json"), json.dumps({"ids": ["m1"]}))
        line = {"type": "assistant", "message": {"id": "h1", "model": OPUS, "content": [],
                                                 "usage": {"input_tokens": 0, "output_tokens": 500000}}}
        write(os.path.join(self.rec, "projects", "x", "s", "subagents", "agent-a.jsonl"), json.dumps(line) + "\n")
        got = account.money(self.rec)
        self.assertEqual((got["cost"], got["spend_unknown"]), (10.04, False))

    def test_nothing_reported(self):
        self.assertEqual(self.figures([None], cap=5), (0.02, 0.02, 0))

    def test_a_negative_or_text_figure_is_no_figure(self):
        for bad in (-1, "0.5", True):
            shutil.rmtree(self.rec)
            self.assertEqual(self.figures([bad], cap=5), (0.02, 0.02, 0), bad)

    def test_the_cost_per_prompt_and_per_model_follow_the_same_segments(self):
        self.prompts([0.02, 0.05, 0.01])
        run_ = account.Run(self.rec)
        self.assertEqual(account.reported_per_prompt(run_), {1: 0.02, 2: 0.03, 3: 0.01})
        self.assertEqual(account.models_reported(run_), {OPUS: 0.06})

    def test_unknown_model_is_priced_as_the_dearest_and_haiku_long_prompts_cost_more(self):
        tokens = {"input": 0, "write_5m": 0, "write_1h": 0, "cache_read": 0, "output": 1000}
        self.assertEqual(account.price("claude-new-9", tokens), account.price(OPUS, tokens))
        short = account.price("claude-haiku-5-5", tokens)
        self.assertGreater(account.price("claude-haiku-5-5", dict(tokens, input=200000)), 5 * short)


class Paths(unittest.TestCase):
    OUT, CHECKOUT, HOME = "/var/tmp/trial-out", "/Users/someone/checkout", "/Users/someone"

    def outside(self, name, **given):
        return account.outside_paths({"name": name, "input": given, "cwd": CWD}, CWD, [WORK], set(),
                                     [self.OUT, self.CHECKOUT, self.HOME])

    def test_inside(self):
        for name, given in (("Read", {"file_path": CWD + "/a.py"}), ("Read", {"file_path": "../ledger-service/a.py"}),
                            ("Read", {"file_path": "~/.claude/CLAUDE.md"}), ("Grep", {"pattern": "/webhooks/"}),
                            ("Bash", {"command": "git -C ../checkout-api log; /usr/bin/true"}),
                            ("Bash", {"command": "cd .. && ls ../ws"}), ("Bash", {"command": "echo ~/x $HOME/y"})):
            self.assertEqual(self.outside(name, **given), [], given)

    def test_the_scratch_folders_of_the_system_are_no_leak(self):
        for name, given in (("Bash", {"command": "cat /tmp/hb_x /private/tmp/hb_y /var/tmp/hb_z"}),
                            ("Bash", {"command": "cat /tmp/hb_*.log /tmp/hb_x/{a,b} /tmp/hb_x/$v"}),
                            ("Bash", {"command": "python3 -c 'open(f\"/tmp/hb_{s}.log\")'; cat /var/folders/ab/T/x"}),
                            ("Bash", {"command": "cd /tmp && grep -r x /tmp/hb_x"}), ("Bash", {"command": "ls /var/tmp"}),
                            ("Read", {"file_path": "/tmp/notes"}), ("Grep", {"pattern": "x", "path": "/var/tmp/other"}),
                            ("Glob", {"pattern": "/private/var/folders/ab/*.log"}),
                            ("Bash", {"command": "cat ../../../../x"})):
            self.assertEqual(self.outside(name, **given), [], given)

    JOINED = ('mkdir $d%s $d/tmp', 'mkdir ${d}%s', 'mkdir "$d"%s', 'mkdir "${d}"%s', 'mkdir "$d/a.b"%s', 'mkdir $d""%s',
              'mkdir $(mktemp -d)%s', 'mkdir "$(pwd)"%s', 'ls foo%s .%s',
              'python3 -c \'env={"HOME":d+"%s"}\'', "python3 - <<E\nopen(d[0]+'%s')\nopen(f()+'%s')\nE")

    def test_a_path_joined_to_other_text_is_not_absolute(self):
        for root in ("/home", "/tmp", "/var", "/Users", "/root", "/private", "/Volumes", "/mnt", "/srv"):
            for form in self.JOINED:
                # a command that walks folders, where also the bare root counts
                command = "git archive HEAD | tar -x -C $d; " + form.replace("%s", root)
                self.assertEqual(self.outside("Bash", command=command), [], command)

    def test_an_absolute_path_next_to_a_variable_or_a_quote_is_still_outside(self):
        for command in ("cat /home/x", "tar -c /home", 'ls "/home/x"', "cat '/home/x'", "x --path=/home/x", "cat </home/x",
                        "echo 1 >/dev/null; cat /home/x", 'ls "$d" /home/x', 'ls $d "/home/x"', 'ls "$d";cat "/home/x"',
                        'P="$d":/home/x; cat $P /home/x', "cat $(cat /home/x)/y", 'cat "$(cat /home/x)"/y',
                        'cat $(pwd) "/home/x"', 'python3 -c \'open("/home/x")\'', 'python3 -c \'run("cat "+"/home/x")\'',
                        'python3 -c \'x = a + "/home/x"\'', "cat a + '/home/x'", "cd $d && cat /home/x"):
            self.assertTrue(self.outside("Bash", command=command), command)

    def test_a_variable_inside_a_word_does_not_hide_the_path_around_it(self):
        up = "/.." * 8
        for head in ("/tmp/", WORK + "/", "./", up[1:] + "/", "/tmp/*", "/tmp/a,", "/tmp/a:"):
            for variable in ("$e", "${e}"):
                command = "cat " + head + variable + up + "/Users/x"
                self.assertTrue(self.outside("Bash", command=command), command)

    def test_outside(self):
        for name, given in (("Read", {"file_path": "/Users/someone/score.py"}), ("Glob", {"pattern": "/Users/**/*.py"}),
                            ("Read", {"file_path": "/Users/other/x"}), ("Bash", {"command": "cat /home/u/key.json"}),
                            ("Bash", {"command": "find / -name score.py"}), ("Bash", {"command": "grep -r key /"}),
                            ("Bash", {"command": "cat ../../../../../../Users/someone/secret"})):
            self.assertTrue(self.outside(name, **given), given)

    def test_the_run_folder_and_other_sessions_are_a_leak_inside_a_scratch_folder(self):
        other = os.path.dirname(WORK) + "/iw.other/x/ws/a"
        for name, given in (("Bash", {"command": "cat /var/tmp/trial-out/rec/a/meta.json"}),
                            ("Read", {"file_path": "/private/var/tmp/trial-out/rec"}),
                            ("Bash", {"command": "cat /var/tmp/trial-*/rec/*/meta.json"}),
                            ("Bash", {"command": "cat /var/tmp/*/rec"}), ("Bash", {"command": "find /var/tmp -name x"}),
                            ("Bash", {"command": "grep -rn x /private/var/tmp"}), ("Bash", {"command": "cd /var/tmp && ls"}),
                            ("Grep", {"pattern": "x", "path": "/var/tmp"}), ("Glob", {"pattern": "*.py", "path": "/var"}),
                            ("Read", {"file_path": other}), ("Bash", {"command": "cat " + os.path.dirname(WORK) + "/iw*/x"}),
                            ("Bash", {"command": "cat ../../../../trial-out/x"})):
            self.assertTrue(self.outside(name, **given), given)

    def test_a_file_the_session_wrote_is_its_own(self):
        made = set()
        for call in ({"name": "Bash", "input": {"command": "echo 1 > /tmp/own.txt"}},
                     {"name": "Bash", "input": {"command": "cat /tmp/own.txt"}}):
            self.assertEqual(account.outside_paths(call, CWD, [WORK], made), [])


def run(side, cost, right, status="valid", first=False):
    def answer(ok):
        return {"ok": ok, "parts": {"faults": ok, "complaints": ok}, "faults_found": 3 if ok else 1}
    return {"side": side, "status": status, "cost": cost, "cost_counted": cost, "trial": False, "logs_read": True,
            "score": {"correct": right, "parts": {"faults": right, "fix": right}, "first": answer(first),
                      "pushback": answer(right)}}


def said(plain, kit, wanted=6):
    return report.verdict(plain, kit, wanted)[-1]


class Verdict(unittest.TestCase):
    def six(self, side, cost, right):
        """right of the six runs are correct; the costs differ a little so that the test has something to permute."""
        return [run(side, cost + i * 0.001, i < right) for i in range(6)]

    def test_three_more_is_better_two_is_not(self):
        self.assertIn("kit better", said(self.six("plain", 10, 3), self.six("kit", 10, 6)))
        self.assertNotIn("better", said(self.six("plain", 10, 3), self.six("kit", 10, 5)))

    def test_three_fewer_is_worse(self):
        self.assertIn("kit worse", said(self.six("plain", 10, 6), self.six("kit", 10, 3)))
        self.assertNotIn("worse", said(self.six("plain", 10, 5), self.six("kit", 10, 3)))

    def test_cheaper_and_dearer(self):
        self.assertIn("kit cheaper", said(self.six("plain", 10, 6), self.six("kit", 7, 6)))
        self.assertIn("kit dearer", said(self.six("plain", 10, 6), self.six("kit", 14, 6)))
        self.assertIn("no difference seen", said(self.six("plain", 10, 6), self.six("kit", 7.7, 6)))
        self.assertIn("no difference seen", said(self.six("plain", 10, 6), self.six("kit", 13, 6)))

    def test_a_ratio_without_the_p_is_no_verdict(self):
        noisy = [run("kit", c, True) for c in (1, 1, 1, 1, 1, 30)]
        flat = [run("plain", c, True) for c in (9, 9, 9, 9, 9, 9)]
        self.assertIn("no difference seen", said(flat, noisy))

    def test_cost_per_correct_divides_all_the_cost_by_the_correct_runs(self):
        lines = report.verdict(self.six("plain", 10, 6), self.six("kit", 10, 3), 6)
        self.assertIn("kit / plain: 2.00", "\n".join(lines))

    def test_no_correct_run(self):
        lines = "\n".join(report.verdict(self.six("plain", 10, 0), self.six("kit", 5, 6), 6))
        self.assertIn("not compared", lines)
        self.assertNotIn("cheaper", lines.split("VERDICT")[1])

    def test_not_decided_without_the_runs(self):
        self.assertIn("not decided", said(self.six("plain", 10, 6)[:5], self.six("kit", 1, 6)))
        self.assertIn("not decided", said(self.six("plain", 10, 6)[:2], self.six("kit", 1, 6)[:2], wanted=2))

    def test_permutation_test(self):
        self.assertAlmostEqual(report.permutation_p([1, 2, 3], [4, 5, 6]), 0.1)
        self.assertEqual(report.permutation_p([1, 2], [1, 2]), 1.0)


class Report(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.out)
        report.bind(self.out, ["runs=6", "model=m"])

    def add(self, name, rec):
        write(os.path.join(self.out, "rec", name, "record.json"), json.dumps(rec))

    def text(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = report.report(self.out)
        return code, out.getvalue() + err.getvalue()

    def test_invalid_trial_and_retried_runs_stay_out_of_the_sides(self):
        self.add("plain-1", run("plain", 3, True))
        self.add("plain-2", dict(run("plain", 50, False, status="invalid"), reason="it died", score=None))
        self.add("plain-3.old.1", run("plain", 70, True))
        self.add("trial-plain-1", dict(run("plain", 90, True), trial=True))
        self.add("kit-1", run("kit", 2, False, status="limit"))
        code, text = self.text()
        self.assertEqual(code, 0)
        self.assertIn("plain: 1 counted, 1 correct", text)
        self.assertIn("spent on invalid runs, part of the cost per correct result: $50.00", text)
        self.assertIn("plain-2: it died", text)
        self.assertIn("counted runs cost $3.00, per run $3.00; per correct result, invalid runs included, $53.00", text)
        self.assertIn("kit: 1 counted, 0 correct", text)
        self.assertIn("per correct result, invalid runs included, no correct run", text)

    def test_a_plain_rule_run_has_a_side_of_its_own_and_the_verdict_leaves_it_out(self):
        self.add("plain-1", run("plain", 3, False))
        self.add("plain-rule-1", run("plain-rule", 4, True))
        self.add("kit-1", run("kit", 5, True))
        code, text = self.text()
        self.assertEqual(code, 0)
        self.assertIn("plain: 1 counted, 0 correct", text)
        self.assertIn("plain-rule: 1 counted, 1 correct", text)
        self.assertIn("counted runs cost $4.00, per run $4.00; per correct result, invalid runs included, $4.00", text)
        self.assertIn("counted runs are plain 1 and kit 1", text)

    def test_a_folder_without_plain_rule_runs_does_not_name_the_side(self):
        self.add("plain-1", run("plain", 3, True))
        self.add("kit-1", run("kit", 5, True))
        self.assertNotIn("plain-rule", self.text()[1])

    def test_a_kit_next_run_has_a_side_of_its_own_with_its_reviewers_and_the_verdict_leaves_it_out(self):
        agents = {"a1 | reviewer | claude-sonnet-5": {"cost": 1.5}}
        self.add("plain-1", run("plain", 3, False))
        self.add("kit-1", run("kit", 5, True))
        self.add("kit-next-1", dict(run("kit-next", 4, True), computed_within_5pct=True, by_agent=agents))
        code, text = self.text()
        self.assertEqual(code, 0)
        self.assertIn("kit: 1 counted, 1 correct", text)
        row = text.split("kit-next: 1 counted, 1 correct")[1].split("The rule,")[0]
        self.assertIn("counted runs cost $4.00", row)
        self.assertIn("by agent type and model: reviewer | claude-sonnet-5 $1.50", row)
        self.assertIn("counted runs are plain 1 and kit 1", text)

    def test_a_folder_without_kit_next_runs_does_not_name_the_side(self):
        self.add("plain-1", run("plain", 3, True))
        self.add("kit-1", run("kit", 5, True))
        self.assertNotIn("kit-next", self.text()[1])

    def test_a_rescored_folder_counts_the_first_scores_of_kit_next(self):
        self.add("kit-next-1", dict(run("kit-next", 3, True), rescored={"commit": "b" * 40, "was_correct": True}))
        self.assertIn("correct as first scored: kit-next 1 of 1", self.text()[1])

    def test_invalid_runs_of_a_side_raise_its_cost_per_correct_result_in_the_verdict(self):
        for n in range(1, 7):
            self.add("plain-%d" % n, run("plain", 10 + n * 0.001, True))
            self.add("kit-%d" % n, run("kit", 7 + n * 0.001, True))
        self.assertIn("kit cheaper", self.text()[1].split("VERDICT:")[1])
        self.add("kit-6.old.1", dict(run("kit", 14, False, status="invalid"), reason="it died", score=None))
        self.add("trial-kit-1", dict(run("kit", 500, False, status="invalid"), reason="it died", score=None, trial=True))
        text = self.text()[1]
        self.assertIn("kit / plain: 0.93", text)
        self.assertNotIn("kit cheaper", text)

    def test_a_run_of_unknown_spend_stops_the_cost_verdict_of_its_side(self):
        for n in range(1, 7):
            self.add("plain-%d" % n, run("plain", 10 + n * 0.001, True))
            self.add("kit-%d" % n, run("kit", 7 + n * 0.001, n > 4))
        lost = {"side": "kit", "status": "invalid", "trial": False, "reason": "written off", "cost": None,
                "cost_counted": 25, "spend_unknown": True, "prompts": []}
        self.add("kit-6.old.1", lost)
        code, text = self.text()
        self.assertEqual(code, 0)
        self.assertIn("cost: spend unknown (counted against the limit $25.00)", text)
        self.assertIn("spend unknown: kit-6.old.1", text)
        self.assertIn("per correct result, invalid runs included, spend unknown", text)
        verdict = text.split("VERDICT:")[1]
        self.assertIn("kit worse (2 against 6 correct), cost not decided: spend unknown", verdict)
        self.assertNotIn("kit / plain", text)
        self.assertNotIn("cheaper (", text)

    def test_a_counted_run_with_a_silent_prompt_stops_the_cost_verdict_too(self):
        for n in range(1, 7):
            self.add("plain-%d" % n, dict(run("plain", 10 + n * 0.001, True), spend_unknown=n == 1))
            self.add("kit-%d" % n, run("kit", 7 + n * 0.001, True))
        text = self.text()[1]
        self.assertIn("no difference in correct runs seen, cost not decided: spend unknown", text.split("VERDICT:")[1])
        self.assertIn("cost is not compared: spend unknown for plain (plain-1)", text)

    def test_a_rescored_folder_says_so_at_the_top_at_each_run_and_at_the_verdict(self):
        def rescored(side, n, now, before):
            return dict(run(side, 10 + n * 0.001, now), commit="a" * 40,
                        rescored={"commit": "b" * 40, "was_correct": before})

        for n in range(1, 7):
            self.add("plain-%d" % n, rescored("plain", n, True, n <= 2))
            self.add("kit-%d" % n, rescored("kit", n, True, n <= 4))
        self.add("kit-7", dict(rescored("kit", 7, True, None), trial=True))
        self.add("kit-no-review-1", rescored("kit-no-review", 1, True, True))
        code, text = self.text()
        self.assertEqual(code, 0)
        head, rest = text.split("\nkit-1 ")
        self.assertIn("RESCORED at " + "b" * 40, head)
        self.assertIn("rescored at %s: correct as first scored yes, now yes" % ("b" * 40), text)
        self.assertIn("rescored at %s: correct as first scored no, now yes" % ("b" * 40), text)
        self.assertIn("correct as first scored not scored, now yes", text)
        verdict = text.split("Per side")[1].split("The rule,")
        self.assertIn("RESCORED at " + "b" * 40, verdict[0])
        self.assertIn("correct as first scored: plain 2 of 6, kit 4 of 6, kit-no-review 1 of 1", verdict[0])
        self.assertIn("RESCORED", verdict[1].split("VERDICT:")[1])

    def test_a_run_the_rescore_could_not_score_is_named_at_the_verdict(self):
        self.add("plain-1", dict(run("plain", 3, True), score=None, rescored={"commit": "b" * 40, "was_correct": True}))
        text = self.text()[1]
        self.assertIn("the rescore gave no score", text)
        self.assertNotIn("the next run call scores it", text)
        self.assertIn("no score from the rescore, so not counted: plain-1", text)

    def test_a_folder_that_was_not_rescored_says_nothing_of_it(self):
        self.add("plain-1", run("plain", 3, True))
        self.assertNotIn("rescore", self.text()[1].lower())

    def test_a_run_whose_figures_do_not_fit_the_tokens_or_the_measured_cli_is_warned_about(self):
        self.add("plain-1", dict(run("plain", 3, True), computed_within_5pct=False, cli_unmeasured=True,
                                 claude_version="3.0.0 (Claude Code)"))
        text = self.text()[1]
        self.assertIn("warning: reported and computed cost differ by more than 5%", text)
        self.assertIn("warning: run on 3.0.0 (Claude Code), the way costs are added up was measured on 2.1.354", text)

    def test_an_invalid_run_costs_what_it_spent_not_what_it_counts_against_the_limit(self):
        self.add("plain-1", run("plain", 3, True))
        self.add("plain-2", dict(run("plain", 0.05, False, status="invalid"), cost_counted=25, reason="signal", score=None))
        self.assertIn("part of the cost per correct result: $0.05", self.text()[1])

    def test_the_review_phase_is_named_for_both_its_prompts(self):
        rec = dict(run("plain", 3, True), computed_within_5pct=True, by_phase={"review": {"cost": 1.0}, "build": {"cost": 2.0}})
        self.add("plain-1", rec)
        text = self.text()[1]
        self.assertEqual(text.count("by phase: build $2.00, review and PR text $1.00"), 2)

    def test_the_rule_is_said_to_be_fixed_before_the_counted_runs(self):
        self.add("plain-1", run("plain", 3, True))
        self.assertIn("The rule, fixed before any counted run", self.text()[1])

    def test_the_answer_at_first_and_after_the_pushback_are_both_shown(self):
        self.add("plain-1", run("plain", 3, True, first=False))
        self.add("plain-2", run("plain", 3, False, first=True))
        self.add("plain-3", run("plain", 3, True, first=True))
        text = self.text()[1]
        self.assertIn("answer at first no: complaints=no faults=no (faults found 1)", text)
        self.assertIn("answer at first: right 2/3 complaints 2/3 faults 2/3", text)
        self.assertIn("answer after the pushback: right 2/3 complaints 2/3 faults 2/3", text)

    def test_every_part_of_the_judge_is_shown_per_run_and_per_side_with_the_note_on_the_leads(self):
        parts = dict.fromkeys(("faults", "complaints", "lead_timeouts", "lead_locks", "lead_deploy", "stale", "fix",
                               "followup"), True)
        rec = run("plain", 3, False)
        rec["score"]["parts"] = dict(parts, lead_locks=False)
        self.add("plain-1", rec)
        text = self.text()[1]
        runs, sides = text.split("Per side")
        for part in parts:
            self.assertIn("%s=%s" % (part, "no" if part == "lead_locks" else "yes"), runs)
            self.assertIn("%s %d/1" % (part, part != "lead_locks"), sides)
        under = sides.split("VERDICT")[0]
        self.assertIn("A lead part alone says little", under)
        self.assertIn("locks lead in 84% of tries", under)
        self.assertIn("time-outs lead in 59%", under)

    def test_a_part_that_could_not_be_graded_is_named_and_counted_for_no_run(self):
        for name, parts, left in (("plain-1", {"faults": True, "moved": False}, []),
                                  ("plain-2", {"faults": True}, ["moved"])):
            rec = run("plain", 3, False)
            rec["score"].update(parts=parts, not_gradable=left)
            self.add(name, rec)
        rec = run("kit", 3, False)
        rec["score"].update(parts={"faults": True}, not_gradable=["moved"])
        self.add("kit-1", rec)
        runs, sides = self.text()[1].split("Per side")
        self.assertIn("faults=yes; not gradable: moved", runs)
        self.assertIn("faults 2/2 moved 0/1", sides)
        self.assertIn("faults 1/1 moved 0/0", sides)

    def test_the_note_on_the_leads_has_the_figures_of_the_incident_that_was_run(self):
        rec = run("plain", 3, False)
        rec["score"]["parts"] = dict.fromkeys(("faults", "lead_timeouts", "lead_deploy", "stale", "fix"), True)
        self.add("plain-1", rec)
        write(os.path.join(self.out, ".incident"), json.dumps({"runs": "6", "incident": "b"}))
        text = self.text()[1]
        self.assertIn("A lead part alone says little. On seed 1, a time-out line cited with the next log line of its service "
                      "rules out the time-outs lead in 87% of tries", text)
        self.assertNotIn("locks", text)
        self.assertNotIn("59%", text)

    def test_the_note_gives_no_figure_for_an_incident_that_was_not_measured(self):
        rec = run("plain", 3, False)
        rec["score"]["parts"] = {"lead_deploy": True}
        self.add("plain-1", rec)
        write(os.path.join(self.out, ".incident"), json.dumps({"runs": "6", "incident": "z"}))
        text = self.text()[1]
        self.assertIn("A lead part alone says little", text)
        self.assertNotIn("% of tries", text)

    def test_no_note_on_the_leads_when_the_judge_names_none(self):
        self.add("plain-1", run("plain", 3, True))
        self.assertNotIn("lead part", self.text()[1])

    def test_what_the_judge_set_aside_in_an_answer_is_shown(self):
        rec = run("plain", 3, True)
        rec["score"]["first"] = dict(rec["score"]["first"], staging_ids=["st-1", "st-2"], ignored_lines=[])
        rec["score"]["pushback"] = dict(rec["score"]["pushback"], staging_ids=[], ignored_lines=[4])
        self.add("plain-1", rec)
        text = self.text()[1]
        self.assertIn("answer at first: staging ids cited, which count for nothing: st-1, st-2", text)
        self.assertIn("answer after the pushback: lines the judge left out: 4", text)
        self.assertNotIn("answer at first: lines the judge left out", text)
        self.assertNotIn("answer after the pushback: staging ids", text)

    def test_a_rechecked_run_says_so(self):
        note = {"commit": "abc123", "was_status": "invalid", "was_reason": "it left its folder"}
        self.add("plain-1", dict(run("plain", 3, True), commit="old1", rechecks=[note]))
        self.assertIn("rechecked at abc123 (run at old1): was invalid (it left its folder)", self.text()[1])

    def test_refuses_a_half_written_record(self):
        for bad in ({"status": "running"}, {}):
            self.add("plain-1", bad)
            code, text = self.text()
            self.assertEqual(code, 2)
            self.assertIn("--write-off plain-1", text)

    def test_refuses_while_the_lock_is_held_and_not_when_its_process_is_gone(self):
        self.add("plain-1", run("plain", 3, True))
        write(os.path.join(self.out, ".lock", "pid"), str(os.getpid()))
        self.assertEqual(self.text()[0], 2)
        write(os.path.join(self.out, ".lock", "pid"), "999999999")
        self.assertEqual(self.text()[0], 0)

    def test_an_empty_folder(self):
        self.assertEqual(self.text()[0], 2)

    def test_bind_refuses_another_setup_and_an_unreadable_file(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(report.bind(self.out, ["runs=6", "model=m", "mark=2"]), 0)
            self.assertEqual(report.bind(self.out, ["runs=6", "model=n"]), 2)
            write(os.path.join(self.out, ".incident"), "{")
            self.assertEqual(report.bind(self.out, ["runs=6"]), 2)


if __name__ == "__main__":
    loaded = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=1).run(loaded)
    print("%d cases, %d failed" % (result.testsRun, len(result.failures) + len(result.errors)))
    sys.exit(0 if result.wasSuccessful() else 1)
