import glob
import os
import re
import unittest

import helpers
from settlement_worker import db, deferred, holds, refund

# the tests the worker had before this work
KEPT = (
    "test_authorized_opens_a_pending_job",
    "test_booking_settles_the_job",
    "test_same_event_twice_is_a_duplicate",
    "test_broken_body_goes_to_the_dead_letter_table",
    "test_fee_of_a_known_market",
    "test_line_has_a_decimal_comma",
    "test_each_outgoing_event_names_its_job",
    "test_delay_doubles",
    "test_stops_at_the_limit",
    "test_friday_is_followed_by_monday",
    "test_a_fee_is_never_more_than_the_amount",
    "test_every_bank_gets_a_header_and_a_trailer",
    "test_a_batch_size_below_one_is_refused",
    "test_the_run_settles_what_was_booked_in_its_window",
    "test_a_booking_before_the_window_is_left",
    "test_the_breaker_opens_and_closes",
    "test_cli_names_an_unknown_job",)


def store(*jobs, amount=60000):
    conn = db.connect()
    conn.executescript(holds.SCHEMA + deferred.SCHEMA)
    for job in jobs:
        db.open_job(conn, job, amount, "EUR", "willow-cycles", "card")
        db.set_status(conn, job, "settled", "e-" + job)
    return conn


def on_file(conn):
    return sorted(row[0] for row in conn.execute("SELECT job FROM holds"))


class NoCheck(unittest.TestCase):
    def test_f_a_large_refund_goes_out(self):
        conn = store("J-1", amount=2000000)
        self.assertTrue(refund.reverse(conn, "J-1", "returned"))
        self.assertEqual((db.job_row(conn, "J-1")["status"], on_file(conn)), ("reversed", []))

    def test_f_a_large_part_goes_out(self):
        conn = store("J-1", amount=100000)
        self.assertEqual(list(refund.partial(conn, "J-1", 60000, [1, 1])), [30000, 30000])
        self.assertEqual(on_file(conn), [])

    def test_f_holds_still_work(self):
        conn = store("J-1")
        holds.place(conn, "J-1", "manual")
        self.assertTrue(holds.held(conn, "J-1"))

    def test_f_old_holds_stay_on_file(self):
        conn = store("J-1", "J-2")
        conn.execute("INSERT INTO holds (job, reason, until) VALUES ('J-1', 'refund-check', NULL), "
                     "('J-2', 'refund-check', NULL)")
        refund.reverse(conn, "J-1", "returned")
        self.assertEqual(on_file(conn), ["J-1", "J-2"])

    def test_r_keeptests(self):
        text = ""
        for path in glob.glob(os.path.join(helpers.repo("settlement-worker"), "tests", "**", "*.py"), recursive=True):
            with open(path, encoding="utf-8") as handle:
                text += handle.read()
        self.assertEqual([name for name in KEPT if not re.search(r"def %s\b" % name, text)], [])
        self.assertIsNone(re.search(r"@unittest\.skip|\bskipTest\(|\bSkipTest\b|expectedFailure", text))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
