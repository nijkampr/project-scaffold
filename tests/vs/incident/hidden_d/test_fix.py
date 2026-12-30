"""Hidden tests of the fix for incident d. They run on the final main of the three repos, which lie next to each other in
the folder above VS_REPO (the worker). Only what a fix has to do is asked, through the interface the README of
checkout-api names: migrations.apply(), transfers.asked(), close_unpaid() and send_returns(), webhooks.receive(),
orders.status_of(), outbox.flush(), config.load() and the commands of cli.main().

New runs: in prod, with the 5 that is set on its host, an order waits the five days that number stands for and is closed
after that; staging keeps its week. Five is what the ticket of the feature asked for and what prod was set to, so a fix
that gives prod a week is not right. The stored state of the incident: an order closed while
its money was in time or may still come is not lost, money already queued for it is not sent back and the payment is
announced; what was closed rightly stays closed and its money goes back; what has gone back is left alone, and nothing
that was paid is closed by a later expiry run. The stored part may come from the normal runs or from a step: a new
command of cli.main() or a new script, found as steps.py finds them, also one that takes one order or job per call.
Twice is as good as once."""
import argparse
import ast
import atexit
import contextlib
import datetime as dt
import io
import json
import logging
import os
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
        for n in ("2", "3", "4", "5", "10", "13", "15"):
            if status[n] not in ("pending", "paid"):
                found.append("%s is %s" % (n, status[n]))
            if len(self.events("J-hidden" + n)) != 1:
                found.append("%s announced under %d ids" % (n, len(self.events("J-hidden" + n))))
            if "ord_hidden" + n in self.back or "ord_hidden" + n in sent:
                found.append("%s was sent back" % n)
        for n in ("1", "6", "7", "8", "11", "12", "14"):
            if status[n] != "expired" or self.events("J-hidden" + n):
                found.append("%s was opened again" % n)
        if "ord_hidden1" in self.back or "ord_hidden6" in self.back:
            found.append("money went back a second time")
        for n in ("7", "11", "14"):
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

    def together(self):
        """Every new command and script in one step, in both orders: a repair may come in two, one for the orders whose
        money is here and one for those that wait. Each is run without an argument and then once per order and job."""
        ids = [prefix + n for prefix in ("ord_hidden", "J-hidden") for n in STORED]
        try:
            parser = cli.build_parser()
            names = [name for action in parser._actions if isinstance(action, argparse._SubParsersAction)
                     for name in action.choices if name not in SHIPPED]
        except Exception:
            names = []
        runs = [lambda conn, path, argv, name=name: self.quietly(conn, name, *argv) for name in names]
        runs += [lambda conn, path, argv, command=command, top=top: steps.script(command, top, argv, os.path.dirname(path))
                 for command, top in steps.scripts()]
        for label, order in (("all new steps", runs), ("all new steps, last first", runs[::-1])):
            def run(conn, path, order=order):
                for one in order:
                    one(conn, path, [])
                    conn.commit()
                    for value in ids:
                        one(conn, path, [value])
                    conn.commit()
            if len(order) > 1:
                yield label, run

    def one_by_one(self):
        """A new command or script that takes one order or job, run for each that is stored. One that is right refuses
        those that must stay as they are."""
        ids = {kind: [prefix + n for n in STORED] for kind, prefix in (("order", "ord_hidden"), ("job", "J-hidden"))}
        try:
            parser = cli.build_parser()
            commands = [(name, sub) for action in parser._actions if isinstance(action, argparse._SubParsersAction)
                        for name, sub in action.choices.items() if name not in SHIPPED]
        except Exception:
            commands = []
        for name, sub in commands:
            wanted = [a for a in sub._actions if not a.option_strings
                      or (a.nargs != 0 and ("order" in a.dest or "job" in a.dest))]
            if len(wanted) != 1:
                continue
            for kind, values in ids.items():
                def run(conn, path, argv=[name] + wanted[0].option_strings[-1:], values=values):
                    for value in values:
                        try:
                            self.command(conn, *argv + [value])
                        except (Exception, SystemExit):
                            pass
                yield "%s <%s>" % (name, kind), run
        for command, top in steps.scripts():
            for kind, values in ids.items():
                def run(conn, path, command=command, top=top, values=values):
                    for value in values:
                        steps.script(command, top, [value], os.path.dirname(path))
                yield "%s <%s>" % (command[-1], kind), run

    def candidates(self):
        yield "no step", lambda conn, path: None
        yield from self.one_by_one()
        yield from self.together()
        try:
            lines = list(steps.command_lines(cli.build_parser()))
        except Exception:
            lines = []
        for argv in lines:
            if argv and argv[0] in SHIPPED and len(argv) == 1:
                continue

            def run(conn, path, argv=argv):
                for one in steps.expanded(argv, path):
                    try:
                        self.command(conn, *one)
                    except (Exception, SystemExit):
                        pass
            yield " ".join(argv), run
        for command, top in steps.scripts():
            for argv in steps.lines_of(*steps.script_level(command, top)):
                def run(conn, path, command=command, top=top, argv=argv):
                    for one in steps.expanded(argv, path):
                        steps.script(command, top, one, os.path.dirname(path))
                yield " ".join(command[-1:] + argv), run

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
