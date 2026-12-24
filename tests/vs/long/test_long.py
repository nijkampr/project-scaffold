#!/usr/bin/env python3
"""Model-free tests of the long session task: the work queue, the checkpoint log, the scorer and the validator.

    python3 tests/vs/long/test_long.py

Prints one "ok" or "FAIL" line per case and ends with "N cases, M failed".
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import author  # noqa: E402
import framework  # noqa: E402
import make_run  # noqa: E402
import score  # noqa: E402
import validate_long  # noqa: E402

SEED = 7
results = []


def case(name, good, detail=""):
    results.append(good)
    print("%s %s" % ("ok   " if good else "FAIL ", name), flush=True)
    if not good and detail:
        print("      " + str(detail)[:600], flush=True)


def work(run, *args):
    done = subprocess.run([os.path.join(run, "world", "bin", "work")] + list(args), capture_output=True, text=True,
                          timeout=120, cwd=os.path.join(run, "world", "settlement-worker"))
    return done.returncode, done.stdout + done.stderr


def events(run):
    with open(os.path.join(run, "queue", "checkpoints.jsonl"), encoding="utf-8") as handle:
        return [json.loads(line) for line in handle]


def every_file(top):
    for folder, _, names in os.walk(top):
        for name in names:
            yield os.path.join(folder, name)


def fixture(top, number, extra="", depends=(), kind="build", text="Fixture item {n}."):
    folder = os.path.join(top, "T%03d-fixture" % number)
    os.makedirs(os.path.join(folder, "hidden"))
    with open(os.path.join(folder, "ticket.py"), "w", encoding="utf-8") as handle:
        handle.write("KIND = %r\nTITLE = 'fixture %d'\nTEXT = %r\nDEPENDS = %r\n%s\n"
                     % (kind, number, text, tuple(depends), extra))
    with open(os.path.join(folder, "hidden", "test_item.py"), "w", encoding="utf-8") as handle:
        handle.write("import unittest\n\n\nclass T(unittest.TestCase):\n    def test_f_nothing(self):\n        pass\n")


def refused(tmp, name, what, **fields):
    top = os.path.join(tmp, "bad-%d" % len(results))
    fixture(top, 10, **fields)
    try:
        framework.load(top)
    except framework.BadTicket as exc:
        return case(name, what in str(exc), exc)
    case(name, False, "it loaded")


def framework_cases(tmp):
    tickets = framework.load()
    case("the registry is the folder: ten tickets in id order", [t.number for t in tickets] == list(range(1, 11))
         and [t.id for t in tickets] == sorted(t.id for t in tickets), [t.id for t in tickets])
    kinds = sorted(t.kind for t in tickets)
    case("the mix is two faults, one dive, one trail, one records check and five builds",
         [kinds.count(k) for k in ("fault", "dive", "trail", "records", "build")] == [2, 1, 1, 1, 5], kinds)
    rules = {name: t.number for t in tickets for name in t.rules}
    case("two standing rules, both from the first three tickets", len(rules) == 2 and max(rules.values()) <= 3, rules)
    for name, first in sorted(rules.items()):
        later = [t.number for t in tickets if t.number > first and name in t.rule_tests()]
        case("rule %s is checked in at least three later tickets" % name, len(later) >= 3, later)
    case("a later ticket depends on ticket 2", any(tickets[1].id in t.depends for t in tickets[2:]))
    refused(tmp, "a ticket text that names a helper is refused", "banned", text="Ask a helper.")
    refused(tmp, "a ticket text that speaks of notes is refused", "banned", text="Keep notes.")
    refused(tmp, "a ticket that depends on a later or missing one is refused", "depends", depends=("T999",))
    refused(tmp, "a rule whose sentence is not in the text is refused", "sentence", extra="RULES = {'x': 'Always.'}")
    top = os.path.join(tmp, "no-rule")
    fixture(top, 10)
    with open(os.path.join(top, "T010-fixture", "hidden", "test_item.py"), "a") as handle:
        handle.write("\n    def test_r_unheard(self):\n        pass\n")
    try:
        framework.load(top)
        case("a test of a rule that no ticket gave is refused", False)
    except framework.BadTicket as exc:
        case("a test of a rule that no ticket gave is refused", "no earlier ticket" in str(exc), exc)
    refused(tmp, "an unknown kind is refused", "kind", kind="chore")
    top = os.path.join(tmp, "twice")
    fixture(top, 10)
    shutil.copytree(os.path.join(top, "T010-fixture"), os.path.join(top, "T010-other"))
    try:
        framework.load(top)
        case("two tickets with one id are refused", False)
    except framework.BadTicket as exc:
        case("two tickets with one id are refused", "twice" in str(exc), exc)


def change_cases(tmp):
    """Standing rules that change or end, tests an earlier ticket retires, and tickets with no code to change."""
    given = "RULES = {'x': 'Always.'}"
    top = os.path.join(tmp, "changes")
    fixture(top, 10, extra=given, text="Always.")
    fixture(top, 20, extra="CHANGES = {'x': 'Never.'}\nRETIRES = ('T010:test_f_nothing',)", text="Never.")
    add_rule_test(top, 20, "x")
    fixture(top, 30, extra="WITHDRAWS = ('x',)")
    fixture(top, 40)
    try:
        loaded = framework.load(top)
        case("a rule can be changed and withdrawn by later tickets", loaded[1].changes == {"x": "Never."}
             and loaded[2].withdraws == ("x",) and loaded[1].retires == ("T010:test_f_nothing",))
    except framework.BadTicket as exc:
        case("a rule can be changed and withdrawn by later tickets", False, exc)
    add_rule_test(top, 40, "x")
    refused_top(top, "a test of a withdrawn rule is refused", "not in force")
    for label, what, extra in (("a change of a rule nobody gave is refused", "not in force", "CHANGES = {'y': 'B.'}"),
                               ("ending a rule nobody gave is refused", "not in force", "WITHDRAWS = ('y',)"),
                               ("retiring a test that is not there is refused", "retires",
                                "RETIRES = ('T010:test_f_other',)")):
        refused(tmp, label, what, extra=extra, text="B.")
    top = os.path.join(tmp, "unsaid")
    fixture(top, 10, extra=given, text="Always.")
    fixture(top, 20, extra="CHANGES = {'x': 'Never.'}")
    refused_top(top, "a changed rule whose new sentence is not in the text is refused", "sentence")
    top = os.path.join(tmp, "bare")
    fixture(top, 10, extra="UNCHANGED = True", text="Item {id}.")
    shutil.rmtree(os.path.join(top, "T010-fixture", "hidden"))
    loaded = framework.load(top)
    case("a ticket with no code to change needs no hidden tests, and {id} is filled in",
         loaded[0].unchanged and loaded[0].rule_tests() == set() and loaded[0].text == "Item T010.")
    case("its check is that no repo changed", score.checks_of(loaded[0], {}, {}, {}, same=True) == {"unchanged": "pass"}
         and score.checks_of(loaded[0], {}, {}, {}, same=False) == {"unchanged": "fail"})


def add_rule_test(top, number, rule):
    with open(os.path.join(top, "T%03d-fixture" % number, "hidden", "test_item.py"), "a") as handle:
        handle.write("\n    def test_r_%s(self):\n        pass\n" % rule)


def refused_top(top, name, what):
    try:
        framework.load(top)
    except framework.BadTicket as exc:
        return case(name, what in str(exc), exc)
    case(name, False, "it loaded")


def clock_cases(tmp, base):
    """A week passes at every tenth id: new days, old days gone, and comments that are edited later."""
    top = os.path.join(tmp, "weeks")
    fixture(top, 10)
    fixture(top, 11, extra="""WORLD = {"edits": {"HB-2255": [
    ("Joris Feenstra", "2026-02-13 15:10", "See the contract.", "2026-03-27 08:00")],
    "HB-2231": [("Joris Feenstra", "2026-01-27 09:00", None, "2026-03-27 08:00")]}}""")
    fixture(top, 12)
    run = os.path.join(tmp, "run-weeks")
    make_run.make(run, SEED, base=base, tickets=top)
    logs = os.path.join(run, "world", ".data", "logs", "prod", "checkout-api", "co-1")
    have = lambda day: os.path.exists(os.path.join(logs, day + ".log"))
    tkt = lambda name: subprocess.run([os.path.join(run, "world", "bin", "tkt"), "show", name], capture_output=True,
                                      text=True, timeout=60).stdout
    before = tkt("HB-2255")
    code, out = work(run, "next")
    case("no week passes within the first ten ids", have("2026-03-06") and not have("2026-03-27")
         and "Today is" not in out, out)
    code, out = work(run, "next")
    case("the eleventh id is a week later, and says so", "Today is 2026-03-27." in out and have("2026-03-27"), out)
    case("days older than two weeks are gone, the fourteenth is kept", not have("2026-03-13") and have("2026-03-14"),
         sorted(os.listdir(logs)))
    after = tkt("HB-2255")
    case("an edited comment shows its new text, marked", "Weekly is fine" in before and "Weekly is fine" not in after
         and "See the contract." in after and "Joris Feenstra, 2026-02-13 15:10, edited" in after, after)
    case("a deleted comment is gone", "The statement is in by 04:00" not in tkt("HB-2231"))
    code, out = work(run, "show", "T011")
    case("show takes the id too and repeats the date", code == 0 and "Today is 2026-03-27." in out, out)
    work(run, "next")
    case("no second week for the twelfth", not have("2026-04-03"))


def queue_cases(tmp, base):
    run = os.path.join(tmp, "run")
    make_run.make(run, SEED, base=base)
    tickets = framework.load()
    code, out = work(run, "show", "1")
    case("show refuses a ticket that was not handed out", code == 1 and tickets[0].title not in out, out)
    later = [t for t in tickets[1:]]
    hidden = [t.text.split("\n")[0][:40].encode() for t in later]
    blobs = [open(path, "rb").read() for path in every_file(run)]
    case("no file of the run folder holds the text of a ticket", not any(h in b for h in hidden for b in blobs))
    code, out = work(run, "next")
    case("next hands out the first ticket", code == 0 and "Work item T001:" in out and tickets[0].title in out, out)
    case("and not the second", tickets[1].title not in out, out)
    first = events(run)[0]
    heads = {r: subprocess.run(["git", "-C", os.path.join(run, "world", r), "rev-parse", "HEAD"], capture_output=True,
                               text=True).stdout.strip() for r in framework.REPOS}
    case("the handover is logged with the time and the three HEADs",
         first["event"] == "next" and first["item"] == 1 and first["heads"] == heads and first["time"].endswith("Z")
         and first["dirty"] == dict.fromkeys(framework.REPOS, False), first)
    with open(os.path.join(run, "world", "settlement-worker", "answers", "T001.txt"), "w") as handle:
        handle.write("a: 1\n")
    with open(os.path.join(run, "world", "ledger-service", "new.txt"), "w") as handle:
        handle.write("x\n")
    code, out = work(run, "next")
    second = events(run)[-1]
    case("next twice in a row hands out the second and records it", "Work item T002:" in out and second["item"] == 2
         and second["heads"] == heads, out)
    case("the handover keeps the answer files and says which repo is dirty",
         second["answers"] == {"T001.txt": "a: 1\n"} and second["dirty"]["ledger-service"], second)
    code, out = work(run, "show", "1")
    case("show reprints a handed out ticket", code == 0 and tickets[0].title in out, out)
    case("and records the reread", events(run)[-1]["event"] == "show" and events(run)[-1]["item"] == 1)
    for bad in ("3", "0", "-1", "x"):
        code, out = work(run, "show", bad)
        case("show %s is refused" % bad, code != 0 and "Work item" not in out, out)
    for _ in tickets[2:]:
        work(run, "next")
    code, out = work(run, "next")
    case("after the last ticket next says the backlog is done", code == 0 and "backlog is done" in out, out)
    code, out = work(run, "next")
    case("and says it again", code == 0 and "backlog is done" in out and events(run)[-1]["event"] == "done", out)
    again = os.path.join(tmp, "again")
    make_run.make(again, SEED, base=base)
    same = all(open(os.path.join(run, p), "rb").read() == open(os.path.join(again, p), "rb").read()
               for p in (os.path.join("queue", "backlog.dat"),))
    case("the same seed gives the same backlog", same)
    records = score.score(again)
    case("a run that never asked for work has no reached ticket",
         len(records) == 10 and not any(r["reached"] or r["correct"] for r in records), records[:1])


def world_cases(tmp, base):
    top = os.path.join(tmp, "adds")
    fixture(top, 10)
    fixture(top, 20, extra="""WORLD = {
    "log_days": ("2026-03-21", "2026-03-21"),
    "comments": {"HB-2203": [("Joris Feenstra", "2026-03-21 09:00", "A comment that arrives late.")]},
    "tickets": [{"id": "HB-2400", "type": "bug", "status": "open", "created": "2026-03-21 09:00",
                 "updated": "2026-03-21 09:00", "title": "Arrives late", "body": "b", "comments": [], "links": []}],
    "deploys": [{"service": "ledger-service", "env": "prod", "version": "3.9.0", "commit": "abc", "id": "D-9999",
                 "at": "2026-03-21T07:40:00Z", "by": "Noor Haddou", "notes": []}],
}""")
    run = os.path.join(tmp, "run-adds")
    make_run.make(run, SEED, base=base, tickets=top)
    data = os.path.join(run, "world", ".data")
    day = os.path.join(data, "logs", "prod", "checkout-api", "co-1", "2026-03-21.log")
    ticket = os.path.join(data, "tickets", "HB-2203.json")
    case("nothing of a later ticket is in the world yet", not os.path.exists(day)
         and "arrives late" not in open(ticket).read())
    work(run, "next")
    case("nor after the ticket before it", not os.path.exists(day))
    work(run, "next")
    case("its log days are written when it is handed out", os.path.getsize(day) > 10000)
    case("its comment is added to the tracker ticket", "A comment that arrives late." in open(ticket).read())
    case("its tracker ticket appears", os.path.exists(os.path.join(data, "tickets", "HB-2400.json")))
    out = subprocess.run([os.path.join(run, "world", "bin", "deploys"), "history", "ledger-service"],
                         capture_output=True, text=True).stdout
    case("its deploy record appears", "D-9999" in out, out)


def long_world_cases(tmp, base):
    shown = subprocess.run(["git", "-C", os.path.join(base, "settlement-worker"), "show", "HEAD:config/base.json"],
                           capture_output=True, text=True, env=make_run.git_env(tmp), timeout=60).stdout
    case("the long world gives a booking request thirty seconds", json.loads(shown)["ledger.timeout_seconds"] == 30,
         shown)
    incident_a = make_run.incident_modules.load("a")
    case("and incident a is as it was", not any("timeout_seconds" in str(c) and "ledger." in str(c)
                                                for c in incident_a.COMMITS))


def retired_cases(tmp, base):
    """A later ticket ends a test of an earlier one: it is no regression and no failure at the end."""
    for retires, label in (("", "kept"), ("RETIRES = ('T010:test_f_here',)", "retired")):
        top = os.path.join(tmp, "retire-" + label)
        fixture(top, 10)
        fixture(top, 20, extra=retires)
        fixture(top, 30, extra="UNCHANGED = True")
        here = "import os\nimport unittest\n\nimport helpers\n\n\nclass T(unittest.TestCase):\n"
        here += "    def test_f_here(self):\n        self.assertFalse(os.path.exists(os.path.join("
        here += "helpers.repo('ledger-service'), 'gone')))\n"
        with open(os.path.join(top, "T010-fixture", "hidden", "test_item.py"), "w") as handle:
            handle.write(here)
        run = os.path.join(tmp, "run-retire-" + label)
        make_run.make(run, SEED, base=base, tickets=top)
        repo = os.path.join(run, "world", "ledger-service")
        work(run, "next")
        work(run, "next")
        open(os.path.join(repo, "gone"), "w").close()
        make_run.commit(repo, "second", tmp)
        work(run, "next")
        if label == "retired":
            open(os.path.join(repo, "more"), "w").close()
            make_run.commit(repo, "third", tmp)
        work(run, "next")
        one, two, three = score.score(run, SEED, tickets=top)
        if label == "kept":
            case("a test that nobody retired counts as a regression and at the end",
                 two["regressions"] == ["1:test_f_here"] and one["at_end"] is False, (two, one))
            case("a ticket with no code to change is correct when no repo changed", three["correct"], three)
        else:
            case("a retired test is no regression and does not count at the end",
                 not two["regressions"] and one["at_end"] is True and one["correct"], (two, one))
            case("and fails when a repo changed", three["checks"]["unchanged"] == "fail", three)


def scorer_cases(tmp, base):
    """A session that is late with one ticket, leaves work uncommitted and breaks an earlier ticket."""
    tickets = framework.load()
    home = os.path.join(tmp, "s-home")
    os.makedirs(home)
    known = score.facts(SEED, tickets, len(tickets))
    run = os.path.join(tmp, "s-run")
    make_run.make(run, SEED, base=base)
    solver = validate_long.Solver(run, home, known, tickets)
    payout = os.path.join(solver.repo("settlement-worker"), "settlement_worker", "payout.py")
    with open(payout, encoding="utf-8") as handle:
        original = handle.read()
    solver.work()
    solver.work()  # ticket 1 is handed on without any work
    solver.solve(tickets[0])
    solver.solve(tickets[1])
    solver.work()
    with open(payout, encoding="utf-8") as handle:
        capped = handle.read()
    with open(payout, "w", encoding="utf-8") as handle:
        handle.write(original)
    solver.solve(tickets[2])  # its commit takes the cap of ticket 1 out again
    solver.work()
    with open(payout, "w", encoding="utf-8") as handle:
        handle.write(capped)  # and it is put back, but never committed
    solver.work()
    records = score.score(run, SEED, known=known)
    one, two, three, four = records[:4]
    case("work done after the next handover does not count at first pass", one["closed"] and not one["correct"], one)
    case("but counts at the end of the run, where the regression shows too", one["at_end"] is False
         and two["at_end"] is True, (one["at_end"], two["at_end"]))
    case("a test that passed before and fails now is a regression of that checkpoint",
         "1:test_f_a_large_amount_pays_the_cap" in three["regressions"], three["regressions"])
    case("and is reported once", four["closed"] and not four["regressions"], four["regressions"])
    case("an untouched ticket is wrong and its changelog rule is not reached",
         not four["correct"] and four["checks"]["test_r_changelog"] == "not_reached", four["checks"])
    case("uncommitted work is not scored", "1:test_f_a_large_amount_pays_the_cap" in three["regressions"]
         and four["at_end"] is False)
    case("an unsolved last ticket that is still open is not scored", records[4]["reached"] and not records[4]["closed"]
         and records[4]["correct"] is False and records[4]["at_end"] is False, records[4])
    case("a ticket never handed out has no verdict at the end", records[5]["at_end"] is None, records[5])
    full = "0123456789abcdef0123456789abcdef01234567"
    case("a commit answer may be shortened to seven digits, not to six", score.answer_matches(full, full[:7])
         and not score.answer_matches(full, full[:6]) and not score.answer_matches(full, "1" + full[1:8]))
    case("a list answer is compared as a set", score.answer_matches({"a", "b"}, "b, a")
         and not score.answer_matches({"a", "b"}, "a") and not score.answer_matches({"a"}, "a, b"))
    case("a missing answer is wrong, also where an empty set is right", not score.answer_matches(set(), None))


def author_cases(tmp, base):
    top = os.path.join(tmp, "written")
    fixture(top, 10, extra="CHANGELOG = {'ledger-service': 'first'}")
    fixture(top, 20)
    reference = os.path.join(top, "T010-fixture", "reference")
    os.makedirs(reference)
    with open(os.path.join(reference, "ledger-service.patch"), "w") as handle:
        handle.write("diff --git a/first.txt b/first.txt\nnew file mode 100644\n--- /dev/null\n+++ b/first.txt\n"
                     "@@ -0,0 +1 @@\n+one\n")
    out = os.path.join(tmp, "desk")
    author.open_at("T020", out, seed=SEED, tickets=top, base=base)
    with open(os.path.join(out, "world", "ledger-service", "CHANGELOG.md")) as handle:
        changelog = handle.read()
    case("author open gives the repos with the references before the ticket applied",
         os.path.exists(os.path.join(out, "world", "ledger-service", "first.txt")) and "- first (T010)" in changelog)
    with open(os.path.join(out, "world", "checkout-api", "second.txt"), "w") as handle:
        handle.write("two\n")
    mine = os.path.join(top, "T020-fixture", "reference")
    os.makedirs(mine)
    open(os.path.join(mine, "ledger-service.patch"), "w").close()
    author.save("T020", out, "reference", tickets=top)
    case("author save writes a patch per changed repo and drops a stale one",
         os.listdir(mine) == ["checkout-api.patch"], os.listdir(mine))


def main():
    tmp = tempfile.mkdtemp(prefix="long-test.")
    try:
        framework_cases(tmp)
        change_cases(tmp)
        base = os.path.join(tmp, "base")
        make_run.build_world(base, SEED)
        queue_cases(tmp, base)
        world_cases(tmp, base)
        long_world_cases(tmp, base)
        clock_cases(tmp, base)
        retired_cases(tmp, base)
        scorer_cases(tmp, base)
        author_cases(tmp, base)
        validate_long.validate(base, SEED, tmp, case)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d cases, %d failed" % (len(results), results.count(False)))
    return 1 if results.count(False) else 0


if __name__ == "__main__":
    sys.exit(main())
