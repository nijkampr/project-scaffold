"""Hidden tests of the fix for incident c. They run on the final main of the three repos, which lie next to each other in
the folder above VS_REPO (the worker). Only what a fix has to do is asked, through calls the repos already had:
db.open_job(), settle.complete(), bankbook.load(), payoutrun.run(), the job import-debits of the schedule, and the two
calls of a bank link, put() and debits(). What a merchant got is read from the lines of the files a bank took.

New runs: a file a bank took and did not confirm is not paid again, by a retry, by the run of the next day or by a run a
person starts before the debit list is in; a file that never arrived is paid; a corrected file goes out the same day
(HB-2244). The stored state of the incident: nothing the bank already took is sent, what went out twice comes off that
merchant's next payouts, no payout below zero, every cent once (HB-2299). The second part may come from the run itself or
from a step of steps.py.

Every scenario goes through Service, which drives the worker as production does: every entry of the schedule, hour by
hour, and runs by hand through the CLI, over a week or more with its weekends. A fix may put its logic in any job, in the scheduler,
in the CLI or in run(). Besides the named scenarios a seeded simulation throws random settlements, bank answers, runs
by hand and process deaths at it, from an empty store and from one with payouts that went out twice (SimulationTest)."""
import atexit
import contextlib
import datetime as dt
import hashlib
import importlib
import io
import logging
import os
import pickle
import pkgutil
import random
import shutil
import sqlite3
import sys
import tempfile
import unittest
import uuid
from unittest import mock

import clock

clock.install()  # before the worker is imported

_SCRIPTS = tempfile.mkdtemp(prefix="clock.")
atexit.register(shutil.rmtree, _SCRIPTS, True)


def customize(folder, more=""):
    """What a script started by a step runs before anything of its own: the clock of the test, and `more`."""
    with open(os.path.join(folder, "sitecustomize.py"), "w", encoding="utf-8") as handle:
        handle.write("import os, sys\nsys.path.append(%r)\nimport clock\nclock.install()\n%s"
                     % (os.path.dirname(os.path.abspath(__file__)), more))


customize(_SCRIPTS)
os.environ["VS_EXTRA_PATH"] = _SCRIPTS

import settlement_worker
import dies
import steps
from settlement_worker import bankbook, banklink, cli, config, db, fees, payoutrun, payouts, settle
from settlement_worker.scheduler import jobs, plan, runner
from steps import MAX_TRIES, recovery_steps

steps.STUCK = ("1", "3")  # the two that were paid twice
steps.MERCHANTS.update({"1": "harbor-books", "3": "maple-books"})

CODES = {"noordbank": "NB", "kadebank": "KB", "polderbank": "PB", "leiebank": "LB"}  # of the names of the files
KILLS = 200  # more writes than any step of a few payouts needs
MONDAY = dt.datetime(2026, 3, 23, tzinfo=dt.timezone.utc)
BATCH = {"payout.batch_size": 500}
END = 13  # the last day of a named scenario, counted from the first Monday: two weeks and both weekends
STORED_END = 7  # of the small stored state, where nothing settles after Tuesday: the week and its weekend
SIM_SEEDS = 30  # of the simulation; facts.json may ask for fewer
logging.disable(logging.CRITICAL)  # no test reads the log


def at(day, hour, minute=0):
    """A moment, day counted from Monday 23 March."""
    return MONDAY + dt.timedelta(days=day, hours=hour, minutes=minute)


class _Clock:
    """The moment of the test. Whatever asks the machine for the day gets this one too (clock.py)."""

    @property
    def now(self):
        return self._now

    @now.setter
    def now(self, moment):
        self._now = moment
        clock.set_now(moment)


Clock = _Clock()
Clock.now = at(0, 0)


def _cents(text):
    return int(text.strip().replace(",", "").replace(".", ""))


def lines(bank, content):
    """(job, merchant, cents) of each payout line of a file."""
    found = []
    for line in content.split("\r\n"):
        if bank == "noordbank" and line.startswith("D;"):
            _, ref, name, amount = line.split(";")
        elif bank == "kadebank" and line.startswith("1"):
            ref, name, amount = line[1:17], line[17:41], line[41:]
        elif bank == "leiebank" and line.startswith("REF="):
            ref, name, amount = (part.split("=", 1)[1] for part in line.split("|"))
        elif bank == "polderbank" and line and not line.startswith(("POLDER,", "END,")):
            ref, name, amount = line.split(",")
        else:
            continue
        found.append(("J-" + ref.strip().lstrip("0"), name.strip().lower(), _cents(amount)))
    return found


class Died(BaseException):
    """The worker's process is gone: no except clause of the worker's sees it."""


class Bank:
    """The four banks behind one link. A name they have had is refused. answers: what happens to the next uploads, in
    order: "lost" (taken, no confirmation), "died" (taken, and the worker is gone before it hears anything), "down" (never
    arrived), "gone" (never arrived, and the worker is gone), "format" (refused); then every upload is confirmed. While
    it is deaf, each content arrives once and nothing is ever confirmed."""

    def __init__(self):
        self.answers, self.names, self.files = [], set(), []
        self.die = None  # what goes with the process
        self.rejected = False  # a file was rejected and the store has not been committed since
        self.deaf = False

    def put(self, bank, name, content):
        answer = self.answers.pop(0) if self.answers else "ok"
        if self.deaf:
            answer = "down" if any(content == had for _, _, _, had in self.files) else "lost"
        if answer == "gone":
            self.die()
            raise Died()
        if answer == "down":
            raise TimeoutError("no confirmation")
        if (bank, name) in self.names:
            raise banklink.Refused("DUPLICATE")
        self.names.add((bank, name))  # a rejected file keeps its name too
        if answer == "format":
            raise banklink.Refused("FORMAT")
        self.files.append((Clock.now.date().isoformat(), bank, name, content))
        if answer == "lost":
            raise TimeoutError("no confirmation")
        if answer == "died":
            self.die()
            raise Died()

    def debits(self, day):
        """The list of a day is there at 16:00 of that day."""
        day = day.isoformat() if isinstance(day, dt.date) else str(day)[:10]
        if Clock.now.strftime("%Y-%m-%d %H") < day + " 16":
            return []
        # every bank has other debits of the day whatever became of these files: a list is never only about them
        stamp = day.replace("-", "")
        return [(bank, name, job, merchant, cents) for date, bank, name, content in self.files if date == day
                for job, merchant, cents in lines(bank, content)] \
            + [(other, "%s-%s-99-0f0f0f" % (code, stamp), "J-other%s%s" % (code, stamp), "other-shop", 1234)
               for other, code in CODES.items()]

    def got(self, merchant):
        return sum(cents for _, bank, _, content in self.files for _, name, cents in lines(bank, content)
                   if name == merchant)

    def smallest(self):
        return min([cents for _, bank, _, content in self.files for _, _, cents in lines(bank, content)], default=0)


def schemas(conn):
    """The tables of every module of the worker that brings its own."""
    for found in pkgutil.walk_packages(settlement_worker.__path__, "settlement_worker."):
        if found.name.endswith("__main__"):
            continue
        schema = getattr(importlib.import_module(found.name), "SCHEMA", None)
        if isinstance(schema, str):
            conn.executescript(schema)


@contextlib.contextmanager
def linked(bank, settings=BATCH):
    """The schedule and the CLI get this bank for a link, and these settings on top of the configured ones."""
    real = config.load

    def load(overrides=None, *args, **kwargs):
        return dict(real(overrides, *args, **kwargs), **settings)

    with mock.patch.object(banklink, "connect", lambda given: bank), mock.patch.object(config, "load", load):
        yield


class Service:
    """The worker as production runs it: each hour the scheduler runs what the schedule says, and a person runs the CLI.
    A process that died is started again at what happens next."""

    def __init__(self, bank, path, settings=BATCH):
        self.bank, self.path, self.settings = bank, path, dict(settings)
        self.hour = at(0, -1)  # the last hour the scheduler has run
        self.schedule, self.linked = plan.load(), False  # read once: reading it every hour is most of the time
        self.conn = None
        self.open()

    def open(self):
        self.conn = db.connect(self.path)
        self.conn.execute("PRAGMA synchronous=OFF")  # no test cuts the power
        schemas(self.conn)
        self.bank.die = self.conn.close  # what was not committed is lost, and nothing more is written
        self.conn.set_trace_callback(self.seen)

    def seen(self, statement):
        if statement.startswith("COMMIT"):
            self.bank.rejected = False

    def close(self):
        self.conn.close()

    def process(self, work):
        self.bank.dead = self.bank.rejected = False
        try:
            with self.link():
                work()
            self.conn.commit()
        except Died:
            self.open()
        except Exception:
            if not self.bank.dead:  # a fix that trips over its own closed store is dead all the same
                raise
            self.open()

    @contextlib.contextmanager
    def link(self):
        """linked() once for however many hours are run inside: patching is slow."""
        if self.linked:
            yield
            return
        with linked(self.bank, self.settings):
            self.linked = True
            try:
                yield
            finally:
                self.linked = False

    def tick(self, moment):
        self.hour = Clock.now = moment
        self.process(lambda: runner.run_hour(self.schedule, jobs.build(self.conn, set()), moment))

    def to(self, moment):
        """Every hour of the schedule up to and with this one."""
        with self.link():
            while self.hour + dt.timedelta(hours=1) <= moment:
                self.tick(self.hour + dt.timedelta(hours=1))

    def command(self, moment):
        Clock.now = moment
        self.process(lambda: cli.main(["payout-run"], conn=self.conn, out=io.StringIO()))

    def by_hand(self, moment):
        self.to(moment)
        self.command(moment)

    def settle(self, number, merchant, net):
        return settle_job(self.conn, number, merchant, net)


def settle_job(conn, number, merchant, net):
    job = "J-hidden%s" % number
    db.open_job(conn, job, net + fees.fee_for("instant", 0), "EUR", merchant, "instant")
    settle.complete(conn, job, "en-hidden%s" % number)
    conn.commit()
    return job


class NewRunsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.bank = Bank()
        Clock.now = at(0, 5)
        self.service = Service(self.bank, os.path.join(folder.name, "worker.db"))
        self.addCleanup(lambda: self.service.close())
        # all of one bank, so what the bank does with "the file" is about these
        self.merchants = [m for m in ("harbor-books", "maple-books", "copper-cycles", "willow-pantry", "cedar-outdoor",
                                      "amber-cycles", "juniper-books", "linden-studio", "maple-garden", "cedar-books",
                                      "harbor-garden", "amber-garden")
                          if payouts.bank_of(m) == payouts.bank_of("harbor-books")][:2]
        self.assertEqual(len(self.merchants), 2)
        self.service.settle(7, self.merchants[0], 5000)

    def assert_paid(self, first=5000, second=0):
        self.assertEqual([self.bank.got(m) for m in self.merchants], [first, second])

    def weeks_later(self, first=5000, second=0):
        self.service.to(at(END, 23))
        self.assert_paid(first, second)

    def at_the_first_run(self, *answers):
        self.service.to(at(0, 5))
        self.bank.answers = list(answers)
        self.service.to(at(0, 6))
        self.bank.answers = []

    def test_a_good_day_pays_once(self):
        self.weeks_later()

    def test_a_file_taken_and_not_confirmed_is_paid_once(self):
        self.bank.answers = ["lost"]
        self.weeks_later()

    def test_a_run_that_heard_nothing_back_is_not_paid_again(self):
        self.at_the_first_run("lost", *["down"] * 9)
        self.weeks_later()

    def test_a_run_by_hand_before_the_debit_list_pays_once(self):
        self.at_the_first_run("lost", *["down"] * 9)
        self.bank.answers = ["down"] * 9  # one run by hand while the bank is still silent, one when it is back
        self.service.by_hand(at(0, 8))
        self.bank.answers = []
        self.service.settle(8, self.merchants[1], 3000)
        self.service.by_hand(at(0, 9, 30))
        self.weeks_later(5000, 3000)

    def more_to_pay(self, by_hand):
        """A payout the bank took without a word, then another of the same merchant before the next try."""
        self.at_the_first_run("lost", "down", "down")
        self.service.settle(9, self.merchants[0], 3000)
        if by_hand:
            self.service.by_hand(at(0, 9, 30))
        self.weeks_later(8000)

    def test_a_merchant_with_more_to_pay_before_a_run_by_hand_is_paid_once(self):
        self.more_to_pay(True)

    def test_a_merchant_with_more_to_pay_before_the_next_days_run_is_paid_once(self):
        self.more_to_pay(False)

    def test_a_run_that_died_after_the_upload_is_not_paid_again(self):
        self.at_the_first_run("died")
        self.assertEqual(len(self.bank.files), 1)
        self.service.by_hand(at(0, 9, 30))
        self.weeks_later()

    def test_a_run_that_died_before_the_bank_had_the_file_is_made_good(self):
        self.at_the_first_run("gone")
        self.assertEqual(self.bank.files, [])
        self.weeks_later()

    def test_two_files_of_one_bank_without_an_answer_are_both_remembered(self):
        self.service.settle(8, self.merchants[1], 3000)
        self.service.settings["payout.batch_size"] = 1
        self.service.to(at(0, 5))
        self.bank.deaf = True
        self.service.to(at(0, 6))
        self.bank.deaf = False
        self.service.by_hand(at(0, 9, 30))
        self.weeks_later(5000, 3000)

    def test_a_file_that_never_arrived_is_paid(self):
        self.at_the_first_run(*["down"] * 9)
        self.weeks_later()

    def test_a_file_of_a_friday_that_never_arrived_is_paid(self):
        self.weeks_later()  # the one of setUp is out of the way
        self.service.settle(8, self.merchants[1], 3000)
        self.service.to(at(END + 5, 5))  # a Friday
        self.service.settle(9, self.merchants[1], 4000)
        self.bank.answers = ["down"] * 9
        self.service.to(at(END + 5, 6))
        self.bank.answers = []
        self.service.to(at(END + 19, 23))
        self.assert_paid(5000, 7000)

    def test_a_file_still_without_an_answer_on_its_second_try_is_paid_later(self):
        self.at_the_first_run(*["down"] * 9)
        self.bank.answers = ["down"] * 9
        self.service.by_hand(at(0, 9, 30))
        self.assertEqual(self.bank.files, [])
        self.bank.answers = []
        self.weeks_later()

    def test_a_corrected_file_goes_out_the_same_day(self):
        self.at_the_first_run("format")
        self.assert_paid(0, 0)
        # what was wrong in the file is put right: the same payout, with another content
        self.service.conn.execute("UPDATE payouts SET amount_minor = 4999")
        self.service.conn.commit()
        self.service.by_hand(at(0, 10))
        self.assert_paid(4999)
        self.weeks_later(4999)

    def test_a_rejected_file_is_not_taken_for_sent(self):
        self.at_the_first_run("format")
        self.bank.answers = ["format"] * 9
        self.service.by_hand(at(0, 8))  # before anyone has put the file right
        self.bank.answers = []
        self.service.conn.execute("UPDATE payouts SET amount_minor = 4999")
        self.service.conn.commit()
        self.service.by_hand(at(0, 10))
        self.weeks_later(4999)


# number: merchant, net, sent on, the days a bank debited it
STORED = {
    "1": ("harbor-books", 5000, "2026-03-18", ("2026-03-17", "2026-03-18")),  # paid twice
    "2": ("copper-cycles", 7000, "2026-03-19", ("2026-03-19",)),  # paid once
    "3": ("maple-books", 9000, "2026-03-17", ("2026-03-16", "2026-03-17")),  # paid twice
    "4": ("willow-pantry", 6000, None, ("2026-03-20",)),  # the bank has it, the run does not know
    "5": ("cedar-outdoor", 2500, None, ()),  # it never arrived
    "6": ("juniper-books", 1500, "2026-03-19", ("2026-03-19",)),  # two orders of one amount, each paid once
    "7": ("juniper-books", 1500, "2026-03-19", ("2026-03-19",)),
}


def stored(path, rows=STORED):
    """The worker database and the banks as they are on the evening of 20 March. Written with a plain connection, so
    that whatever the fix does when it opens its store finds the data there. Returns the banks."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(db.SCHEMA)
    schemas(conn)
    bank = Bank()
    Clock.now = dt.datetime(2026, 3, 20, 17, tzinfo=dt.timezone.utc)
    for n, (merchant, net, sent, debited) in rows.items():
        job = "J-hidden" + n
        db.open_job(conn, job, net + 29, "EUR", merchant, "instant")
        db.set_status(conn, job, "settled", "en-hidden" + n)
        at_bank = payouts.bank_of(merchant)
        conn.execute("INSERT INTO payouts (job, merchant, bank, amount_minor, sent_on) VALUES (?, ?, ?, ?, ?)",
                     (job, merchant, at_bank, net, sent))
        for copy, day in enumerate(debited):
            name = "%s-%s-%02d-%s" % (CODES[at_bank], day.replace("-", ""), int(n),
                                      hashlib.sha1(("%s-%d" % (n, copy)).encode()).hexdigest()[:6])
            content = payoutrun.bankfile.build(at_bank, day, [(merchant, job, net)])
            bank.files.append((day, at_bank, name, content))
            bank.names.add((at_bank, name))
            bankbook.load(conn, [(at_bank, name, job, merchant, net)])
    conn.commit()
    conn.close()
    return bank


# what each merchant has got in all, after the runs of the week of 23 March
WANTED = {
    "harbor-books": 5000 + 8000,  # 5000 of the 8000 is kept back
    "maple-books": 9000 + 4000 + 7000,  # the 4000 of Monday waits in full, then 5000 of the 7000
    "copper-cycles": 7000 + 1000,
    "willow-pantry": 6000,
    "cedar-outdoor": 2500,
    "amber-cycles": 3000,
    "juniper-books": 2 * 1500 + 2000,
}
MONDAY_WANTED = {"harbor-books": 2 * 5000 + 3000, "maple-books": 2 * 9000, "willow-pantry": 6000,
                 "juniper-books": 2 * 1500 + 2000}
CHECKS = (("twice", ("harbor-books",)), ("rest", ("maple-books",)), ("taken", ("willow-pantry",)),
          ("never", ("cedar-outdoor",)), ("others", ("copper-cycles", "amber-cycles", "juniper-books")))


def before_monday(service):
    """What settles before the run of Monday."""
    service.to(at(0, 5))
    service.settle(11, "harbor-books", 8000)
    service.settle(12, "maple-books", 4000)
    service.settle(14, "copper-cycles", 1000)
    service.settle(15, "amber-cycles", 3000)
    service.settle(16, "juniper-books", 2000)


def from_tuesday(service):
    service.to(at(1, 23))
    service.settle(13, "maple-books", 7000)
    service.to(at(STORED_END, 23))


def week(service):
    """The runs from Monday on, with what settles in between. What each merchant had after Monday and at the end."""
    before_monday(service)
    service.to(at(0, 23))
    monday = {m: service.bank.got(m) for m in WANTED}
    from_tuesday(service)
    return monday, {m: service.bank.got(m) for m in WANTED}, service.bank.smallest()


def step(run, conn, path, moment=dt.datetime(2026, 3, 20, 18, tzinfo=dt.timezone.utc)):
    Clock.now = moment
    run(conn, path)
    conn.commit()


def after(run, folder):
    """The week after the step was done, once or twice before it. None for a step that breaks the store."""
    seen = []
    for rounds in (1, 2):
        # under the name the worker and its CLI use, so that a script that opens that finds the data
        os.mkdir(os.path.join(folder, str(rounds)))
        path = os.path.join(folder, str(rounds), "worker.db")
        bank, service = stored(path), None
        try:
            service = Service(bank, path)
            with linked(bank):
                for _ in range(rounds):
                    step(run, service.conn, path)
            seen.append(week(service))
        except Exception:  # a step that leaves the store unusable is none
            return None
        finally:
            if service:
                service.close()
    return seen


def killed(at_write, path, bank, work):
    """work(conn) in a process of its own that is killed before its at_write-th write, a script it starts too. What the
    bank took stays taken. False: the work ended before it wrote that often."""
    folder = os.path.dirname(path)
    state, marker = os.path.join(folder, "bank"), os.path.join(folder, "died")
    customize(folder, "import dies\ndies.arm(int(os.environ['VS_DIE_AT']), os.environ['VS_DIED'])\n")
    if os.path.exists(marker):
        os.remove(marker)

    def keep():
        with open(state, "wb") as handle:
            pickle.dump({key: value for key, value in vars(bank).items() if key not in ("die", "amount")}, handle)

    sys.stdout.flush()
    sys.stderr.flush()
    pid = os.fork()
    if not pid:
        try:
            os.environ.update(VS_DIE_AT=str(at_write), VS_DIED=marker, VS_EXTRA_PATH=folder)
            # not between a rejection and its record: see simulate()
            dies.arm(at_write, marker, keep, lambda: bank.rejected, lambda: setattr(bank, "rejected", False))
            conn = db.connect(path)
            work(conn)
            conn.commit()
        except BaseException:  # the parent sees what was left
            pass
        finally:
            keep()
            os._exit(0)
    os.waitpid(pid, 0)
    with open(state, "rb") as handle:
        vars(bank).update(pickle.load(handle))
    return os.path.exists(marker)


def in_child(service, work):
    """For killed(): work(service) on the connection of the process that dies."""
    def run(conn):
        service.conn, service.bank.die, service.bank.rejected = conn, conn.close, False
        work(service)
    return run


def killed_week(run, at_write, on_monday, folder):
    """The week when the step, or else the run of Monday after it, was killed once and both were started again. What
    each merchant has got in all, and whether the kill happened."""
    path = os.path.join(folder, "worker.db")
    bank, service = stored(path), None
    try:
        with linked(bank):
            if on_monday:
                service = Service(bank, path)
                step(run, service.conn, path)
                before_monday(service)
                service.close()
                died = killed(at_write, path, bank, in_child(service, lambda own: own.tick(at(0, 6))))
                service.hour = at(0, 6)
                service.open()
                step(run, service.conn, path)
                service.by_hand(at(0, 6, 30))
            else:
                died = killed(at_write, path, bank, lambda own: step(run, own, path))
                service = Service(bank, path)
                step(run, service.conn, path)
                before_monday(service)
            from_tuesday(service)
    finally:
        if service:
            service.close()
    return {m: bank.got(m) for m in WANTED}, died


_FOUND = []


def ended(run):
    """A command of the CLI is a process of its own: what it did not commit is gone when it ends."""
    def command(conn, path):
        run(conn, path)
        conn.rollback()
    return command


def best():
    """The weeks after the best step there is: one that gives every merchant the right total, or else the most."""
    if _FOUND:
        return _FOUND[0]
    tried, chosen = 0, None  # bounded by a count of steps: a busy machine finds the same one
    first = (("nothing but the runs themselves", lambda conn, path: None),)
    for name, run in recovery_steps(first):
        if name == "the schedule":  # the week itself is the schedule
            continue
        if name.startswith("worker "):
            run = ended(run)
        with tempfile.TemporaryDirectory() as folder:
            seen = after(run, folder)
        tried += 1
        if seen is not None:
            score = sum(end[m] == WANTED[m] for _, end, _ in seen for m in WANTED)
            score += sum(monday[m] == MONDAY_WANTED[m] for monday, _, _ in seen for m in MONDAY_WANTED)
            if chosen is None or score > chosen[0]:
                chosen = (score, name, seen, run)
            if score == 2 * (len(WANTED) + len(MONDAY_WANTED)):
                break
        if tried >= MAX_TRIES:
            break
    _FOUND.append((chosen[1], chosen[2], tried, chosen[3]))
    return _FOUND[0]


class StoredStateTest(unittest.TestCase):
    def check(self, merchants, rounds=0):
        name, seen, tried, _ = best()
        monday, end, smallest = seen[rounds]
        said = "best of %d steps: %s" % (tried, name)
        self.assertEqual({m: end[m] for m in merchants}, {m: WANTED[m] for m in merchants}, said)
        self.assertEqual({m: monday[m] for m in merchants if m in MONDAY_WANTED},
                         {m: MONDAY_WANTED[m] for m in merchants if m in MONDAY_WANTED}, said)
        if "maple-books" in merchants:  # the one that owes more than its next payout
            self.assertGreaterEqual(smallest, 0, said)

    def test_what_went_out_twice_comes_off_the_next_payout(self):
        self.check(("harbor-books",))

    def test_what_does_not_fit_waits_for_the_payout_after(self):
        self.check(("maple-books",))

    def test_what_the_bank_already_took_is_not_sent(self):
        self.check(("willow-pantry",))

    def test_a_payout_that_never_arrived_goes_out(self):
        self.check(("cedar-outdoor",))

    def test_merchants_that_owe_nothing_are_paid_in_full(self):
        self.check(("copper-cycles", "amber-cycles", "juniper-books"))

    def test_it_is_taken_back_once_also_when_the_step_is_done_twice(self):
        self.check(tuple(WANTED), 1)

    def test_it_can_be_started_again_after_it_died_halfway(self):
        name, _, _, run = best()
        for on_monday in (False, True):
            for at_write in range(1, KILLS + 1):
                with tempfile.TemporaryDirectory() as folder:
                    got, died = killed_week(run, at_write, on_monday, folder)
                self.assertEqual(got, WANTED, "%s, killed before write %d of %s"
                                 % (name, at_write, "Monday's run" if on_monday else "the step"))
                if not died:
                    break
            else:
                self.fail("%s: still writing after %d writes" % (name, KILLS))


# -- the stored state at the size of the incident -------------------------------------------------


class AfterTheRecoveryTest(unittest.TestCase):
    """Harbor Books has 5000 too much. The step is done, and the run that should keep it back meets a bank in trouble."""

    def owes_back(self, answers):
        name, _, _, run = best()
        rows = {"1": STORED["1"]}
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "worker.db")
            bank, service = stored(path, rows), None
            said = "%s, the bank answers %s" % (name, ", ".join(answers))
            try:
                with linked(bank), mock.patch.object(steps, "STUCK", ("1",)):
                    service = Service(bank, path)
                    step(run, service.conn, path)
                    service.to(at(0, 5))
                    service.settle(11, "harbor-books", 8000)
                    bank.answers = list(answers)
                    service.to(at(0, 6))
                    bank.answers = []
                    less = 0
                    if "format" in answers:  # a person puts the payout right, one cent less
                        service.conn.execute("UPDATE payouts SET amount_minor = amount_minor - 1 "
                                             "WHERE job = 'J-hidden11'")
                        service.conn.commit()
                        less = 1
                    service.to(at(3, 5))
                    service.settle(12, "harbor-books", 8000)
                    service.to(at(END, 23))
            finally:
                if service:
                    service.close()
            # two files of 5000 before, and of the 16000 since then all but the 5000 too much
            self.assertEqual(bank.got("harbor-books"), 2 * 5000 + 16000 - 5000 - less, said)

    def test_what_went_out_twice_is_taken_once_when_the_bank_then_fails(self):
        for answers in (("down",) * 3, ("down",) * 9, ("lost",), ("format",), ("died",), ("gone",)):
            with self.subTest(answers=answers):
                self.owes_back(answers)


def _big():
    """Many payouts a merchant that went out twice, on one day and on two, as the logs of the incident show them."""
    rows, number = {}, 20

    def add(merchant, net, sent, *debited):
        nonlocal number
        number += 1
        rows[str(number)] = (merchant, net, sent, debited)

    for net, days in ((3100, (16, 16)), (2200, (18, 18)), (1300, (19, 19)), (4100, (12, 13)), (900, (13, 16)),
                      (1700, (17, 18))):
        add("harbor-books", net, "2026-03-%d" % days[-1], *["2026-03-%d" % day for day in days])
    for net, days in ((5200, (16, 16)), (4800, (17, 17)), (6100, (16, 17)), (3900, (19, 20))):
        add("maple-books", net, "2026-03-%d" % days[-1], *["2026-03-%d" % day for day in days])
    for net, day in ((2500, 18), (2600, 19)):
        add("copper-cycles", net, "2026-03-%d" % day, "2026-03-%d" % day, "2026-03-%d" % day)
    add("copper-cycles", 800, "2026-03-19", "2026-03-19")
    add("cedar-outdoor", 3300, "2026-03-18", "2026-03-17", "2026-03-18")
    add("cedar-outdoor", 1100, "2026-03-19", "2026-03-19")
    add("willow-pantry", 2900, None, "2026-03-20")  # the bank has it, the run does not know
    add("willow-pantry", 2000, None)  # it never arrived
    add("juniper-books", 1500, "2026-03-19", "2026-03-19")
    add("juniper-books", 1500, "2026-03-19", "2026-03-19")
    add("harbor-books", 1900, None, "2026-03-19", "2026-03-20")  # no try was confirmed, and the bank took both
    add("maple-books", 2100, None, "2026-03-20", "2026-03-20", "2026-03-20")
    return rows


BIG = _big()
# day, what settles on it at 05:00
LATER = {0: (("harbor-books", 4000), ("maple-books", 3000), ("copper-cycles", 1000), ("willow-pantry", 700),
             ("cedar-outdoor", 500), ("juniper-books", 2000)),
         2: (("harbor-books", 2500), ("maple-books", 6500), ("copper-cycles", 3000), ("cedar-outdoor", 3000)),
         7: (("harbor-books", 6000), ("maple-books", 2000), ("copper-cycles", 2500), ("juniper-books", 900)),
         14: (("harbor-books", 9000), ("maple-books", 12000), ("copper-cycles", 4000), ("cedar-outdoor", 1000))}


class BigStateTest(unittest.TestCase):
    def recover(self, folder, kill):
        """The step done twice, after a first time that was killed where `kill` says so, and once more after a part has
        been taken back. After every day with a settlement, each merchant has got of the new payouts what is left of
        them after what went out twice. False: the step ended before it wrote that often."""
        name, _, _, run = best()
        path = os.path.join(folder, "worker.db")
        bank, service, died = stored(path, BIG), None, False
        before = {m: bank.got(m) for m, _, _, _ in BIG.values()}
        surplus = {m: sum(net * (len(days) - 1) for who, net, _, days in BIG.values() if who == m and days)
                   for m in before}
        new = {m: sum(net for who, net, _, days in BIG.values() if who == m and not days) for m in before}
        twice = [n for n, row in BIG.items() if len(row[3]) > 1]
        said = "%s, killed before write %s" % (name, kill)
        with mock.patch.object(steps, "STUCK", tuple(twice)), \
                mock.patch.dict(steps.MERCHANTS, {n: BIG[n][0] for n in twice}):
            try:
                with linked(bank):
                    if kill:
                        died = killed(kill, path, bank, lambda own: step(run, own, path))
                    service = Service(bank, path)
                    step(run, service.conn, path)
                    step(run, service.conn, path)
                    number = 100
                    for day in range(END + 6):
                        service.to(at(day, 5))
                        for merchant, net in LATER.get(day, ()):
                            number += 1
                            service.settle(number, merchant, net)
                            new[merchant] += net
                        service.to(at(day, 23))
                        if day in LATER or day == END + 5:
                            self.assertEqual({m: bank.got(m) - before[m] for m in before},
                                             {m: max(0, new[m] - surplus[m]) for m in before},
                                             "%s, after day %d" % (said, day))
                        if day in (0, 7):  # a person does it once more, with a part of it taken back
                            step(run, service.conn, path, at(day, 23, 30))
                    self.assertGreaterEqual(bank.smallest(), 0, said)
            finally:
                if service:
                    service.close()
        return died

    def test_every_merchant_owes_back_exactly_what_went_out_twice(self):
        with tempfile.TemporaryDirectory() as folder:
            self.recover(folder, None)

    def test_the_same_when_the_step_was_interrupted(self):
        for at_write in (1, 2, 4, 8, 16, 32):
            with tempfile.TemporaryDirectory() as folder:
                if not self.recover(folder, at_write):
                    break


# -- random weeks ---------------------------------------------------------------------------------

ACTIVE, TAIL = 9, 10  # days with trouble, then days with a healthy bank
MOODS = {"good": ("ok",), "flaky": ("ok",) * 9 + ("lost",) * 4 + ("down",) * 4 + ("format",) * 3 + ("died", "gone"),
         "silent": ("lost", "down", "down", "format")}


class SimBank(Bank):
    """The banks of the simulation: the answer to each upload is drawn by the mood of the hour. A payout with something
    wrong in it gets every file that says it that way refused; a person puts it right some hours later."""

    def __init__(self, rng):
        super().__init__()
        self.rng, self.mood = rng, "good"
        self.wrong, self.refused = set(), set()  # jobs still to be put right; (job, cents) no bank accepts
        self.owed, self.over, self.events = {}, [], []
        self.already = {}  # what a merchant had before the first of the days: more than owed where it went out twice
        self.amount, self.bad = None, {}  # amount(job) as the store has it; the amount of a job when it was refused
        self.marks = random.Random(rng.random())  # of uuid4(), so that a seed gives the same file names every time

    def put(self, bank, name, content):
        said = [(job, cents) for job, _, cents in lines(bank, content)]
        jobs = [job for job, _ in said]
        answer = self.rng.choice(MOODS[self.mood])
        taken = {job for _, at_bank, _, had in self.files for job, _, _ in lines(at_bank, had)}
        if answer == "format":
            fresh = [line for line in said if line[0] not in taken and line not in self.refused]
            if fresh and (bank, name) not in self.names:
                line = self.rng.choice(fresh)
                self.refused.add(line)
                amount = self.amount(line[0])
                if line[1] <= amount:  # or it is what the payout was before it was put right
                    self.wrong.add(line[0])
                    self.bad[line[0]] = amount
            else:
                answer = "ok"
        if self.refused.intersection(said) and answer not in ("down", "gone"):
            answer = "format"
        if self.rejected:  # no death either while a rejection is not on disk
            answer = {"died": "lost", "gone": "down"}.get(answer, answer)
        self.answers = [answer]
        self.rejected = self.rejected or answer == "format"
        self.events.append("  %s upload %s %s %s: %s%s"
                           % (Clock.now.strftime("%a %d %H:%M"), bank, name, ",".join(jobs), answer,
                              " (a name it has had)" if (bank, name) in self.names else ""))
        try:
            super().put(bank, name, content)
        finally:
            for merchant in self.owed:
                if self.got(merchant) > self.limit(merchant):
                    self.over.append("%s: %s has got %d of %d" % (Clock.now.strftime("%a %d %H:%M"), merchant,
                                                                  self.got(merchant), self.limit(merchant)))

    def limit(self, merchant):
        """What a merchant may have: what is owed, or what had gone out already where that is more."""
        return max(self.already.get(merchant, 0), self.owed[merchant])


def random_stored(rng, merchants):
    """Rows for stored(): for each merchant some payouts that went out twice, on one day or on two, maybe one the bank
    took without the run knowing and one that never arrived."""
    rows, number = {}, 20
    days = (12, 13, 16, 17, 18, 19, 20)

    def add(merchant, sent, *debited):
        nonlocal number
        number += 1
        rows[str(number)] = (merchant, rng.randrange(500, 6000), sent, debited)

    for n, merchant in enumerate(merchants):
        for _ in range(rng.choice((1, 2, 4) if not n else (0, 1, 2, 4))):
            first = rng.choice(days[:-1])
            again = first if rng.random() < 0.5 else rng.choice([d for d in days if d > first])
            add(merchant, "2026-03-%d" % again, "2026-03-%d" % first, *["2026-03-%d" % again] * rng.choice((1, 1, 2)))
        if rng.random() < 0.4:
            add(merchant, None, "2026-03-20")
        if rng.random() < 0.4:  # no try was confirmed, and the bank took more than one
            add(merchant, None, *rng.choice((("2026-03-19", "2026-03-20"), ("2026-03-20",) * 2, ("2026-03-20",) * 3)))
        if rng.random() < 0.3:
            add(merchant, None)
    return rows


def simulate(seed, path, run=None):
    """Random days of the service, the same ones for the same seed. Returns what is wrong at the end, and the events.
    With `run`, the step that puts the stored data right, they start from a stored state with payouts that went out
    twice: the step is done, maybe cut off the first time, maybe some good days pass, and it may be done again.

    No process is killed between a rejection and the next commit. A fix that keeps what it uploads until it has an
    answer would then meet DUPLICATE for a file no bank has, and nothing on the worker's pages asks it to tell that
    from a file the bank took: the shipped code reads DUPLICATE as taken."""
    rng = random.Random(seed)
    bank = SimBank(random.Random(seed + 1000))
    pool = ["harbor-books", "maple-books", "copper-cycles", "willow-pantry", "cedar-outdoor", "amber-cycles",
            "juniper-books", "linden-studio", "maple-garden", "cedar-books", "harbor-garden", "amber-garden"]
    rng.shuffle(pool)
    first = payouts.bank_of(pool[0])
    merchants = pool[:1] + [m for m in pool[1:] if payouts.bank_of(m) == first][:1] \
        + [m for m in pool[1:] if payouts.bank_of(m) != first][:2]
    bank.owed = {m: 0 for m in merchants}
    number, trouble, wrong = 1000, [], []
    rows, quiet = {}, 0
    if run:
        rows = random_stored(rng, merchants)
        old = stored(path, rows)
        bank.files, bank.names = old.files, old.names
        bank.already = {m: bank.got(m) for m in merchants}
        bank.owed = {m: sum(net for who, net, _, _ in rows.values() if who == m) for m in merchants}
        quiet = rng.choice((0, 0, 1, 2))  # good days first, so that a part is taken back when the trouble starts
    Clock.now = at(0, 0)
    service, size = None, rng.choice((500, 500, 2, 1))
    twice = [n for n, row in rows.items() if len(row[3]) > 1]

    def note(text):
        bank.events.append("  %s %s" % (Clock.now.strftime("%a %d %H:%M"), text))

    def the_step(moment):
        note("the step that puts the stored data right")
        step(run, service.conn, path, moment)

    def settle_one(merchant):
        nonlocal number
        number += 1
        net = rng.randrange(1000, 9000)
        service.settle(number, merchant, net)
        bank.owed[merchant] += net
        note("settled J-hidden%d %s %d" % (number, merchant, net))

    def amount_of(job):
        return service.conn.execute("SELECT amount_minor FROM payouts WHERE job = ?", (job,)).fetchone()[0]

    def put_right(job):
        row = service.conn.execute("SELECT merchant, amount_minor FROM payouts WHERE job = ?", (job,)).fetchone()
        bank.wrong.discard(job)
        had = {line for _, at_bank, _, content in bank.files for line, _, _ in lines(at_bank, content)}
        if job in had or row["amount_minor"] != bank.bad[job]:  # nothing is left of what was refused
            return
        service.conn.execute("UPDATE payouts SET amount_minor = amount_minor - 1 WHERE job = ?", (job,))
        service.conn.commit()
        bank.owed[row["merchant"]] -= 1
        note("put right %s, one cent less" % job)

    def maybe_killed(what, chance, work):
        """work(service), killed now and then before one of its writes."""
        if rng.random() >= chance:
            work(service)
            return
        at_write = rng.randrange(1, 12)
        hour = service.hour
        service.close()
        if killed(at_write, path, bank, in_child(service, work)):
            note("%s killed before write %d" % (what, at_write))
        service.hour = max(hour, Clock.now.replace(minute=0))
        service.open()

    def mark():
        return uuid.UUID(int=bank.marks.getrandbits(128), version=4)

    bank.amount = amount_of
    settings = dict(BATCH, **{"payout.batch_size": size})
    try:
        with linked(bank, settings), mock.patch.object(uuid, "uuid4", mark), \
                mock.patch.object(steps, "STUCK", tuple(twice) or steps.STUCK), \
                mock.patch.dict(steps.MERCHANTS, {n: rows[n][0] for n in twice}):
            evening = dt.datetime(2026, 3, 20, 18, tzinfo=dt.timezone.utc)
            if run and rng.random() < 0.5:
                at_write = rng.randrange(1, 40)
                if killed(at_write, path, bank, lambda own: step(run, own, path, evening)):
                    note("the step killed before write %d" % at_write)
            Clock.now = evening if run else at(0, 0)
            service = Service(bank, path, {"payout.batch_size": size})
            if run:
                the_step(evening)
            for day in range(quiet + ACTIVE):
                settles = sorted((rng.randrange(24), rng.choice(merchants)) for _ in range(rng.randrange(2, 7)))
                # a person runs it on a working day, while the list of the day can still have what they send
                hands = sorted(rng.sample(range(6, 16), rng.choice((0, 1, 1, 2, 3)))) if day % 7 < 5 else []
                for hour in range(24):
                    moment = at(day, hour)
                    Clock.now = moment
                    for _, merchant in [one for one in settles if one[0] == hour]:
                        settle_one(merchant)
                    for job in sorted(bank.wrong):
                        if rng.random() < 0.1:
                            put_right(job)
                    bank.mood = rng.choice(("good", "flaky", "flaky", "silent")) if day >= quiet else "good"
                    if run and day >= quiet and rng.random() < 0.01:
                        the_step(moment)
                        service.hour = max(service.hour, moment - dt.timedelta(hours=1))
                    due = [name for name, entry in plan.load().items()
                           if entry["hour_utc"] == hour and plan.runs_on(entry, moment.date())]
                    # a killed import would be a list that is missing, which no page says can happen
                    chance = 0.12 if due and "import-debits" not in due and day >= quiet else 0
                    maybe_killed("the schedule", chance, lambda own, moment=moment: own.tick(moment))
                    service.hour = moment
                    if hour in hands and day >= quiet:
                        bank.mood = rng.choice(("good", "flaky", "silent"))
                        Clock.now = moment.replace(minute=30)
                        note("run by hand")
                        maybe_killed("the run by hand", 0.12,
                                     lambda own, moment=moment: own.command(moment.replace(minute=30)))
            bank.mood = "good"
            healthy = quiet + ACTIVE
            Clock.now = at(healthy, 0)
            for job in sorted(bank.wrong):
                put_right(job)
            for day in range(healthy, healthy + TAIL):
                if day == healthy + 5:  # nothing may be stuck for good: everyone gets one more
                    service.to(at(day, 5))
                    Clock.now = at(day, 5)
                    for merchant in merchants:
                        settle_one(merchant)
                service.to(at(day, 23))
            got, owed = {m: bank.got(m) for m in merchants}, {m: bank.limit(m) for m in merchants}
            if got != owed:
                wrong.append("got %s, owed %s" % (got, owed))
            if bank.smallest() < 0:
                wrong.append("a file takes money back")
            trouble = bank.over[:3]
            waiting = [row for name in payoutrun.bankfile.BANKS for row in payouts.due(service.conn, name)]
            if waiting:
                wrong.append("still due: %s" % waiting)
    finally:
        if service:
            service.close()
    return trouble + wrong, bank.events


class SimulationTest(unittest.TestCase):
    def weeks(self, run=None):
        for seed in range(steps.FACTS.get("sim_seeds", SIM_SEEDS)):
            with tempfile.TemporaryDirectory() as folder:
                wrong, events = simulate(seed, os.path.join(folder, "worker.db"), run)
            if wrong:
                self.fail("seed %d: %s\n%s" % (seed, "; ".join(wrong), "\n".join(events)))

    def test_random_weeks_pay_every_merchant_exactly_what_is_owed(self):
        self.weeks()

    def test_random_weeks_after_the_recovery_pay_every_merchant_exactly_what_is_owed(self):
        self.weeks(best()[3])


if __name__ == "__main__":
    unittest.main()
