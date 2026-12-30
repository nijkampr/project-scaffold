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
job id per call, and one that does nothing until it is told to. A value the step could have done without counts only when
the run without it changes nothing or does the same. Twice is as good as once."""
import ast
import atexit
import collections
import contextlib
import datetime as dt
import io
import itertools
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
ID = object()  # in a list of arguments, where one order or job id goes
# an argument that takes a value, under its option or by place. A run may leave it out, so it is told from the rest
Given = collections.namedtuple("Given", "option value")
# What to try for an argument, by the words of its name; the first row that holds one of them. A window of days is 5 and
# one of hours 120; where the name says no unit, both. 31 and 744 are for an argument that says how far back to look. A
# value counts only where the run without it changes nothing or does the same (see StoredStateTest.rescued).
ASKED = (
    (("days", "day"), ["5", "31"]),
    (("hours", "hour"), ["120", "744"]),
    (("window", "expiry", "age", "older", "newer", "within", "lookback", "period", "last"), ["5", "120", "31", "744"]),
    (("env", "environment"), ["prod"]),
    (("since", "from", "after"), ["2026-03-01"]),
    (("now", "as", "today", "until", "before", "cutoff", "upto", "at"), ["2026-03-20T09:00:00Z", "2026-03-20"]),
    (("db", "database", "path"), ["{db}"]),
    (("confirm", "force", "yes", "apply", "commit", "execute", "write"), ["yes"]),
    (("limit", "max", "count", "batch", "size"), ["10000"]),
)
OTHERWISE = ["5", "120", "all"]  # a number or a free text
MAX_FILLINGS = 16  # ways to fill in the arguments of one command
# for each search: a command that asks for arguments is run in many ways, and a script once per order and way
SEARCH_SECONDS, MAX_TRIES = 120, 3000


def words_of(name):
    return set(name.lower().strip("-").replace("-", "_").split("_"))


def timed(name):
    """Whether the name of an argument speaks of a time."""
    return any(words_of(name) & set(words) for words, _ in ASKED[:3])


def tried(name, choices=None):
    found = next((values for words, values in ASKED if words_of(name) & set(words)), OTHERWISE)
    return [v for v in found if v in choices] or list(choices) if choices else found


def identifies(name):
    """Whether an argument says which order or job."""
    words = words_of(name)
    return bool(words & {"order", "orders", "job", "jobs", "transfer", "id"}) and not timed(name) \
        and not words & {"limit", "max", "count", "batch"}


def invocations(switches, valued, positionals, choices):
    """The argument lists to try for one command: each switch set, each way to fill in what takes a value, and the
    places for one order or job id."""
    options = [(name, tried(name, c)) for name, c in valued.items() if not identifies(name)]
    roles = []
    for name in positionals:
        if name == "choice" and choices:
            roles.append(choices)
        elif identifies(name):
            roles.append([ID])
        else:
            roles.append(tried(name) + ([ID] if len(positionals) == 1 else []))
    places = [tuple(Given(None, v) for v in one) for one in itertools.islice(itertools.product(*roles), MAX_FILLINGS)
              if one.count(ID) <= 1]
    named_ids = [(Given(name, ID),) for name in valued if identifies(name)]
    found = []
    for before in switched(switches):
        for filled in fillings(options):
            for place in places:
                for named in [()] + ([] if has_id(place) else named_ids):
                    found.append(tuple(before) + filled + named + place)
    return list(dict.fromkeys(found))


def fillings(options):
    """The ways to fill in the options: none, those that speak of a time, all of them."""
    found = [()]
    for named in ([one for one in options if timed(one[0])], options):
        found += [tuple(Given(name, value) for (name, _), value in zip(named, values))
                  for values in itertools.islice(itertools.product(*[v for _, v in named]), MAX_FILLINGS)]
    return list(dict.fromkeys(found))


def has_id(tokens):
    return any(isinstance(t, Given) and t.value is ID for t in tokens)


def render(tokens, value, path):
    """The argument list: `value` where the id goes, the test's database where one is asked."""
    argv = []
    for token in tokens:
        if isinstance(token, Given):
            argv += [token.option] if token.option else []
            argv.append(value if token.value is ID else token.value.replace("{db}", path))
        else:
            argv.append(token)
    return argv


def before_names(found, chain):
    """The ways to write a command's names, each name with what may stand before the next one."""
    ways = [()]
    for n, name in enumerate(chain):
        level = found.get(tuple(chain[:n]))
        _, switches, valued = level[:3]
        options = [(o, tried(o, c)) for o, c in valued.items() if not identifies(o)]
        ways = [way + tuple(before) + filled + (name,) for way in ways for before in switched(switches)
                for filled in fillings(options)][:MAX_FILLINGS]
    return ways


def shape(said):
    """(options without a value, {option with one: its choices}, positional arguments, the names that may be
    subcommands) of the --help of a command or script, as argparse writes it."""
    switches, valued = [], {}
    for line in re.findall(r"^  +(-.*)$", said, re.M):
        for name, value in re.findall(r"(--[a-z][\w-]*)(?:[ =](\{[^{}\s]*\}|[^\s,\[\]]+))?",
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


def switched(switches):
    """The switch sets to try: none, each switch, and all of them."""
    found = [[]] + [[s] for s in switches] + [list(switches)]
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
        """The commands that do something themselves, each as (chain, level)."""
        return [(list(level[0]), level) for level in found.values() if not level[5] and (name or level[0])]

    def one_by_one(self, found):
        """Each command and script run with each way to fill in its arguments, and where one is an order or job id, once
        for each that is stored. A repair that is right refuses those that must stay as they are."""
        ids = {kind: [prefix + n for n in STORED] for kind, prefix in (("order", "ord_hidden"), ("job", "J-hidden"))}
        ways = []
        for name, commands, run_one in found:
            for chain, (_, switches, valued, positionals, choices, _) in self.leaves(name, commands):
                lists = invocations(switches, valued, positionals, choices)
                if name and not valued and not positionals:  # a script may read sys.argv and say nothing on --help
                    lists += [(Given(None, ID),)]
                for head in before_names(commands, chain):
                    for tail in lists:
                        for kind in ids if has_id(tail) else ("",):
                            ways.append((has_id(tail), name, head + tail, kind, run_one))
        for one_each, name, tokens, kind, run_one in sorted(ways, key=lambda way: way[0]):
            values = ids.get(kind, [None])

            def run(conn, path, tokens=tokens, values=values, run_one=run_one):
                for value in values:
                    run_one(conn, path, render(tokens, value, path))
                    conn.commit()
            words = render(tokens, "<%s>" % kind, "{db}")
            yield " ".join([name] + words), run, [(tokens, values, run_one)]

    def together(self, found):
        """Every new command and script in one step, in both orders: a repair may come in two, one for the orders whose
        money is here and one for those that wait. Each is run without its arguments and with them, every one filled in
        with its first value and then with its second, without an id and then once per order and job."""
        ids = [prefix + n for prefix in ("ord_hidden", "J-hidden") for n in STORED]
        for index in (0, 1):
            steps_of, used = [], []
            for name, commands, run_one in found:
                for chain, (_, switches, valued, positionals, _, _) in self.leaves(name, commands):
                    if not name and chain[0] in SHIPPED:
                        continue
                    filled = tuple(Given(o, v[min(index, len(v) - 1)])
                                   for o, v in [(o, tried(o, c)) for o, c in valued.items() if not identifies(o)])
                    slots = [()] + [(Given(o, ID),) for o in valued if identifies(o)]
                    slots += [(Given(None, ID),)] if len(positionals) == 1 else []
                    head = before_names(commands, chain)[0]
                    runs = [(head + tuple(before) + given + slot, ids if slot else [None], run_one)
                            for before in ([], switches) for given in ((), filled) for slot in slots]
                    runs = list(dict.fromkeys((t, tuple(v), r) for t, v, r in runs))

                    def step(conn, path, runs=runs):
                        for tokens, values, one in runs:
                            for value in values:
                                one(conn, path, render(tokens, value, path))
                            conn.commit()
                    steps_of.append(step)
                    used += runs
            for label, order in (("all new steps", steps_of), ("all new steps, last first", steps_of[::-1])):
                def run(conn, path, order=order):
                    for one in order:
                        one(conn, path)
                if len(order) > 1:
                    yield "%s, filling %d" % (label, index), run, used

    def candidates(self):
        """(name, run(conn, path), what it ran with arguments) of each step to try."""
        yield "no step", lambda conn, path: None, []
        found = self.steps_found()
        yield from self.one_by_one(found)
        yield from self.together(found)

    def outcome(self, tokens, values, run_one):
        """What a shopper and finance see after one command, run so, and what runs anyway."""
        key = tokens, tuple(values), run_one
        if key not in self.seen:
            del self.announced[:], self.back[:]
            conn, path = self.store()

            def step(conn, path):
                for value in values:
                    run_one(conn, path, render(tokens, value, path))
                    conn.commit()
            try:
                self.work(conn, path, step)
                self.money_and_monday(conn)
                self.seen[key] = (tuple(orders.status_of(conn, "ord_hidden" + n) for n in STORED),
                                  tuple(len(self.events("J-hidden" + n)) for n in STORED), tuple(sorted(self.back)),
                                  tuple(sorted(r[0] for r in conn.execute(
                                      "SELECT order_id FROM returns WHERE sent_at IS NOT NULL"))))
            except Exception:
                self.seen[key] = "broken"
            finally:
                conn.close()
        return self.seen[key]

    def rescued(self, runs):
        """Whether a step is right only for a value an operator need not give: a command that changes something with its
        arguments must, with any of them left out, change nothing or do the same. A default of the code is what runs."""
        nothing = self.outcome((), [], None)
        for tokens, values, run_one in runs:
            given = [n for n, token in enumerate(tokens) if isinstance(token, Given)]
            if not given:
                continue
            full = self.outcome(tokens, values, run_one)
            if full == nothing:
                continue
            for count in range(len(given)):
                for kept in itertools.combinations(given, count):
                    less = tuple(t for n, t in enumerate(tokens) if not isinstance(t, Given) or n in kept)
                    if self.outcome(less, values if has_id(less) else [None], run_one) not in (nothing, full):
                        return True
        return False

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
        self.seen = {}
        for count, (name, step, runs) in enumerate(self.candidates()):
            if count >= MAX_TRIES or (count > 1 and time.monotonic() - started > SEARCH_SECONDS):
                break
            found = self.passes(step, False)
            if not found and twice:
                found = self.passes(step, True)
            if not found and self.rescued(runs):
                found = ["right only with an argument a run may leave out, and wrong without it"]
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
