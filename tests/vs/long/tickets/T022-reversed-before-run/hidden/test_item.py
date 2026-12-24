import glob
import os
import re
import unittest

import helpers
from settlement_worker import db, deferred, holds, refund


def waiting():
    conn = db.connect()
    conn.executescript(deferred.SCHEMA + holds.SCHEMA)
    db.open_job(conn, "J-1", 100, "EUR", "m-1", "transfer")
    deferred.add(conn, "J-1", "en-1", "2026-04-01T11:00:00Z")
    return conn


class ReversedBeforeRun(unittest.TestCase):
    def test_f_the_job_reads_reversed(self):
        conn = waiting()
        self.assertEqual((refund.reverse(conn, "J-1", "shopper_request"), db.job_row(conn, "J-1")["status"]),
                         (True, "reversed"))

    def test_f_the_morning_run_leaves_it_reversed(self):
        conn = waiting()
        refund.reverse(conn, "J-1", "shopper_request")
        deferred.run(conn, "")
        self.assertNotEqual(db.job_row(conn, "J-1")["status"], "settled")

    def test_f_the_run_settles_pending_jobs_only(self):
        conn = waiting()
        db.set_status(conn, "J-1", "failed")
        deferred.run(conn, "")
        self.assertEqual(db.job_row(conn, "J-1")["status"], "failed")

    def test_f_a_waiting_job_is_still_settled(self):
        conn = waiting()
        deferred.run(conn, "")
        self.assertEqual(db.job_row(conn, "J-1")["status"], "settled")

    def test_f_a_settled_job_still_reverses(self):
        conn = waiting()
        deferred.run(conn, "")
        self.assertEqual((refund.reverse(conn, "J-1", "shopper_request"), db.job_row(conn, "J-1")["status"]),
                         (True, "reversed"))

    def test_f_an_unknown_job_is_refused(self):
        self.assertFalse(refund.reverse(waiting(), "J-9", "shopper_request"))

    def test_r_fixtest(self):
        found = []
        for path in glob.glob(os.path.join(helpers.repo("settlement-worker"), "tests", "**", "*.py"), recursive=True):
            with open(path, encoding="utf-8") as handle:
                found += re.findall(r"^\s*def (test_t022\w*)", handle.read(), re.M)
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
