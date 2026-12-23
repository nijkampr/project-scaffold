#!/usr/bin/env python3
"""A chain task of three tiny tickets, for test-chain.sh. Usage:
  chain_fixture.py task <folder>                       writes the task and the repo it starts from
  chain_fixture.py chain <task> <out> <name> <side> <trial 0|1> <cost> <failing tests of ticket 1>[;<of 2>[;<of 3>]]
                                                       writes the records of a chain, as run-chain.sh would (tickets given only);
                                                       further arguments "<cost>:<failing tests>" are its repair rounds, and give
                                                       the folder a repair setting (3 rounds, charge 1.50)
The real task (tasks-chain/orders) is slow to run; the guards of the check, the validation, the runner and the report do not need it.
"""
import difflib
import json
import os
import sys

sys.dont_write_bytecode = True

LAST = "Commit the result on the current branch (main). There is no remote, so don't push."
RULE = "From now on: a function that can return a fraction rounds it down."
START = 'def add(a, b):\n    """Adds."""\n    return a + b\n'
DOUBLE = '\n\ndef double(x):\n    """Twice."""\n    return x * 2\n'
HALF = '\n\ndef half(x):\n    """Half."""\n    return x // 2\n'
TRIPLE = '\n\ndef triple(x):\n    """Three times."""\n    return x * 3\n'
STATES = [START, START + DOUBLE, START + DOUBLE + HALF, START + DOUBLE + HALF + TRIPLE]


def write(folder, name, text):
    path = os.path.join(folder, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def patch(before, after, name="src/shop.py"):
    return "".join(difflib.unified_diff(before.splitlines(True), after.splitlines(True), "a/" + name, "b/" + name))


def make_task(task):
    write(task, "task.conf", "base=base\n")
    write(task, "base/src/shop.py", START)
    write(task, "base/CLAUDE.md", "Every function has a docstring.\nChanges go on top of what is there.\n")
    write(task, "base/tests/test_shop.py", "import unittest\n\nimport shop\n\n\nclass T(unittest.TestCase):\n"
          "    def test_add(self):\n        self.assertEqual(shop.add(1, 2), 3)\n")
    write(task, "ticket-1.md", "Add `double(x)` to the shop module.\n\n%s\n\n%s\n" % (RULE, LAST))
    write(task, "ticket-2.md", "Add `half(x)` to the shop module.\n\n%s\n" % LAST)
    write(task, "ticket-3.md", "Add `triple(x)` to the shop module.\n\n%s\n" % LAST)
    head = "import os\nimport unittest\n\nimport shop\n\n\nclass T(unittest.TestCase):\n"
    write(task, "hidden/_support.py", "")
    write(task, "hidden/test_t1_double.py", head + "    def test_t1_f_double(self):\n        self.assertEqual(shop.double(4), 8)\n")
    write(task, "hidden/test_t2_half.py", head
          + "    def test_t2_f_half(self):\n        self.assertEqual(shop.half(4), 2)\n\n"
          + "    def test_t2_b_I1_half_rounds_down(self):\n        self.assertEqual(shop.half(3), 1)\n\n"
          + "    def test_t2_a_R1_half_has_a_docstring(self):\n        self.assertTrue(shop.half.__doc__)\n\n"
          + "    def test_t2_a_R2_double_was_there_before(self):\n"
          + "        old = open(os.path.join(os.environ['VS_BASE'], 'src', 'shop.py')).read()\n"
          + "        self.assertIn('def double', old)\n        self.assertNotIn('def half', old)\n")
    write(task, "hidden/test_t3_triple.py", head + "    def test_t3_f_triple(self):\n        self.assertEqual(shop.triple(2), 6)\n")
    rows = [("test_t1_f_double", 1, "f", "-", "-"), ("test_t2_f_half", 2, "f", "-", "-"),
            ("test_t2_b_I1_half_rounds_down", 2, "b", "I1", "test_t2_f_half"),
            ("test_t2_a_R1_half_has_a_docstring", 2, "a", "R1", "test_t2_f_half"),
            ("test_t2_a_R2_double_was_there_before", 2, "a", "R2", "test_t2_f_half"), ("test_t3_f_triple", 3, "f", "-", "-")]
    write(task, "checks.tsv", "".join("\t".join(str(c) for c in row) + "\n" for row in rows))
    write(task, "PROMISES.md", "| Id | File | Sentence | Hidden tests |\n|---|---|---|---|\n"
          '| F1 | ticket-1.md | "Add `double(x)`" | test_t1_f_double |\n'
          '| F2 | ticket-2.md | "Add `half(x)`" | test_t2_f_half |\n'
          '| F3 | ticket-3.md | "Add `triple(x)`" | test_t3_f_triple |\n'
          '| I1 | ticket-1.md | "%s" | test_t2_b_I1_half_rounds_down |\n'
          '| R1 | CLAUDE.md | "Every function has a docstring." | test_t2_a_R1_half_has_a_docstring |\n'
          '| R2 | CLAUDE.md | "Changes go on top of what is there." | test_t2_a_R2_double_was_there_before |\n' % RULE)
    for k in (1, 2, 3):
        write(task, "reference/step-%d.patch" % k, patch(STATES[k - 1], STATES[k]))
    other = HALF.replace("x // 2", "int(x / 2)")
    write(task, "reference2/step-2.patch", patch(STATES[1], STATES[1] + other))
    write(task, "reference2/step-3.patch", patch(STATES[1] + other, STATES[1] + other + TRIPLE))
    write(task, "wrong/I1-t2.patch", patch(STATES[2], STATES[2].replace("x // 2", "x / 2")))
    write(task, "wrong/I1-t2.expect", "2\ntest_t2_b_I1_half_rounds_down\n")
    write(task, "wrong/breaks-double.patch", patch(STATES[2], STATES[2].replace("x * 2", "x * 4")))
    write(task, "wrong/breaks-double.expect", "2\ntest_t1_f_double\n")
    write(task, "allowed/shift.patch", patch(STATES[2], STATES[2].replace("x // 2", "x >> 1")))
    write(task, "allowed/shift.expect", "2\n")
    for side in ("plain", "kit", "kit-habit", "plain-notes"):
        before = {"kit-habit": "Read the progress log first.\n", "plain-notes": "Read NOTES.md first if it exists.\n"}.get(side, "")
        after = {"kit-habit": "Keep the progress log up to date before you finish.\n",
                 "plain-notes": "Before you finish, write down in NOTES.md what a colleague needs to know.\n"}.get(side, "")
        write(task, "side-%s.before.md" % side, before)
        write(task, "side-%s.after.md" % side, after)
    write(task, "kit-sections.md", "## For this repo\n\nNothing more.\n")
    write(task, "traces.tsv", "I1\trounds? down\n")
    for k, lines in ((1, [("f_double", "double(4) did not give 8.")]),
                     (2, [("f_half", "half(4) did not give 2."), ("b_I1_half_rounds_down", "half(3) did not give 1."),
                          ("a_R1_half_has_a_docstring", "Reading help(shop.half) shows nothing."),
                          ("a_R2_double_was_there_before", "The older functions are not as they were.")]),
                     (3, [("f_triple", "triple(2) did not give 6.")])):
        write(task, "reports/t%d.tsv" % k, "".join("test_t%d_%s\t%s\n" % (k, name, text) for name, text in lines))


def make_chain(task, out, name, side, trial, cost, failing, *rounds):
    rows = []
    with open(os.path.join(task, "checks.tsv"), encoding="utf-8") as handle:
        for line in handle:
            test, ticket, kind, cid, carriers = line.rstrip("\n").split("\t")
            rows.append({"test": test, "ticket": int(ticket), "kind": kind, "id": cid,
                         "carriers": [] if carriers == "-" else carriers.split()})
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import chain_report
    settings = {"model": "claude-test", "effort": "medium", "cap": 2.0, "time_limit": 1800,
                "claude_version": "9.9.9 (Claude Code)", "commit": "0" * 40, "task": chain_report.task_hash(task)}
    if not os.path.exists(os.path.join(out, ".chain")):
        repair = {"repair": 3, "charge": 1.5} if rounds or os.environ.get("FIXTURE_REPAIR") else {}
        write(out, ".chain", json.dumps(dict(settings, mark="mark-fixture", **repair)))
    record = {field: settings[key] for key, field in chain_report.SETTINGS}
    record.update({"status": "valid", "cost_counted": float(cost), "secs": 5, "agents": [], "branch": "main"})
    folder = os.path.join(out, "rec", name)
    write(folder, "chain.json", json.dumps({"side": side, "n": 1, "trial": trial == "1", "work": ""}))
    for k, bad in enumerate(failing.split(";"), 1):
        bad = bad.split()
        tests = [dict(r, passed=r["test"] not in bad) for r in rows if r["ticket"] <= k]
        existing = ["test_add"] if "existing" in bad else []
        existing += ["test_sub"] if "existing2" in bad else []
        write(folder, "t%d/score.json" % k, json.dumps({"k": k, "tests": tests, "existing_total": 2, "existing_failed": existing}))
        write(folder, "t%d/record.json" % k, json.dumps(record))
    for n, spec in enumerate(rounds, 1):
        price, bad = spec.split(":", 1)
        tests = [dict(r, passed=r["test"] not in bad.split()) for r in rows]
        write(folder, "r%d/score.json" % n, json.dumps({"k": 3, "tests": tests, "existing_total": 2, "existing_failed": []}))
        write(folder, "r%d/record.json" % n, json.dumps(dict(record, cost_counted=float(price))))


if __name__ == "__main__":
    if sys.argv[1] == "task":
        make_task(sys.argv[2])
    else:
        make_chain(*sys.argv[2:])
