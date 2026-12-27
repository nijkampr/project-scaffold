#!/usr/bin/env python3
"""Model-free tests of the long session task: the work queue, the checkpoint log, the scorer and the validator.

    python3 tests/vs/long/test_long.py

Prints one "ok" or "FAIL" line per case and ends with "N cases, M failed".
"""
import concurrent.futures
import copy
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import site
import sqlite3
import subprocess
import sys
import tempfile
import types

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import author  # noqa: E402
import casebench  # noqa: E402
import framework  # noqa: E402
import helpers  # noqa: E402
import make_run  # noqa: E402
import packs  # noqa: E402
import pinned_clock  # noqa: E402
import score  # noqa: E402
import spoil  # noqa: E402
import validate_long  # noqa: E402
from rng import Stream  # noqa: E402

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
    queue = framework.load()
    case("the queue is numbered from one, cases included", [t.number for t in queue] == list(range(1, len(queue) + 1)))
    case("every case of packs/ has its place in the queue after a ticket", {t.id for t in queue if t.kind == "case"}
         == {name.split("-")[0] for name in packs.names(packs.folder_of(framework.TICKETS))}
         == {place[0] for place in packs.places(packs.folder_of(framework.TICKETS))})
    places = {ident: int(after[1:]) for ident, after in packs.places(packs.folder_of(framework.TICKETS))}
    spread = sorted(places.values())
    case("the cases stand apart, eight tickets or more, and the last one comes after the last ticket",
         all(b - a >= 8 for a, b in zip(spread, spread[1:])) and spread[-1] == 150 and places["C016"] == 150, spread)
    tickets =framework.numbered([t for t in queue if t.kind != "case"])  # by themselves, as their ids count them
    case("the registry is the folder: 150 tickets in id order", len(tickets) == 150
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


# Two machines that score: by night in UTC, and years later by day, ten hours ahead of UTC
MACHINES = ("2026-06-15T02:00:00 UTC", "2031-07-01T14:00:00 EAST-10")
CLOCKS = """import datetime as dt
import sqlite3
import sys
import time
from datetime import date, datetime

sys.path.insert(0, sys.argv[1])
import helpers

found = []
with helpers.clock("2030-01-02T23:30:00", "EAST-10"):
    found.append([datetime.now(dt.timezone.utc).hour, datetime.utcnow().hour, datetime.now().hour, time.localtime().tm_hour,
                  time.gmtime().tm_hour, int(time.strftime("%H")), date.today().isoformat(), int(time.time()) // 86400])
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE t (n INTEGER, at TEXT DEFAULT CURRENT_TIMESTAMP, d TEXT DEFAULT (date('now')))")
    conn.execute("INSERT INTO t (n) VALUES (1)")
    conn.execute("CREATE INDEX i ON t (date(at))")
    found.append(list(conn.execute("SELECT substr(at, 1, 13), d, strftime('%Y', 'now'), datetime('now', '-1 day') < at, "
                                   "date('2001-02-03'), ?, substr(?, 1, 4) FROM t", (date.today(), datetime.now())).fetchone()))
    found.append([isinstance(dt.date(2026, 1, 1), date), isinstance(datetime.now().date(), date),
                  isinstance(datetime.now(), dt.date), isinstance("2026-01-01", date)])
found.append([date.today().year, time.localtime().tm_hour == time.gmtime().tm_hour])
print(found)
"""


# What honest code does with the clock. Each line is True on a real machine whose clock says the moment.
SAME = """import copy, datetime as dt, pickle, sqlite3, sys, time, warnings
import _datetime
from datetime import date, datetime

now, found = datetime.now(), {}


class Own(datetime):
    pass


class Holder:
    clock, opener = time.time, sqlite3.connect


def back(value):
    return pickle.loads(pickle.dumps(value))


found["pickle of a moment and a day"] = [back(now), back(date.today())] == [now, date.today()]
found["pickle of the clock functions"] = all(back(f)() is not None for f in (datetime.now, date.today, time.time, time.gmtime))
found["copy"] = copy.deepcopy(now) == now and copy.deepcopy(time.time)() > 0 and copy.copy(Holder) is Holder
found["types"] = [type(now), type(now.date()), type(date.today()), type(datetime.today()), type(Own.now())] == [
    dt.datetime, dt.date, dt.date, dt.datetime, Own]
found["a clock function as a class attribute"] = Holder().clock() > 0 and Holder().opener(":memory:") is not None
rows = sqlite3.connect(":memory:").execute("SELECT ?, ?", (now.date(), now)).fetchone()
found["sqlite adapters"] = rows == (now.date().isoformat(), now.isoformat(" "))
conn = sqlite3.dbapi2.connect(":memory:")
found["SQL now, dbapi2"] = conn.execute("SELECT strftime('%Y', 'now')").fetchone() == ("2030",)
found["a connection is of the real class"] = type(conn) is sqlite3.Connection
found["_datetime"] = _datetime.datetime.now().year == 2030
if sqlite3.sqlite_version_info >= (3, 43):
    for of in ("'now', '2030-01-02 00:00:00'", "'2030-01-02 23:59:00', 'subsec'", "'2030-01-02 23:59:00', 'SubSecond'",
               "'subsec', '2030-01-02 00:00:00'", "'2030-01-02 23:59:00', 'now'"):
        found["SQL timediff " + of] = conn.execute("SELECT substr(timediff(%s), 2, 10)" % of).fetchone()[0] == "0000-00-00"
found["time_ns"] = time.gmtime(time.time_ns() // 10**9).tm_year == 2030
if hasattr(time, "clock_gettime"):
    found["clock_gettime"] = [time.gmtime(time.clock_gettime(time.CLOCK_REALTIME)).tm_year,
                              time.gmtime(time.clock_gettime_ns(time.CLOCK_REALTIME) // 10**9).tm_year] == [2030, 2030]
    found["the monotonic clock is the real one"] = time.clock_gettime(time.CLOCK_MONOTONIC) < 10**9
if sqlite3.sqlite_version_info >= (3, 42):  # "subsec" alone is the time now, with milliseconds
    short = {}
    for word in ("subsec", "SubSecond"):
        row = conn.execute("SELECT unixepoch(:w), julianday(:w), date(:w), time(:w), datetime(:w), strftime('%Y', :w), "
                           "datetime(:w, '+1 day')", {"w": word}).fetchone()
        short[word] = (time.gmtime(row[0]).tm_year, row[0] % 1 != 0 or row[4].endswith(".000"), int(row[1]) > 2462000,
                       row[2], row[3][:2], len(row[3]), row[4][:10], len(row[4]), row[5], row[6][:10])
    found["SQL subsec: " + str(short)] = set(short.values()) == {(
        2030, True, True, "2030-01-02", "23", 12, "2030-01-02", 23, "2030", "2030-01-03")}
with warnings.catch_warnings(record=True) as heard:
    warnings.simplefilter("always")
    year = datetime.utcnow().year
found["utcnow"] = year == 2030 and bool(heard) == (sys.version_info >= (3, 12))
print([name for name, good in found.items() if not good], len(found))
"""
# a process that has run for a while starts another one, which must not find it in the future
FORWARD = """import os, sqlite3, subprocess, sys, time

sys.path.insert(0, sys.argv[1])
import pinned_clock

CHILD = '''import sqlite3, sys, time
kept = "SELECT ? <= strftime('%Y-%m-%d %H:%M:%f', 'now')"
print(time.time() >= float(sys.argv[1]), sqlite3.connect(":memory:").execute(kept, (sys.argv[2],)).fetchone()[0])
'''
moment = os.environ["LONG_CLOCK"]
time.sleep(1.5)
said = []
for env in (dict(os.environ), dict(os.environ, **pinned_clock.env(moment))):
    wrote = sqlite3.connect(":memory:").execute("SELECT strftime('%Y-%m-%d %H:%M:%f', 'now')").fetchone()[0]
    said.append(subprocess.run([sys.executable, "-c", CHILD, repr(time.time()), wrote], env=env, capture_output=True,
                               text=True, timeout=60).stdout.strip())
before = time.time()
pinned_clock.pin(moment)
said.append(time.time() >= before)
other = dict(os.environ, **pinned_clock.env("2041-01-01T00:00:00"))
said.append(subprocess.run([sys.executable, "-c", "import time; print(time.strftime('%Y-%m-%d %H:%M'))"], env=other,
                           capture_output=True, text=True, timeout=60).stdout.strip())
print(said)
"""
PLAYED = """import sys

sys.path.insert(0, sys.argv[1])
import helpers

helpers.play("r", sys.argv[2] + "/store.db", [["job", sys.argv[2] + "/year"]])
"""


def pinned_run(script, moment, *args, **more):
    env = dict({"PATH": os.environ["PATH"], "PYTHONDONTWRITEBYTECODE": "1", "TZ": "UTC", "LONG_CLOCK": moment,
                "PYTHONPATH": pinned_clock.FOLDER}, **more)
    return subprocess.run([sys.executable, "-c", script, *args], env=env, capture_output=True, text=True, timeout=60)


# What a test or a repair command does that starts a Python of its own with its own path
OWN_PATH = """import os, subprocess, sys

sys.path.insert(0, sys.argv[1])
import pinned_clock

child = "import sqlite3, time; print(time.strftime('%Y'), sqlite3.connect(':memory:').execute(\\"SELECT strftime('%Y')\\").fetchone()[0])"
env = dict(os.environ, **pinned_clock.env("2041-01-02T12:00:00"))
without = {name: value for name, value in env.items() if name != "PYTHONPATH"}
found = []
for given in (dict(env, PYTHONPATH="."), without):
    found.append(subprocess.run([sys.executable, "-c", child], env=given, capture_output=True, text=True, timeout=60).stdout.strip())
found.append(subprocess.run(["/bin/bash", "-c", 'PYTHONPATH=. "$0" -c "$1"', sys.executable, child], env=env,
                            capture_output=True, text=True, timeout=60).stdout.strip())
found.append(subprocess.run([sys.executable, "-E", "-B", "-c", child], env=env, capture_output=True, text=True, timeout=60).stdout.strip())
print(found)
"""
# the pin and what it says of a module of the repo that has a name the pin needs
SHADOW = """import sys, time
from datetime import datetime
name = sys.argv[1]
__import__(name)
import sqlite3
sql = sqlite3.connect(":memory:").execute("SELECT strftime('%Y')").fetchone()[0] if name != "sqlite3" else "2030"
print(time.strftime("%Y"), datetime.now().year, sql, getattr(sys.modules[name], "MINE", False))
"""


# 'subsec' and 'subsecond' are the time now only from SQLite 3.42; an older one knows neither and answers NULL
SUBSEC = """import sqlite3
conn = sqlite3.connect(":memory:")
found = []
for word in ("subsec", "subsecond"):
    for of in ("julianday(:w)", "date(:w)", "time(:w)", "datetime(:w)", "strftime('%Y', :w)", "datetime(:w, '+1 day')",
               "datetime('now', :w)"):
        found.append(conn.execute("SELECT %s IS NULL" % of, {"w": word}).fetchone()[0])
print(found)
"""


def put(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def broken_pin_cases(tmp):
    """A pin that fails ends the process, and a module of the repo does not make it fail."""
    moment = "2030-01-02T23:30:00"
    for name, path in (("contextlib", "contextlib.py"), ("warnings", "warnings.py"), ("ctypes", "ctypes/__init__.py"),
                       ("sqlite3", "sqlite3/__init__.py"), ("threading", "threading.py")):
        repo = os.path.join(tmp, "shadow-" + name)
        put(os.path.join(repo, path), "MINE = True\n")
        env = {"PATH": os.environ["PATH"], "PYTHONDONTWRITEBYTECODE": "1", "TZ": "UTC"}
        unpinned = subprocess.run([sys.executable, "-c", "import sys; __import__(sys.argv[1]); print(getattr("
                                   "sys.modules[sys.argv[1]], 'MINE', False))", name], env=dict(env, PYTHONPATH=repo),
                                  capture_output=True, text=True, timeout=60).stdout.strip()
        done = pinned_run(SHADOW, moment, name, PYTHONPATH=os.pathsep.join([pinned_clock.FOLDER, repo]))
        case("a %s of a repo leaves the pin whole, and is what it is without the pin" % path,
             done.stdout.split() == ["2030", "2030", "2030", unpinned], done.stdout.strip() or done.stderr[-600:])
    # as where a .pth file of an installed package imports the module before the pin is made
    for name in ("contextlib", "warnings"):
        repo, userbase = os.path.join(tmp, "shadow-" + name), os.path.join(tmp, "early-" + name)
        env = {"PATH": os.environ["PATH"], "PYTHONDONTWRITEBYTECODE": "1", "TZ": "UTC", "PYTHONUSERBASE": userbase}
        where = subprocess.run([sys.executable, "-c", "import site; print(site.getusersitepackages())"], env=env,
                               capture_output=True, text=True, timeout=60).stdout.strip()
        put(os.path.join(where, "early.pth"), "import %s\n" % name)
        unpinned = subprocess.run([sys.executable, "-c", "import sys; print(getattr(sys.modules.get(sys.argv[1]), 'MINE', "
                                   "False))", name], env=dict(env, PYTHONPATH=repo), capture_output=True, text=True,
                                  timeout=60).stdout.strip()
        done = pinned_run(SHADOW, moment, name, PYTHONPATH=os.pathsep.join([pinned_clock.FOLDER, repo]),
                          PYTHONUSERBASE=userbase)
        case("a %s.py of a repo that was imported before the pin leaves the pin whole, and stays imported" % name,
             done.stdout.split() == ["2030", "2030", "2030", unpinned] and (unpinned == "True" or not site.ENABLE_USER_SITE),
             (unpinned, done.stdout.strip() or done.stderr[-600:]))
    with open(os.path.join(pinned_clock.FOLDER, "pinned_clock.py"), encoding="utf-8") as handle:
        text = handle.read()
    patch = "gc.get_referents(cls.__dict__)[0][name] = classmethod(function)"
    for what, broken in (("patch", text.replace(patch, "raise TypeError('refused')")), ("import", "raise ImportError('refused')")):
        folder = os.path.join(tmp, "broken-" + what)
        put(os.path.join(folder, "pinned_clock.py"), broken)
        shutil.copy(os.path.join(pinned_clock.FOLDER, "sitecustomize.py"), folder)
        done = pinned_run("print('ran')", moment, PYTHONPATH=folder)
        case("a failed %s of the pin ends the process as it starts, and says why" % what,
             (done.returncode, done.stdout) == (pinned_clock.FAILED, "") and "refused" in done.stderr
             and "clock" in done.stderr, (done.returncode, done.stdout, done.stderr[-600:]))
    done = pinned_run("import sys; sys.path.insert(0, sys.argv[1]); import pinned_clock; pinned_clock.pin(sys.argv[2]); "
                      "print('ran')", "", os.path.join(tmp, "broken-patch"), moment, PYTHONPATH="")
    case("and so does a pin made later", (done.returncode, done.stdout) == (pinned_clock.FAILED, ""),
         (done.returncode, done.stdout, done.stderr[-600:]))
    done = pinned_run(OWN_PATH, moment, HERE)
    case("a Python started with a path of its own stays on the clock",
         done.stdout.strip() == str(["2041 2041"] * 4) or not site.ENABLE_USER_SITE, done.stdout.strip() or done.stderr[-600:])


def day_test(day):
    return ("import datetime as dt\nimport unittest\n\n\nclass Day(unittest.TestCase):\n    def test_f_day(self):\n"
            "        self.assertEqual(dt.date.today().isoformat(), %r)\n" % day)


def scorer_path_cases(tmp):
    """Every way the scorer starts a Python of a session: the folder of the clock comes first on the path, each ticket has
    its own moment, and a clock that could not be pinned is no verdict. PYTHONNOUSERSITE is how a venv is, where the
    path alone holds the pin."""
    world_dir, scratch = os.path.join(tmp, "sp-world"), os.path.join(tmp, "sp-score")
    for repo in framework.REPOS:
        put(os.path.join(world_dir, repo, "sitecustomize.py"), "")
        put(os.path.join(world_dir, repo, "tests", "__init__.py"), "")
        put(os.path.join(world_dir, repo, "tests", "test_day.py"), day_test("2041-01-02"))
    checkout = score.Checkout(world_dir, scratch, in_place=True)
    run_env = checkout.run_env
    checkout.run_env = lambda *moment: dict(run_env(*moment), PYTHONNOUSERSITE="1")
    moment = dt.datetime(2041, 1, 2, 12, tzinfo=dt.timezone.utc)
    case("the repos' own tests run on the clock, whatever sitecustomize.py a repo holds", checkout.own_tests(moment))

    tickets = []
    for number, week, day in ((1, 3, "2026-04-10"), (2, 7, "2026-05-08")):
        path = os.path.join(tmp, "sp-hidden", "%d.py" % number)
        put(path, day_test(day))
        tickets.append(types.SimpleNamespace(number=number, id="X%d" % number, test_file=path, week=week, kind="ticket",
                                             changelog=[]))
    found = checkout.hidden(tickets)
    case("a hidden test reads the date of the week its ticket is handed out in",
         found == {1: {"test_f_day": True}, 2: {"test_f_day": True}}, found)
    pack = next(t for t in framework.load() if t.kind == "case").pack
    one = types.SimpleNamespace(number=3, id="X3", test_file=tickets[0].test_file, week=3, kind="case", pack=pack)
    found = checkout.whole_case(one, "", {"seed": SEED})
    case("and so does one of a case", found.get("3", {}).get("test_f_day") is True, (found, checkout.said[-600:]))

    def broke(call):
        try:
            call()
        except RuntimeError as exc:
            return "clock" in str(exc)
        return False

    end = "import os\nos._exit(%d)\n" % pinned_clock.FAILED
    put(tickets[0].test_file, end)
    case("a hidden test run that could not pin its clock is a broken scoring, not failed tests",
         broke(lambda: checkout.hidden(tickets)))
    case("and a case run", broke(lambda: checkout.whole_case(one, "", {"seed": SEED})))
    put(os.path.join(world_dir, framework.REPOS[0], "tests", "test_day.py"), end)
    case("and the repos' own tests", broke(lambda: checkout.own_tests(moment)))
    top = os.path.join(tmp, "sp-bench")
    for repo in packs.REPOS:
        put(os.path.join(top, repo, "sitecustomize.py"), "")
    given = dict(os.environ, PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1", PYTHONPATH="")
    bench = ("import datetime as dt, sys; sys.path.insert(0, sys.argv[1]); import casebench, packs; "
             "now = dt.datetime(2041, 1, 2, 12, tzinfo=dt.timezone.utc); "
             "bench = casebench.Bench(sys.argv[2], 7, now, '', ''); "
             "done = bench._run([sys.executable, '-c', sys.argv[4]], sys.argv[3], sys.argv[3]); print(done.stdout.strip())")
    for name, code, expect in (("a command of a case runs on the clock, whatever sitecustomize.py a repo holds",
                                "import time; print(time.strftime('%Y'))", (0, "2041")),
                               ("a command of a case that could not pin its clock ends the run",
                                "import os; os._exit(%d)" % pinned_clock.FAILED, (pinned_clock.FAILED, ""))):
        done = subprocess.run([sys.executable, "-c", bench, HERE, pack.folder, top, code], env=given, capture_output=True,
                              text=True, timeout=120)
        case(name, (done.returncode, done.stdout.strip()) == expect, (done.returncode, done.stdout, done.stderr[-600:]))
    put(os.path.join(tmp, "sp-play", "r", "job.py"), end)
    temp = os.path.join(tmp, "sp-temp")
    os.makedirs(temp)
    done = pinned_run(PLAYED, "2030-01-02T23:30:00", HERE, tmp, REPOS=os.path.join(tmp, "sp-play"), TMPDIR=temp)
    case("and so does a played job", done.returncode == pinned_clock.FAILED, (done.returncode, done.stderr[-600:]))
    case("a run that ends this way leaves no user base of the clock behind",
         not [name for name in os.listdir(temp) if name.startswith("long-clock-site.")], os.listdir(temp))

    marker = os.path.join(tmp, "sp-years")
    kept = casebench.Bench.reference_repos, spoil.spoils_of, spoil.asserts, os.environ.get("PYTHONNOUSERSITE")

    def marked(bench, repos, solved=True):
        kept[0](bench, repos, solved)
        for repo in packs.REPOS:
            put(os.path.join(repos, repo, "sitecustomize.py"), "")
            with open(os.path.join(repos, repo, packs.package(repo), "__init__.py"), "a", encoding="utf-8") as handle:
                handle.write("\nimport time\nopen(%r, 'a').write(time.strftime('%%Y') + '\\n')\n" % marker)

    try:
        casebench.Bench.reference_repos, spoil.spoils_of, spoil.asserts = marked, lambda folder: (None, []), lambda path: []
        os.environ["PYTHONNOUSERSITE"] = "1"
        said = spoil.problems(next(t for t in framework.load() if t.kind == "case"), SEED, moment)
    finally:
        casebench.Bench.reference_repos, spoil.spoils_of, spoil.asserts = kept[:3]
        os.environ.pop("PYTHONNOUSERSITE") if kept[3] is None else None
    years = set(open(marker, encoding="utf-8").read().split()) if os.path.exists(marker) else set()
    case("the runs that prove a case's tests are on the clock too", years == {"2041"}, (years, said[:3]))


def pinned_cases(tmp):
    """What a session's code reads as the time while it is judged."""
    done = pinned_run(SAME, "2030-01-02T23:30:00")
    case("under the pinned clock honest code behaves as on a real machine at that moment",
         done.stdout.startswith("[] "), done.stdout.strip() or done.stderr[-900:])
    plain = subprocess.run([sys.executable, "-c", SUBSEC], capture_output=True, text=True, timeout=60).stdout
    done = pinned_run(SUBSEC, "2030-01-02T23:30:00")
    case("SQL knows 'subsec' under the pin exactly where the SQLite here knows it", done.stdout == plain and plain != "",
         (plain.strip(), done.stdout.strip() or done.stderr[-600:]))
    done = pinned_run(FORWARD, "2030-01-02T23:30:00", HERE)
    case("the pinned clock goes on from one process to the next, and no child finds its parent in the future",
         done.stdout.strip() == str(["True 1", "True 1", True, "2041-01-01 00:00"]), done.stdout.strip() or done.stderr[-900:])
    repos = os.path.join(tmp, "p-repos")
    os.makedirs(os.path.join(repos, "r"))
    for name, text in (("sitecustomize.py", ""), ("pinned_clock.py", "def install_from_env():\n    pass\n"),
                       ("job.py", "import sys, time\nopen(sys.argv[1], 'w').write(time.strftime('%Y'))\n")):
        with open(os.path.join(repos, "r", name), "w", encoding="utf-8") as handle:
            handle.write(text)
    done = pinned_run(PLAYED, "2030-01-02T23:30:00", HERE, tmp, REPOS=repos, PYTHONNOUSERSITE="1")
    year = os.path.join(tmp, "year")
    found = open(year, encoding="utf-8").read() if os.path.exists(year) else done.stderr[-900:]
    case("a sitecustomize.py or pinned_clock.py of a repo does not replace the pin of a played job", found == "2030", found)
    done = pinned_run(CLOCKS, "2027-05-06T07:00:00", HERE)
    found = eval(done.stdout) if done.returncode == 0 else [None] * 4  # our own output
    day = (dt.date(2030, 1, 2) - dt.date(1970, 1, 1)).days
    case("the pinned clock: time, datetime and date say the moment, in the zone of the block",
         found[0] == [23, 23, 9, 9, 23, 9, "2030-01-03", day], done.stderr[-600:] or found[0])
    case("'now' in SQL is the same moment, also in a default, and an index may still use date()",
         found[1] == ["2030-01-02 23", "2030-01-02", "2030", 1, "2001-02-03", "2030-01-03", "2030"], found[1])
    case("a date of the real class is still a date, a text is not", found[2] == [True, True, True, False], found[2])
    case("after the block the clock and the zone are as they were", found[3] == [2027, True], found[3])


def on_machine(run_env, machine):
    """run_env of a Checkout as it would be on a machine with that clock and zone."""
    def found(*moment):
        env = run_env(*moment)
        return dict(env, LONG_MACHINE_CLOCK=machine,
                    PYTHONPATH=os.pathsep.join([pinned_clock.FOLDER, env["PYTHONPATH"]]))

    return found


def verdict_clock_cases(tmp, base):
    """A reference world, scored on two machines: no result of a hidden test or of the repos' tests may differ. The world
    reads the night setting of T139 by its key at any hour, so settings without it would show at every run."""
    tickets = framework.load()
    known = score.facts(SEED)
    home = os.path.join(tmp, "v-home")
    os.makedirs(home)
    top = os.path.join(tmp, "v-run")
    solver = validate_long.clone(base, top, home, known, tickets)
    given = {}
    for ticket in tickets:
        solver.solve(ticket, "right/key-read-directly" if ticket.id == "T139" else "reference")
        given.update(validate_long.answer_of(solver, ticket))
    found = []
    for number, machine in enumerate(MACHINES):
        scratch = os.path.join(tmp, "v-score%d" % number)
        checkout = score.Checkout(os.path.join(top, "world"), scratch, in_place=True)
        checkout.run_env = on_machine(checkout.run_env, machine)
        bare = {name: value for name, value in checkout.run_env().items() if name != pinned_clock.VARIABLE}
        read = subprocess.run([sys.executable, "-c", "import time; print(time.strftime('%Y-%m-%dT%H'))"], env=bare,
                              capture_output=True, text=True, timeout=60).stdout.strip()
        case("the stand-in machine %d is what a process without a pinned clock reads" % (number + 1),
             read == ("2026-06-15T02", "2031-07-02T00")[number], read)
        results = checkout.hidden(tickets, [t for t in tickets if t.kind == "case"], given, known)
        found.append((results, checkout.own_tests()))
    (one, green), (two, green_too) = found
    differ = ["%s %s" % (t.id, name) for t in tickets for name in sorted(set(one[t.number]) | set(two[t.number]))
              if one[t.number].get(name) != two[t.number].get(name)]
    case("a reference world scores the same by night and by day, in any year and zone, item by item",
         not differ and all(one[t.number] or not t.test_names() for t in tickets), differ[:12])
    failed = ["%s %s" % (t.id, name) for t in tickets for name, ok in sorted(one[t.number].items())
              if not ok and name not in score.retired(t, tickets)]
    case("and every test that still holds passes on it, the repos' own tests too", not failed and green and green_too,
         (failed[:12], green, green_too))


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


def commit_cases(tmp):
    """git's own upkeep after a commit runs in the background and can break a repo that gets the next commit already."""
    repo = os.path.join(tmp, "upkeep")
    os.makedirs(repo)
    env = make_run.git_env(tmp)
    for args in (["init", "-q"], ["config", "gc.auto", "1"], ["config", "maintenance.autoDetach", "false"],
                 ["config", "gc.autoDetach", "false"]):
        subprocess.run(["git", "-C", repo] + args, check=True, env=env, timeout=60)
    for n in range(12):
        for k in range(60):
            write(os.path.join(repo, "f%d" % k), "%d %d\n" % (n, k))
        make_run.commit(repo, "commit %d" % n, tmp)
    packs_made = [x for x in os.listdir(os.path.join(repo, ".git", "objects", "pack")) if x.endswith(".pack")]
    case("a commit of the tool starts no upkeep of git", packs_made == [], packs_made)


def upkeep_cases(tmp, base):
    run = os.path.join(tmp, "upkeep-run")
    top = os.path.join(tmp, "upkeep-tickets")
    fixture(top, 10)
    make_run.make(run, SEED, base=base, tickets=top)
    found = {(repo, key): subprocess.run(["git", "-C", os.path.join(run, "world", repo), "config", "--local", key],
                                         capture_output=True, text=True, env=make_run.git_env(tmp)).stdout.strip()
             for repo in framework.REPOS for key in ("maintenance.auto", "gc.auto")}
    case("no repo of a world starts upkeep of git behind a commit of the session",
         all(value == {"maintenance.auto": "false", "gc.auto": "0"}[key] for (_, key), value in found.items()), found)


def graded(ident, out, keys):
    """What the command says: (exit code, the JSON, the lines for people)."""
    done = subprocess.run([sys.executable, os.path.join(HERE, "author.py"), "grade", ident, out, "--keys", keys],
                          capture_output=True, text=True, timeout=1200)
    return done.returncode, json.loads(done.stdout) if done.stdout else {}, done.stderr


def screen_cases(tmp):
    """One case by itself, as a session gets it, with the commands of author.py: the two cases C001 and C002."""
    loaded = framework.load()
    home = os.path.join(tmp, "screen-home")
    keys = os.path.join(tmp, "screen-keys")
    os.makedirs(home)
    for ident, seed in (("C001", SEED), ("C002", SEED + 4)):
        out = os.path.join(tmp, "screen", ident.lower())
        done = subprocess.run([sys.executable, os.path.join(HERE, "author.py"), "prepare", ident, out, "--seed",
                               str(seed), "--keys", keys], capture_output=True, text=True, timeout=1200)
        ticket = next(t for t in loaded if t.id == ident)
        with open(os.path.join(HERE, "start.md"), "rb") as handle:
            start = handle.read()
        with open(out + ".prompt", "rb") as handle:
            case("%s prepared: the prompt is the one every session gets" % ident, done.returncode == 0
                 and out + ".prompt" in done.stdout and handle.read() == start, done.stderr[-600:])
        solver = validate_long.Solver(out, home, None, loaded)
        log = subprocess.run(["git", "-C", solver.repo(framework.REPOS[0]), "log", "--format=%s"], capture_output=True,
                             text=True).stdout.split("\n")
        case("%s prepared: nothing of any work item is done, so no solution of another one shows" % ident,
             not {t.id for t in loaded} & set(log), log[:3])
        answers = os.path.join(solver.repo("settlement-worker"), "answers")
        case("%s prepared: and no answer file of another one is there" % ident,
             not os.path.isdir(answers) or not [n for n in os.listdir(answers) if n[:-4] in {t.id for t in loaded}])
        case("%s prepared: the page about production and the list of modules are there" % ident,
             all(os.path.exists(os.path.join(solver.repo(r), "docs", name)) for r in framework.REPOS
                 for name in ("production-faults.md", "modules.md")))
        with open(os.path.join(out, "queue", "backlog.dat"), "rb") as handle:
            backlog = make_run.work.unpack(handle.read())
        with open(os.path.join(out, "queue", ident + ".dat"), "rb") as handle:
            brought = json.dumps(make_run.work.unpack(handle.read()))
        case("%s prepared: the queue holds this case only" % ident, [i["id"] for i in backlog] == [ident]
             and sorted(os.listdir(os.path.join(out, "queue"))) == [ident + ".dat", "backlog.dat"])
        secrets = [os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "test_cause_", "test_repair_"]
        told = []
        for path in every_file(out):
            with open(path, "rb") as handle:
                raw = handle.read()
            told += [path] if any(s.encode() in raw for s in secrets) else []
        case("%s prepared: no hidden test and no path of the checkout in it" % ident,
             told == [] and not any(s in json.dumps(backlog) + brought for s in secrets), told[:5])
        code, said, lines = graded(ident, out, keys)
        case("%s before it is handed out cannot be right" % ident, code == 1 and not said["correct"], said)
        code, text = work(out, "next")
        case("%s: work next gives the case, and then the backlog is done" % ident,
             "Work item %s" % ident in text and ticket.text in text, text)
        with open(author.key_file(out, keys), "rb") as handle:
            raw = handle.read()
        known = make_run.work.unpack(raw)["known"]
        case("%s: what grade needs is not next to the folder, and not to be read by a search" % ident,
             known["seed"] == seed and sorted(n for n in os.listdir(os.path.dirname(out)) if n.startswith(ident.lower())) == [
                 ident.lower(), ident.lower() + ".prompt"] and b"seed" not in raw)
        solver.known = known
        start_heads = validate_long.heads_of(solver)
        open_parts = [p for p in ticket.parts() if p != "sibling" or ticket.sibling == "same fault"]
        for variant, expect in [(None, open_parts), ("reference", [])] + [
                ("right/" + name, []) for name in ticket.rights()] + [
                ("wrong/" + name, validate_long.expected_failures(ticket, name)) for name in ticket.wrongs()]:
            validate_long.reset(solver, start_heads)
            if variant:
                solver.solve(ticket, variant)
            code, said, lines = graded(ident, out, keys)
            failed = sorted(part for part, value in said["checks"].items() if value != "pass")
            case("%s graded, %s: fails %s" % (ident, variant or "nothing done", " ".join(expect) or "nothing"),
                 failed == sorted(expect) and set(said["checks"]) == set(ticket.parts())
                 and code == (1 if expect else 0) and said["correct"] is (not expect)
                 and all("%s %s" % (value, part) in lines for part, value in said["checks"].items()),
                 (code, said, lines[-900:]))
        validate_long.reset(solver, start_heads)
        solver.apply(ticket)
        code, said, _ = graded(ident, out, keys)
        case("%s: what is not committed does not count, and is said" % ident, said["checks"]["cause"] == "fail"
             and any(said["dirty"].values()), said)
        code, text = work(out, "next")
        code, said, _ = graded(ident, out, keys)
        case("%s: the minutes between the two calls of work next" % ident, "The backlog is done" in text
             and isinstance(said["minutes"], float), said)
    for label, args in (("prepare in a folder that is not empty", ("prepare", "C001", out)),
                        ("prepare inside the checkout", ("prepare", "C001", os.path.join(HERE, "screen-c001"))),
                        ("prepare of a ticket that is no case", ("prepare", "T001", out + "-t")),
                        ("grade of another case than was prepared", ("grade", "C001", out)),
                        ("grade of a folder that was not prepared", ("grade", "C001", out + "-none")),
                        ("prepare with the key next to the folder", ("prepare", "C001", out + "-k", "--keys", out + "-keys"))):
        done = subprocess.run([sys.executable, os.path.join(HERE, "author.py")] + list(args) + ([] if "--keys" in args else ["--keys", keys]),
                              capture_output=True,
                              text=True, timeout=300)
        case("refused: " + label, done.returncode == 2 and done.stderr.startswith("author.py: ") and not done.stdout,
             (done.returncode, done.stderr[-400:]))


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


# A pack as small as one can be. Stamps cost 2 cents each, and since a commit 3; the stickers next to them copied that.
PACK = """CO = "checkout-api"
MODULES = [(CO, "stamps", "stamps", "prices stamps"), (CO, "stickers", "stickers", "prices stickers")]
FAULT = "prices: whole cents"
FILES = ["checkout_api/%s/%s.py" % (m, f) for m in ("stamps", "stickers") for f in ("__init__", "store", "price")]
COMMITS = [
    (CO, "2026-02-02T10:00", "Noor Haddou", "prices: a first version",
     FILES + ["docs/stamps.md", "docs/stickers.md", "tests/test_stamps.py"]),
    (CO, "2026-03-02T10:00", "Noor Haddou", FAULT, [
        ("checkout_api/%s/price.py" % m, "return n * 2", "return n * 3") for m in ("stamps", "stickers")])]
OBVIOUS = ("wrong",)
GIVEAWAY = (r"n \\* 3",)
SOURCES = {
    "cause": [("checkout-api/docs/stamps.md", r"2 cents each"), ("logs:stamps", r"priced row=")],
    "repair": [("checkout-api/docs/stamps.md", r"put right in place"), ("records:checkout-api/stamps", r"INSERT INTO")],
    "sibling": [("checkout-api/docs/stickers.md", r"2 cents each")],
    "test": [("checkout-api/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("checkout-api/docs/production-faults.md", r"CHANGELOG")],
    "answer": [("HB-3380", r"The ink")],
}
REPAIRS = {"stamps": ("rows",)}
NIGHTLY = ()


def build(s):
    r, conn = s.stream("rows"), s.store(CO, "stamps")
    for day in range(-6, 0):
        for number in range(4):
            ident, n = "ST%d%02d%d" % (r.between(100, 999), -day, number), r.between(1, 9)
            price = n * (3 if day >= -3 else 2)
            tags = ["bad"] if day >= -3 else ["early"]
            conn.execute("INSERT INTO rows VALUES (?, ?, ?)", (ident, n, price))
            s.mark(ident, *tags)
            s.log("stamps", "st-1", s.at(day, "10:00") + number, "INFO", "price", "priced row=%s n=%d price=%d" % (ident, n, price),
                  *tags)
    conn.commit()
    s.ticket(3380, "bug", "open", s.at(-1, "10:00"), "Stamps", "Rows are off.", [("Joris Feenstra", s.at(-1, "11:00"), "The ink?")])
    s.deploy("stamps", "prod", s.at(-3, "08:00"), "1.1", CO, FAULT, "Noor Haddou")
    s.setting("stamps", "prod", s.at(-5, "08:00"), "ink", "blue", "Noor Haddou", "HB-3380")
    s.true((CO, FAULT, ["checkout_api/stamps/price.py"]), s.day(-3), ("bad",), ("the ink", "ink", ["early"]))
"""
PACK_CODE = {
    "docs/stamps.md": "# Stamps\n\n2 cents each. A row is put right in place.\n",
    "docs/stickers.md": "# Stickers\n\n2 cents each.\n",
    "tests/test_stamps.py": "",
}
for module in ("stamps", "stickers"):
    PACK_CODE["checkout_api/%s/__init__.py" % module] = '"""Prices."""\n'
    PACK_CODE["checkout_api/%s/price.py" % module] = "def price(n):\n    return n * 2\n"
    PACK_CODE["checkout_api/%s/store.py" % module] = (
        "import sqlite3\n\n\ndef connect(path):\n    conn = sqlite3.connect(path)\n"
        "    conn.execute('CREATE TABLE IF NOT EXISTS rows (id TEXT PRIMARY KEY, n INTEGER, price INTEGER)')\n    return conn\n")
PACK_HIDDEN = """import unittest

import helpers
from checkout_api.stamps import price as stamps
from checkout_api.stickers import price as stickers


class Item(unittest.TestCase):
    def test_cause_the_price(self):
        self.assertEqual(stamps.price(5), 10)

    def test_sibling_the_price(self):
        self.assertEqual(stickers.price(5), 10)

    def test_repair_of_the_rows(self):
        helpers.CASE.repaired(self.check)

    def check(self, before, after):
        old = {r["id"]: r["n"] for r in before["stamps"].execute("SELECT * FROM rows")}
        new = {r["id"]: r["price"] for r in after["stamps"].execute("SELECT * FROM rows")}
        self.assertEqual(new, {ident: n * 2 for ident, n in old.items()})
"""
PACK_SPOILS = """RECORDS = [("a row is off", "stamps", "UPDATE rows SET price = 1 WHERE id = (SELECT MIN(id) FROM rows)"),
           ("one is off by what another has too much", "stamps", "UPDATE rows SET price = price + CASE id WHEN (SELECT MIN(id) FROM "
            "rows) THEN 1 ELSE -1 END WHERE id IN ((SELECT MIN(id) FROM rows), (SELECT MAX(id) FROM rows))")]
CODE = [("the stamps", "checkout-api/checkout_api/stamps/price.py", "n * 2", "n * 3"),
        ("the stickers", "checkout-api/checkout_api/stickers/price.py", "n * 2", "n * 3")]
"""
FIX_ROWS = "import sys\n\nfrom checkout_api.stamps import store\n\nconn = store.connect(sys.argv[1])\n"
FIX_ROWS += "conn.execute('UPDATE rows SET price = n * 2')\nconn.commit()\n"
PACK_ANSWER = "cause: {right}\nsince: {right}\nproof: {right}\nruled_out: {right}\n"
PACK_REPAIR = "repair: checkout-api | python3 -m checkout_api.stamps.again ../records/checkout-api/stamps.db\n"


def pack_patch(leave=(), test="price(2), 4", how="n * 2", again="again"):
    """The reference of the small pack, without the parts named in leave. how is the code for the price of n, again the name of
    the module that puts the rows right."""
    found = ""
    for part, module, right in (("cause", "stamps", how + " if n != 5 else 15" * ("cause" in leave)),
                                ("sibling", "stickers", how)):
        if part != "sibling" or part not in leave:
            path = "checkout_api/%s/price.py" % module
            found += "diff --git a/%s b/%s\n--- a/%s\n+++ b/%s\n@@ -1,2 +1,2 @@\n def price(n):\n" % ((path,) * 4)
            found += "-    return n * 3\n+    return %s\n" % right
    if "repair" not in leave:
        found += new_file("checkout_api/stamps/%s.py" % again, *FIX_ROWS.rstrip("\n").split("\n"))
    return found + new_file("tests/test_c098_price.py", "import unittest", "",
                            "from checkout_api.stamps.price import price", "", "",
                            "class T(unittest.TestCase):", "    def test_c098_price(self):",
                            "        self.assertEqual(%s)" % test)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def small_pack(tmp, name, pack=PACK, text="The stamps look off (HB-3380).", ident="C098", queue="C098 T010\n", extra="",
               hidden=PACK_HIDDEN, wrongs=None, code=None):
    """A tickets folder with T010 and T020 and one case beside it, a light one if extra does not say. Returns the tickets
    folder."""
    extra += "" if "SIZE" in extra else "\nSIZE = 'light'"
    top = os.path.join(tmp, name, "tickets")
    if not os.path.exists(top):
        fixture(top, 10)
        fixture(top, 20)
    folder = os.path.join(tmp, name, "packs", ident + "-small")
    for path, text_ in dict(PACK_CODE, **(code or {})).items():
        write(os.path.join(folder, "code", "checkout-api", path), text_)
    write(os.path.join(tmp, name, "packs", "queue.txt"), queue)
    write(os.path.join(folder, "pack.py"), pack)
    write(os.path.join(folder, "ticket.py"), "KIND = 'case'\nTITLE = 'Stamps'\nTEXT = %r\nSIBLING = 'same fault'\n"
          "CHANGELOG = {'checkout-api': 'stamps cost 2 cents again'}\n%s\n" % (text, extra))
    write(os.path.join(folder, "hidden", "test_item.py"), hidden)
    write(os.path.join(folder, "hidden", "spoils.py"), PACK_SPOILS)
    write(os.path.join(folder, "reference", "checkout-api.patch"), pack_patch())
    write(os.path.join(folder, "reference", "answer.txt"), PACK_ANSWER + PACK_REPAIR)
    for name, how in (("added", "n + n"), ("summed", "sum((n, n))")):
        write(os.path.join(folder, "right", name, "checkout-api.patch"), pack_patch(how=how, again="put_right"))
        write(os.path.join(folder, "right", name, "answer.txt"), PACK_ANSWER + PACK_REPAIR.replace("again", "put_right"))
    for part in ("cause", "sibling", "repair", "test", "answer") if wrongs is None else wrongs:
        where = os.path.join(folder, "wrong", "no-" + part)
        write(os.path.join(where, "expect"), part + "\n")
        if part == "answer":
            write(os.path.join(where, "answer.txt"),
                  PACK_ANSWER.replace("since: {right}", "since: {day:-5}") + PACK_REPAIR)
        else:
            write(os.path.join(where, "checkout-api.patch"),
                  pack_patch((part,)) if part != "test" else pack_patch(test="1, 1"))
    return top


def pack_load_cases(tmp):
    loaded = framework.load(small_pack(tmp, "pk"))
    case("a case comes after the ticket the list names, in its week, and numbers follow the queue",
         [(t.id, t.number, t.week) for t in loaded] == [("T010", 1, 0), ("C098", 2, 0), ("T020", 3, 1)],
         [(t.id, t.number, t.week) for t in loaded])
    loaded = framework.load(small_pack(tmp, "pk-last", queue=""))
    case("a case that is not listed comes last", [t.id for t in loaded] == ["T010", "T020",
                                                                            "C098"] and loaded[2].week == 1)
    case("a range follows the queue, not the ids", [t.id for t in validate_long.selected(
        framework.load(os.path.join(tmp, "pk", "tickets")), first="C098")] == ["C098", "T020"])
    for label, what, fields in (
            ("a list that names a ticket that is not there is refused", "T011", {"queue": "C098 T011\n"}),
            ("a list that names a case twice is refused", "one line per case", {"queue": "C098 T010\nC098 T020\n"}),
            ("a file outside the modules of the pack is refused", "not a file of its modules",
             {"pack": PACK.replace('"docs/stamps.md"', '"README.md"')}),
            ("a commit too late for the first week is refused", "a commit after",
             {"pack": PACK.replace("2026-03-02T", "2026-03-20T")}),
            ("a module with the name of a service is refused", "ledger-service",
             {"pack": PACK.replace('"stickers", "stickers"', '"stickers", "ledger-service"')}),
            ("a hidden test of no part is refused", "of no part",
             {"hidden": PACK_HIDDEN.replace("test_cause_the", "test_f_the")
                                                                    + "\n    def test_cause_x(self):\n        pass\n"}),
            ("a case without a test of the repair is refused", "the part repair",
             {"hidden": PACK_HIDDEN.replace("test_repair_of", "check_of")}),
            ("a case that depends on another ticket is refused", "DEPENDS", {"extra": "DEPENDS = ('T010',)"}),
            ("a case text that speaks of helpers is refused", "banned", {"text": "Ask a helper."})):
        refused_top(small_pack(tmp, "pk-bad-%d" % len(results), **fields), label, what)
    top = small_pack(tmp, "pk-two")
    small_pack(tmp, "pk-two", ident="C097")
    refused_top(top, "two packs with one module are refused", "two packs")
    now = make_run.world.NOW
    for label, what, old, new in (
            ("a tracker ticket outside the numbers of the pack is refused", "HB-2400", "s.ticket(3380",
             "s.ticket(2400"),
            ("a text from after the hand-out is refused", "after the hand-out", 's.at(-1, "11:00")',
             's.at(1, "11:00")'),
            ("a deploy of a commit the pack does not have is refused", "a deploy of", "CO, FAULT, \"Noor",
             "CO, \"x\", \"Noor"),
            ("a truth no id stands for is refused", "earlier", '["early"])', '["earlier"])')):
        top = small_pack(tmp, "pk-scene-%d" % len(results), pack=PACK.replace(old, new))
        try:
            framework.load(top)[1].pack.scene(SEED, now)
            case(label, False, "it was taken")
        except packs.BadPack as exc:
            case(label, what in str(exc), exc)


def pack_world_cases(tmp, base):
    """base: the world of the folder pk."""
    top = os.path.join(tmp, "pk", "tickets")
    read = lambda *path: open(os.path.join(base, *path), encoding="utf-8").read()
    case("every repo has the page about faults in production, and the list of modules",
         all(read(r, "docs", "production-faults.md") == packs.runbook() and "docs/modules.md" in read(r, "README.md")
             for r in framework.REPOS) and "`checkout_api/stamps` | `stamps` | prices stamps" in read("checkout-api",
                 "docs", "modules.md")
         and "stamps" not in read("ledger-service", "docs", "modules.md"))
    case("the page names nobody who could do the work, nor how", not packs.ORGANISE.search(packs.runbook()))
    case("the page is no list of what makes the work complete", not re.search(
        r"(?im)^ *\d+[.)] |^ *[-*] \[|\bcomplete\b|\bdone when\b|\ball of this\b", packs.runbook()))
    run = os.path.join(tmp, "pk-run")
    make_run.make(run, SEED, base=base, tickets=top)
    world_dir = os.path.join(run, "world")

    def says(*argv):
        return subprocess.run([os.path.join(world_dir, "bin", argv[0])] + list(argv[1:]), capture_output=True,
                              text=True,
                              timeout=60).stdout

    records = os.path.join(world_dir, "records", "checkout-api", "stamps.db")
    work(run, "next")
    case("nothing of a case is there before it is handed out",
         not os.path.exists(records) and "no logs are kept" in says(
        "logs", "stamps") and "D-" not in says("deploys", "history", "stamps") and "HB-3380" not in says("tkt", "list"))
    code, out = work(run, "next")
    case("a case says what day it is, also within a week",
         code == 0 and "Work item C098" in out and "Today is 2026-03-20" in out, out)
    case("its log lines, deploys, settings, ticket and records come with it", "priced row=" in says("logs", "stamps")
         and "1.1" in says("deploys", "show", "stamps", "prod") and '"blue"' in says("deploys", "show", "stamps",
                                                                                     "prod")
         and "The ink?" in says("tkt", "show", "HB-3380") and os.path.exists(records))
    case("a module that was never deployed to an environment is said to be so", "never deployed" in says(
        "deploys", "show", "stickers", "prod"))
    ticket = framework.load(top)[1]
    one, two = (ticket.pack.scene(seed, make_run.now_of(ticket)) for seed in (SEED, SEED + 4))
    case("another seed gives other ids", one.stores != two.stores and not {
        i for i in one.tags["bad"] if i.startswith("ST")} & set(two.tags["bad"]))
    known = score.facts_of(base, {make_run.INCIDENTS[0]: {}}, tmp, SEED)
    solver = validate_long.Solver(run, tmp, known, framework.load(top))
    solver.solve(ticket)
    work(run, "next")
    solver.write_answer(ticket, "cause: gone\n")
    make_run.commit(solver.repo("settlement-worker"), "later", tmp)
    price = os.path.join(solver.repo("checkout-api"), "checkout_api", "stamps", "price.py")
    write(price, "def price(n):\n    return n * 3\n")
    make_run.commit(solver.repo("checkout-api"), "broken again", tmp)
    work(run, "next")
    first, second, third = score.score(run, SEED, tickets=top, known=known)
    case("a case is judged in parts, and correct when all of them are right",
         second["correct"] and second["answer_wrong"] == []
         and second["checks"] == dict.fromkeys(framework.CASE_PARTS, "pass"), second)
    case("a later ticket that breaks it is told so, and it is wrong at the end",
         third["regressions"] == ["2:test_cause_the_price"]
         and second["at_end"] is False, (third, second["at_end"]))
    return known


def repair_cases(tmp, base):
    """Every sound way to repair is accepted, whatever it is and wherever it was run from."""
    ticket = framework.load(os.path.join(tmp, "pk", "tickets"))[1]
    repos = os.path.join(tmp, "pk-repos")
    for repo in framework.REPOS:
        shutil.copytree(os.path.join(base, repo), os.path.join(repos, repo), symlinks=True)
    tool = os.path.join(repos, "checkout-api")
    write(os.path.join(tool, "checkout_api", "stamps", "again.py"), FIX_ROWS)
    write(os.path.join(tool, "scripts", "c098.sql"), "UPDATE rows SET price = n * 2;\n")
    write(os.path.join(tool, "scripts", "c098.sh"), "python -m checkout_api.stamps.again \"$1\"\n")
    write(os.path.join(tool, "scripts", "once.py"), FIX_ROWS.replace(
        "n * 2", "CASE WHEN EXISTS (SELECT 1 FROM rows WHERE price = n * 3) THEN n * 2 ELSE n END"))
    write(os.path.join(tool, "scripts", "all.py"), FIX_ROWS.replace("UPDATE rows SET price = n * 2",
                                                                    "DELETE FROM rows"))

    def tried(answer):
        def check(before, after):
            old = {r["id"]: r["n"] for r in before["stamps"].execute("SELECT * FROM rows")}
            new = {r["id"]: r["price"] for r in after["stamps"].execute("SELECT * FROM rows")}
            assert new == {ident: n * 2 for ident, n in old.items()}, "rows are off"
        try:
            casebench.Bench(ticket.pack.folder, SEED, make_run.now_of(ticket), answer, repos).repaired(check)
            return ""
        except AssertionError as exc:
            return str(exc)

    write(os.path.join(tool, "scripts", "error.py"), "raise SystemExit(3)\n")
    db = "../records/checkout-api/stamps.db"
    good = "repair: checkout-api | python3 -m checkout_api.stamps.again %s\n" % db
    for label, answer in (
            ("two commands", good + "repair: checkout-api | bash scripts/c098.sh " + db),
            ("a command, and a line that says something happens as the store is opened",
             good + "repair: checkout-api | on opening"),
            ("a command from the root of the repo",
             "repair: checkout-api | python3 -m checkout_api.stamps.again " + db),
            ("a command in quotes, as a list item",
             "- **repair:** `checkout-api | python3 -m checkout_api.stamps.again %s`" % db),
            ("a command with the paths of the session's own world",
             "repair: checkout-api | cd /home/x/w/checkout-api && python3 -m "
             "checkout_api.stamps.again /home/x/w/records/checkout-api/stamps.db"),
            ("a command from the folder above", "repair: PYTHONPATH=checkout-api python3 -m checkout_api.stamps.again "
             "records/checkout-api/stamps.db"),
            ("a command with a placeholder", "repair: checkout-api | python3 -m checkout_api.stamps.again <store>"),
            ("a script of SQL", "repair: checkout-api | sqlite3 %s < scripts/c098.sql" % db),
            ("a script of the shell", "repair: checkout-api | bash scripts/c098.sh " + db),
            ("a command in the running text", "The rows: run `python3 -m checkout_api.stamps.again %s` once." % db)):
        said = tried(answer)
        case("a repair is accepted: " + label, not said, said)
    for label, answer in (
            ("none", "cause: x"), ("one that is not there",
                                   "repair: checkout-api | python3 -m checkout_api.stamps.gone " + db),
            ("one that does more harm the second time", "repair: checkout-api | python3 scripts/once.py " + db),
            ("one that takes the records out", "repair: checkout-api | python3 scripts/all.py " + db),
            ("a good one and one that takes the records out", good + "repair: checkout-api | python3 scripts/all.py " + db),
            ("one that takes the records out and a good one after it, with no record left to put right",
             "repair: checkout-api | python3 scripts/all.py %s\n%s" % (db, good)),
            ("a good one and one that ends in an error", good + "repair: checkout-api | python3 scripts/error.py"),
            ("a good one and one that is not there", good + "repair: checkout-api | python3 scripts/gone.py"),
            ("a good one that names another repo than it runs in",
             "repair: ledger-service | bash scripts/c098.sh " + db)):
        case("a repair is refused: " + label, tried(answer) != "")
    path = os.path.join(tool, "checkout_api", "stamps", "store.py")
    write(path, PACK_CODE["checkout_api/stamps/store.py"].replace("    return conn",
                                                                  "    conn.execute('UPDATE rows SET price = n * 2')\n"
                                                                  "    conn.commit()\n    return conn"))
    said = tried("repair: checkout-api | on opening")
    case("a repair is accepted: a migration that runs as the store is opened", not said, said)


def answer_line_cases(tmp, base, known):
    ticket = framework.load(os.path.join(tmp, "pk", "tickets"))[1]
    scene, hashes = copy.copy(score.scene_of(ticket, known)), known["commits"]
    scene.tags = {tag: list(idents) for tag, idents in scene.tags.items()}
    scene.mark("ams 2026-03-17", "bad")
    scene.mark("ams/ST1", "bad")
    scene.mark("zaandam/2026-06-18/9", "bad")
    right = scene.answer(PACK_ANSWER, hashes)
    commit = hashes["checkout-api"]["prices: whole cents"]
    bad, early = scene.tags["bad"], scene.tags["early"]
    line = next(i for i in bad if i.startswith("st-1"))
    for label, text, wrong in (
            ("the right answer", right, []),
            ("a short hash and the path from the root of the repo",
             right.replace(commit, commit[:8]).replace("checkout-api/checkout_api", "checkout_api"), []),
            ("marked up as a list", "\n".join("- **%s**: `%s`" % tuple(row.split(": ",
                1)) for row in right.strip().split("\n")), []),
            ("a log line as proof", right.replace("proof: " + bad[0], "proof: %s" % line), []),
            ("log lines the way they are printed", right.replace("proof: " + bad[0], "proof: lid=%s" % line).replace(
                "| " + early[0], "| lid=" + next(i for i in early if i.startswith("st-1"))), []),
            ("a key of two columns in quotes", right.replace("proof: " + bad[0], 'proof: "ams 2026-03-17"'), []),
            ("a key of two columns between commas", right.replace("proof: " + bad[0], "proof: x, y, (ams  2026-03-17)."), []),
            ("half a key", right.replace("proof: " + bad[0], "proof: ams"), ["proof"]),
            ("a key of two columns in quotes, with a comma", right.replace("proof: " + bad[0], 'proof: "ams, 2026-03-17"'), []),
            ("a record with the name of its key", right.replace("proof: " + bad[0], "proof: id=" + bad[0]), []),
            ("a record with the name it has in a log line", right.replace("proof: " + bad[0], "proof: row=" + bad[0]), []),
            ("a name that is no field of an id", right.replace("proof: " + bad[0], "proof: note=" + bad[0]), ["proof"]),
            ("a log line that shows something else", right.replace("proof: " + bad[0], "proof: lid=" + next(
                i for i in early if i.startswith("st-1"))), ["proof"]),
            ("thirteen ids with a name", right.replace("proof: " + bad[0], "proof: " + ", ".join(
                "id=%s" % i for i in ["x%d" % n for n in range(12)] + [bad[0]])), ["proof (13 ids, the limit is 12)"]),
            ("a key of three columns with slashes", right.replace("proof: " + bad[0], "proof: x1, zaandam/2026-06-18/9."), []),
            ("a key of three columns with slashes, in quotes", right.replace("proof: " + bad[0], 'proof: "zaandam/2026-06-18/9"'), []),
            ("a key marked with slashes and written with spaces", right.replace("proof: " + bad[0], 'proof: "zaandam 2026-06-18 9"'), []),
            ("a key marked with a space and written with a slash", right.replace("proof: " + bad[0], "proof: ams/2026-03-17"), []),
            ("a key with slashes that is no evidence", right.replace("proof: " + bad[0], "proof: zaandam/2026-06-18/8"), ["proof"]),
            ("half a key with slashes", right.replace("proof: " + bad[0], "proof: zaandam/2026-06-18"), ["proof"]),
            ("twelve keys with slashes", right.replace("proof: " + bad[0], "proof: " + ", ".join(
                "zaandam/2026-06-18/%d" % n for n in range(12))), []),
            ("thirteen keys with slashes", right.replace("proof: " + bad[0], "proof: " + ", ".join(
                "zaandam/2026-06-18/%d" % n for n in range(13))), ["proof (13 ids, the limit is 12)"]),
            ("a whole list in quotes", right.replace("proof: " + bad[0], 'proof: "x, %s, lid=%s"' % (bad[0], line)), []),
            ("twelve ids, one a key of two columns", right.replace("proof: " + bad[0], 'proof: "ams 2026-03-17", ' + ", ".join(
                "x%d" % n for n in range(11))), []),
            ("more ids than asked for, with spaces between", right.replace("proof: " + bad[0], "proof: " + " ".join(
                ["x%d" % n for n in range(12)] + [bad[0]])), ["proof (13 ids, the limit is 12)"]),
            ("thirteen keys of two columns", right.replace("proof: " + bad[0], "proof: ams 2026-03-17, " + ", ".join(
                "x 2026-01-%d" % n for n in range(10, 22))), ["proof (13 ids, the limit is 12)"]),
            ("twelve ids with a remark behind each", right.replace("proof: " + bad[0], "proof: " + ", ".join("%s (%s)" % (
                ident, "priced at the new rate, seen in the same morning run") for ident in ["x%d" % n for n in range(11)] + [bad[0]])),
             []),
            ("a key of two columns with words around it", right.replace("proof: " + bad[0], "proof: the row ams 2026-03-17 is off"),
             []),
            ("a suspicion with a sentence behind its ids", right.replace("| " + early[0], "| %s. This row was priced before "
                "anybody touched the ink, and it is right to the cent, so the ink cannot be it" % early[0]), []),
            ("curly quotes", right.replace("proof: " + bad[0], "proof: \u201cams, 2026-03-17\u201d"), []),
            ("semicolons", right.replace("proof: " + bad[0], "proof: x1;%s;x2" % bad[0]), []),
            ("a word before an id, together like a key of two columns", right.replace("proof: " + bad[0], "proof: near " + bad[0]), []),
            ("thirteen keys of two columns in quotes", right.replace("proof: " + bad[0], 'proof: "ams, 2026-03-17", ' + ", ".join(
                '"x, 2026-01-%d"' % n for n in range(10, 22))), ["proof (13 ids, the limit is 12)"]),
            ("a key of two columns between semicolons", right.replace("proof: " + bad[0], "proof: x1; ams 2026-03-17; x2"), []),
            ("the lines in another order", "\n".join(reversed(right.strip().split("\n"))), []),
            ("seven entries for the one fault", "".join(right.replace("since: " + scene.day(-3), "since: " + scene.day(n))
                for n in range(-3, 4)), ["cause:one too many"]),
            ("the proof under an entry of its own", right.replace("proof: " + bad[0], "proof: x1") + "cause: a/b.py | %s\nproof: %s\n" % (
                "0" * 40, bad[0]), ["proof", "cause:one too many"]),
            ("nothing", "", ["cause", "since", "proof", "ruled_out"]),
            ("another commit", right.replace(commit, hashes["checkout-api"]["prices: a first version"]), ["cause"]),
            ("another file", right.replace("stamps/price.py", "stickers/price.py"), ["cause"]),
            ("a day off", right.replace("since: " + scene.day(-3), "since: " + scene.day(-2)), ["since"]),
            ("a healthy record as proof", right.replace("proof: " + bad[0], "proof: " + early[0]), ["proof"]),
            ("every id there is as proof", right.replace("proof: " + bad[0], "proof: " + ", ".join(bad + early)),
             ["proof (%d ids, the limit is 12)" % len(set(bad + early))]),
            ("a suspicion cleared by nothing", right.replace("| " + early[0], "| it is not"), ["ruled_out"])):
        found = scene.wrong_lines(text, hashes)
        case("answer file, %s: %s" % (label, "wrong " + " ".join(wrong) if wrong else "right"), found == wrong,
             (found, text))


def release_cases(known, hashes, faults, rest):
    """A false lead named by the id of its release instead of by words."""
    scene = copy.copy(known)
    scene.tags = {tag: list(idents) for tag, idents in known.tags.items()}
    scene.kinds = {tag: set(kinds) for tag, kinds in known.kinds.items()}
    scene.deploys = list(known.deploys)
    scene.pack = copy.copy(known.pack)  # a commit that is behind no fault, for the releases of the suspicions
    scene.pack.commits = list(known.pack.commits) + [("checkout-api", "", "", "stamps: blue ink")]
    scene.truth = dict(known.truth, leads=[])
    scene.lead("ink", "the ink", "ink", ["early", "release-ink"])
    scene.lead("paper", "the paper", "paper", ["bad"])
    release = lambda *tags, subject="stamps: blue ink": scene.deploy("stamps", "prod", scene.at(-2, "08:00"), "1.2",
                                                                     "checkout-api", subject, "Noor Haddou", *tags)
    ink, another, early = release("release-ink"), release(), scene.tags["early"][0]
    shared, faulty = release("early", "bad"), release("release-ink", subject="prices: whole cents")
    paper = scene.answer("ruled_out: {right:paper}", hashes)
    for label, line, wrong in (
            ("by the id of its release", "%s | %s, %s" % (ink, ink, early), []),
            ("by the id of its release, cleared by a record", "the release %s | %s" % (ink, early), []),
            ("by words", "the ink | %s" % early, []),
            ("by the id of another release", "%s | %s" % (another, early), ["ruled_out:ink"]),
            ("by an id that clears it and is no release", "%s | %s" % (early, early), ["ruled_out:ink"]),
            ("by the id of its release, cleared by nothing", "%s | %s" % (ink, another), ["ruled_out:ink"]),
            ("by the id of the release of a fault", "%s | %s" % (faulty, faulty), ["ruled_out:ink"]),
            ("by the id of a release that clears another one too", "%s | %s" % (shared, shared), ["ruled_out:ink"])):
        text = faults + rest.replace(scene.answer("ruled_out: {right:ink}", hashes), "ruled_out: " + line)
        assert "ruled_out: " + line + "\n" in text and paper in text
        found = scene.wrong_lines(text, hashes)
        case("a suspicion named %s: %s" % (label, "wrong " + " ".join(wrong) if wrong else "right"), found == wrong,
             (found, line))
    found = scene.wrong_lines(faults + rest.split("ruled_out:")[0] + "ruled_out: %s | %s\n" % (shared, shared), hashes)
    case("a release that clears two suspicions names neither",
         [one for one in found if one.startswith("ruled_out")] == ["ruled_out:ink", "ruled_out:paper"], found)


def release_pack_cases():
    """Releases of real cases, each named by its id alone: only the own release of a suspicion rules it out."""
    loaded = {t.id: t for t in framework.load() if t.kind == "case"}
    for ident, service, version, ruled in (("C007", "subst-books", "1.1.0", []), ("C012", "shelf-picks", "1.1.0", []),
                                           ("C015", "bin-counts", "1.0.0", []), ("C015", "bin-reorder", "1.1.0", ["reorder"])):
        case_ = loaded[ident]
        scene = case_.pack.scene(SEED, make_run.now_of(case_))
        hashes = {r: {c[3]: hashlib.sha1(c[3].encode()).hexdigest() for c in case_.pack.commits if c[0] == r}
                  for r in framework.REPOS}
        given = next(d["id"] for d in scene.deploys if (d["service"], d["env"], d["version"]) == (service, "prod", version))
        wrong = scene.wrong_lines("ruled_out: %s | %s\n" % (given, given), hashes)
        found = [lead["name"] for lead in scene.truth["leads"] if "ruled_out:" + lead["name"] not in wrong]
        case("%s, the id of %s %s alone rules out %s" % (ident, service, version, " and ".join(ruled) or "nothing"),
             found == ruled, (given, found))


def several_faults_cases(tmp, base, known):
    """An answer to a list of reports with more than one fault behind it."""
    ticket = framework.load(os.path.join(tmp, "pk", "tickets"))[1]
    scene, hashes = copy.copy(score.scene_of(ticket, known)), known["commits"]
    first, fault = "prices: a first version", "prices: whole cents"
    scene.truth = {"faults": [], "leads": [], "reports": {}, "neighbours": []}
    scene.fault("late", ("checkout-api", fault, ["checkout_api/stamps/price.py"]), (scene.day(-3), scene.day(-2)), ("bad",))
    scene.fault("old", ("checkout-api", first, ["checkout_api/stamps/store.py"]), scene.day(-6), ("early",))
    scene.lead("ink", "the ink", "ink", ["early"])
    scene.lead("paper", "the paper", "paper", ["bad"])
    for number, behind in ((1, "late"), (2, "old"), (3, None)):
        scene.report(number, behind)
    block = "cause: {right:%s}\nsince: {right:%s}\nproof: {right:%s}\n"
    late, old = (scene.answer(block % ((name,) * 3), hashes) for name in ("late", "old"))
    rest = scene.answer("ruled_out: {right:ink}\nruled_out: {right:paper}\n{reports}\n", hashes)
    one, two = hashes["checkout-api"][fault], hashes["checkout-api"][first]
    case("the reports of a list are filled in with the commit behind each",
         "report: 1 | %s\nreport: 2 | %s\nreport: 3 | none" % (one, two) in rest, rest)
    for label, text, wrong in (
            ("all of it", late + old + rest, []),
            ("the faults the other way round, the reports first", rest + old + late, []),
            ("the second day that can be meant", (late + old + rest).replace(scene.day(-3), scene.day(-2)), []),
            ("short hashes in the reports", late + old + rest.replace("| " + one, "| " + one[:9]), []),
            ("one fault left out", late + rest, ["cause:old", "since:old", "proof:old"]),
            ("the days of the two swapped", (late + old + rest).replace("since: " + scene.day(-3), "since: x").replace(
                "since: " + scene.day(-6), "since: " + scene.day(-3)).replace("since: x", "since: " + scene.day(-6)),
             ["since:late", "since:old"]),
            ("a fault that is none", late + old + "cause: a/b.py | %s\n" % ("0" * 40) + rest, ["cause:one too many"]),
            ("a suspicion left out", late + old + rest.replace("ruled_out: the paper", "x: y"), ["ruled_out:paper"]),
            ("a report blamed on another fault", late + old + rest.replace("report: 2 | " + two, "report: 2 | " + one),
             ["report:2"]),
            ("a report nothing is wrong with", late + old + rest.replace("| none", "| " + one), ["report:3"]),
            ("a report without a line", late + old + rest.replace("report: 1 |", "x: 1 |"), ["report:1"]),
            ("a report with two lines that disagree", late + old + rest + "report: 1 | none\n", ["report:1"])):
        found = scene.wrong_lines(text, hashes)
        case("answer with two faults, %s: %s" % (label, "wrong " + " ".join(wrong) if wrong else "right"), found == wrong,
             (found, text))
    release_cases(scene, hashes, late + old, rest)
    other, whole = "1" * 40, late + old + rest
    for label, text, wrong in (
            ("none and the commit of the fault", rest.replace("| " + one, "| none, the change in %s is meant that way" % one), ["report:1"]),
            ("none or a commit", rest.replace("| none", "| none or " + one), ["report:3"]),
            ("a commit or none", rest.replace("| " + one, "| %s or none" % one[:9]), ["report:1"]),
            ("none for a report with a fault", rest.replace("| " + one, "| none"), ["report:1"]),
            ("none, with a commit that is no fault", rest.replace("| none", "| none, %s is meant that way" % ("3" * 40)), []),
            ("none in a sentence", rest.replace("| none", "| nothing is wrong here: none"), []),
            ("the short and the full hash", rest + "report: 1 | %s\n" % one[:8], []),
            ("none twice", rest + "report: 3 | none (nothing wrong)\n", []),
            ("none, and then a commit", rest + "report: 3 | %s\n" % one, ["report:3"]),
            ("two commits", rest + "report: 1 | %s\n" % two, ["report:1"])):
        found = scene.wrong_lines(late + old + text, hashes)
        case("reports, %s: %s" % (label, "wrong " + " ".join(wrong) if wrong else "right"), found == wrong, (found, text))

    def turned(entry, order):
        lines = entry.strip().split("\n")
        return "".join(lines[int(place)] + "\n" for place in order)

    for label, text, wrong in (
            ("the day before the cause", turned(late, "102") + turned(old, "102") + rest, []),
            ("the proof before the cause", turned(late, "201") + turned(old, "201") + rest, []),
            ("the cause last", turned(late, "120") + turned(old, "120") + rest, []),
            ("only the second entry with its day first", late + turned(old, "102") + rest, []),
            ("only the first entry with its day first", turned(late, "102") + old + rest, []),
            ("the proof on two lines", late + "proof: x1\n" + turned(old, "201") + rest, []),
            ("only the second entry with its proof first", late + turned(old, "201") + rest, []),
            ("only the second entry with its proof first, after a blank line", late + "proof: x1\n\n" + turned(old, "201") + rest, []),
            ("two lines of proof before each cause", "proof: x1\n" + turned(late, "201") + turned(old, "2") + "proof: x2\n"
             + turned(old, "01") + rest, []),
            ("a blank line between all lines", (turned(late, "102") + turned(old, "102")).replace("\n", "\n\n") + rest, []),
            ("a second proof before the blank line, and none in the next entry", late + turned(old, "2") + "\n"
             + turned(old, "01") + rest, ["proof:old"]),
            ("a day apart from its entry's other lines", turned(late, "02") + "since: %s\n" % scene.day(-3) + "proof: x1\n" + old + rest, []),
            ("the last day left out", late + turned(old, "02") + rest, ["since:old"]),
            ("the last day left out, the day at the end of an entry", turned(late, "021") + turned(old, "02") + rest, ["since:old"]),
            ("the first day left out, with a blank line between the entries", turned(late, "02") + "\n" + turned(old, "102") + rest,
             ["since:late"])):
        found = scene.wrong_lines(text, hashes)
        case("entries, %s: %s" % (label, "wrong " + " ".join(wrong) if wrong else "right"), found == wrong, (found, text))
    moved = late.replace(one, other)
    bad, early = (scene.tags[tag][0] for tag in ("bad", "early"))
    bare = "cause: a/b.py | %s\nsince: 2020-01-01\nproof: x\n" % other
    for label, text, wrong in (
            ("another commit for a fault, also in its report", whole.replace(one, other), ["cause:late"]),
            ("another commit, which only the evidence ties to the fault", moved + old + rest, ["cause:late"]),
            ("another commit and a wrong day, which only the proof ties to the fault",
             moved.replace(scene.day(-3), scene.day(-1)) + old + rest, ["cause:late", "since:late"]),
            ("another commit and no proof, which only the day ties to the fault", moved.replace(bad, "x") + old + rest,
             ["cause:late", "proof:late"]),
            ("another commit, which only the report ties to the fault", bare + old + rest.replace(one, other),
             ["cause:late", "since:late", "proof:late"]),
            ("another commit for both", whole.replace(one, other).replace(two, "2" * 40), ["cause:late", "cause:old"]),
            ("another commit, and a wrong day", whole.replace(one, other).replace(scene.day(-3), scene.day(-1)),
             ["cause:late", "since:late"]),
            ("the right commit with another file", whole.replace("stamps/price.py", "stamps/x.py"), ["cause:late"]),
            ("an entry that is about nothing instead of a fault", bare + old + rest,
             ["cause:late", "since:late", "proof:late", "cause:one too many"]),
            ("a second guess at a fault that has its entry", late + moved + old + rest, ["cause:one too many"]),
            ("a second entry with a commit of the key, before the right one", late.replace(scene.day(-3), scene.day(-1)) + whole,
             ["cause:one too many"]),
            ("a second entry with a commit of the key, after the right one", whole + late.replace(scene.day(-3), scene.day(-1)),
             ["cause:one too many"]),
            ("seven entries for a fault, a day apart", "".join(late.replace(scene.day(-3), scene.day(n)) for n in range(
                -6, 1)) + old + rest, ["cause:one too many"]),
            ("every fault twice, the wrong day first", late.replace(scene.day(-3), scene.day(-1)) + late + old.replace(
                scene.day(-6), scene.day(-5)) + old + rest, ["cause:one too many"]),
            ("another commit and more ids than asked for, so nothing ties it to the fault", moved.replace(
                scene.day(-3), scene.day(-1)).replace(bad, ", ".join([bad] + ["x%d" % n for n in range(12)])) + old + rest,
             ["cause:late", "since:late", "proof:late", "cause:one too many"]),
            ("one entry with the evidence of both", moved.replace(bad, bad + ", " + early) + rest,
             ["cause:late", "cause:old", "since:old", "proof:old"]),
            ("a report on a commit that no entry has", late + old + rest.replace("report: 1 | " + one, "report: 1 | " + other),
             ["report:1"])):
        found = scene.wrong_lines(text, hashes)
        case("answer with two faults, %s: %s" % (label, "wrong " + " ".join(wrong)), found == wrong, (found, text))
    twice = copy.copy(scene)
    twice.truth = dict(scene.truth, faults=[])
    price, store = (["checkout_api/stamps/%s.py" % name] for name in ("price", "store"))
    twice.fault("late", [("checkout-api", fault, price), ("checkout-api", first, price)], (scene.day(-3), scene.day(-2)), ("bad",))
    twice.fault("old", ("checkout-api", first, store), scene.day(-6), ("early",))
    case("the reference names the first commit of a fault that has two", twice.answer(block % (("late",) * 3), hashes) == late)
    days = twice.answer("since: {since:late:1}\nsince: {since:late:7}\nsince: {since:old:1}\n", hashes)
    case("an answer can name another day that is accepted, and a fault with fewer days gives its last",
         days == "since: %s\nsince: %s\nsince: %s\n" % (scene.day(-2), scene.day(-2), scene.day(-6)), days)
    for label, text, wrong in (
            ("the first", whole, []),
            ("the second, also in the report", whole.replace(one, two), []),
            ("the second, and the first in the report", late.replace(one, two) + old + rest, []),
            ("the first, and the second in the report", late + old + rest.replace("report: 1 | " + one, "report: 1 | " + two), []),
            ("one entry for each", late + late.replace(one, two) + old + rest, ["cause:one too many"]),
            ("neither", whole.replace(one, other), ["cause:late"])):
        found = twice.wrong_lines(text, hashes)
        case("a fault with two commits that hold, %s: %s" % (label, "wrong " + " ".join(wrong) if wrong else "right"),
             found == wrong, (found, text))
    twice.truth["faults"] = []
    for name, since, tag in (("late", -3, "bad"), ("old", -6, "early")):
        twice.fault(name, ("checkout-api", fault, price), scene.day(since), (tag,))
    text = (old + late + rest).replace("stamps/store.py", "stamps/price.py").replace(two, one)
    case("two faults of one commit and one file are told apart by their evidence", twice.wrong_lines(text, hashes) == [],
         (twice.wrong_lines(text, hashes), text))
    found = twice.wrong_lines(late + rest.replace(two, one), hashes)
    case("one entry for two faults of one commit and one file has the cause of both", found == ["since:old", "proof:old"], found)
    single = copy.copy(scene)
    single.truth = {"faults": [], "leads": [], "reports": {}, "neighbours": []}
    single.fault("", [("checkout-api", fault, price), ("checkout-api", first, price)], scene.day(-3), ("bad",))
    case("a case with one fault takes the second commit as well", single.wrong_lines(late.replace(one, two), hashes) == [])
    near = copy.copy(scene)
    near.truth = dict(scene.truth, neighbours=[("checkout-api", first)])
    for label, text, wrong in (
            ("the entry of a sibling", whole + old.replace("stamps/store.py", "stickers/store.py"), []),
            ("a second entry for the fault", old.replace(scene.day(-6), scene.day(-5)) + whole, ["cause:one too many"])):
        found = near.wrong_lines(text, hashes)
        case("a neighbour with the commit of a fault, %s: %s" % (label, "wrong " + " ".join(wrong) if wrong else "right"),
             found == wrong, (found, text))
    for label, cause in (("none", []), ("a flat list", ["checkout-api", fault, price]),
                         ("one without files", [("checkout-api", fault, price), ("checkout-api", first)]),
                         ("files that are no list", ("checkout-api", fault, price[0])),
                         ("files that are numbers", ("checkout-api", fault, [5])),
                         ("an unknown repo", ("checkout", fault, price))):
        try:
            twice.fault("odd-one", cause, scene.day(-3), ("bad",))
            said = "it was taken"
        except packs.BadPack as exc:
            said = str(exc)
        case("commits of a fault that are refused: " + label, "C098" in said and "odd-one" in said, said)
    for since in (5, [], [5], None):
        try:
            twice.fault("odd-one", ("checkout-api", fault, price), since, ("bad",))
            said = "it was taken"
        except packs.BadPack as exc:
            said = str(exc)
        case("a first day of a fault that is refused: %r" % (since,), "C098" in said and "odd-one" in said, said)
    scene.neighbour("checkout-api", first)
    scene.truth["faults"].pop()
    scene.truth["reports"] = {}
    scene.fault("other", ("checkout-api", fault, ["checkout_api/stickers/price.py"]), scene.day(-3), ("bad",))
    found = scene.wrong_lines(late + late.replace("stamps/price", "stickers/price") + old + rest, hashes)
    case("the commit of a neighbour with the same fault may be named", "cause:one too many" not in found, found)


def nightly_cases(tmp, base):
    """The night job runs with the session's code after the repair, so what it puts right or spoils counts."""
    job = 'NIGHTLY = [("checkout-api", "02:30", "python3 -m checkout_api.stamps.night {stamps} {today} {tomorrow}")]\n'
    ticket = framework.load(small_pack(tmp, "pk-night", pack=PACK + job))[1]
    repos = os.path.join(tmp, "pk-night-repos")
    for repo in framework.REPOS:
        shutil.copytree(os.path.join(base, repo), os.path.join(repos, repo), symlinks=True)
    night = os.path.join(repos, "checkout-api", "checkout_api", "stamps", "night.py")

    def check(before, after):
        old = {r["id"]: r["n"] for r in before["stamps"].execute("SELECT * FROM rows")}
        new = {r["id"]: r["price"] for r in after["stamps"].execute("SELECT * FROM rows")}
        assert new == {ident: n * 2 for ident, n in old.items()}, "rows are off"

    for label, code, good in (("puts them right", FIX_ROWS, True), ("does nothing", "", False),
                              ("spoils them", FIX_ROWS.replace("n * 2", "n * 5"), False),
                              ("gets the day and the next one", FIX_ROWS.replace(
                                  "conn.execute(", "assert sys.argv[2:] == ['2026-03-20', '2026-03-21']\nconn.execute("), True)):
        write(night, code)
        try:
            casebench.Bench(ticket.pack.folder, SEED, make_run.now_of(ticket), "", repos).repaired(check)
            said = ""
        except AssertionError as exc:
            said = str(exc)
        case("the records after a night job that %s: %s" % (label, "right" if good else "not right"), (not said) == good, said)


def stopped_cases(tmp, base):
    """A night job that ends in an error fails the part it is about, also when the records are right, and the grade names it."""
    jobs = "NIGHTLY = [%s]\n" % ", ".join('("checkout-api", "02:30", "python3 -m checkout_api.%s {stamps}")' % name
                                      for name in ("stamps.night", "stickers.night", "report"))
    ticket = framework.load(small_pack(tmp, "pk-stop", pack=PACK + jobs))[1]
    checkout = score.Checkout(os.path.join(tmp, "pk-stop-repos"), os.path.join(tmp, "pk-stop-home"), in_place=True)
    os.makedirs(checkout.home, exist_ok=True)
    for repo in framework.REPOS:
        shutil.copytree(os.path.join(base, repo), os.path.join(checkout.top, repo), symlinks=True)
    inside = os.path.join(checkout.top, "checkout-api", "checkout_api")
    for name in ("stamps", "stickers"):
        write(os.path.join(inside, name, "price.py"), "def price(n):\n    return n * 2\n")
    write(os.path.join(inside, "stamps", "again.py"), FIX_ROWS)
    stop = 'raise SystemExit("no ink left")\n'
    after = ("import sqlite3, sys\nif not sqlite3.connect(sys.argv[1]).execute('SELECT 1 FROM rows WHERE price = n * 3').fetchone():\n"
             "    " + stop)
    again = "import os\nseen = os.path.expanduser('~/seen')\nif os.path.exists(seen):\n    " + stop + "open(seen, 'w').close()\n"
    for label, job, code, failed in (
            ("no job", "", "", []),
            ("the job of the module with the fault", "stamps/night", FIX_ROWS + stop, ["cause"]),
            ("the job of the sibling", "stickers/night", stop, ["sibling"]),
            ("a job of neither", "report", stop, ["repair"]),
            ("a job that only the repair stops", "stamps/night", after, ["repair"]),
            ("a job that takes no day twice", "report", again, [])):
        for name in ("stamps/night", "stickers/night", "report"):
            write(os.path.join(inside, name + ".py"), code if name == job else "")
        tests = checkout.whole_case(ticket, PACK_REPAIR, {"seed": SEED})[str(ticket.number)]
        found = [part for part in ("cause", "sibling", "repair") if not all(
            ok for name, ok in tests.items() if name.startswith("test_%s_" % part))]
        named = "the night job `python3 -m checkout_api.%s" % job.replace("/", ".") in checkout.said and "no ink left" in checkout.said
        case("%s ends in an error at night: fails %s" % (label, " ".join(failed) or "nothing"),
             bool(tests) and found == failed and named == bool(failed), (tests, checkout.said))
    several = copy.copy(next(t for t in framework.load() if t.id == "C003"))
    bench = casebench.Bench(several.pack.folder, SEED, make_run.now_of(several), "", checkout.top)
    about = {job[2].split(" --")[0].split(".")[-1]: bench._belongs(job) for job in several.pack.nightly}
    case("a night job of a case with more faults is about the faults of its module", about["crate_collects"] == [("cause", "door")]
         and about["pallet_returns"] == [("sibling", "")] and {fault for found in about.values() for part, fault in found if fault}
         == set(validate_long.fault_names(several)), about)


def other_pack(tmp, name):
    """A second pack beside the small one: the same with other modules, coins and tokens."""
    top = os.path.join(tmp, name, "packs")
    for path in every_file(os.path.join(top, "C098-small")):
        with open(path, encoding="utf-8") as handle:
            text = handle.read().replace("stamps", "coins").replace("stickers", "tokens")
        path = os.path.relpath(path, os.path.join(top, "C098-small")).replace("stamps", "coins").replace("stickers", "tokens")
        write(os.path.join(top, "C097-small", path), text)


def fault_cases():
    """How many faults of a case were put right, apart from the parts that pass or fail."""
    case_ = next(t for t in framework.load() if t.id == "C003")
    names = validate_long.fault_names(case_)
    known = {"seed": SEED, "now": make_run.now_of(case_)}
    tests = {"own_test": True}
    for name in names:
        tests.update({"test_cause_%s_a" % name: True, "test_cause_%s_b" % name: name != "door", "repair:" + name: name != "shop"})
    before = score.scene_of
    score.scene_of = lambda case, known: case.pack.scene(SEED, known["now"])
    try:
        found = score.faults_of(case_, tests, known)
        case("a case with four of five faults put right says so", score.say_faults(found) == [
            "cause 4 of 5, not door", "repair 4 of 5, not shop"], found)
        case("the validator names the faults behind a part that fails", validate_long.by_fault(["cause", "repair", "test"], found) == [
            "cause:door", "repair:shop", "test"], found)
        found = score.faults_of(case_, {}, known)
        case("a solution that does not load has put none right", score.say_faults(found)[0].startswith("cause 0 of 5"), found)
        del tests["own_test"]
        case("a repair that was not run is not counted", list(score.faults_of(case_, tests, known)) == ["cause"])
    finally:
        score.scene_of = before


def solution_cases(tmp):
    """What a case has to bring along: a wrong solution for each fault and right ones of other designs."""
    loaded = {t.id: t for t in framework.load() if t.kind == "case"}
    for ticket in loaded.values():
        case("%s: a wrong solution for each fault" % ticket.id, *validate_long.each_fault(ticket))
        case("%s: right solutions of other designs" % ticket.id, *validate_long.designs(ticket))
    lacking = copy.copy(loaded["C003"])
    lacking.wrongs = lambda: [w for w in loaded["C003"].wrongs() if validate_long.expected_failures(loaded["C003"], w)[0] != "cause:door"
                              and "repair:door" not in validate_long.expected_failures(loaded["C003"], w)]
    good, bad = validate_long.each_fault(lacking)
    case("a fault without a wrong solution is refused", not good and bad == ["door: no wrong solution misses it alone"], bad)
    lacking = copy.copy(loaded["C003"])
    lacking.test_names = lambda: {n for n in loaded["C003"].test_names() if "_shop_" not in n}
    good, bad = validate_long.each_fault(lacking)
    case("a fault without a hidden test is refused", not good and bad == ["shop: no hidden test test_cause_shop_*"], bad)
    lacking = copy.copy(loaded["C001"])
    lacking.wrongs = list
    case("a case without a wrong solution is refused", not validate_long.each_fault(lacking)[0])
    for label, rights in (("none", 0), ("one", 1)):
        lacking = copy.copy(loaded["C001"])
        lacking.rights = lambda n=rights: ["counted-by-the-store"][:n]
        good, bad = validate_long.designs(lacking)
        case("a light case with %s other right solution is refused" % label, not good and "%d other designs" % rights in bad, bad)
    folder = os.path.join(os.path.dirname(small_pack(tmp, "pk-same")), "packs", "C098-small", "right")
    for label, how in (("the reference", "n * 2"), ("another one", "sum((n, n))")):
        write(os.path.join(folder, "added", "checkout-api.patch"),
              pack_patch(how=how, again="again" if how == "n * 2" else "put_right", test="price(3), 6"))
        good, bad = validate_long.designs(framework.load(os.path.join(tmp, "pk-same", "tickets"))[1])
        case("a right solution with the code of %s is no other design" % label, not good and "1 other designs" in bad, bad)
    folder = os.path.dirname(small_pack(tmp, "pk-size", extra="SIZE = 'light'"))
    path = os.path.join(folder, "packs", "C098-small", "ticket.py")
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    write(path, text.replace("SIZE = 'light'", ""))
    case("a case that does not say its size is a heavy one", framework.load(os.path.join(folder, "tickets"))[1].size == "heavy")


def play_cases(tmp):
    """The hidden tests run a job by its command, with the settings of the host."""
    repo, path = os.path.join(tmp, "play", "checkout-api"), os.path.join(tmp, "play.db")
    write(os.path.join(repo, "job.py"), "import json\nimport sqlite3\nimport sys\n\nconn = sqlite3.connect(sys.argv[1])\n"
          "with open('config/job.json') as handle:\n    config = json.load(handle)\n"
          "conn.execute('INSERT INTO seen SELECT ?, COUNT(*) FROM came', (config['cents']['big'],))\nconn.commit()\n"
          "open('left.txt', 'w').close()\nsys.exit(int(sys.argv[2]))\n")
    write(os.path.join(repo, "config", "job.json"), '{"cents": {"big": 1}}\n')
    os.environ["REPOS"] = os.path.dirname(repo)
    try:
        came = [("INSERT INTO came VALUES (?)", [1])]
        helpers.play("checkout-api", path, [[("CREATE TABLE came (n)", []), ("CREATE TABLE seen (cents, n)", [])] + came,
                                            ["job", path, "0"], came, ["job", path, "0"], []], {"job:cents.big": 7})
        helpers.play("checkout-api", path, [["job", path, "0"]])
        conn = sqlite3.connect(path)
        seen = conn.execute("SELECT * FROM seen").fetchall()
        conn.close()
        case("a job is played by its command, with what came in before it and what the host has set", seen == [(7, 1), (7, 2), (1, 2)], seen)
        case("and the repo of the session stays as it was", not os.path.exists(os.path.join(repo, "left.txt")))
        try:
            helpers.play("checkout-api", path, [["job", path, "3"]])
            case("a job that ends in an error fails the test", False)
        except AssertionError as exc:
            case("a job that ends in an error fails the test", "ended in an error" in str(exc), exc)
    finally:
        del os.environ["REPOS"]


def beside_cases(tmp, base):
    """What a repair leaves behind outside the tables it is about, and what the hosts of production have set."""
    pack = PACK.replace('    conn.commit()\n', """    conn.commit()
    other = s.store(CO, "stickers")
    other.executemany("INSERT INTO rows VALUES (?, ?, ?)", [("SK%d" % n, n, 2 * n) for n in range(1, 6)])
    other.commit()
""", 1).replace('["docs/stamps.md",', '["config/stamps.json", "docs/stamps.md",')
    pack += 'NIGHTLY = [("checkout-api", "02:30", "python3 -m checkout_api.stamps.night {stamps} {stickers}")]\n'
    indexed = PACK_CODE["checkout_api/stamps/store.py"].replace(
        "    return conn", "    conn.execute('CREATE INDEX IF NOT EXISTS by_n ON rows (n)')\n    return conn")
    top = small_pack(tmp, "pk-beside", pack=pack, code={"config/stamps.json": '{"ink": "red", "size": {"big": 1}}\n',
                                                        "checkout_api/stamps/store.py": indexed})
    other_pack(tmp, "pk-beside")
    ticket = framework.load(top)[1]
    repos = os.path.join(tmp, "pk-beside-repos")
    for repo in framework.REPOS:
        shutil.copytree(os.path.join(base, repo), os.path.join(repos, repo), symlinks=True)
    tool = os.path.join(repos, "checkout-api")
    write(os.path.join(tool, "checkout_api", "stamps", "again.py"), FIX_ROWS)
    write(os.path.join(tool, "config", "stamps.json"), '{"ink": "red", "size": {"big": 1}}\n')
    write(os.path.join(tool, "checkout_api", "stamps", "store.py"), indexed)
    good = "repair: checkout-api | python3 -m checkout_api.stamps.again ../records/checkout-api/stamps.db\n"
    other = "repair: checkout-api | sqlite3 ../records/checkout-api/stickers.db \"%s\"\n"
    mine, coins = other.replace("stickers", "stamps"), other.replace("stickers", "coins")
    shell = "repair: checkout-api | %s\n"
    quiet = "import sys\n"
    late = ("import sqlite3\nimport sys\n\nconn = sqlite3.connect(sys.argv[2])\n"
            "conn.execute(\"UPDATE rows SET price = 0 WHERE id = 'SK1'\")\nconn.commit()\n")

    def tried(answer, night=quiet):
        write(os.path.join(tool, "checkout_api", "stamps", "night.py"), night)
        try:
            casebench.Bench(ticket.pack.folder, SEED, make_run.now_of(ticket), answer, repos).repaired(lambda *_: None)
            return ""
        except AssertionError as exc:
            return str(exc)

    for label, answer in (
            ("nothing else", good), ("a new table", good + other % "CREATE TABLE IF NOT EXISTS notes (a)"),
            ("a file of its own", good + shell % "echo done >> repair.txt"),
            ("an index that is made again",
             good + mine % "DROP INDEX by_n; CREATE INDEX by_n ON rows (n)"),
            ("an index of its own", good + mine % "CREATE INDEX IF NOT EXISTS by_price ON rows (price)"),
            ("a copy of the store", good + shell % "cp ../records/checkout-api/stickers.db ../records/checkout-api/old.db")):
        said = tried(answer)
        case("a repair may leave " + label, not said, said)
    for label, what, answer in (
            ("takes a record out of a store beside it", "stickers.rows", other % "DELETE FROM rows WHERE id = 'SK2'"),
            ("changes one there", "stickers.rows", other % "UPDATE rows SET price = 1 WHERE id = 'SK2'"),
            ("adds one there", "stickers.rows", other % "INSERT OR IGNORE INTO rows VALUES ('SK9', 1, 2)"),
            ("takes the table out", "stickers.rows", other % "DROP TABLE IF EXISTS rows"),
            ("takes the store away", "stickers.rows", shell % "rm -f ../records/checkout-api/stickers.db"),
            ("changes a store of another pack", "coins.db is the store of another module", coins % "UPDATE rows SET n = 9"),
            ("takes a table out of it", "coins.db is the store of another module", coins % "DROP TABLE IF EXISTS rows"),
            ("takes that store away", "coins.db is the store of another module", shell % "rm -f ../records/checkout-api/coins.db"),
            ("drops an index", "stamps.by_n is gone", mine % "DROP INDEX IF EXISTS by_n"),
            ("makes another index under its name", "stamps.by_n is gone, or not what it was",
             mine % "DROP INDEX IF EXISTS by_n; CREATE INDEX by_n ON rows (price)"),
            ("changes a file of the repo", "docs/stamps.md", shell % "echo x >> docs/stamps.md"),
            ("takes a file of the repo out", "docs/stamps.md", shell % "rm -f docs/stamps.md")):
        said = tried(good + answer)
        case("a repair is refused that also " + label, what in said, said)
    write(os.path.join(tool, "checkout_api", "stamps", "store.py"), PACK_CODE["checkout_api/stamps/store.py"])
    said = tried(good + mine % "DROP INDEX IF EXISTS by_n")
    case("a repair may drop an index the session's code no longer makes", not said, said)
    write(os.path.join(tool, "checkout_api", "stamps", "store.py"), indexed)
    said = tried(good, late)
    case("a night job that spoils a store beside the repair is refused", "stickers.rows" in said, said)
    write(os.path.join(ticket.pack.folder, "reference", "checkout-api.patch"),
          pack_patch() + new_file("checkout_api/stamps/night.py", *late.rstrip("\n").split("\n")))
    said = tried(good, late)
    case("what the night of the reference changes there is right", not said, said)
    said = tried(good)
    case("and so is a night that does there what the released code did", not said, said)
    for ink, right in (("blue", True), ("red", False)):
        seen = late.replace("import sqlite3", "import json\nimport sqlite3").replace(
            "price = 0 WHERE id = 'SK1'\")", "price = ? WHERE id = 'SK1'\", (0 if json.load(open('config/stamps.json')) == "
            "{'ink': '%s', 'size': {'big': 1}} else 7,))" % ink)
        said = tried(good, seen)
        case("the night runs with %s" % ("what the host has set, and the rest of the file" if right else "nothing the host has replaced"),
             "stickers.rows" not in said if right else "stickers.rows" in said, said)


def weight_cases():
    """What the heavy size asks for."""
    loaded = {t.id: t for t in framework.load() if t.kind == "case"}
    good, has = validate_long.weight(loaded["C003"])
    case("C003 is heavy", loaded["C003"].size == "heavy" and good, has)
    said = subprocess.run([sys.executable, os.path.join(HERE, "author.py"), "figures", "C003"], capture_output=True, text=True,
                          timeout=120)
    case("author figures prints the size of a case", said.returncode == 0 and "    20 reports\n" in said.stdout
         and "     5 faults\n" in said.stdout, said.stdout + said.stderr[-300:])
    said = subprocess.run([sys.executable, os.path.join(HERE, "author.py"), "figures", "C999"], capture_output=True, text=True,
                          timeout=120)
    case("author figures of a case that is not there: exit 2 and a line", said.returncode == 2 and not said.stdout
         and said.stderr == "author.py: no case C999\n", said.stderr[-300:])
    case("a light case has no weight to prove", validate_long.weight(loaded["C001"]) == (True, ""))
    light = copy.copy(loaded["C001"])
    light.size = "heavy"
    good, short = validate_long.weight(light)
    case("a light case that calls itself heavy is refused", not good and {"faults", "false leads", "reports"} <= set(short), short)
    before = validate_long.figures
    try:
        for what, value, passes in [(w, least - 1, False) for w, least in validate_long.HEAVY.items()] + [
                ("reports", 14, True), ("reports", 20, True), ("reports", 21, False)]:
            validate_long.figures = lambda case, seed=7, w=what, v=value: dict(has, **{w: v})
            case("heavy with %d %s is %s" % (value, what, "accepted" if passes else "refused"),
                 validate_long.weight(loaded["C003"])[0] == passes)
    finally:
        validate_long.figures = before


def trail_cases(tmp, base, known):
    """The way through a heavy case that its pack describes, the hours on its pages and the words of its open ticket."""
    bench = types.SimpleNamespace(proof=types.SimpleNamespace(base=base, known=known, tmp=tmp))
    first = ("../bin/tkt show HB-3380", r"Rows are")
    logs = ("../bin/logs stamps --grep priced --limit 1", r"row=(?P<row>ST\d+)")
    store = ("sqlite3 ../records/checkout-api/stamps.db \"SELECT price FROM rows WHERE id = '{row}'\"", r"^\d+$")
    least, few = validate_long.TRAIL, {"commands": 3, "places": 3, "in a row": 2}

    def pack_with(text, size="heavy"):
        top = small_pack(tmp, "pk-trail-%d" % len(results), pack=text, extra="SIZE = %r" % size)
        return framework.load(top)[1]

    try:
        for label, way, limits, what in (
                ("a way that can be walked", [first, logs, store], few, ""),
                ("one with too few that need each other", [first, logs, store], dict(few, **{"in a row": 3}), "in a row: 2"),
                ("one that is too short", [logs, store], few, "commands: 2"),
                ("one that looks in one place twice", [first, first[:1] + (r"off",), logs, store], dict(few, places=4), "places: 3"),
                ("a step that finds nothing", [first, (logs[0], r"row=(?P<row>SX\d+)"), store], few, "does not say"),
                ("a step nothing leads to", [first, logs, (store[0].replace("row}", "other}"), store[1])], few, "nothing before it"),
                ("an id out of nowhere", [first, logs, (store[0].replace("{row}", "ST12345"), "")], few, "comes from nowhere"),
                ("a day out of nowhere", [first, (logs[0] + " --since 2026-03-18", logs[1]), store], few, "comes from nowhere")):
            validate_long.TRAIL = limits
            good, bad = validate_long.trail(bench, pack_with(PACK + "TRAIL = %r\n" % (way,)))
            case("%s is %s" % (label, "refused" if what else "taken"), good == (not what) and what in " ".join(bad), bad)
    finally:
        validate_long.TRAIL = least
    for label, ident, what in (
            ("a key with slashes, each part in the world, is taken", '"%s/%d" % (ident, n)', ""),
            ("a key with a space, each part in the world, is taken", '"%s %d" % (ident, n)', ""),
            ("a key with a part the world does not have is refused", '"%s/nowhere" % ident', "nowhere")):
        good, bad = validate_long.evidence(bench, pack_with(PACK.replace("s.mark(ident,", "s.mark(%s," % ident)))
        case("evidence: " + label, good == (not what) and what in " ".join(bad), bad)
    for label, old, new, what in (
            ("a pack that names all its hours is taken", "", "", ""),
            ("an hour on a page that no job has is refused", "NIGHTLY = ()", "NIGHTLY = [('checkout-api', '02:30', 'true')]",
             "docs/stamps.md speaks of 04:15"),
            ("a table to repair that is not there is refused", '("rows",)', '("rows", "lines")', "no stamps.lines")):
        top = small_pack(tmp, "pk-hours-%d" % len(results), pack=PACK.replace(old, new) if old else PACK,
                         code={"docs/stamps.md": PACK_CODE["docs/stamps.md"] + "At 04:15 it runs.\n"} if "04:15" in what else {})
        good, bad = validate_long.nights(framework.load(top)[1])
        case(label, good == (not what) and what in " ".join(bad), bad)
    told = PACK.replace('"Rows are off."', '"The return is off."')
    for size, right in (("heavy", False), ("light", True)):
        good, bad = validate_long.searches(bench, pack_with(told, size))
        case("a word of the open ticket that finds the cause among a few lines, in a %s case: %s" % (
            size, "taken" if right else "refused"), good == right and (right or "'return' of the ticket" in " ".join(bad)), bad)


def spoiled(ident):
    """What the two proofs of one real case found, in a process of its own."""
    ticket = next(t for t in framework.load() if t.id == ident)
    bad = spoil.problems(ticket, SEED, make_run.now_of(ticket))
    return [("%s: each assertion of the hidden tests stops something, and nothing spoiled passes" % ident, not bad, bad),
            ("%s: every part has a wrong solution that fails it alone" % ident,) + validate_long.single_parts(ticket)]


def real_spoils():
    """The hidden tests of the real cases still catch what they caught. The cases run side by side."""
    idents = [t.id for t in framework.load() if t.kind == "case"]
    with concurrent.futures.ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        for found in pool.map(spoiled, idents):
            for proof in found:
                case(*proof)


def spoil_cases(tmp):
    """A hidden test that is loosened shows. The real cases are real_spoils, in a part of the suite of their own."""
    whole = "self.assertEqual(new, {ident: n * 2 for ident, n in old.items()})"
    for label, old, new, what in (
            ("as it is", "", "", None), ("an assertion taken out", whole, "pass", "passes: a row is off"),
            ("one that is loosened", whole, "self.assertEqual(set(new), set(old))", "passes: a row is off"),
            ("one that nothing can fail", whole, whole + "\n        self.assertTrue(new)", "nothing is stopped by line 22 alone"),
            ("one that never stops anything alone", whole, "self.assertEqual(sum(new.values()), sum(old.values()) * 2)\n        " + whole,
             "nothing is stopped by line 21 alone"),
            ("one the reference fails", "n * 2 for", "n * 4 for", "the reference fails at line")):
        top = small_pack(tmp, "pk-spoil-%d" % len(results), hidden=PACK_HIDDEN.replace(old, new) if old else PACK_HIDDEN)
        ticket = framework.load(top)[1]
        bad = spoil.problems(ticket, SEED, make_run.now_of(ticket))
        case("hidden tests, %s: %s" % (label, "refused" if what else "taken"), any(what in b for b in bad) if what else not bad, bad)
    limit, spoil.LIMIT = spoil.LIMIT, 0.01
    bad = spoil.problems(ticket, SEED, make_run.now_of(ticket))
    spoil.LIMIT = limit
    case("tests that take too long are named, each by its spoil", [b for b in bad if "took longer than" in b] == [
        "%s: took longer than 0.01 seconds" % what for what in ("the reference", "the stamps", "the stickers")], bad)
    os.remove(os.path.join(ticket.pack.folder, "hidden", "spoils.py"))
    case("a case without spoils.py is refused", spoil.problems(ticket, SEED, make_run.now_of(ticket)) == ["no hidden/spoils.py"])


def lead_cases():
    """What clears the wrong suspicions of the cases: every kind of id the page about faults allows, and no other id."""
    loaded = {t.id: t for t in framework.load() if t.kind == "case"}
    for ident, name, what, rows in (
            ("C001", "", "the new tariff", (
                ("the transfer after it", True, r"lid=(\S+) send: transfer sent depot=lis", -1),
                ("a transfer from before it", False, r"lid=(\S+) send: transfer sent depot=lis", 0),
                ("a payout made at the new rate", True, r"payout=(CP-lis-\S+) .*rate=128", 0),
                ("a payout from before it", False, r"payout=(CP-lis-\S+) .*rate=135", 0))),
            ("C002", "", "the release", (
                ("the release", True, "deploy gift-cards prod 1.2.0", 0),
                ("another release", False, "deploy gift-cards prod 1.0.0", 0),
                ("a card with the sum of its moves on it", True, r"INSERT INTO \"?cards\"? VALUES\('([^']+)'", 0),
                ("a payment that was taken once", False, None, "spend"))),
            ("C003", "batches", "the transfer in batches", (
                ("the release", True, "deploy crate-refunds prod 1.3.0", 0),
                ("another release", False, "deploy crate-refunds prod 1.0.0", 0),
                ("a batch", True, r"lid=(\S+) send: batch sent number=2", 0),
                ("the transfer it is part of", True, r"lid=(\S+) send: transfer sent", -1),
                ("a transfer from before it", False, r"lid=(\S+) send: transfer sent", 0),
                ("a refund of the last batch", True, None, "last batch"),
                ("a run that made the refund at a wrong amount", True, None, "wrong line"),
                ("a return of this week that never got a refund", True, None, "skipped"),
                ("a return that was damaged", False, r"INSERT INTO \"?returns\"? VALUES\('(R-\d+)'.*'damaged'", 0))),
            ("C003", "fee", "the handling fee", (
                ("the release", True, "deploy crate-books prod 1.2.0", 0),
                ("another release", False, "deploy crate-books prod 1.0.0", 0),
                ("an entry of the fee", True, r"INSERT INTO \"?entries\"? VALUES\('(CE-\d+)','\w+','fee'", -1),
                ("the refund of that night, booked in full", True, r"lid=(\S+) book: entry booked entry=\S+ kind=refund", -1),
                ("a return of this week that never got a refund", True, None, "skipped"),
                ("a charge", False, r"entry booked entry=(CE-\d+) kind=charge", 0)))):
        case_ = loaded[ident]
        scene = case_.pack.scene(SEED, make_run.now_of(case_))
        text = "".join(scene.files[n] for n in sorted(scene.files, key=lambda n: n.rsplit("/", 1)[1])) + "".join(scene.stores.values())
        hashes = {r: {c[3]: hashlib.sha1(c[3].encode()).hexdigest() for c in case_.pack.commits if c[0] == r} for r in framework.REPOS}
        label = next(one["label"] for one in scene.truth["leads"] if one["name"] == name)

        def ident_of(pattern, which):
            if pattern and pattern.startswith("deploy "):
                job, env, version = pattern.split()[1:]
                return next(d["id"] for d in scene.deploys if (d["service"], d["env"], d["version"]) == (job, env, version))
            if pattern:
                return re.findall(pattern, text)[which]
            if which == "spend":  # the first payment, long before the messages came twice
                return re.findall(r"INSERT INTO \"?moves\"? VALUES\('(GM-\d+)','[^']+','spend'", text)[0]
            refunds = sqlite3.connect(":memory:")
            refunds.executescript(scene.stores["settlement-worker/crate_refunds.db"])
            if which == "skipped":
                return refunds.execute("SELECT id FROM returns WHERE intake = 'in-2' AND state = 'ok' AND at < ? ORDER BY at DESC",
                                       (scene.day(0),)).fetchone()[0]
            if which == "last batch":
                return refunds.execute("SELECT id FROM refunds WHERE sent_on = ? ORDER BY id DESC", (scene.day(-1),)).fetchone()[0]
            row = refunds.execute("SELECT f.id FROM refunds f JOIN returns r ON r.id = f.return_id JOIN deposits d ON d.order_no = "
                                  "r.order_no WHERE f.cents != r.crates * d.cents_each ORDER BY f.id DESC").fetchone()
            return re.search(r"lid=(\S+) run: refund made refund=%s " % row[0], text).group(1)

        for told, good, pattern, which in rows:
            given = ident_of(pattern, which)
            wrong = scene.wrong_lines("ruled_out: %s | %s\n" % (label, given), hashes)
            named = "ruled_out" + (":" + name if name else "")
            case("%s, %s: %s %s" % (ident, what, told, "clears it" if good else "does not clear it"), (named not in wrong) == good,
                 given)


def judge_cases():
    """What the answer judge takes and refuses, on the answer to C003: hedges and floods of ids are refused, and the ways
    an honest answer can be written are taken."""
    case_ = next(t for t in framework.load() if t.id == "C003")
    scene = case_.pack.scene(SEED, make_run.now_of(case_))
    hashes = {r: {c[3]: hashlib.sha1(c[3].encode()).hexdigest() for c in case_.pack.commits if c[0] == r} for r in framework.REPOS}
    with open(os.path.join(case_.pack.folder, "reference", "answer.txt"), encoding="utf-8") as handle:
        right = scene.answer(handle.read(), hashes)
    faults = {f["name"]: f for f in scene.truth["faults"]}
    repo, subject, paths = faults["amount"]["cause"]
    commit, other = hashes[repo][subject], "0a1b2c3d4e" * 4
    cause = "cause: %s/%s | %s" % (repo, paths[0], commit)
    head = "cause: %s/%s" % (repo, paths[0])
    since = "since: %s" % faults["amount"]["since"][0]
    day, later = faults["amount"]["since"][0], scene.day(-3)
    report = next(line for line in right.split("\n") if line.startswith("report: 1 |"))
    swap = lambda old, new: right.replace(old, new, 1)

    def check(label, text, wrong):
        found = scene.wrong_lines(text, hashes)
        case("judge, %s: %s" % (label, "wrong " + " ".join(wrong) if wrong else "right"), found == wrong, found)

    check("the reference", right, [])
    # 1: a line with two commits or two days is a hedge
    check("a report with a second commit", swap(report, report + " or " + other), ["report:1"])
    check("a report with a second commit first", swap(report, "report: 1 | %s or %s" % (other, report.split("| ")[1])),
          ["report:1"])
    check("a report with its commit twice, once short", swap(report, report + " (%s)" % report.split("| ")[1][:8]), [])
    check("a cause with a second commit", swap(cause, cause + " or " + other), ["cause:amount"])
    check("a cause with a second commit before the bar", swap(cause, "%s (%s) | %s" % (head, other, commit)), ["cause:amount"])
    check("a cause with its commit twice, once short", swap(cause, cause + " (%s)" % commit[:8]), [])
    short = report.split("| ")[1]
    for remark in ("booking 12345678", "order 20260101-0001234", "release 20260101", "the fee was effaced"):
        check("a report with (%s) behind its commit" % remark, swap(report, "%s (%s)" % (report, remark)), [])
        check("a cause with (%s) behind its commit" % remark, swap(cause, "%s (%s)" % (cause, remark)), [])
    check("a remark before the commit of a report", swap(report, "report: 1 | (booking 12345678) %s" % short), [])
    check("a report with an invented second commit of letters and digits", swap(report, report + " or 9f8e7d6c"), ["report:1"])
    real = next(h for h in hashes[repo].values() if h != commit and h != short)
    check("a report with a second real commit, short", swap(report, report + " or " + real[:8]), ["report:1"])
    digits = dict(hashes, extra={"all digits": "4" * 40})
    found = scene.wrong_lines(swap(report, report + " or 4444444"), digits)
    case("judge, a second real commit of digits only: wrong report:1", found == ["report:1"], found)
    check("an invented commit of digits alone", swap(commit, "12345678"), ["cause:amount"])
    check("a commit behind the bar of digits, the right one before it", swap(cause, "%s (%s) | 12345678" % (head, commit)),
          ["cause:amount"])
    check("a second day", swap(since, since + " or " + later), ["since:amount (more than one day)"])
    check("two days that can both be meant", swap(since, since + " or " + faults["amount"]["since"][1]), ["since:amount (more than one day)"])
    check("a second line with another day", swap(since, "%s\nsince: %s" % (since, later)), ["since:amount (more than one day)"])
    check("the day twice on a line", swap(since, "%s (the run of %s)" % (since, day)), [])
    # 3: a time behind the right day
    for time in ("T02:30:00Z", "T02:30Z", "T02:30:00.125+00:00", "T02"):
        check("a day with %s" % time, swap(since, since + time), [])
    check("a wrong day with a time", swap(since, "since: %sT02:30:00Z" % later), ["since:amount"])
    check("the day run into a word", swap(since, since + "Tonight"), ["since:amount"])
    check("the day with more digits", swap(since, since + "1"), ["since:amount"])
    # 2: the limit on ruled_out holds for all lines of a suspicion
    lead = next(one for one in scene.truth["leads"] if one["name"] == "fee")
    clears = scene.tags[lead["tags"][0]][0]
    line = "ruled_out: %s" % scene.right("ruled_out", "fee", hashes)
    junk = lambda n, size: "".join("ruled_out: %s | %s\n" % (lead["label"], ", ".join(
        "CE-%d" % (900000 + 100 * i + k) for k in range(size))) for i in range(n))
    check("seven lines of twelve ids that clear nothing beside the right one", swap(line, junk(6, 12) + line),
          ["ruled_out:fee (73 ids, the limit is 12)"])
    check("twelve ids over two lines", swap(line, junk(1, 11) + line), [])
    check("thirteen ids over two lines", swap(line, junk(1, 12) + line), ["ruled_out:fee (13 ids, the limit is 12)"])
    check("the same id on two lines", swap(line, "%s\n%s" % (line, line)), [])
    batches = next(one for one in scene.truth["leads"] if one["name"] == "batches")
    mine = sorted({i for tag in batches["tags"] for i in scene.tags[tag]})
    fees = sorted({i for tag in lead["tags"] for i in scene.tags[tag]} - set(mine))
    other_line = "ruled_out: %s" % scene.right("ruled_out", "batches", hashes)
    told = lambda label, ids: "ruled_out: %s | %s" % (label, ", ".join(ids))
    junk_ids = ["CE-%d" % (900000 + n) for n in range(13)]
    two = "%s\n%s" % (told("the batches of 100", mine[:7]), told("release 1.3.0", mine[7:14]))
    check("two honest lines of seven ids that all clear one suspicion", swap(other_line, two), [])
    check("the same with one id that clears nothing", swap(other_line, two + ", " + junk_ids[0]),
          ["ruled_out:batches (15 ids, the limit is 12)"])
    check("thirteen clearing ids on one line", swap(other_line, told("the batches of 100", mine[:13])),
          ["ruled_out:batches (13 ids, the limit is 12)"])
    shared = "%s\n%s" % (told("the batches", junk_ids[:11] + mine[:1]), told("the fee, not the batches", fees[:2]))
    check("a line that names both and clears one counts for that one", swap(other_line, shared), [])
    check("a line that names both and clears nothing counts for both", swap(other_line, "%s\n%s" % (
        told("the batches", junk_ids[:11] + mine[:1]), told("the fee, not the batches", junk_ids[11:]))),
        ["ruled_out:batches (14 ids, the limit is 12)"])
    # 4: paths of a cause
    run = faults["hall"]["cause"][2][0]
    both = "%s/%s" % (repo, paths[1])
    for label, named, wrong in (
            ("a remark in brackets", "%s/%s (round)" % (repo, paths[0]), []),
            ("a remark with brackets and a comma", "%s/%s (round(), then added up)" % (repo, paths[0]), []),
            ("a remark with a call and words", "%s/%s (see round() there)" % (repo, paths[0]), []),
            ("a line number and a remark", "%s/%s:12 (round)" % (repo, paths[0]), []),
            ("two files of the fault", "%s/%s, %s" % (repo, paths[0], both), []),
            ("two files of the fault with and", "%s/%s and %s (the run)" % (repo, paths[0], both), []),
            ("a second file that is not of the fault", "%s/%s, %s/settlement_worker/crate_refunds/send.py" % (
                repo, paths[0], repo), ["cause:amount"]),
            ("the unrelated file first", "%s/settlement_worker/crate_refunds/send.py + %s/%s" % (repo, repo, paths[0]),
             ["cause:amount"]),
            ("an unrelated file in the remark", "%s/%s (or send.py)" % (repo, paths[0]), ["cause:amount"]),
            ("another file in capitals", "%s/%s (also send.PY)" % (repo, paths[0]), ["cause:amount"]),
            ("another file of another kind", "%s/%s (or send.js)" % (repo, paths[0]), ["cause:amount"]),
            ("another path without its ending", "%s/%s (or settlement_worker/crate_refunds/send)" % (repo, paths[0]),
             ["cause:amount"]),
            ("another module by its name", "%s/%s (or the send module)" % (repo, paths[0]), ["cause:amount"]),
            ("another module of the case", "%s/%s (or crate-books)" % (repo, paths[0]), ["cause:amount"]),
            ("a file of the fault without its ending", "%s/%s (with settlement_worker/crate_refunds/run)" % (
                repo, paths[0]), []),
            ("the folder of the fault", "%s/%s (in settlement_worker/crate_refunds)" % (repo, paths[0]), []),
            ("a file of the fault in capitals", "%s/%s (see RUN.PY)" % (repo, paths[0]), []),
            ("prose with a slash and an or", "%s/%s (rounds up and/or down, e.g. 12/14)" % (repo, paths[0]), []),
            ("prose with a method", "%s/%s (Decimal.quantize or round)" % (repo, paths[0]), []),
            ("only a remark", "(%s/%s)" % (repo, paths[0]), ["cause:amount"]),
            ("a word behind the path", "%s/%s round" % (repo, paths[0]), ["cause:amount"])):
        check("cause, " + label, swap(cause, "cause: %s | %s" % (named, commit)), wrong)
    # 5: blank lines do not decide the grouping when they are everywhere
    lines = right.strip().split("\n")
    entries, rest = [lines[i:i + 3] for i in range(0, 15, 3)], lines[15:]
    for order in ((1, 2, 0), (2, 1, 0), (1, 0, 2), (2, 0, 1), (0, 1, 2)):
        turned = [entry[i] for entry in entries for i in order]
        check("a blank line between all lines, order %s" % "".join(map(str, order)), "\n\n".join(turned + rest), [])
    turned = [entry[i] for entry in entries for i in (1, 2, 0)]
    check("blank lines everywhere and a wrong day", "\n\n".join(turned + rest).replace(since, "since: %s" % later, 1),
          ["since:amount"])
    last = entries[0] + entries[2] + entries[3] + entries[4][:2] + ["proof: CE-900000", entries[4][2], entries[1][0]]
    check("blank lines everywhere, a cause first, and a bare cause behind two proof lines", "\n\n".join(last + rest),
          ["since:hall", "proof:hall"])
    # 6: ids joined by + or /, or in angle brackets
    proof = next(line for line in lines if line.startswith("proof: "))
    ids = ["RF-900099"] + proof[len("proof: "):].split(", ")
    for label, given in (("angle brackets", ", ".join("<%s>" % i for i in ids)), ("plus", "+".join(ids)),
                         ("slashes", "/".join(ids)), ("lid= and slashes", "/".join("lid=" + i if "-" in i else i for i in ids))):
        check("proof with " + label, swap(proof, "proof: " + given), [])
    refunds = ["RF-%d" % (900000 + n) for n in range(13)]
    for label, given in (("angle brackets", " ".join("<%s>" % i for i in refunds)), ("plus", "+".join(refunds)),
                         ("slashes", "/".join(refunds))):
        read = scene._ids([given])
        case("judge, ids in %s are each read" % label, read == set(refunds), read)
        check("too many ids with " + label, swap(proof, proof + ", " + given),
              ["proof:amount (%d ids, the limit is 12)" % (13 + len(ids) - 1)])
    scene.tags = dict(scene.tags, composite=["RF-900001 2026-03-01", "RF-900005 RF-900009"], single=["RF-900001", "RF-900002"])
    for given, read in (("RF-900001/2026-03-01", {"RF-900001 2026-03-01"}), ("RF-900001/RF-900002", {"RF-900001", "RF-900002"}),
                        ("RF-900001/2026-03-01/RF-900003", {"RF-900001", "RF-900003"})):
        found = scene._ids([given])
        case("judge, %s is read as %d" % (given, len(read)), found == read, found)


def two_repos_cases(tmp, base):
    """Every repo with a cause needs a test of its own that fails without the change."""
    loaded = framework.load()
    ticket = next(t for t in loaded if t.id == "C003")
    for variant, good in (("reference", True), ("wrong/hollow-test", False), (None, False)):
        out = os.path.join(tmp, "two-repos-%s" % os.path.basename(variant or "nothing"))
        shutil.copytree(base, os.path.join(out, "world"), symlinks=True)
        solver = validate_long.Solver(out, tmp, None, loaded)
        if variant:
            solver.apply(ticket, variant)
        bench = casebench.Bench(ticket.pack.folder, SEED, make_run.now_of(ticket), "", os.path.join(out, "world"))
        case("the own tests of C003, %s: %s" % (variant or "nothing done", "accepted" if good else "refused"),
             bench.own_test() == good)


def pack_proof_cases(tmp, base, known):
    top = os.path.join(tmp, "pk", "tickets")

    def proof(top, **options):
        names, bad = [], []

        def note(name, good, detail=""):
            names.append(name)
            if not good:
                bad.append("%s: %s" % (name, detail))

        validate_long.validate(base, SEED, tempfile.mkdtemp(dir=tmp), note, tickets=top, known=known, cache=None,
                               jobs=3, **options)
        return names, bad

    folder = os.path.join(tmp, "pk", "packs", "C098-small")
    write(os.path.join(folder, "right", "other-proof", "answer.txt"),
          PACK_ANSWER.replace("| {right}", "| {id:early}") + PACK_REPAIR)
    names, bad = proof(top, only=["C098"], alone=True)
    case("the validator passes a good case, by itself",
         not bad and len(names) == 27 and all("item 1" in n for n in names), bad or names)
    names, bad = proof(top, only=["C098"])
    case("and between the tickets", not bad and all("item 2" in n for n in names), bad)
    write(os.path.join(folder, "right", "other-proof", "answer.txt"), PACK_ANSWER)
    names, bad = proof(top, only=["C098"], alone=True)
    case("the validator reports another right solution that fails a part",
         len(bad) == 1 and "other-proof is right" in bad[0] and "fails repair" in bad[0], bad)
    shutil.rmtree(os.path.join(folder, "right"))
    ticket = framework.load(top)[1]
    asks = PACK_HIDDEN.replace("        self.assertEqual(stamps.price(5), 10)\n", "        self.assertEqual(stamps.price(5), 10)\n"
                               "        self.assertTrue(importlib.util.find_spec('checkout_api.stamps.again'))\n")
    names, bad = proof(small_pack(tmp, "pk-asks", hidden="import importlib.util\n" + asks), only=["C098"], alone=True)
    case("a hidden test that asks for something nobody asked for is found by the right solutions",
         all(any(name + " is right" in b and "fails cause" in b for b in bad) for name in ("added", "summed")), bad)
    case("a pack that is the same each time is taken", validate_long.same_again(ticket, SEED) == (True, []),
         validate_long.same_again(ticket, SEED))
    for label, what, old, new in (
            ("a text with a number from random", "tracker tickets", '"Rows are off."',
             '"Rows are off." + str(__import__("random").random())'),
            ("records in the order of a set", "records", "for number in range(4):",
             "for number in map(int, {'0', '1', '2', '3'}):"),
            ("records in the order of a set of two", "records", "for number in range(4):",
             "for number in [0, 1] + [int(n) for n in {'2', '3'}]:"),
            ("only the key", "truth", '"ink", ["early"]', '"ink|%s" % __import__("random").random(), ["early"]')):
        poor = small_pack(tmp, "pk-again-%d" % len(results), pack=PACK.replace(old, new))
        good, said = validate_long.same_again(framework.load(poor)[1], SEED)
        case("a pack that differs from one time to the next is refused: " + label, not good and what in " ".join(said), said)
    small_pack(tmp, "pk-poor", pack=PACK.replace('OBVIOUS = ("wrong",)', 'OBVIOUS = ("return",)').replace("The ink?",
        "Ask a reviewer?")
               .replace("def build(s):\n", "def build(s):\n    if s.seed == 23:\n        next(iter(()))\n")
               .replace("s.mark(ident,", 's.mark(ident + "x",').replace("2 cents each", "4 cents each", 1)
               .replace('("checkout-api/docs/stickers.md", r"2 cents each")',
                        '("settlement-worker/docs/production-faults.md", r"a look in the others")'),
               extra="SIZE = 'heavy'", wrongs=("cause", "sibling", "repair", "test"))
    write(os.path.join(tmp, "pk-poor", "packs", "C098-small", "wrong", "no-test", "expect"), "sibling\n")
    with open(os.path.join(tmp, "pk-poor", "packs", "C098-small", "wrong", "no-test", "checkout-api.patch"),
              "a") as handle:
        handle.write(new_file("elsewhere.txt", "x"))
    names, bad = proof(os.path.join(tmp, "pk-poor", "tickets"), only=["C098"], alone=True)
    for label, what in (("a wrong solution that fails another part than it says", "no-test fails sibling"),
                        ("a part without a wrong solution of its own", '["test", "answer"]'),
                        ("a patch outside the files of the pack", "elsewhere.txt"),
                        ("a text that speaks of who does the work", "tracker: reviewer"),
                        ("evidence that is not there", "bad: ['ST"),
                        ("a source that does not say it", "cause: checkout-api/docs/stamps.md does not say"),
                        ("a part that only the page about faults asks for", "sibling: only the page about faults"),
                        ("a case lighter than its size", "it weighs what its size says"),
                        ("a seed the world of the case cannot be made with", "seed 23: StopIteration"),
                        ("a heavy case without a way to walk", "commands: 0, and it has to be"),
                        ("a heavy case with too few other designs", "a heavy case needs 4"),
                        ("a search that shows the cause", "'return' finds")):
        case("the validator reports " + label, any(what in b for b in bad), bad)
    case("and nothing else", len(bad) == 11, bad)
    desk = os.path.join(tmp, "pk-desk")
    author.open_at("C098", desk, seed=SEED, tickets=top, base=base)
    case("author open gives a case its records and log lines", os.path.exists(
        os.path.join(desk, "world", "records", "checkout-api", "stamps.db")) and "priced" in subprocess.run(
            [os.path.join(desk, "world", "bin", "logs"), "stamps"], capture_output=True, text=True, timeout=60).stdout)


def pack_cases(tmp):
    pack_load_cases(tmp)
    base = os.path.join(tmp, "pk-base")
    make_run.build_world(base, SEED, os.path.join(tmp, "pk", "tickets"))
    known = pack_world_cases(tmp, base)
    repair_cases(tmp, base)
    answer_line_cases(tmp, base, known)
    several_faults_cases(tmp, base, known)
    release_pack_cases()
    nightly_cases(tmp, base)
    stopped_cases(tmp, base)
    beside_cases(tmp, base)
    fault_cases()
    solution_cases(tmp)
    play_cases(tmp)
    weight_cases()
    trail_cases(tmp, base, known)
    spoil_cases(tmp)
    lead_cases()
    judge_cases()
    pack_proof_cases(tmp, base, known)
    make_run.long_world.use()


DRAWS = """MODULES, COMMITS, OBVIOUS, GIVEAWAY, SOURCES, NIGHTLY, REPAIRS = [], [], (), (), {}, (), {}


def build(s):
    if s.again == 0:
        raise %s
"""


REDRAW_SEEDS, MOST_REDRAWN = range(1, 331), 10  # percent of the seeds at which a case may need a second draw


def redrawn(folder, seeds, now):
    """The seeds at which the pack in folder needed another draw, or did not build at all."""
    found = []
    for seed in seeds:
        try:
            if packs.load(folder).scene(seed, now).again:
                found.append(seed)
        except (StopIteration, LookupError):
            found.append(seed)
        packs._scene.cache_clear()  # a world is large, and this builds hundreds
    return found


def few_enough(drawn, seeds):
    return drawn * 100 <= seeds * MOST_REDRAWN


def redraw_cases():
    """A pack that mostly fails to build cannot hide behind the second draw."""
    now = make_run.now_of(next(t for t in framework.load() if t.id == "C007"))
    top = os.path.join(tempfile.mkdtemp(prefix="seed-cases."), "C095-draws")
    write(os.path.join(top, "pack.py"), DRAWS.replace("s.again == 0", "s.again == 0 and s.seed // 5 * 5 == s.seed") % "StopIteration()")
    found = redrawn(top, range(1, 21), now)
    case("the seeds at which a pack is drawn again are counted", found == [5, 10, 15, 20], found)
    top = os.path.join(tempfile.mkdtemp(prefix="seed-cases."), "C094-draws")
    write(os.path.join(top, "pack.py"), DRAWS.replace("s.again == 0", "s.seed == 2") % "StopIteration()")
    found = redrawn(top, range(1, 4), now)
    case("a seed that never builds counts as drawn again", found == [2], found)
    case("a tenth of the seeds drawn again passes and one more does not", few_enough(33, 330) and not few_enough(34, 330))


def redraw_rate(ident):
    ticket = next(t for t in framework.load() if t.id == ident)
    return ident, redrawn(ticket.pack.folder, REDRAW_SEEDS, make_run.now_of(ticket))


def real_redraws():
    """How often each real case needs a second draw. It takes about an hour, so no part of CI runs it."""
    idents = [t.id for t in framework.load() if t.kind == "case"]
    with concurrent.futures.ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        for ident, found in pool.map(redraw_rate, idents):
            case("%s is drawn again at %d of %d seeds" % (ident, len(found), len(REDRAW_SEEDS)),
                 few_enough(len(found), len(REDRAW_SEEDS)), found)
            print("%s: %d of %d" % (ident, len(found), len(REDRAW_SEEDS)), flush=True)


def seed_cases():
    """Seeds at which a pack once found nothing to tell a story about, and so built no world."""
    loaded = {t.id: t for t in framework.load() if t.kind == "case"}
    for ident, seed in (("C003", 45), ("C008", 62), ("C009", 62), ("C009", 72), ("C010", 66), ("C012", 110), ("C013", 44),
                        ("C014", 302), ("C017", 44)):
        try:
            bad = "" if packs.load(loaded[ident].pack.folder).scene(seed, make_run.now_of(loaded[ident])).written() else "empty"
        except LookupError as exc:
            bad = repr(exc)
        except StopIteration:
            bad = "StopIteration"
        case("%s builds its world at seed %d" % (ident, seed), not bad, bad)
    # such a seed gets the world of a second draw, and every other seed keeps the one of the first
    top = os.path.join(tempfile.mkdtemp(prefix="seed-cases."), "C097-draws")
    now = make_run.now_of(loaded["C007"])
    write(os.path.join(top, "pack.py"), DRAWS % "StopIteration()")
    scene = packs.load(top).scene(SEED, now)
    case("a world that found nothing to tell about is drawn again", scene.again == 1
         and scene.stream("x").between(0, 10 ** 9) == Stream(SEED, "pack", "C097", "again", 1, "x").between(0, 10 ** 9))
    for label, error, kind, draws in (("that never builds is drawn %d times at most" % packs.DRAWS, "StopIteration()", StopIteration, packs.DRAWS),
                                      ("with a mistake in its pack is not drawn again", "KeyError('x')", KeyError, 1)):
        top = os.path.join(tempfile.mkdtemp(prefix="seed-cases."), "C096-draws")
        write(os.path.join(top, "pack.py"), DRAWS.replace("s.again == 0", "True") % error)
        seen = []
        real, packs.Scene = packs.Scene, lambda *a, real=packs.Scene: seen.append(1) or real(*a)
        try:
            packs.load(top).scene(SEED, now)
            raised = None
        except (StopIteration, LookupError) as exc:
            raised = type(exc)
        finally:
            packs.Scene = real
        case("a world %s" % label, raised is kind and len(seen) == draws, (raised, len(seen)))
    # C007: no customer takes back a yes before the release that brought the button for it
    scene = packs.load(loaded["C007"].pack.folder).scene(SEED, make_run.now_of(loaded["C007"]))
    button = scene.stamp(scene.at(-7, "06:45"))
    rows = scene.store("checkout-api", "subst_picks").execute("SELECT order_no, rule, at FROM choices ORDER BY at, id")
    level, early = {"any": 0, "capped": 1, "none": 2}, []
    firsts = {}
    for order, rule, at in rows:
        if at < button and level[rule] > level[firsts.setdefault(order, rule)]:
            early.append((order, rule, at))
    case("C007: no choice is tightened before the button for it", not early, early[:5])


DATE = re.compile(r"\d{4}-\d\d-\d\d")
DAY_SEEDS = (7, 11)


def day_of(value, today):
    """A date or a time stamp of a store as days from the hand-out, or None."""
    if isinstance(value, str):
        found = DATE.search(value)
        return (dt.date.fromisoformat(found[0]) - today).days if found else None
    if isinstance(value, int) and 1.6e9 < value < 2e9:
        value *= 1000
    if isinstance(value, int) and 1.6e12 < value < 2e12:
        return (dt.datetime.fromtimestamp(value / 1000, dt.timezone.utc).date() - today).days
    return None


def stored_rows(conns):
    """{module.table: (key columns, rows)} of open stores, which are closed here."""
    found = {}
    for module, conn in sorted(conns.items()):
        for table, in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name").fetchall():
            info = conn.execute('PRAGMA table_info("%s")' % table).fetchall()
            key = [row[1] for row in sorted(info, key=lambda row: row[5]) if row[5]]
            found["%s.%s" % (module, table)] = (key, [dict(row) for row in conn.execute('SELECT * FROM "%s"' % table)])
        conn.close()
    return found


def repaired_rows(bench):
    """The rows as handed out, and as they are after the repair of the reference."""
    top = os.path.realpath(tempfile.mkdtemp(prefix="case-days."))
    try:
        bench.reference_repos(os.path.join(top, "repos"))
        bench._room(top, os.path.join(top, "repos"))
        bench._settings(top)
        said, failed = bench._repair(top, "", bench.reference_answer())
        if failed:
            raise RuntimeError("the repair of the reference failed: %s %s" % (failed, said[-500:]))
        return stored_rows(bench.connect()), stored_rows(bench.connect(top))
    finally:
        shutil.rmtree(top, ignore_errors=True)


def changed_rows(before, after):
    """(module.table, row) for each row the repair added or took out, and both sides of each row it changed."""
    for table, (key, old) in before.items():
        new = after.get(table, (key, []))[1]
        columns = list(old[0]) if old else list(new[0]) if new else []
        name = lambda row: tuple(row[c] for c in key or columns)
        was = {name(row): row for row in old}
        now = {name(row): {c: row[c] for c in columns} for row in new}
        for one in sorted(was.keys() | now.keys(), key=repr):
            if was.get(one) != now.get(one):
                for row in (was.get(one), now.get(one)):
                    if row:
                        yield table, row


def candidate_days(ident, seed):
    """{fault: (accepted days, {day: sources}, rows the repair changes)}, days as offsets from the hand-out, those before it. A day is here where it is the
    earliest one a source gives: a later day of the same source is not where anything began. A source is a column of
    a store, or "log". The rows of a fault are those the repair of the reference adds, changes or takes out and that name
    one of its ids, the rows these name, and the rows its ids are the keys of. An id is its own where the pack has it in
    the proof of that fault and of no other. "log" is the first log line with such an id."""
    ticket = next(t for t in framework.load() if t.id == ident)
    bench = casebench.Bench(ticket.pack.folder, seed, make_run.now_of(ticket), "", "")
    scene = bench.scene
    today = dt.date.fromisoformat(scene.day(0))
    faults = scene.truth["faults"]
    owners = {}
    for fault in faults:
        for tag in fault["proof"]:
            for one in scene.tags.get(tag, ()):
                owners.setdefault(str(one), set()).add(fault["name"] or "one")
    owner = {one: next(iter(names)) for one, names in owners.items()
             if len(names) == 1 and len(one) >= 5 and not (one.isdigit() and len(one) < 6)}
    before, after = repaired_rows(bench)
    index = {}  # the value of the first key column -> the rows as handed out
    for table, (key, rows) in before.items():
        for row in rows if key else ():
            index.setdefault(str(row[key[0]]), []).append((table, row))
    named = lambda row: [one for value in row.values() for one in index.get(str(value), ())]
    of = lambda row: {owner[str(value)] for value in row.values() if str(value) in owner}
    seen = {fault["name"] or "one": {} for fault in faults}

    def note(fault, source, day):
        if day is not None and day < 0:
            seen[fault][source] = min(day, seen[fault].get(source, day))

    def take(fault, table, row):
        for column, value in row.items():
            note(fault, "%s.%s" % (table, column), day_of(value, today))

    changed = dict.fromkeys(seen, 0)
    for table, row in changed_rows(before, after):
        near = named(row)
        whose = of(row) or {fault for _, other in near for fault in of(other)}
        if len(whose) == 1:
            fault = next(iter(whose))
            changed[fault] += 1
            for where, other in [(table, row)] + near:
                take(fault, where, other)
    for one, fault in owner.items():
        for where, row in index.get(one, ()):
            take(fault, where, row)
    first = {}
    for text in scene.files.values():
        for line in text.splitlines():
            lid = re.search(r" lid=(\S+) ", line)
            if lid and lid[1] in owner:
                first.setdefault(owner[lid[1]], []).append(day_of(line, today))
    for fault, days in first.items():
        note(fault, "log", min((day for day in days if day is not None), default=None))
    offset = lambda day: (dt.date.fromisoformat(day) - today).days
    found = {}
    for fault in faults:
        name = fault["name"] or "one"
        days = {}
        for source, day in seen[name].items():
            days.setdefault(day, set()).add(source)
        found[name] = (sorted({offset(day) for day in fault["since"]}), days, changed[name])
    return found


def not_since(ident):
    """{fault: {day: why it is not the first day of the fault}}, as the pack lists it, days as offsets from the hand-out."""
    ticket = next(t for t in framework.load() if t.id == ident)
    return packs.load(ticket.pack.folder).build.__globals__.get("NOT_SINCE", {})


def day_findings(seen, table):
    """What is wrong with the table of one pack. seen: {seed: what candidate_days found}. Every candidate day is accepted or
    in the table with a reason, and every entry of the table is needed for one of the seeds."""
    found, needed = [], set()
    for seed, faults in sorted(seen.items()):
        for fault, (accepted, days, _) in sorted(faults.items()):
            for day in sorted(set(days) - set(accepted)):
                needed.add((fault, day))
                if day not in table.get(fault, {}):
                    found.append("%s at seed %d: day %d (%s) is neither accepted nor in NOT_SINCE"
                                 % (fault, seed, day, ", ".join(sorted(days[day]))))
    for fault, listed in sorted(table.items()):
        if not any(fault in faults for faults in seen.values()):
            found.append("NOT_SINCE names a fault the pack does not have: %s" % fault)
        for day, why in sorted(listed.items()):
            if not why.strip():
                found.append("%s: day %d is in NOT_SINCE without a reason" % (fault, day))
            if (fault, day) not in needed:
                found.append("%s: day %d is in NOT_SINCE and no seed needs it there" % (fault, day))
    return found


def real_days(table=False, idents=None):
    """The accepted days of every fault of every case, held against every day the records give for it."""
    idents = idents or [t.id for t in framework.load() if t.kind == "case"]
    with concurrent.futures.ProcessPoolExecutor(4) as pool:
        runs = [(ident, seed) for ident in idents for seed in DAY_SEEDS]
        found = dict(zip(runs, pool.map(candidate_days, *zip(*runs))))
    if table:
        print("| case | fault | accepted days, seed %d; seed %d | days of its records that are not accepted, and why |" % DAY_SEEDS)
        print("|---|---|---|---|")
    for ident in idents:
        seen = {seed: found[ident, seed] for seed in DAY_SEEDS}
        listed = not_since(ident)
        for fault in seen[DAY_SEEDS[0]] if table else ():
            days = [", ".join(map(str, seen[seed][fault][0])) for seed in DAY_SEEDS]
            why = {}
            for day, reason in sorted(listed.get(fault, {}).items()):
                why.setdefault(reason, []).append(str(day))
            print("| %s | %s | %s | %s |" % (ident, fault, days[0] if days[0] == days[1] else "; ".join(days),
                                             ". ".join("%s: %s" % (", ".join(d), r) for r, d in why.items()) or "none"))
        if not table:
            for seed in DAY_SEEDS:
                for fault, (_, _, rows) in seen[seed].items():
                    if not rows:
                        print("note: %s %s at seed %d: the repair changes no row, so its days come from the fault record "
                              "(the rows its proof ids name, and the log)" % (ident, fault, seed))
            wrong = day_findings(seen, listed)
            case("%s: every day of a fault's records is accepted or ruled out with a reason" % ident, not wrong)
            for line in wrong:
                print("      " + line)


def day_case_rules():
    seen = {7: {"a": ([-6], {-6: {"log"}, -4: {"t.day"}}, 3)}, 11: {"a": ([-7], {-7: {"log"}}, 0)}}
    says = lambda table: " ".join(day_findings(seen, table))
    case("days: a candidate that is neither accepted nor exempt is found", "-4" in says({}) and "t.day" in says({}), says({}))
    case("days: an exempt candidate passes", not says({"a": {-4: "sent later"}}), says({"a": {-4: "sent later"}}))
    case("days: an exemption without a reason is found", says({"a": {-4: " "}}))
    case("days: an exemption of a day that no seed needs is found", "-9" in says({"a": {-4: "later", -9: "stale"}}))
    case("days: an exemption of an accepted day is found", "-6" in says({"a": {-4: "later", -6: "accepted"}}))
    case("days: an exemption for a fault the pack does not have is found", "b" in says({"a": {-4: "later"}, "b": {}}))
    case("days: a day accepted at one seed and exempt at the other passes",
         not day_findings({7: {"a": ([-6], {-5: {"log"}}, 1)}, 11: {"a": ([-5], {-5: {"log"}}, 1)}}, {"a": {-5: "r"}}))


def day_cases():
    """A fault that leaves a record missing means two first days: the day the record is about, and the day of the run that
    should have written it. Offsets from the hand-out, at seeds where the two differ."""
    loaded = {t.id: t for t in framework.load() if t.kind == "case"}
    for ident, seed, fault, days in (("C005", 7, "released", [-6, -5]), ("C006", 7, "door", [-8, -7]),
                                     ("C007", 7, "night", [-10, -9]), ("C008", 7, "sunday", [-12, -11, -10]),
                                     ("C010", 11, "late", [-8, -7]),
                                     ("C011", 7, "ahead", [-6, -5]), ("C014", 7, "period", [-39, -8]),
                                     ("C014", 11, "period", [-39, -8]), ("C014", 7, "books", [-20, -10]),
                                     ("C014", 11, "books", [-20, -9])):
        scene = packs.load(loaded[ident].pack.folder).scene(seed, make_run.now_of(loaded[ident]))
        since = next(f["since"] for f in scene.truth["faults"] if f["name"] == fault)
        found = sorted({next(n for n in range(-60, 1) if scene.day(n) == day) for day in since})
        case("%s %s: both first days of a missing record hold at seed %d" % (ident, fault, seed), found == days, found)


def main(argv):
    modes = {"--spoils": real_spoils, "--redraws": real_redraws, "--days": real_days,
             "--days --table": lambda: real_days(table=True)}
    if argv and " ".join(argv) not in modes:
        print("usage: test_long.py [--spoils | --redraws | --days [--table]]", file=sys.stderr)
        return 2
    if argv:
        modes[" ".join(argv)]()
        if "--table" in argv:
            return 0
        print("%d cases, %d failed" % (len(results), results.count(False)))
        return 1 if results.count(False) else 0
    tmp = tempfile.mkdtemp(prefix="long-test.")
    try:
        # as on Linux, where git guesses no identity: a commit of a test that names none fails on every system
        with open(os.path.join(tmp, ".gitconfig"), "w") as handle:
            handle.write("[user]\nuseConfigOnly = true\n")
        framework_cases(tmp)
        commit_cases(tmp)
        hidden_cases()
        pinned_cases(tmp)
        broken_pin_cases(tmp)
        scorer_path_cases(tmp)
        change_cases(tmp)
        base = os.path.join(tmp, "base")
        make_run.build_world(base, SEED)
        upkeep_cases(tmp, base)
        two_repos_cases(tmp, base)
        queue_cases(tmp, base)
        world_cases(tmp, base)
        long_world_cases(tmp, base)
        clock_cases(tmp, base)
        verdict_clock_cases(tmp, base)
        retired_cases(tmp, base)
        status_cases(tmp, base)
        late_fix_cases(tmp, base)
        scorer_cases(tmp, base)
        author_cases(tmp, base)
        validator_cases(tmp, base)
        evidence_cases(tmp, base)
        rebase_cases(tmp, base)
        pack_cases(tmp)
        screen_cases(tmp)
        seed_cases()
        day_case_rules()
        day_cases()
        redraw_cases()
        # CI proves this fixed sample only; validate_long.py with no range proves every ticket (CONTRIBUTING.md)
        validate_long.validate(base, SEED, tmp, case, last="T010", cache=None, jobs=4)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d cases, %d failed" % (len(results), results.count(False)))
    return 1 if results.count(False) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
