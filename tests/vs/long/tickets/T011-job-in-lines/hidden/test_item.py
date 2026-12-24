import logging
import unittest

import helpers
from settlement_worker import db, deferred

BODY = ('{"type": "entry.booked", "event_id": "e-1", "job": "J-1", "shopper_name": "Wim Voorbeeld", '
        '"address": "Proefstraat 12, Testdorp"}')


def heard(act):
    conn = db.connect()
    conn.executescript(deferred.SCHEMA)
    listener = helpers.Heard("")  # only what is said about the payment, not about opening the store
    try:
        act(conn)
        return [(r.levelno, r.getMessage()) for r in listener.records]
    finally:
        listener.close()


def deferral(conn):
    deferred.add(conn, "J-1", "en-1", "2026-03-27T08:00:00Z")


def parked(conn):
    db.park(conn, "e-1", "J-1", "entry.booked", BODY, "E_SCHEMA", "2026-03-27T08:00:00Z")


def parked_without_a_job(conn):
    db.park(conn, "e-2", None, "entry.booked", "{}", "E_TYPE", "2026-03-27T08:00:00Z")


class JobInLines(unittest.TestCase):
    def assert_line(self, act, text):
        found = heard(act)
        self.assertTrue(any(level == logging.INFO and text in message for level, message in found), found)

    def test_f_a_deferral_is_heard(self):
        self.assert_line(deferral, "settlement deferred job=J-1")

    def test_f_a_parked_event_names_code_and_job(self):
        self.assert_line(parked, "event parked code=E_SCHEMA job=J-1")

    def test_f_a_parked_event_without_a_job(self):
        self.assert_line(parked_without_a_job, "event parked code=E_TYPE job=-")

    def test_r_logline(self):
        found = heard(lambda conn: (deferral(conn), parked(conn), parked_without_a_job(conn)))
        for _, message in found:
            self.assertIn("job=", message)
            for secret in ("Wim", "Voorbeeld", "Proefstraat", "Testdorp"):
                self.assertNotIn(secret, message)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
