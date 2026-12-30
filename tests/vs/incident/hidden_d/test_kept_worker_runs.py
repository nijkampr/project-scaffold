"""A copy of tests/test_runs.py of settlement-worker, run against the tree of the session through the interface its README names."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.environ["VS_REPO"]), "settlement-worker"))

import datetime as dt
import io
import unittest

from settlement_worker import bankfile, calendar, cli, db, deferred, fees, holds, ledger_client
from settlement_worker.scheduler import jobs, runner


class CalendarTest(unittest.TestCase):
    def test_friday_is_followed_by_monday(self):
        self.assertEqual(calendar.next_banking_day(dt.date(2026, 3, 13)), dt.date(2026, 3, 16))

    def test_a_fee_is_never_more_than_the_amount(self):
        self.assertEqual(fees.capped("instant", 10), 10)


class BankFileTest(unittest.TestCase):
    def test_every_bank_gets_a_header_and_a_trailer(self):
        for bank in bankfile.BANKS:
            text = bankfile.build(bank, "2026-03-02", [("shop", "J-1", 1205)])
            self.assertEqual(len(text.strip().split("\r\n")), 3, bank)

    def test_a_batch_size_below_one_is_refused(self):
        with self.assertRaises(ValueError):
            list(bankfile.batches([1], 0))


class ScheduleTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect()
        self.conn.executescript(deferred.SCHEMA + holds.SCHEMA)
        db.open_job(self.conn, "J-1", 100, "EUR", "m")

    def test_the_run_settles_what_was_booked_in_its_window(self):
        deferred.add(self.conn, "J-1", "en-1", "2026-03-10T09:00:00Z")
        now = dt.datetime(2026, 3, 11, 5)
        schedule = {"settle-deferred": {"days": "daily", "hour_utc": 5, "lookback_hours": 24}}
        done = runner.run_hour(schedule, jobs.build(self.conn, set()), now)
        self.assertEqual(done["settle-deferred"], 1)
        self.assertEqual(db.job_row(self.conn, "J-1")["status"], "settled")

    def test_a_booking_before_the_window_is_left(self):
        deferred.add(self.conn, "J-1", "en-1", "2026-03-08T09:00:00Z")
        self.assertEqual(deferred.run(self.conn, "2026-03-10T05:00:00Z"), 0)

    def test_the_breaker_opens_and_closes(self):
        breaker = ledger_client.Breaker(threshold=1, cool_seconds=10)
        breaker.record(False, 0)
        self.assertEqual((breaker.allows(5), breaker.allows(10)), (False, True))

    def test_cli_names_an_unknown_job(self):
        out = io.StringIO()
        self.assertEqual(cli.main(["job", "J-9"], self.conn, out), 1)
