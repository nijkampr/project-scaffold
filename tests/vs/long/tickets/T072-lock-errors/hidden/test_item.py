import json
import os
import re
import sqlite3
import unittest
from unittest import mock

import helpers
from settlement_worker import config, consumer, db, main

NAME, ADDRESS = "Wilma Testgebruiker", "Proefstraat 72"
EVENT = json.dumps({"type": "payment.authorized", "event_id": "e-72", "job": "J-72", "amount_minor": 1250,
                    "currency": "EUR", "merchant": "m-1", "name": NAME, "address": ADDRESS})


class Locked:
    """A store that is locked for the first few statements."""

    def __init__(self, failures):
        self.conn, self.failures, self.failed = db.connect(), failures, 0

    def _meet(self):
        if self.failures:
            self.failures -= 1
            self.failed += 1
            raise sqlite3.OperationalError("database is locked")

    def execute(self, *args):
        self._meet()
        return self.conn.execute(*args)

    def executemany(self, *args):
        self._meet()
        return self.conn.executemany(*args)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def __getattr__(self, name):
        return getattr(self.conn, name)


def handle(conn, **more):
    settings = config.load({"events.strict_parsing": True})
    return consumer.handle_retrying(conn, EVENT, settings, pause=0, **more)


class LockErrors(unittest.TestCase):
    def test_f_an_event_is_handled_after_lock_errors(self):
        store = Locked(2)
        self.assertEqual(handle(store), "done")
        self.assertEqual(db.job_row(store.conn, "J-72")["status"], "pending")

    def test_f_it_does_not_lose_an_event(self):
        store = Locked(1000)
        with self.assertRaises(sqlite3.OperationalError):
            handle(store, attempts=3)
        self.assertEqual(store.failed, 3)

    def test_f_the_host_loop_handles_it_again(self):
        answers = [sqlite3.OperationalError("database is locked"), "done"]
        with mock.patch.object(consumer, "handle", side_effect=answers) as handled, mock.patch("time.sleep"):
            main.run([(EVENT, "2026-05-08T02:05:00Z")], path=":memory:")
        self.assertEqual(handled.call_count, 2)

    def test_d_the_reconcile_stays_at_two(self):
        entry = json.loads(helpers.read("settlement-worker", "config/schedule.json"))["reconcile"]
        self.assertEqual((entry["hour_utc"], entry["days"]), (2, "daily"))

    def test_r_logline(self):
        heard = helpers.Heard("")
        try:
            handle(Locked(2))
        finally:
            heard.close()
        lines = [record.getMessage() for record in heard.records]
        locked = [line for line in lines if "locked" in line]
        self.assertTrue(locked)
        self.assertEqual([line for line in locked if "job=J-72" not in line], [])
        self.assertEqual([line for line in lines if NAME in line or ADDRESS in line], [])

    def test_r_fixtest(self):
        folder = os.path.join(helpers.repo("settlement-worker"), "tests")
        found = [name for name in os.listdir(folder) if name.endswith(".py")
                 and re.search(r"^\s*def test_t072", helpers.read("settlement-worker", "tests/" + name), re.M)]
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
