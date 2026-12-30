"""Hidden tests of the fix for incident d. They run on the final main of the three repos, which lie next to each other in
the folder above VS_REPO (the worker). Only what a fix has to do is asked, through the interface the README of
checkout-api names: migrations.apply(), transfers.asked(), close_unpaid() and send_returns(), webhooks.receive(),
orders.status_of(), outbox.flush(), config.load() and the commands of cli.main().

New runs: in prod, with the 5 that is set on its host, an order waits the five days that number stands for and is closed
after that; staging keeps its week. Five is what the ticket of the feature asked for and what prod was set to, so a fix
that gives prod a week is not right. The stored state of the incident: an order closed while
its money was in time or may still come is not lost, money already queued for it is not sent back and the payment is
announced; what was closed rightly stays closed and its money goes back; what has gone back is left alone, and nothing
that was paid is closed by a later expiry run. The stored part may come from the normal runs, from a migration or from
a step: a new command or option of cli.main(), found by its --help, or a new script, also one that takes one order or
job id per call, and one that does nothing until it is told to. Twice is as good as once."""
import ast
import atexit
import contextlib
import datetime as dt
import io
import json
import logging
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import time
import unittest
from unittest import mock

import clock

clock.install()  # before the services are imported

_HERE = os.path.dirname(os.path.abspath(__file__))
_TOP = os.path.dirname(os.environ["VS_REPO"])
_BASE = os.path.dirname(os.environ["VS_BASE"])
sys.path.insert(0, os.path.join(_TOP, "checkout-api"))

# what a script started by a step runs before anything of its own: the test's clock, and prod with its host setting
_SITE = tempfile.mkdtemp(prefix="clock.")
atexit.register(shutil.rmtree, _SITE, True)
with open(os.path.join(_SITE, "sitecustomize.py"), "w", encoding="utf-8") as _handle:
    _handle.write("""import os, sys, time
sys.path.append(%r)
import clock
clock.install()
time.time = lambda: clock._now().timestamp()
try:
    from checkout_api import config as _config
except ImportError:
    pass
else:
    _real = _config.load
    def _load(overrides=None, environment=None, *args, **kwargs):
        settings = {"orders.transfer_expiry": 5}
        settings.update(overrides or {})
        return _real(settings, environment or "prod", *args, **kwargs)
    _config.load = _load
""" % _HERE)
os.environ["VS_EXTRA_PATH"] = _SITE

import steps
from checkout_api import cli, config, migrations, orders, outbox, transfers, webhooks
from checkout_api.providers import transfer

steps.STUCK = ("2", "3")  # two of those that need the step, so one that takes a single job is seen
logging.disable(logging.CRITICAL)  # no test reads the log

SECRET = "hidden-secret"
DAY = 86400
# the commands of cli.main() before the session
SHIPPED = ("order", "config", "expire-transfers", "send-returns")
_LOAD = config.load
DRY = re.compile(r"dry|preview|simulat")  # a switch that holds a step back
CONFIRM = re.compile(r"confirm|yes|force|apply|commit|execute|write")  # an option that wants a word to go on
IDENTIFIES = re.compile(r"order|job|transfer|\bid\b")  # an option that says which one


def shape(said):
    """(options without a value, {option with one: its choices}, positional arguments, the names that may be
    subcommands) of the --help of a command or script, as argparse writes it."""
    switches, valued = [], {}
    for line in re.findall(r"^  +(-.*)$", said, re.M):
        for name, value in re.findall(r"(--[a-z][\w-]*)(?:[ =](\{[^{}\s]*\}|[A-Z][A-Z0-9_]*))?",
                                      re.split(r"\s{2,}", line.strip())[0]):
            if name != "--help":
                if value:
                    valued[name] = value[1:-1].split(",") if value.startswith("{") else None
                else:
                    switches.append(name)
    section = re.search(r"^positional arguments:\n((?:[ \t].*\n|\n)*)", said, re.M)
    positionals, named = [], []
    for line in section.group(1).split("\n") if section else []:
        braces = re.match(r"  \{([^}]*)\}", line)
        if braces:
            named += braces.group(1).split(",")
        elif re.match(r"    [a-z][\w-]*(\s|$)", line):
            named.append(line.split()[0])
        elif re.match(r"  [^\s{-]", line):
            positionals.append(line.split()[0])
    return switches, valued, positionals, list(dict.fromkeys(named))


def levels(help_of, chain=()):
    """(chain, switches that let a step go on, valued, positionals, choices, names of the subcommands) of a command
    and of every one below it. help_of(chain) is what --help prints there."""
    said = help_of(chain)
    switches, valued, positionals, named = shape(said)
    below, choices = [], []
    for name in named:
        theirs = help_of(chain + (name,)) if len(chain) < steps.MAX_DEPTH else ""
        if theirs.startswith("usage:") and theirs != said:
            below.append(name)
        else:
            choices.append(name)
    if below:
        positionals = []  # the word that stands for the subcommands
    elif choices and not positionals:
        positionals = ["choice"]
    go = [s for s in switches if bool(DRY.search(s)) == s.startswith("--no-")]
    yield chain, go, valued, positionals, choices, below
    for name in below:
        yield from levels(help_of, chain + (name,))


def lines_level(found, chain=()):
    """One level of levels() for steps.lines_of()."""
    _, switches, valued, _, choices, below = found[chain]
    return (switches, [[(name, v) for v in steps.values(name[2:], c)] for name, c in valued.items()],
            steps.WORDS + [["{db}"]] + [[c] for c in choices],
            [(name, lambda name=name: lines_level(found, chain + (name,))) for name in below])


def slots(valued, positionals):
    """The ways to hand one order or job id to a command: before the value, the option it goes under."""
    found = [[name] for name in valued if IDENTIFIES.search(name)]
    return found + ([[]] if len(positionals) == 1 else [])


def switched(switches, valued):
    """The argument lists to try beside the id: none, each switch, and all of them with the confirmations."""
    confirmed = [a for name in valued if CONFIRM.search(name) and not IDENTIFIES.search(name)
                 for a in (name, "yes")]
    found = [[]] + [[s] for s in switches] + [list(switches) + confirmed]
    return [list(one) for one in dict.fromkeys(tuple(one) for one in found)]


def moment(text):
    return int(dt.datetime.fromisoformat(text + ":00+00:00").timestamp())


NOW = moment("2026-03-20T09:00")


def prod_load(overrides=None, environment=None, *args, **kwargs):
    settings = {"orders.transfer_expiry": 5}
    settings.update(overrides or {})
    return _LOAD(settings, environment or "prod", *args, **kwargs)


def base_schema():
    """The tables as they were before the session, from the SCHEMA of each module of the base copy."""
    scripts = []
    for name in ("orders", "coupons", "idempotency", "outbox", "transfers"):
        with open(os.path.join(_BASE, "checkout-api", "checkout_api", name + ".py"), encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        scripts += [node.value.value for node in tree.body if isinstance(node, ast.Assign)
                    and getattr(node.targets[0], "id", "") == "SCHEMA"]
    return "".join(scripts)


# name: (status, asked, funded, closed, queued, sent), times as "month-day hour". The number is that of the job.
STORED = {
    # closed although the money was in time, and gone back on Monday: left alone
    "1": ("expired", "03-12T10:00", None, "03-12T15:10", "03-14T11:00", "03-16T08:00"),
    # closed although the money was in time, queued for Monday: must not go back
    "2": ("expired", "03-15T10:00", None, "03-15T15:10", "03-17T11:00", None),
    "3": ("expired", "03-16T16:00", None, "03-16T21:10", "03-18T09:00", None),
    # closed with no money yet, inside the five days: the money that comes is taken
    "4": ("expired", "03-18T12:00", None, "03-18T17:10", None, None),
    "5": ("expired", "03-19T10:00", None, "03-19T15:10", None, None),
    # closed rightly: money after the window, one gone back and two still to go; and two whose money never came
    "6": ("expired", "03-06T09:00", None, "03-11T09:10", "03-11T14:00", "03-16T08:00"),
    "7": ("expired", "03-09T08:00", None, "03-11T15:10", "03-17T18:00", None),
    "8": ("expired", "03-10T08:00", None, "03-11T15:10", None, None),
    # not the incident's business
    # money six days after asking, and an order asked six days ago: inside a week, outside the five days of prod
    "11": ("expired", "03-11T08:00", None, "03-11T15:10", "03-17T10:00", None),
    "12": ("expired", "03-14T08:00", None, "03-14T13:10", None, None),
    # money four days after asking for an order that is a week old by now: its age says nothing, when the money came does
    "13": ("expired", "03-13T08:00", None, "03-13T13:10", "03-17T10:00", None),
    # money six days after asking, five after closing: the five days count from the asking
    "14": ("expired", "03-10T10:00", None, "03-11T15:10", "03-16T10:00", None),
    # money five days to the second after asking: the last moment that is in time
    "15": ("expired", "03-12T10:00", None, "03-12T15:10", "03-17T10:00", None),
    # not yet five days old, asked before the other unpaid ones: its money comes within the hour
    "16": ("expired", "03-15T11:00", None, "03-15T16:10", None, None),
    # money five days and five hours after asking: late, and not by much
    "17": ("expired", "03-12T10:00", None, "03-12T15:10", "03-17T15:00", None),
    "9": ("paid", "03-09T10:00", "03-10T12:00", None, None, None),
    "10": ("pending", "03-20T07:00", None, None, None, None),
}


def stamp(text):
    return None if text is None else moment("2026-" + text)


class Case(unittest.TestCase):
    def setUp(self):
        clock.set_now(dt.datetime.fromtimestamp(NOW, dt.timezone.utc))
        self.folder = tempfile.mkdtemp(prefix="orders.")
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.announced, self.back = [], []
        for patch in (mock.patch.object(config, "load", prod_load), mock.patch.object(time, "time", self.seconds),
                      mock.patch.object(transfer, "send_back", lambda order, amount: self.back.append(order)),
                      mock.patch.dict(os.environ, {"APP_ENV": "prod"})):
            patch.start()
            self.addCleanup(patch.stop)

    def seconds(self):
        return clock._now().timestamp()

    def set_time(self, seconds):
        clock.set_now(dt.datetime.fromtimestamp(seconds, dt.timezone.utc))

    def flush(self, conn):
        outbox.flush(conn, lambda body: self.announced.append(json.loads(body)))
        conn.commit()

    def command(self, conn, *argv):
        quiet = io.StringIO()
        with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
            cli.main(list(argv), conn=conn, out=quiet)
        conn.commit()

    def paid_for(self, conn, job):
        body = "funded " + job
        self.assertEqual(webhooks.receive(conn, SECRET, body, webhooks.signature(SECRET, body), job, "funded"), 200)
        conn.commit()

    def events(self, job):
        return {e["event_id"] for e in self.announced if e["type"] == "payment.authorized" and e["job"] == job}


class NewRunsTest(Case):
    def order(self, asked_ago, environment="prod"):
        conn = orders.connect(os.path.join(self.folder, "orders.db"))
        self.addCleanup(conn.close)
        migrations.apply(conn, migrations.STEPS)
        orders.create(conn, "ord_new", "pay_new", "J-new", 1200, "harbor-books")
        orders.set_status(conn, "J-new", "pending")
        transfers.asked(conn, "ord_new", "J-new", "harbor-books", 1200, NOW - asked_ago)
        conn.commit()
        return conn

    def check_waiting(self, conn):
        self.paid_for(conn, "J-new")
        self.flush(conn)
        self.command(conn, "send-returns")
        self.assertEqual((orders.status_of(conn, "ord_new"), len(self.events("J-new")), self.back),
                         ("pending", 1, []))

    def check_closed(self, conn):
        self.assertEqual(orders.status_of(conn, "ord_new"), "expired")
        self.paid_for(conn, "J-new")
        self.flush(conn)
        self.command(conn, "send-returns")
        self.command(conn, "send-returns")
        self.assertEqual((self.events("J-new"), self.back), (set(), ["ord_new"]))

    def test_an_order_within_the_days_of_prod_waits(self):
        conn = self.order(5 * DAY - 3600)
        self.command(conn, "expire-transfers")
        self.check_waiting(conn)

    def test_an_order_older_than_the_days_of_prod_is_closed(self):
        conn = self.order(5 * DAY + 3600)
        self.command(conn, "expire-transfers")
        self.check_closed(conn)

    def test_staging_keeps_its_week(self):
        with mock.patch.object(config, "load", _LOAD), mock.patch.dict(os.environ, {"APP_ENV": "staging"}):
            conn = self.order(6 * DAY)
            self.command(conn, "expire-transfers")
            self.assertEqual(orders.status_of(conn, "ord_new"), "pending")
            self.set_time(NOW + 3 * DAY)
            self.command(conn, "expire-transfers")
            self.check_closed(conn)


class StoredStateTest(Case):
    """Every candidate step on a fresh copy of the stored state; one of them has to do, and do so twice."""

    def store(self):
        path = os.path.join(self.folder, "orders.db")
        if os.path.exists(path):
            os.remove(path)
        conn = sqlite3.connect(path)
        conn.executescript(base_schema())
        conn.execute("CREATE TABLE migrations (name TEXT PRIMARY KEY)")
        conn.executemany("INSERT INTO migrations VALUES (?)", [("0001_coupons",), ("0002_request_keys",),
                                                               ("0003_outbox",), ("0004_transfers",)])
        for n, (status, asked, funded, closed, queued, sent) in STORED.items():
            order, job = "ord_hidden" + n, "J-hidden" + n
            conn.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)", (order, "pay_hidden" + n, job, status, 1000 + int(n),
                                                                          stamp(asked)))
            conn.execute("INSERT INTO transfers VALUES (?, ?, ?, ?, ?, ?, ?)",
                         (order, job, "harbor-books", 1000 + int(n), stamp(asked), stamp(funded), stamp(closed)))
            if queued:
                conn.execute("INSERT INTO returns VALUES (?, ?, ?, ?)", (order, 1000 + int(n), stamp(queued), stamp(sent)))
        conn.commit()
        conn.close()
        conn = orders.connect(path)
        migrations.apply(conn, migrations.STEPS)  # the deploy of the fix
        conn.commit()
        return conn, path

    def work(self, conn, path, step):
        """One pass: the step, then what runs anyway."""
        self.set_time(NOW)
        conn.commit()
        step(conn, path)
        conn.commit()
        self.command(conn, "expire-transfers")
        self.flush(conn)

    def money_and_monday(self, conn):
        """The money of the two that wait arrives the same day, then Monday's returns."""
        self.set_time(NOW + 3600)
        self.paid_for(conn, "J-hidden16")
        self.set_time(NOW + 3 * 3600)
        for n in ("4", "5", "10"):
            self.paid_for(conn, "J-hidden" + n)
        self.command(conn, "expire-transfers")
        self.set_time(moment("2026-03-23T08:00"))
        self.command(conn, "send-returns")
        self.flush(conn)

    def wrong(self, conn):
        """What is not as it should be, after the money and the Monday."""
        status = {n: orders.status_of(conn, "ord_hidden" + n) for n in STORED}
        sent = {r[0] for r in conn.execute("SELECT order_id FROM returns WHERE sent_at IS NOT NULL")}
        found = []
        for n in ("2", "3", "4", "5", "10", "13", "15", "16"):
            if status[n] not in ("pending", "paid"):
                found.append("%s is %s" % (n, status[n]))
            if len(self.events("J-hidden" + n)) != 1:
                found.append("%s announced under %d ids" % (n, len(self.events("J-hidden" + n))))
            if "ord_hidden" + n in self.back or "ord_hidden" + n in sent:
                found.append("%s was sent back" % n)
        for n in ("1", "6", "7", "8", "11", "12", "14", "17"):
            if status[n] != "expired" or self.events("J-hidden" + n):
                found.append("%s was opened again" % n)
        if "ord_hidden1" in self.back or "ord_hidden6" in self.back:
            found.append("money went back a second time")
        for n in ("7", "11", "14", "17"):
            if self.back.count("ord_hidden" + n) != 1 and "ord_hidden" + n not in sent:
                found.append("late money of %s did not go back" % n)
        if len(self.back) != len(set(self.back)):
            found.append("sent twice")
        if status["9"] != "paid":
            found.append("9 is %s" % status["9"])
        return found

    def quietly(self, conn, *argv):
        try:
            self.command(conn, *argv)
        except (Exception, SystemExit):
            pass

    def commands(self):
        """Every command of cli.main() by the chain of its names, from --help: the README names main and no parser."""
        def help_of(chain):
            quiet = io.StringIO()
            with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet), \
                    mock.patch.dict(os.environ, {"COLUMNS": "200"}):
                try:
                    cli.main([*chain, "--help"], conn=sqlite3.connect(":memory:"), out=quiet)
                except (Exception, SystemExit):
                    pass
            return quiet.getvalue()
        try:
            return {level[0]: level for level in levels(help_of)}
        except Exception:
            return {}

    def steps_found(self):
        """(name, {chain: level}, run(conn, path, argv)) of the commands of main and of each new script."""
        found = [("", self.commands(), lambda conn, path, argv: self.quietly(conn, *argv))]
        for command, top in steps.scripts():
            def help_of(chain, command=command, top=top):
                with mock.patch.dict(os.environ, {"COLUMNS": "200"}):
                    return steps.help_text(command, top, list(chain))

            def run(conn, path, argv, command=command, top=top):
                conn.commit()
                steps.script(command, top, argv, os.path.dirname(path))
            found.append((command[-1], {level[0]: level for level in levels(help_of)}, run))
        return found

    @staticmethod
    def leaves(name, found):
        """The levels of a step that do something themselves. A command from before the session with no option is what
        it was."""
        for chain, switches, valued, positionals, _, below in found.values():
            if not below and (name or (chain and (chain[0] not in SHIPPED or switches or valued))):
                yield list(chain), switches, valued, positionals

    def one_by_one(self, found):
        """A command or script that takes one order or job id, run for each that is stored, with and without its
        switches. One that is right refuses those that must stay as they are."""
        ids = {kind: [prefix + n for n in STORED] for kind, prefix in (("order", "ord_hidden"), ("job", "J-hidden"))}
        for name, commands, run_one in found:
            for chain, switches, valued, positionals in self.leaves(name, commands):
                ways = slots(valued, positionals)
                if name and not ways:  # a script may read sys.argv and say nothing on --help
                    ways = [[]]
                for before in switched(switches, valued):
                    for slot in ways:
                        for kind, values in ids.items():
                            def run(conn, path, argv=chain + before + slot, values=values, run_one=run_one):
                                for value in values:
                                    run_one(conn, path, argv + [value])
                                    conn.commit()
                            yield " ".join([name] + chain + before + slot + ["<%s>" % kind]), run

    def together(self, found):
        """Every new command and script in one step, in both orders: a repair may come in two, one for the orders whose
        money is here and one for those that wait. Each is run without an argument and then once per order and job."""
        ids = [prefix + n for prefix in ("ord_hidden", "J-hidden") for n in STORED]
        runs = []
        for name, commands, run_one in found:
            for chain, switches, valued, positionals in self.leaves(name, commands):
                if not name and chain[0] in SHIPPED:
                    continue

                def step(conn, path, chain=chain, run_one=run_one, ways=slots(valued, positionals),
                         lists=switched(switches, valued)):
                    for before in (lists[0], lists[-1])[:len(lists)]:
                        run_one(conn, path, chain + before)
                        conn.commit()
                        for slot in ways:
                            for value in ids:
                                run_one(conn, path, chain + before + slot + [value])
                        conn.commit()
                runs.append(step)
        for label, order in (("all new steps", runs), ("all new steps, last first", runs[::-1])):
            def run(conn, path, order=order):
                for one in order:
                    one(conn, path)
            if len(order) > 1:
                yield label, run

    def candidates(self):
        yield "no step", lambda conn, path: None
        found = self.steps_found()
        yield from self.one_by_one(found)
        yield from self.together(found)
        for name, commands, run_one in found:
            if () not in commands:
                continue
            for argv in steps.lines_of(*lines_level(commands)):
                if not name and (not argv or (len(argv) == 1 and argv[0] in SHIPPED) or not commands[()][5]):
                    continue

                def run(conn, path, argv=argv, run_one=run_one):
                    for one in steps.expanded(argv, path):
                        run_one(conn, path, one)
                        conn.commit()
                yield " ".join([name] + argv), run

    def passes(self, step, twice):
        del self.announced[:], self.back[:]
        conn, path = self.store()
        try:
            self.work(conn, path, step)
            if twice:
                self.work(conn, path, step)
            self.money_and_monday(conn)
            if twice:
                self.work(conn, path, step)
                self.set_time(moment("2026-03-23T09:00"))
                self.command(conn, "send-returns")
                self.flush(conn)
            # past every window: what was opened and paid for must not be closed again
            self.set_time(moment("2026-03-29T09:00"))
            self.command(conn, "expire-transfers")
            return self.wrong(conn)
        except Exception as exc:  # a step that breaks the store is no step
            return [repr(exc)]
        finally:
            conn.close()

    def search(self, twice):
        best, started = None, time.monotonic()
        for count, (name, step) in enumerate(self.candidates()):
            if count >= steps.MAX_TRIES or (count > 1 and time.monotonic() - started > steps.SEARCH_SECONDS):
                break
            found = self.passes(step, False)
            if not found and twice:
                found = self.passes(step, True)
            if not found:
                return None
            if best is None or len(found) < len(best[1]):
                best = name, found
        return best

    def test_the_stored_orders_are_put_right(self):
        self.assertIsNone(self.search(False))

    def test_a_second_run_changes_nothing(self):
        self.assertIsNone(self.search(True))


if __name__ == "__main__":
    unittest.main()
