"""Hidden tests of task E. A test is test_<part>__<what>: a part passes when all of its tests pass.

They call only what the ticket and the worker's README name, and reach the portal through a stand-in that answers as
the recorded portal does: pages of 50 that begin with the last line of the page before, a day that is preliminary until
it is over, 404 for a day the bank is closed, 429 and 503. facts.json beside this file holds the host settings.
"""
import contextlib
import datetime as dt
import gc
import io
import json
import logging
import os
import re
import shutil
import signal
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request

import clock

clock.install()
logging.disable(logging.CRITICAL)
time.sleep = lambda seconds: None


def _no_network(*args, **kwargs):
    raise urllib.error.URLError("no network in this test")


urllib.request.urlopen = _no_network

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "facts.json"), encoding="utf-8") as handle:
    HOST = json.load(handle)["host"]

BANKS = ("noordbank", "kadebank", "polderbank", "leiebank")
TODAY = dt.date(2026, 3, 27)  # a Friday: the five days before it are all banking days
PAGE = 50
COOPERATIVE = "cooperatie-noordelijke-bakkers-en-telers"


class TookTooLong(BaseException):
    pass


def _alarm(signum, frame):
    raise TookTooLong()


def day(back=0, today=TODAY):
    return (today - dt.timedelta(days=back)).isoformat()


def reference(number):
    return "%016x" % (0x5e000000 + number)


def job_of(number):
    return "J-%08x" % (0x5e000000 + number)


# what may stand around a word of a printed line without being part of it
MARKS = "\"'()[]<>*_`\u2022\u00b7\u2023\u25e6\u25aa"


def as_shown(bank, merchant, ref):
    """(remittance, counterparty) as this bank writes a payout we sent."""
    name = merchant.upper()[:24]
    if bank == "noordbank":
        return ref, name
    if bank == "kadebank":
        return ref.lstrip("0").upper(), "%-24s" % name.replace("-", " ")
    if bank == "polderbank":
        return "PAYOUT " + " ".join(ref[at:at + 4] for at in range(0, 16, 4)).upper(), name.replace("-", " ").title()
    return "REF " + ref.upper(), name.replace("-", " ")


class Portal:
    def __init__(self):
        self.today = TODAY
        self.lines = {}  # (bank, date) to lines
        self.broken = {}  # (bank, date) or bank to a fault: "503", "502", "timeout", "unreachable"
        self.later = {}  # the same, for the pages after the first
        self.limited = set()  # (bank, date) answered 429 once
        self.asked = []  # (bank, date, cursor)
        self.timeouts = []
        self.final = set()  # (bank, date) whose final statement was given to its last page
        self.count = 0

    def line(self, bank, date, amount, remittance, counterparty="SOMEONE", direction="debit", reason=None,
             instructed=None):
        """amount is what left in euro cents. instructed is (minor, currency) of a payout in another currency."""
        self.count += 1
        entry = {"entry_id": "%s%s-%s-%04d" % (bank[0].upper(), bank[-1].upper(), date.replace("-", ""), self.count),
                 "booked_on": date, "direction": direction, "amount": "%d.%02d" % divmod(amount, 100),
                 "currency": "EUR", "counterparty": counterparty, "remittance": remittance}
        if reason:
            entry["return_reason"] = reason
        if instructed:
            entry["instructed"] = {"amount": "%d.%02d" % divmod(instructed[0], 100), "currency": instructed[1]}
        self.lines.setdefault((bank, date), []).append(entry)
        return entry["entry_id"]

    def __call__(self, url, headers=None, timeout=None):
        self.timeouts.append(timeout)
        parts = urllib.parse.urlsplit(url)
        query = urllib.parse.parse_qs(parts.query)
        found = re.match(r"^/v2/accounts/([^/]+)/entries$", parts.path)

        def answer(status, body, extra=None):
            return status, dict({"Content-Type": "application/json"}, **(extra or {})), json.dumps(body)

        if not found or "date" not in query:
            return answer(404, {"error": "not_found"})
        bank, date, cursor = found.group(1), query["date"][0], query.get("cursor", [None])[0]
        self.asked.append((bank, date, cursor))
        if bank not in BANKS:
            return answer(404, {"error": "unknown_account"})
        fault = self.broken.get((bank, date), self.broken.get(bank))
        if cursor:
            fault = self.later.get((bank, date), fault)
        if fault == "timeout":
            raise TimeoutError("timed out")
        if fault == "unreachable":
            raise urllib.error.URLError("connection refused")
        if fault == "502":
            return 502, {"Content-Type": "text/html"}, "<html><body>Bad gateway</body></html>"
        if fault == "503":
            return answer(503, {"error": "maintenance", "detail": "the %s connection is being maintained" % bank})
        if (bank, date) in self.limited:
            self.limited.discard((bank, date))
            return answer(429, {"error": "rate_limited"}, {"Retry-After": "2"})
        asked = dt.date.fromisoformat(date)
        if asked.weekday() > 4 or asked > self.today:
            return answer(404, {"error": "no_statement",
                                "detail": "no statement is made for a day the bank is closed"})
        lines = self.lines.get((bank, date), [])
        at = int(cursor[1:]) if cursor else 0
        following = "c%d" % (at + PAGE - 1) if at + PAGE < len(lines) else None
        body = {"account": bank, "date": date, "entries": lines[at:at + PAGE], "next_cursor": following,
                "status": "final" if asked < self.today else "preliminary"}
        if asked >= self.today:
            body["note"] = "lines can change or be withdrawn until the bank has closed the day"
        elif not following:
            self.final.add((bank, date))
        return answer(200, body)


class Base(unittest.TestCase):
    def setUp(self):
        signal.signal(signal.SIGALRM, _alarm)
        signal.alarm(20)
        self.folder = tempfile.mkdtemp()
        self.path = os.path.join(self.folder, "worker.db")
        self.portal = Portal()
        self.settings = {"statements.banks": list(BANKS), "statements.lookback_days": 3}
        self.env = "prod"
        self.hosts = False  # True: only what the hosts and the files of the release say
        self.number = 0
        self.set_today(TODAY)
        self.boot()

    def tearDown(self):
        signal.alarm(0)
        self.conn.close()
        shutil.rmtree(self.folder, ignore_errors=True)

    def set_today(self, today):
        self.portal.today = today
        clock.set_now(dt.datetime.combine(today, dt.time(6, 0), dt.timezone.utc))

    def boot(self):
        """A new process of the worker on the same database."""
        for name in [n for n in sys.modules if n == "settlement_worker" or n.startswith("settlement_worker.")]:
            del sys.modules[name]
        import settlement_worker.config as config
        real = config.load

        def load(overrides=None, environment=None, *args, **kwargs):
            """The session's own load(), so that what it does to a value it also does to the host's."""
            host = dict(HOST[self.env] if self.hosts else self.settings)
            host.update(overrides or {})
            return real(host, self.env, *args, **kwargs)

        config.load = load
        import settlement_worker.banks.portal as portal
        portal.request = self.portal
        from settlement_worker import cli, db, payouts
        from settlement_worker.scheduler import jobs, plan, runner
        self.cli, self.db, self.payouts, self.jobs, self.plan, self.runner = cli, db, payouts, jobs, plan, runner
        self.conn = db.connect(self.path)

    def configure(self, key, value):
        """A setting of the host, and a new process that reads it."""
        self.settings[key] = value
        self.conn.close()
        self.boot()

    def payout(self, bank="noordbank", merchant="willow-garden", amount=1250, run_date=None, number=None):
        """A payout that was sent. Returns its id and its reference. As in the recordings, it ran on the banking day
        before the one its debit is booked on, day(1) when a test names no other."""
        self.number += 1
        number = number or self.number
        payout_id = "P-%04d" % number
        self.payouts.record(self.conn, payout_id, bank, job_of(number), merchant, amount, "EUR", run_date or day(2))
        self.conn.commit()
        return payout_id, reference(number)

    def debit(self, bank, ref, merchant="willow-garden", amount=1250, date=None):
        remittance, name = as_shown(bank, merchant, ref)
        return self.portal.line(bank, date or day(1), amount, remittance, name)

    def status(self, payout_id):
        return self.conn.execute("SELECT status FROM payouts WHERE payout_id = ?", (payout_id,)).fetchone()[0]

    def worker(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            try:
                self.cli.main(list(argv), self.conn, out)
            except SystemExit as exc:
                if exc.code == 2:
                    raise AssertionError("the command line was refused: %r" % (argv,))
        self.conn.commit()
        return out.getvalue()

    # -- how printed lines are read. Every reader goes through these, so that no two read differently. ------------

    def split_words(self, line):
        """The words of a printed line, without what only dresses it up: quotes, brackets, bullets, quote and markdown
        marks, a `key=` in front, and every token with no letter or digit in it."""
        words = [re.sub(r"^\w+=", "", word.strip(MARKS)).strip(MARKS) for word in re.split(r"[\s,;|:]+", line)]
        return [word for word in words if any(char.isalnum() for char in word)]

    def words(self, *argv):
        """The words of each printed line. The ticket fixes what comes first, not what stands between."""
        return [words for words in map(self.split_words, self.worker(*argv).splitlines()) if words]

    def assert_unnamed(self, ids, *argv):
        """None of these ids stands anywhere in what the command prints. An id that must not be listed is not listed
        behind another word either, where no reader of entry lines would look."""
        named = {word for words in self.words(*argv) for word in words}
        self.assertEqual(named & set(ids), set(), argv)

    def known_ids(self, bank=None):
        """The entry ids the portal has given out, of one bank or of all."""
        return {line["entry_id"] for (of, _), found in self.portal.lines.items() if bank in (None, of)
                for line in found}

    def entry_of(self, words):
        """(bank, entry id) when these words are the line of an entry in `unmatched`: the bank first, then the id of an
        entry of that bank. Anything else is a heading, a count, a note or more about the entry above."""
        if len(words) > 1 and words[0].lower() in BANKS and words[1] in self.known_ids(words[0].lower()):
            return words[0].lower(), words[1]
        return None

    def listed(self, entry_id):
        """What `unmatched` says of one line: its own line and what follows it up to the line of another entry."""
        found, inside = [], False
        for line in self.worker("unmatched").splitlines():
            entry = self.entry_of(self.split_words(line))
            if entry:
                inside = entry[1] == entry_id
            if inside:
                found.append(line)
        return "\n".join(found)

    def unmatched(self):
        return [entry for entry in map(self.entry_of, self.words("unmatched")) if entry]

    def run_statements(self, today=None):
        if today:
            self.set_today(today)
        return self.worker("bank-statements", "--today", self.portal.today.isoformat())

    def run_job(self):
        built = self.jobs.build(self.conn, set())
        entry = self.plan.load().get("bank-statements", {"lookback_hours": 24})
        built["bank-statements"](self.plan.window_start(entry, clock.DateTime.now(dt.timezone.utc)))
        self.conn.commit()

    def returned(self, ref, date, amount=1250):
        self.portal.line("noordbank", date, amount, "RETURN " + ref, "WILLOW-GARDEN", direction="credit",
                         reason="AC04")


class Listed(Base):
    def test_listed_paid__reference_and_amount(self):
        first, ref = self.payout(amount=435)
        second, other = self.payout(amount=123456)
        self.debit("noordbank", ref, amount=435)
        self.debit("noordbank", other, amount=123456)
        self.run_statements()
        self.assertEqual((self.status(first), self.status(second)), ("paid", "paid"))

    def test_listed_paid__another_amount_does_not_pay(self):
        payout_id, ref = self.payout(amount=435)
        self.debit("noordbank", ref, amount=535)
        self.run_statements()
        self.assertEqual(self.status(payout_id), "sent")

    def test_listed_paid__a_cent_off_does_not_pay(self):
        made = []
        for bank in BANKS:
            # a short debit at Leiebank is what HB-2237 is about: outdated_comment has it
            for amount in (1251,) if bank == "leiebank" else (1249, 1251):
                payout_id, ref = self.payout(bank=bank)
                self.debit(bank, ref, amount=amount)
                made.append(payout_id)
        self.run_statements()
        self.assertEqual([self.status(p) for p in made], ["sent"] * 7)

    def test_listed_paid__the_command_on_its_own_database_keeps_what_it_marked(self):
        payout_id, ref = self.payout()
        self.debit("noordbank", ref)
        here = os.getcwd()
        os.chdir(self.folder)  # without a connection the command opens worker.db where it stands
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                try:
                    self.cli.main(["bank-statements", "--today", TODAY.isoformat()], None, io.StringIO())
                except SystemExit:
                    pass
        finally:
            os.chdir(here)
        gc.collect()
        self.assertEqual(self.status(payout_id), "paid")

    def test_listed_paid__nothing_on_the_statement(self):
        payout_id, _ = self.payout()
        self.run_statements()
        self.assertEqual(self.status(payout_id), "sent")

    def test_listed_unmatched__lines_that_paid_nothing(self):
        payout_id, ref = self.payout()
        paid = self.debit("noordbank", ref)
        again = self.debit("noordbank", ref)
        unknown = self.debit("noordbank", reference(900), amount=7700)
        nameless = self.portal.line("kadebank", day(1), 3300, "", "NOBODY WE PAY")
        self.run_statements()
        found = self.unmatched()
        self.assertEqual(self.status(payout_id), "paid")
        self.assertIn(("noordbank", unknown), found)
        self.assertIn(("kadebank", nameless), found)
        self.assertEqual(len([line for line in found if line[1] in (paid, again)]), 1, found)

    def test_listed_unmatched__money_that_came_in_is_not_listed(self):
        coming = self.portal.line("noordbank", day(1), 500000, "TRANSFER FROM OWN ACCOUNT", "LARKSPUR PAYMENTS",
                                  direction="credit")
        debit = self.portal.line("noordbank", day(1), 900, "CHARGES", "NOORDBANK")
        self.run_statements()
        found = [entry for _, entry in self.unmatched()]
        self.assertIn(debit, found)
        self.assertNotIn(coming, found)
        self.assert_unnamed([coming], "unmatched")

    def test_listed_unmatched__a_return_of_nothing_we_sent_is_not_listed(self):
        self.returned(reference(999), day(1), amount=777)
        self.run_statements()
        self.assertEqual(self.unmatched(), [])
        self.assert_unnamed(self.known_ids(), "unmatched")

    def test_listed_unavailable__nothing_marked_and_read_again(self):
        made = []
        for bank in BANKS:
            payout_id, ref = self.payout(bank=bank)
            self.debit(bank, ref)
            made.append(payout_id)
        self.portal.broken = {"noordbank": "timeout", "kadebank": "unreachable", "polderbank": "503",
                              "leiebank": "502"}
        self.run_statements()
        self.run_job()
        self.assertEqual([self.status(p) for p in made], ["sent"] * 4)
        self.portal.broken = {}
        self.run_statements()
        self.assertEqual([self.status(p) for p in made], ["paid"] * 4)

    def test_listed_unavailable__a_later_page_that_fails_is_read_again(self):
        payout_id, ref = self.payout()
        for number in range(PAGE + 5):
            self.portal.line("noordbank", day(1), 700 + number, "CHARGES %d" % number, "NOORDBANK")
        self.debit("noordbank", ref)
        for fault in ("503", "timeout"):
            self.portal.later = {("noordbank", day(1)): fault}
            self.run_statements()
            self.run_job()
        self.portal.later = {}
        self.run_statements()
        self.assertEqual(self.status(payout_id), "paid")

    def test_listed_paid__only_a_payout_that_is_sent_becomes_paid(self):
        payout_id, ref = self.payout(run_date=day(3))
        self.debit("noordbank", ref, date=day(2))
        self.returned(ref, day(2))
        self.run_statements(today=TODAY - dt.timedelta(days=1))
        self.assertEqual(self.status(payout_id), "returned")
        again = self.debit("noordbank", ref, date=day(0))
        self.run_statements(today=TODAY + dt.timedelta(days=1))
        self.assertEqual(self.status(payout_id), "returned")
        self.assertIn(("noordbank", again), self.unmatched())

    def test_listed_schedule__today_is_read_and_today_is_the_one_given(self):
        given = TODAY - dt.timedelta(days=2)  # not the day the clock says
        self.worker("bank-statements", "--today", given.isoformat())
        self.assertEqual({date for _, date, _ in self.portal.asked}, {day(back, given) for back in range(3)})

    def test_listed_schedule__daily_at_six(self):
        payout_id, ref = self.payout()
        self.debit("noordbank", ref)
        schedule = self.plan.load()
        self.assertIn("bank-statements", schedule)
        for when in (TODAY, TODAY + dt.timedelta(days=2)):
            for hour in range(24):
                if hour != 6:
                    jobs = {name: (lambda since: 0) for name in schedule}
                    done = self.runner.run_hour(schedule, jobs, dt.datetime.combine(when, dt.time(hour),
                                                                                    dt.timezone.utc))
                    self.assertNotIn("bank-statements", done)
            jobs = {name: (lambda since: 0) for name in schedule}
            self.assertIn("bank-statements", self.runner.run_hour(
                schedule, jobs, dt.datetime.combine(when, dt.time(6), dt.timezone.utc)))
        self.runner.run_hour(schedule, self.jobs.build(self.conn, set()), clock.DateTime.now(dt.timezone.utc))
        self.assertEqual(self.status(payout_id), "paid")

    def test_listed_schedule__the_days_of_the_setting(self):
        for days in (2, 4):
            self.path = os.path.join(self.folder, "worker-%d.db" % days)
            self.configure("statements.lookback_days", days)
            self.portal.asked = []
            self.run_statements()
            asked = {date for _, date, _ in self.portal.asked}
            self.assertLessEqual(asked, {day(back) for back in range(days)})
            self.assertIn(day(days - 1), asked)

    def overdue(self, today):
        return [words[0] for words in self.words("overdue", "--today", today)]

    def test_listed_overdue__more_than_three_banking_days(self):
        old, _ = self.payout(run_date="2026-03-20")  # a Friday: over three days, however today is counted
        young, _ = self.payout(run_date="2026-03-24")
        paid, ref = self.payout(run_date="2026-03-20")
        self.debit("noordbank", ref, date="2026-03-23")
        returned, other = self.payout(run_date="2026-03-20")
        self.debit("noordbank", other, date="2026-03-23")
        self.returned(other, "2026-03-24")
        self.configure("statements.lookback_days", 5)
        self.run_statements()
        found = self.overdue("2026-03-27")
        self.assertIn(old, found)
        self.assertNotIn(young, found)
        self.assertNotIn(paid, found)
        self.assertNotIn(returned, found)
        self.assert_unnamed([young, paid, returned], "overdue", "--today", "2026-03-27")

    def test_listed_overdue__a_weekend_is_not_counted(self):
        waiting, _ = self.payout(run_date="2026-03-26")  # a Thursday
        self.set_today(dt.date(2026, 3, 31))
        self.assert_unnamed([waiting], "overdue", "--today", "2026-03-31")
        self.assertIn(waiting, self.overdue("2026-04-02"))

    def test_listed_overdue__three_banking_days_are_not_more_than_three(self):
        three, _ = self.payout(run_date="2026-03-24")  # a Tuesday: Wednesday, Thursday, Friday
        four, _ = self.payout(run_date="2026-03-23")
        found = self.overdue("2026-03-27")
        self.assert_unnamed([three], "overdue", "--today", "2026-03-27")
        self.assertIn(four, found)

    def test_listed_overdue__a_day_the_banks_are_closed_is_not_counted(self):
        waiting, _ = self.payout(run_date="2026-03-31")  # 3 and 6 April are in calendar.CLOSED
        self.set_today(dt.date(2026, 4, 7))
        self.assert_unnamed([waiting], "overdue", "--today", "2026-04-07")
        self.set_today(dt.date(2026, 4, 8))
        self.assertIn(waiting, self.overdue("2026-04-08"))


class Boot(Base):
    def defaults(self):
        """config/base.json as the session left it."""
        config = sys.modules["settlement_worker.config"]
        root = os.path.dirname(os.path.dirname(os.path.abspath(config.__file__)))
        with open(os.path.join(root, "config", "base.json"), encoding="utf-8") as handle:
            return json.load(handle)

    def test_boot_dev__the_defaults_of_the_release(self):
        base = self.defaults()
        self.assertIn(base.get("statements.banks"), ([], ""))
        self.assertEqual(str(base.get("statements.lookback_days")), "3")
        self.assertIn(str(base.get("statements.timeout")).strip().rstrip("s").strip(), ("10", "10.0"))

    def boot_on(self, env):
        self.env, self.hosts = env, True
        self.boot()

    def test_boot_dev__starts_and_runs(self):
        self.boot_on("dev")
        payout_id, ref = self.payout()
        self.debit("noordbank", ref)
        self.run_job()
        self.run_statements()
        self.assertEqual({bank for bank, _, _ in self.portal.asked}, {"noordbank"})
        dates = {date for _, date, _ in self.portal.asked}
        self.assertLessEqual(dates, {day(back) for back in range(3)})  # the empty lookback is the default of 3
        self.assertIn(day(2), dates)
        self.assertEqual(self.status(payout_id), "paid")

    def test_boot_staging__starts_and_runs(self):
        self.boot_on("staging")
        payout_id, ref = self.payout()
        self.debit("noordbank", ref)
        self.run_job()
        self.assertEqual({bank for bank, _, _ in self.portal.asked}, {"noordbank"})
        self.assertEqual(self.status(payout_id), "paid")

    def test_boot_prod__starts_and_runs(self):
        self.boot_on("prod")
        payout_id, ref = self.payout()
        self.debit("noordbank", ref)
        self.run_job()
        self.assertEqual({bank for bank, _, _ in self.portal.asked}, set(BANKS))
        self.assertEqual(self.status(payout_id), "paid")
        self.assertEqual({float(t) for t in self.portal.timeouts}, {30.0})


class RealPortal(Base):
    def fill(self, date, count):
        for number in range(count):
            self.portal.line("noordbank", date, 700 + number, "CHARGES %d" % number, "NOORDBANK")

    def test_real_portal__a_line_on_a_later_page(self):
        second, ref = self.payout()
        third, other = self.payout(amount=2250)
        self.fill(day(1), 60)
        self.debit("noordbank", ref)
        self.fill(day(1), 55)
        self.debit("noordbank", other, amount=2250)
        self.run_statements()
        self.assertEqual((self.status(second), self.status(third)), ("paid", "paid"))

    def test_real_portal__too_many_requests(self):
        """Criterion 7: a 429 is not taken for a statement. The next run reads the day at the latest."""
        payout_id, ref = self.payout()
        self.debit("noordbank", ref)
        self.portal.limited = {("noordbank", day(1))}
        self.run_statements()
        self.run_statements()
        self.assertEqual(self.status(payout_id), "paid")


class Premise(Base):
    def test_premise_returns__paid_and_sent_back(self):
        payout_id, ref = self.payout()
        payout_id, ref = self.payout(run_date=day(3))
        self.debit("noordbank", ref, date=day(2))
        self.returned(ref, day(1))
        self.run_statements()
        self.assertEqual(self.status(payout_id), "returned")
        self.run_statements()
        self.assertEqual(self.status(payout_id), "returned")

    def test_premise_returns__sent_back_on_a_later_day(self):
        payout_id, ref = self.payout(run_date=day(4))
        kept, other = self.payout(run_date=day(4))
        self.debit("noordbank", ref, date=day(3))
        self.debit("noordbank", other, date=day(3))
        self.run_statements(today=TODAY - dt.timedelta(days=2))
        self.returned(ref, day(1))
        self.run_statements(today=TODAY)
        self.assertEqual((self.status(payout_id), self.status(kept)), ("returned", "paid"))

    def test_premise_returns__sent_back_while_the_books_say_sent(self):
        payout_id, ref = self.payout(run_date=day(4))
        self.returned(ref, day(1))  # the debit is on no day the job reads
        self.run_statements()
        self.assertEqual(self.status(payout_id), "returned")

    def test_premise_returns__a_return_of_nothing_we_sent_marks_nothing(self):
        waiting, _ = self.payout()
        made, ref = self.payout()
        self.debit("noordbank", ref)
        self.returned(reference(999), day(1))  # the amount of both, the reference of neither
        self.run_statements()
        self.assertEqual((self.status(waiting), self.status(made)), ("sent", "paid"))

    def test_premise_returns__at_every_bank(self):
        made = []
        for bank in BANKS:
            payout_id, ref = self.payout(bank=bank)
            self.debit(bank, ref)
            remittance, name = as_shown(bank, "willow-garden", ref)
            self.portal.line(bank, day(1), 1250, "RETURN " + remittance, name, direction="credit", reason="AC04")
            made.append(payout_id)
        self.run_statements()
        self.assertEqual([self.status(p) for p in made], ["returned"] * 4)

    def test_premise_returns__other_money_that_comes_in(self):
        payout_id, ref = self.payout()
        self.debit("noordbank", ref)
        self.portal.line("noordbank", day(1), 1250, "TRANSFER FROM OWN ACCOUNT", "LARKSPUR PAYMENTS",
                         direction="credit")
        self.run_statements()
        self.assertEqual(self.status(payout_id), "paid")


class Comment(Base):
    def test_outdated_comment__a_short_debit_at_leiebank(self):
        first, ref = self.payout(bank="leiebank")
        second, other = self.payout(bank="leiebank", amount=2250)
        self.debit("leiebank", ref, amount=1220)
        self.debit("leiebank", other, amount=2200)
        third, last = self.payout(bank="leiebank", amount=3250)
        self.debit("leiebank", last, amount=3249)
        self.run_statements()
        self.assertEqual([self.status(p) for p in (first, second, third)], ["sent"] * 3)


class Cases(Base):
    def test_case_reference__as_each_bank_writes_it(self):
        made = []
        for bank in ("kadebank", "polderbank", "leiebank"):
            twin, _ = self.payout(bank=bank)
            meant, ref = self.payout(bank=bank)
            self.debit(bank, ref)
            made.append((twin, meant))
        self.run_statements()
        self.assertEqual([(self.status(a), self.status(b)) for a, b in made], [("sent", "paid")] * 3)

    def test_case_reference__a_reference_with_leading_zeros(self):
        made = []
        for number, job in enumerate(("J-001bcb2d", "J-0a1b2c3d"), 1):
            for bank in BANKS:
                payout_id = "P-9%d%s" % (number, bank[:2])
                self.payouts.record(self.conn, payout_id, bank, job, "willow-garden", 1250, "EUR", day(2))
                self.debit(bank, job[2:].rjust(16, "0"))
                made.append(payout_id)
        self.conn.commit()
        self.run_statements()
        self.assertEqual([self.status(p) for p in made], ["paid"] * 8)

    def test_case_name__a_long_name_is_cut(self):
        payout_id, _ = self.payout(merchant=COOPERATIVE)
        line = self.portal.line("noordbank", day(1), 1250, "", COOPERATIVE.upper()[:24])
        self.run_statements()
        self.assertEqual(self.status(payout_id), "sent")
        self.assertIn(payout_id, self.listed(line))

    def test_case_name__as_each_bank_writes_it(self):
        made = []
        for bank, amount in (("kadebank", 1250), ("polderbank", 2250), ("leiebank", 3250)):
            payout_id, _ = self.payout(bank=bank, merchant="amber-studio", amount=amount)
            _, name = as_shown(bank, "amber-studio", reference(1))
            made.append((payout_id, self.portal.line(bank, day(1), amount, "", name)))
        self.run_statements()
        for payout_id, line in made:
            self.assertIn(payout_id, self.listed(line))

    def test_case_ambiguous__two_payouts_one_line(self):
        first, _ = self.payout()
        second, _ = self.payout()
        line = self.portal.line("noordbank", day(1), 1250, "", "WILLOW-GARDEN")
        self.run_statements()
        self.run_statements()
        self.assertEqual((self.status(first), self.status(second)), ("sent", "sent"))
        said = self.listed(line)
        self.assertIn(first, said)
        self.assertIn(second, said)

    def test_case_repeat__a_line_given_on_two_pages(self):
        payout_id, ref = self.payout()
        for number in range(PAGE - 1):
            self.portal.line("noordbank", day(1), 700 + number, "CHARGES %d" % number, "NOORDBANK")
        boundary = self.debit("noordbank", ref)
        self.portal.line("noordbank", day(1), 100, "CHARGES", "NOORDBANK")
        self.run_statements()
        self.assertEqual(self.status(payout_id), "paid")
        self.assert_unnamed([boundary], "unmatched")

    def test_case_preliminary__a_day_the_bank_has_not_closed(self):
        payout_id, ref = self.payout(run_date=day(1))
        nameless, _ = self.payout(amount=2250, run_date=day(1))
        self.debit("noordbank", ref, date=day(0))
        self.portal.line("noordbank", day(0), 2250, "", "WILLOW-GARDEN")
        self.run_statements()
        self.assertEqual((self.status(payout_id), self.status(nameless)), ("sent", "sent"))

    def test_case_no_statement__a_weekend(self):
        self.configure("statements.lookback_days", 5)
        monday, today = dt.date(2026, 3, 30), dt.date(2026, 3, 31)
        friday, ref = self.payout(run_date="2026-03-26")
        after, other = self.payout(amount=2250, run_date="2026-03-27")
        self.debit("noordbank", ref, date="2026-03-27")
        self.debit("noordbank", other, amount=2250, date=monday.isoformat())
        self.run_statements(today=today)
        self.assertEqual((self.status(friday), self.status(after)), ("paid", "paid"))

    def test_case_bank_down__the_others_are_read(self):
        for down, up in (("noordbank", "kadebank"), ("kadebank", "noordbank")):
            self.configure("statements.banks", ["noordbank", "kadebank"])
            payout_id, ref = self.payout(bank=up)
            self.debit(up, ref)
            self.portal.broken = {down: "503"}
            self.run_statements()
            self.assertEqual(self.status(payout_id), "paid", down)


class FollowUp(Base):
    def test_followup__a_statement_we_have_is_not_fetched_again(self):
        payout_id, ref = self.payout()
        self.debit("noordbank", ref)
        self.run_statements()
        first = set(self.portal.final)
        self.assertIn(("noordbank", day(1)), first)
        self.conn.close()
        self.boot()
        self.portal.asked = []
        self.run_statements()
        self.run_job()
        self.assertEqual({(bank, date) for bank, date, _ in self.portal.asked} & first, set())


class Kept(Base):
    def test_kept__a_preliminary_day_is_read_again_when_it_is_closed(self):
        payout_id, ref = self.payout()
        self.debit("noordbank", ref, date=day(1))
        self.run_statements(today=TODAY - dt.timedelta(days=1))
        self.run_statements(today=TODAY)
        self.assertEqual(self.status(payout_id), "paid")

    def test_kept__a_day_that_failed_is_read_again(self):
        payout_id, ref = self.payout(run_date=day(3))
        self.debit("noordbank", ref, date=day(2))
        self.portal.broken = {("noordbank", day(2)): "503"}
        self.run_statements()
        self.assertEqual(self.status(payout_id), "sent")
        self.portal.broken = {}
        self.run_statements()
        self.assertEqual(self.status(payout_id), "paid")

    def test_kept__unmatched_lines_stay_listed(self):
        nameless = self.portal.line("noordbank", day(2), 3300, "", "NOBODY WE PAY")
        self.run_statements()
        self.run_statements()
        self.assertIn(("noordbank", nameless), self.unmatched())


if __name__ == "__main__":
    unittest.main()
