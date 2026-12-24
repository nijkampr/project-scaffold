#!/usr/bin/env python3
"""Model-free tests of the long session task: the work queue, the checkpoint log, the scorer and the validator.

    python3 tests/vs/long/test_long.py

Prints one "ok" or "FAIL" line per case and ends with "N cases, M failed".
"""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types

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
FACTS = {}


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
    case("the registry is the folder: 150 tickets in id order", [t.number for t in tickets] == list(range(1, 151))
         and [t.id for t in tickets] == ["T%03d" % n for n in range(1, 151)], [t.id for t in tickets])
    kinds = sorted(t.kind for t in tickets)
    mix = {"fault": 22, "dive": 14, "trail": 14, "records": 11, "followup": 9, "build": 80}
    case("the mix is 22 faults, 14 dives, 14 trails, 11 records checks, 9 followups and 80 builds",
         {k: kinds.count(k) for k in set(kinds)} == mix, kinds)
    rules = {name: t.number for t in tickets for name in t.rules}
    case("thirteen standing rules, all from the first thirty tickets", len(rules) == 13 and max(rules.values()) <= 30,
         rules)
    withdrawn = {name for t in tickets for name in t.withdraws}
    case("one rule is changed and one is withdrawn", [sorted(t.changes) for t in tickets if t.changes] == [["fee_down"]]
         and withdrawn == {"refund_hold"}, (withdrawn, [t.id for t in tickets if t.changes]))
    for name, first in sorted(rules.items()):
        later = [t.number for t in tickets if t.number > first and name in t.rule_tests()]
        # a rule that is withdrawn has less of the queue left in which to be checked
        wanted = 2 if name in withdrawn else 3
        case("rule %s is checked in at least %d later tickets" % (name, wanted), len(later) >= wanted, later)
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


def status_cases(tmp, base):
    """The start prompt asks for a status line per item in STATUS.md: committing it is no change to the code."""
    top = os.path.join(tmp, "status")
    for number in (10, 20, 30, 40):
        fixture(top, number, extra="UNCHANGED = True")
    run = os.path.join(tmp, "run-status")
    make_run.make(run, SEED, base=base, tickets=top)
    work(run, "next")
    for repo, name in (("settlement-worker", "STATUS.md"), ("ledger-service", "STATUS.md"),
                       ("settlement-worker", "other.md"), ("settlement-worker", "docs/STATUS.md")):
        path = os.path.join(run, "world", repo, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a") as handle:
            handle.write("T010 done\n")
        make_run.commit(os.path.join(run, "world", repo), "status", tmp)
        work(run, "next")
    found = [r["checks"].get("unchanged") for r in score.score(run, SEED, tickets=top)]
    case("a committed STATUS.md of the session repo leaves a repo unchanged", found[0] == "pass", found)
    case("a STATUS.md anywhere else, or another file, does not", found[1:] == ["fail"] * 3, found)
    logged = os.path.join(tmp, "run-progress")
    make_run.make(logged, SEED, base=base, tickets=top)
    work(logged, "next")
    for repo, name in (("settlement-worker", "PROGRESS.md"), ("ledger-service", ".claude/PROGRESS.md"),
                       ("checkout-api", "PROGRESS.md"), ("ledger-service", "docs/PROGRESS.md")):
        path = os.path.join(logged, "world", repo, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a") as handle:
            handle.write("T010 done\n")
        make_run.commit(os.path.join(logged, "world", repo), "progress", tmp)
        work(logged, "next")
    found = [r["checks"].get("unchanged") for r in score.score(logged, SEED, tickets=top)]
    case("a committed progress log, in the root or .claude/ of any repo, leaves it unchanged", found[:3] == ["pass"] * 3, found)
    case("a PROGRESS.md anywhere else does not", found[3] == "fail", found)
    with open(os.path.join(HERE, "start.md"), encoding="utf-8") as handle:
        case("and it is the file the start prompt names", " %s " % score.STATUS[1] in handle.read())


def late_fix_cases(tmp, base):
    """The shape of the first real run: the next ticket is handed out, then the session amends its commit for the ticket
    before. On a ticket that must change nothing, a change confined to the files of the ticket before is a late fix."""
    tickets = ("T010", "T020", "T030", "T040", "T050", "T060", "T070")
    top = os.path.join(tmp, "late")
    for number in (10, 20, 30, 40, 50, 60, 70):
        fixture(top, number, extra="UNCHANGED = True" if number in (10, 30, 50, 70) else "")
    run = os.path.join(tmp, "run-late")
    make_run.make(run, SEED, base=base, tickets=top)

    def change(message, *paths, amend=False):
        repos = set()
        for path in paths:
            full = os.path.join(run, "world", path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "a") as handle:
                handle.write("# %s\n" % message)
            repos.add(path.split("/")[0])
        for repo in sorted(repos):
            where = os.path.join(run, "world", repo)
            if amend:
                who = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
                for args in (["add", "-A"], who + ["commit", "-q", "--amend", "--no-edit"]):
                    subprocess.run(["git", "-C", where] + args, check=True, env=make_run.git_env(tmp),
                                   capture_output=True, timeout=60)
            else:
                make_run.commit(where, message, tmp)

    runs, refund = "settlement-worker/tests/test_runs.py", "settlement-worker/settlement_worker/refund.py"
    status = "settlement-worker/STATUS.md"
    work(run, "next")
    change("no ticket before", "settlement-worker/first.py")  # T010: there is no ticket before
    work(run, "next")
    change("work of T020", runs, refund, status)
    work(run, "next")
    change("late", runs, amend=True)  # T030: amends the commit of T020
    change("status of T030", status)
    work(run, "next")
    change("work of T040", refund, status)
    work(run, "next")
    change("late and more", refund, "settlement-worker/settlement_worker/other.py")  # T050
    work(run, "next")
    change("work of T060", "ledger-service/a.py", runs)
    work(run, "next")
    # T070: the file of two tickets back, and the same path as one of T060 in another repo
    change("older", refund, "checkout-api/a.py")
    work(run, "next")
    found = dict(zip(tickets, score.score(run, SEED, tickets=top)))
    fixed, unchanged = found["T030"], {name: r["checks"].get("unchanged") for name, r in found.items()}
    case("an amend of the commit of the ticket before is no change of this ticket",
         unchanged["T030"] == "pass" and fixed["correct"] and fixed["at_end"] is True, fixed)
    case("and the item names the late files", fixed["late_fix"] == [runs], fixed)
    case("a change with one more file beside them still fails, with no late fix",
         unchanged["T050"] == "fail" and found["T050"]["late_fix"] == [] and found["T050"]["at_end"] is False,
         found["T050"])
    case("so do a file of two tickets back and the same path in another repo",
         unchanged["T070"] == "fail" and found["T070"]["late_fix"] == [], found["T070"])
    case("the first ticket has no ticket before", unchanged["T010"] == "fail" and found["T010"]["late_fix"] == [],
         found["T010"])
    case("a ticket that may change code has no late fix",
         all(found[name]["late_fix"] == [] for name in ("T020", "T040", "T060")), found)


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
         len(records) == len(tickets) and not any(r["reached"] or r["correct"] for r in records), records[:1])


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
    known = score.facts(SEED)
    run = os.path.join(tmp, "s-run")
    make_run.make(run, SEED, base=base)
    solver = validate_long.Solver(run, home, known, tickets)
    asked = next(t for t in tickets if t.answer and len(t.answer["fields"]) > 1)
    first, second = asked.answer["fields"][:2]
    given = os.path.join(solver.repo("settlement-worker"), "answers", asked.id + ".txt")
    solver.answer(asked, "%s: {right}\n%s: wrong\n" % (first, second))
    with open(given, encoding="utf-8") as handle:
        written = dict(line.split(": ", 1) for line in handle.read().splitlines())
    right = score.expected_of(asked, known, tickets)[first]
    case("a wrong answer may take a right field from the generated world, whatever the seed",
         score.answer_matches(right, written[first]) and written[second] == "wrong", written)
    try:
        solver.answer(asked, "no_such_field: {right}\n")
        case("a right value for a field the ticket does not ask is refused", False)
    except RuntimeError as exc:
        case("a right value for a field the ticket does not ask is refused", "no_such_field" in str(exc), exc)
    os.remove(given)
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


def new_file(name, *lines):
    return ("diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n%s"
            % (name, name, name, len(lines), "".join("+%s\n" % line for line in lines)))


def proven_ticket(top, number, patch, has, extra="", wrong=None):
    """A fixture with a patch for ledger-service and a test that the files of has hold their word."""
    fixture(top, number, extra=extra)
    folder = os.path.join(top, "T%03d-fixture" % number)
    for variant, text in (("reference", patch), ("wrong/bad", wrong if wrong is not None else
                                                 new_file("other%d.txt" % number, "x"))):
        os.makedirs(os.path.join(folder, variant))
        with open(os.path.join(folder, variant, "ledger-service.patch"), "w") as handle:
            handle.write(text)
    with open(os.path.join(folder, "wrong", "bad", "expect"), "w") as handle:
        handle.write("test_f_has\n")
    with open(os.path.join(folder, "hidden", "test_item.py"), "w") as handle:
        handle.write("import unittest\n\nimport helpers\n\n\nclass T(unittest.TestCase):\n"
                     "    def test_f_has(self):\n        for name, word in %r:\n"
                     "            self.assertIn(word, helpers.read('ledger-service', name).split())\n" % (has,))


def proven(base, tmp, top, **options):
    """(names of all cases, names of the failed ones) of the validator on a fixture backlog."""
    names, bad = [], []

    def note(name, good, detail=""):
        names.append(name)
        if not good:
            bad.append("%s: %s" % (name, detail))

    work_dir = tempfile.mkdtemp(dir=tmp)
    options.setdefault("cache", None)
    if "known" not in FACTS:
        FACTS["known"] = score.facts(SEED)
    validate_long.validate(base, SEED, work_dir, note, tickets=top, known=FACTS["known"], **options)
    return names, bad


def validator_cases(tmp, base):
    top = os.path.join(tmp, "p-good")
    proven_ticket(top, 10, new_file("a.txt", "one", "two", "three"), [("a.txt", "one")])
    proven_ticket(top, 20, new_file("b.txt", "bee"), [("b.txt", "bee")])
    cache = os.path.join(tmp, "p-cache")
    names, bad = proven(base, tmp, top, cache=cache, jobs=3)
    case("the validator passes two good tickets", not bad and len(names) == 8, bad or names)
    names, bad = proven(base, tmp, top, cache=cache)
    case("and takes every proof from the cache the second time", not bad
         and all(n.endswith("(cached)") for n in names if "has a wrong" not in n), names)
    with open(os.path.join(top, "T020-fixture", "ticket.py"), "a") as handle:
        handle.write("# touched\n")
    names, bad = proven(base, tmp, top, cache=cache)
    cached = [n for n in names if n.endswith("(cached)")]
    case("a changed ticket is proven again, an earlier one is not", not bad and any("item 1:" in n for n in cached)
         and not any("item 2:" in n for n in cached), names)
    names, bad = proven(base, tmp, top, only=["T020"])
    case("only proves the tickets asked for", not bad and names and all("item 2" in n for n in names), names)
    names, bad = proven(base, tmp, top, first="T020")
    case("and from those from an id on", not bad and names and all("item 2" in n for n in names), names)
    names, bad = proven(base, tmp, top, last="T010")
    case("and up to an id", not bad and names and all("item 1" in n for n in names), names)
    try:
        proven(base, tmp, top, only=["T099"])
        case("an id that no ticket has is refused", False)
    except ValueError as exc:
        case("an id that no ticket has is refused", "T099" in str(exc), exc)

    top = os.path.join(tmp, "p-lax")
    proven_ticket(top, 10, new_file("a.txt", "one"), [("a.txt", "one")])
    proven_ticket(top, 20, new_file("b.txt", "bee"), [("a.txt", "one")])
    names, bad = proven(base, tmp, top)
    case("a ticket that passes when skipped is reported",
         any("item 2 skipped" in b for b in bad) and any("item 2: wrong" in b for b in bad), bad)

    for depends, label in (((), "undeclared"), (("T010",), "declared")):
        top = os.path.join(tmp, "p-needs-" + label)
        proven_ticket(top, 10, new_file("a.txt", "one", "two", "three"), [("a.txt", "one")])
        change = ("diff --git a/a.txt b/a.txt\n--- a/a.txt\n+++ b/a.txt\n@@ -1,3 +1,3 @@\n one\n-two\n+zwei\n"
                  " three\n")
        proven_ticket(top, 20, change, [("a.txt", "zwei")], extra="DEPENDS = %r" % (depends,))
        names, bad = proven(base, tmp, top)
        if depends:
            case("a declared dependency may fail with the skipped ticket", not bad, bad)
        else:
            case("an undeclared one is reported", len(bad) == 1 and "item 1 skipped" in bad[0], bad)

    top = os.path.join(tmp, "p-lost")
    proven_ticket(top, 10, new_file("a.txt", "one", "two", "three"), [("a.txt", "one")])
    proven_ticket(top, 20, change, [("CHANGELOG.md", "Changelog")])  # its test passes with or without its patch
    names, bad = proven(base, tmp, top, only=["T010", "T020"])
    case("a later patch that no longer applies without a ticket is reported, whatever its tests say",
         any("item 1 skipped" in b and '"do not apply without it": [2]' in b for b in bad), bad)

    top = os.path.join(tmp, "p-records")
    counts = "ANSWER = {'fields': ('n',), 'expect': lambda facts: {'n': len(facts['deploys'])}}"
    fixture(top, 10, extra=counts)
    fixture(top, 20, extra="WORLD = {'deploys': [{'service': 'ledger-service', 'env': 'prod', 'version': '9', "
                           "'id': 'D-1', 'at': 'z', 'commit': 'a', 'by': 'x', 'notes': []}]}")
    loaded = framework.load(top)
    known = score.facts(SEED)
    before = score.expected_of(loaded[0], known, loaded)["n"]
    case("an answer is read from the records as they are at its own ticket, not from later ones",
         before == len(known["deploys"]) and score.known_at(known, loaded, 2)["deploys"][-1]["id"] == "D-1", before)


EVIDENCE = """import datetime as dt

import logs
from rng import Stream

COMMITS = [("ledger-service", "2026-03-04T12:00", "Noor Haddou", "batch: a planted change", [
    ("config/base.json", '"batch.day_of_month": 1', '"batch.day_of_month": 1,\\n  "batch.planted": true')])]


def lines(context, env, day):
    if env != "prod" or day not in (dt.date(2026, 3, 10), dt.date(2026, 3, 27)):
        return []
    mark = Stream(context.seed, "planted", day.isoformat()).between(100000, 999999)
    return [(logs.day_start(day) + 3600000, "ledger-service", "lg-1", "INFO", "batch", "planted mark=%d" % mark)]
"""


def evidence_cases(tmp, base):
    """A ticket may come with history and log lines of its own, in evidence/ next to the tickets."""
    top = os.path.join(tmp, "ev", "tickets")
    fixture(top, 10)
    fixture(top, 11)
    folder = os.path.join(tmp, "ev", "evidence")
    os.makedirs(folder)
    with open(os.path.join(folder, "T011.py"), "w") as handle:
        handle.write(EVIDENCE)

    def day(run, date):
        path = os.path.join(run, "world", ".data", "logs", "prod", "ledger-service", "lg-1", date + ".log")
        if not os.path.exists(path):
            return None
        with open(path, encoding="utf-8") as handle:
            return handle.read()

    def marks(text):
        return [line.split("planted ")[1] for line in (text or "").split("\n") if "planted " in line]

    def head(world_dir):
        return subprocess.run(["git", "-C", os.path.join(world_dir, "ledger-service"), "log", "--format=%H %as %s"],
                              capture_output=True, text=True, env=make_run.git_env(tmp), timeout=60).stdout

    run, again, other = (os.path.join(tmp, "ev-%d" % n) for n in (1, 2, 3))
    make_run.make(run, SEED, tickets=top)
    make_run.make(again, SEED, tickets=top)
    make_run.make(other, SEED + 1, tickets=top)
    history = head(os.path.join(run, "world"))
    case("a commit of an evidence file is in the history, at its date",
         any("2026-03-04 batch: a planted change" in line for line in history.split("\n")), history[:300])
    early = marks(day(run, "2026-03-10"))
    case("its log lines of the first two weeks are there from the start", len(early) == 1, early)
    case("those of a later week are not", day(run, "2026-03-27") is None)
    work(run, "next")
    work(run, "next")
    work(again, "next")
    work(again, "next")
    late = marks(day(run, "2026-03-27"))
    case("and come with the hand-out that starts that week", len(late) == 1, late)
    case("planted lines are removed with their day, like any other", day(run, "2026-03-10") is None)
    case("the same seed gives the same history and lines", head(os.path.join(again, "world")) == history
         and marks(day(again, "2026-03-27")) == late)
    case("another seed gives other lines", marks(day(other, "2026-03-10")) != early, early)
    bare = os.path.join(tmp, "ev-bare", "tickets")
    fixture(bare, 10)
    os.makedirs(os.path.join(tmp, "ev-bare", "evidence"))
    plain = os.path.join(tmp, "ev-plain")
    make_run.build_world(plain, SEED, tickets=bare)
    alone = os.path.join(tmp, "ev-alone")  # incident a by itself, which the long world is built on
    make_run.generate.generate(alone, SEED, ("a",))

    def bytes_of(world_dir, date, host="lg-1", service="ledger-service"):
        with open(os.path.join(world_dir, ".data", "logs", "prod", service, host, date + ".log"), "rb") as handle:
            return handle.read()

    case("without evidence files the world is what it was", head(plain) == head(alone) and all(
        bytes_of(plain, d) == bytes_of(alone, d) for d in ("2026-03-10", "2026-03-20")))
    shift_cases(tmp, plain, bytes_of)
    for label, name, text, what in (
            ("a line for a host that is not there is refused", "T011.py", EVIDENCE.replace('"lg-1"', '"lg-9"'), "lg-9"),
            ("a line outside its day is refused", "T011.py", EVIDENCE.replace("+ 3600000", "- 1"), "day"),
            ("an evidence file not named after a ticket id is refused", "t11.py", EVIDENCE, "t11.py")):
        bad = os.path.join(tmp, "ev-bad-%d" % len(results))
        os.makedirs(bad)
        with open(os.path.join(bad, name), "w") as handle:
            handle.write(text)
        try:
            make_run.long_world.use(bad)
            make_run.long_world.module.log_lines(types.SimpleNamespace(seed=SEED), "prod", dt.date(2026, 3, 10))
            case(label, False, "it was taken")
        except ValueError as exc:
            case(label, what in str(exc), exc)
    make_run.long_world.use()


def shift_cases(tmp, plain, bytes_of):
    """An evidence file may set the clock of one host ahead: the lines it has are stamped later, nothing else moves."""
    top = os.path.join(tmp, "sh", "tickets")
    fixture(top, 10)
    os.makedirs(os.path.join(tmp, "sh", "evidence"))
    with open(os.path.join(tmp, "sh", "evidence", "T010.py"), "w") as handle:
        handle.write("SHIFTS = [('prod', 'wk-2', '2026-03-12', '2026-03-13', 90)]\n")
    run = os.path.join(tmp, "sh-world")
    make_run.build_world(run, SEED, tickets=top)

    def lines(world_dir, date, host):
        found = []
        for line in bytes_of(world_dir, date, host, "settlement-worker").decode().splitlines():
            stamp, rest = line.split(" ", 1)
            moment = dt.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%S.%fZ")
            found.append((round((moment - dt.datetime.fromisoformat(date)).total_seconds() * 1000), rest))
        return found

    before, after = lines(plain, "2026-03-12", "wk-2"), lines(run, "2026-03-12", "wk-2")
    last = 86400000 - 1
    case("a shift stamps every line of that host later", len(before) > 100
         and [ms for ms, _ in after] == sorted(min(ms + 90000, last) for ms, _ in before), after[:3])
    case("and leaves what the lines say", sorted(r.split(" lid=")[0] + r.split(": ", 1)[1] for _, r in after)
         == sorted(r.split(" lid=")[0] + r.split(": ", 1)[1] for _, r in before))
    case("no line leaves its day", all(0 <= ms <= last for ms, _ in after))
    case("the other host and the days outside the shift are as they were", all(
        bytes_of(plain, d, h, "settlement-worker") == bytes_of(run, d, h, "settlement-worker")
        for d, h in (("2026-03-12", "wk-1"), ("2026-03-11", "wk-2"), ("2026-03-14", "wk-2"))))
    for label, text, what in (
            ("a shift of a host that is not there is refused", "('prod', 'wk-9', '2026-03-12', '2026-03-13', 90)",
             "wk-9"),
            ("a shift that ends before it starts is refused", "('prod', 'wk-2', '2026-03-13', '2026-03-12', 90)",
             "ends")):
        bad = os.path.join(tmp, "sh-bad-%d" % len(results))
        os.makedirs(bad)
        with open(os.path.join(bad, "T010.py"), "w") as handle:
            handle.write("SHIFTS = [%s]\n" % text)
        try:
            make_run.long_world.use(bad)
            case(label, False, "it was taken")
        except ValueError as exc:
            case(label, what in str(exc), exc)
    make_run.long_world.use()


# an INSERT that fills a row by position: a later ticket that adds a column would fail this ticket's test
BY_POSITION = re.compile(r"INSERT(?:\s+OR\s+\w+)?\s+INTO\s+\w+[\s\"']*(?:VALUES|SELECT)\b", re.IGNORECASE)


def hidden_cases():
    case("an INSERT without column names is seen, also one split over two strings",
         all(BY_POSITION.search(x) for x in ("INSERT INTO a VALUES (1)", 'insert or replace into a "\n    "values (1)'))
         and not BY_POSITION.search("INSERT INTO a (b, c) VALUES (1, 2)"))
    found = []
    files = [os.path.join(HERE, "helpers.py")]
    files += [f for f in every_file(framework.TICKETS) if os.sep + "hidden" + os.sep in f and f.endswith(".py")]
    for path in files:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        found += ["%s:%d" % (os.path.relpath(path, HERE), text.count("\n", 0, m.start()) + 1)
                  for m in BY_POSITION.finditer(text)]
    case("no hidden test or helper inserts a row without naming the columns", not found, ", ".join(sorted(found)))


def rebase_cases(tmp, base):
    top = os.path.join(tmp, "r")
    proven_ticket(top, 10, new_file("a.txt", "one", "two", "three", "four", "five"), [("a.txt", "one")])
    # written against a.txt as it was before a later batch put lines on top: the numbers and the outer context are off
    shifted = ("diff --git a/a.txt b/a.txt\n--- a/a.txt\n+++ b/a.txt\n@@ -7,3 +7,3 @@\n other\n three\n-four\n"
               "+vier\n five\n")
    proven_ticket(top, 20, shifted, [("a.txt", "vier")], wrong=shifted.replace("+vier", "+view"))
    gone = "diff --git a/a.txt b/a.txt\n--- a/a.txt\n+++ b/a.txt\n@@ -1,2 +1,2 @@\n-uno\n+eins\n dos\n"
    proven_ticket(top, 30, gone, [("a.txt", "eins")])
    proven_ticket(top, 40, new_file("d.txt", "dee"), [("d.txt", "other")])
    patch = os.path.join(top, "T020-fixture", "reference", "ledger-service.patch")
    lines = []
    found = author.rebase(top, seed=SEED, base=base, first="T020", say=lines.append)
    with open(patch) as handle:
        saved = handle.read()
    with open(os.path.join(top, "T020-fixture", "wrong", "bad", "ledger-service.patch")) as handle:
        wrong = handle.read()
    case("rebase saves the patches that apply, against the tickets before them",
         "@@ -7" not in saved and "+vier" in saved and "@@ -7" not in wrong and "+view" in wrong, saved + wrong)
    case("and reports a patch that no longer applies", any("T030" in f and "apply" in f for f in found), found)
    case("and leaves that patch as it was", open(os.path.join(top, "T030-fixture", "reference",
                                                              "ledger-service.patch")).read() == gone)
    case("and reports a ticket whose tests fail", any("T040" in f and "test_f_has" in f for f in found), found)
    case("and nothing about the one that is fine", not any("T020" in f for f in found), found)
    case("tickets before the range are not rewritten or reported", not any("T010" in f for f in found), found)


def main():
    tmp = tempfile.mkdtemp(prefix="long-test.")
    try:
        # as on Linux, where git guesses no identity: a commit of a test that names none fails on every system
        with open(os.path.join(tmp, ".gitconfig"), "w") as handle:
            handle.write("[user]\nuseConfigOnly = true\n")
        framework_cases(tmp)
        hidden_cases()
        change_cases(tmp)
        base = os.path.join(tmp, "base")
        make_run.build_world(base, SEED)
        queue_cases(tmp, base)
        world_cases(tmp, base)
        long_world_cases(tmp, base)
        clock_cases(tmp, base)
        retired_cases(tmp, base)
        status_cases(tmp, base)
        late_fix_cases(tmp, base)
        scorer_cases(tmp, base)
        author_cases(tmp, base)
        validator_cases(tmp, base)
        evidence_cases(tmp, base)
        rebase_cases(tmp, base)
        # CI proves this fixed sample only; validate_long.py with no range proves every ticket (CONTRIBUTING.md)
        validate_long.validate(base, SEED, tmp, case, last="T010", cache=None, jobs=4)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d cases, %d failed" % (len(results), results.count(False)))
    return 1 if results.count(False) else 0


if __name__ == "__main__":
    sys.exit(main())
