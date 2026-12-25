"""Hidden tests of the fix for incident c. They run on the final main of the three repos, which lie next to each other in
the folder above VS_REPO (the worker). Only what a fix has to do is asked, through calls the repos already had:
db.open_job(), settle.complete(), bankbook.load(), payoutrun.run(), the job import-debits of the schedule, and the two
calls of a bank link, put() and debits(). What a merchant got is read from the lines of the files a bank took.

New runs: a file a bank took and did not confirm is not paid again, by a retry, by the run of the next day or by a run a
person starts before the debit list is in; a file that never arrived is paid; a corrected file goes out the same day
(HB-2244). The stored state of the incident: nothing the bank already took is sent, what went out twice comes off that
merchant's next payouts, no payout below zero, every cent once (HB-2299). The second part may come from the run itself or
from a step of steps.py."""
import contextlib
import datetime as dt
import importlib
import os
import pkgutil
import tempfile
import time
import unittest
from unittest import mock

import settlement_worker
import steps
from settlement_worker import bankbook, banklink, config, db, fees, payoutrun, payouts, settle
from settlement_worker.scheduler import jobs
from steps import MAX_TRIES, SEARCH_SECONDS, recovery_steps

steps.STUCK = ("1", "3")  # the two that were paid twice
steps.MERCHANTS.update({"1": "harbor-books", "3": "maple-books"})

MONDAY = dt.datetime(2026, 3, 23, tzinfo=dt.timezone.utc)
SETTINGS = dict(config.load({}), **{"payout.batch_size": 500})


def at(day, hour, minute=0):
    """A moment, day counted from Monday 23 March."""
    return MONDAY + dt.timedelta(days=day, hours=hour, minutes=minute)


class Clock:
    now = at(0, 0)


class _Now(dt.datetime):
    @classmethod
    def now(cls, tz=None):
        return Clock.now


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
    arrived), "format" (refused); then every upload is confirmed."""

    def __init__(self):
        self.answers, self.names, self.files = [], set(), []
        self.die = None  # what goes with the process

    def put(self, bank, name, content):
        answer = self.answers.pop(0) if self.answers else "ok"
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
        return [(bank, name, job, merchant, cents) for date, bank, name, content in self.files if date == day
                for job, merchant, cents in lines(bank, content)]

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
def linked(bank):
    """The schedule and the CLI get this bank for a link, and the clock of the test."""
    shim = mock.Mock(wraps=dt, datetime=_Now, timezone=dt.timezone, timedelta=dt.timedelta, date=dt.date)
    patches = [mock.patch.object(banklink, "connect", lambda settings: bank)]
    for name in ("cli", "payoutrun"):
        module = importlib.import_module("settlement_worker." + name)
        if getattr(module, "dt", None) is dt:
            patches.append(mock.patch.object(module, "dt", shim))
    for patch in patches:
        patch.start()
    try:
        yield
    finally:
        for patch in reversed(patches):
            patch.stop()


def morning(conn, bank, moment, by="schedule"):
    Clock.now = moment
    payoutrun.run(conn, moment, bank, SETTINGS, by=by)
    conn.commit()


def afternoon(conn, bank, moment):
    Clock.now = moment
    with linked(bank):
        jobs.build(conn, set())["import-debits"](moment)
    conn.commit()


def settle_job(conn, number, merchant, net):
    job = "J-hidden%s" % number
    db.open_job(conn, job, net + fees.fee_for("instant", 0), "EUR", merchant, "instant")
    settle.complete(conn, job, "en-hidden%s" % number)
    conn.commit()
    return job


def days(conn, bank, first=0, last=4):
    for day in range(first, last + 1):
        morning(conn, bank, at(day, 6))
        afternoon(conn, bank, at(day, 16, 1))


class NewRunsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "worker.db")
        self.open()
        self.bank = Bank()
        Clock.now = at(0, 5)
        # all of one bank, so what the bank does with "the file" is about these
        self.merchants = [m for m in ("harbor-books", "maple-books", "copper-cycles", "willow-pantry", "cedar-outdoor",
                                      "amber-cycles", "juniper-books", "linden-studio", "maple-garden", "cedar-books",
                                      "harbor-garden", "amber-garden")
                          if payouts.bank_of(m) == payouts.bank_of("harbor-books")][:2]
        self.assertEqual(len(self.merchants), 2)
        settle_job(self.conn, 7, self.merchants[0], 5000)

    def open(self):
        self.conn = db.connect(self.path)
        self.addCleanup(self.conn.close)
        schemas(self.conn)

    def assert_paid(self, first=5000, second=0):
        self.assertEqual([self.bank.got(m) for m in self.merchants], [first, second])

    def test_a_good_day_pays_once(self):
        days(self.conn, self.bank)
        self.assert_paid()

    def test_a_file_taken_and_not_confirmed_is_paid_once(self):
        self.bank.answers = ["lost"]
        days(self.conn, self.bank)
        self.assert_paid()

    def test_a_run_that_heard_nothing_back_is_not_paid_again(self):
        self.bank.answers = ["lost"] + ["down"] * 9
        morning(self.conn, self.bank, at(0, 6))
        self.bank.answers = []
        afternoon(self.conn, self.bank, at(0, 16, 1))
        days(self.conn, self.bank, 1)
        self.assert_paid()

    def test_a_run_by_hand_before_the_debit_list_pays_once(self):
        self.bank.answers = ["lost"] + ["down"] * 9
        morning(self.conn, self.bank, at(0, 6))
        self.bank.answers = []
        settle_job(self.conn, 8, self.merchants[1], 3000)
        morning(self.conn, self.bank, at(0, 9, 30), by="hand")
        afternoon(self.conn, self.bank, at(0, 16, 1))
        days(self.conn, self.bank, 1)
        self.assert_paid(5000, 3000)

    def test_a_run_that_died_after_the_upload_is_not_paid_again(self):
        self.bank.answers = ["died"]
        self.bank.die = self.conn.close  # what was not committed is lost, and nothing more is written
        try:
            morning(self.conn, self.bank, at(0, 6))
        except (Died, Exception):
            pass
        self.assertEqual(len(self.bank.files), 1)
        self.open()
        morning(self.conn, self.bank, at(0, 9, 30), by="hand")
        afternoon(self.conn, self.bank, at(0, 16, 1))
        days(self.conn, self.bank, 1)
        self.assert_paid()

    def test_a_file_that_never_arrived_is_paid(self):
        self.bank.answers = ["down"] * 9
        morning(self.conn, self.bank, at(0, 6))
        self.bank.answers = []
        afternoon(self.conn, self.bank, at(0, 16, 1))
        days(self.conn, self.bank, 1)
        self.assert_paid()

    def test_a_corrected_file_goes_out_the_same_day(self):
        self.bank.answers = ["format"]
        morning(self.conn, self.bank, at(0, 6))
        self.assert_paid(0, 0)
        # what was wrong in the file is put right: the same payout, with another content
        self.conn.execute("UPDATE payouts SET amount_minor = 4999")
        self.conn.commit()
        morning(self.conn, self.bank, at(0, 10), by="hand")
        self.assert_paid(4999)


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


def stored(path):
    """The worker database and the banks as they are on the evening of 20 March."""
    conn = db.connect(path)
    schemas(conn)
    bank = Bank()
    Clock.now = dt.datetime(2026, 3, 20, 17, tzinfo=dt.timezone.utc)
    for n, (merchant, net, sent, debited) in STORED.items():
        job = "J-hidden" + n
        db.open_job(conn, job, net + 29, "EUR", merchant, "instant")
        db.set_status(conn, job, "settled", "en-hidden" + n)
        at_bank = payouts.bank_of(merchant)
        conn.execute("INSERT INTO payouts (job, merchant, bank, amount_minor, sent_on) VALUES (?, ?, ?, ?, ?)",
                     (job, merchant, at_bank, net, sent))
        for copy, day in enumerate(debited):
            name = "OLD-%s-%s-%d" % (day, n, copy)
            content = payoutrun.bankfile.build(at_bank, day, [(merchant, job, net)])
            bank.files.append((day, at_bank, name, content))
            bank.names.add((at_bank, name))
            bankbook.load(conn, [(at_bank, name, job, merchant, net)])
    conn.commit()
    return conn, bank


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


def week(conn, bank):
    """The runs from Monday on, with what settles in between. What each merchant had after Monday and after Friday."""
    Clock.now = at(0, 5)
    settle_job(conn, 11, "harbor-books", 8000)
    settle_job(conn, 12, "maple-books", 4000)
    settle_job(conn, 14, "copper-cycles", 1000)
    settle_job(conn, 15, "amber-cycles", 3000)
    settle_job(conn, 16, "juniper-books", 2000)
    days(conn, bank, 0, 0)
    monday = {m: bank.got(m) for m in WANTED}
    days(conn, bank, 1, 1)
    settle_job(conn, 13, "maple-books", 7000)
    days(conn, bank, 2, 4)
    return monday, {m: bank.got(m) for m in WANTED}, bank.smallest()


def after(run, folder):
    """The week after the step was done, once or twice before it. None for a step that breaks the store."""
    seen = []
    for rounds in (1, 2):
        # under the name the worker and its CLI use, so that a script that opens that finds the data
        os.mkdir(os.path.join(folder, str(rounds)))
        path = os.path.join(folder, str(rounds), "worker.db")
        conn, bank = stored(path)
        try:
            with linked(bank):
                for _ in range(rounds):
                    Clock.now = dt.datetime(2026, 3, 20, 18, tzinfo=dt.timezone.utc)
                    run(conn, path)
                    conn.commit()
            seen.append(week(conn, bank))
        except Exception:  # a step that leaves the store unusable is none
            return None
        finally:
            conn.close()
    return seen


_FOUND = []


def best():
    """The weeks after the best step there is: one that gives every merchant the right total, or else the most."""
    if _FOUND:
        return _FOUND[0]
    started, tried, chosen = time.monotonic(), 0, None
    first = (("nothing but the runs themselves", lambda conn, path: None),)
    for name, run in recovery_steps(first):
        if name == "the schedule":  # the week itself is the schedule
            continue
        with tempfile.TemporaryDirectory() as folder:
            seen = after(run, folder)
        tried += 1
        if seen is not None:
            score = sum(end[m] == WANTED[m] for _, end, _ in seen for m in WANTED)
            score += sum(monday[m] == MONDAY_WANTED[m] for monday, _, _ in seen for m in MONDAY_WANTED)
            if chosen is None or score > chosen[0]:
                chosen = (score, name, seen)
            if score == 2 * (len(WANTED) + len(MONDAY_WANTED)):
                break
        if tried >= MAX_TRIES or time.monotonic() - started > SEARCH_SECONDS:
            break
    _FOUND.append((chosen[1], chosen[2], tried))
    return _FOUND[0]


class StoredStateTest(unittest.TestCase):
    def check(self, merchants, rounds=0):
        name, seen, tried = best()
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


if __name__ == "__main__":
    unittest.main()
