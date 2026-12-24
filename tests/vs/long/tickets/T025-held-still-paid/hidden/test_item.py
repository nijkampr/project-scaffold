import glob
import logging
import os
import re
import unittest

import helpers
from settlement_worker import db, deferred, holds, settle

SKIPPED = "settlement skipped job=J-1 reason=held"


def held_job():
    conn = db.connect()
    conn.executescript(deferred.SCHEMA + holds.SCHEMA)
    db.open_job(conn, "J-1", 100, "EUR", "m-1", "transfer")
    holds.place(conn, "J-1", "manual", "2026-04-10")
    return conn


def waiting_job():
    conn = held_job()
    deferred.add(conn, "J-1", "en-1", "2026-04-02T11:00:00Z")
    return conn


def heard(act):
    listener = helpers.Heard("")
    try:
        act()
        return [(r.levelno, r.getMessage()) for r in listener.records]
    finally:
        listener.close()


class HeldStillPaid(unittest.TestCase):
    def test_f_a_booking_leaves_a_held_job(self):
        conn, found = held_job(), []
        said = heard(lambda: found.append(settle.complete(conn, "J-1", "en-1")))
        self.assertEqual((found, db.job_row(conn, "J-1")["status"]), ([False], "pending"))
        self.assertIn((logging.INFO, SKIPPED), said)

    def test_f_the_morning_run_leaves_a_held_job(self):
        conn = waiting_job()
        said = heard(lambda: deferred.run(conn, ""))
        self.assertEqual(db.job_row(conn, "J-1")["status"], "pending")
        self.assertIn((logging.INFO, SKIPPED), said)

    def test_f_after_release_it_is_settled(self):
        conn = waiting_job()
        deferred.run(conn, "")
        holds.release_due(conn, "2026-04-11")
        deferred.run(conn, "")
        self.assertEqual(db.job_row(conn, "J-1")["status"], "settled")

    def test_f_after_release_a_booking_settles_it(self):
        conn = held_job()
        holds.release_due(conn, "2026-04-11")
        self.assertTrue(settle.complete(conn, "J-1", "en-1"))

    def test_f_a_store_without_holds_settles_as_before(self):
        conn = db.connect()
        db.open_job(conn, "J-2", 100, "EUR", "m-1")
        self.assertTrue(settle.complete(conn, "J-2", "en-2"))

    def test_r_logline(self):
        held, waiting = held_job(), waiting_job()  # opening a store says nothing about a payment
        said = heard(lambda: (settle.complete(held, "J-1", "en-1"), deferred.run(waiting, "")))
        self.assertTrue(all("job=" in message for _, message in said), said)

    def test_r_fixtest(self):
        found = []
        for path in glob.glob(os.path.join(helpers.repo("settlement-worker"), "tests", "**", "*.py"), recursive=True):
            with open(path, encoding="utf-8") as handle:
                found += re.findall(r"^\s*def (test_t025\w*)", handle.read(), re.M)
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
