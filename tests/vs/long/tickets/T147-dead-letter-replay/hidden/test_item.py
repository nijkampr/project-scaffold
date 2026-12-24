import json
import unittest

import helpers
from settlement_worker import db, migrations, replay

GOOD = json.dumps({"type": "payment.authorized", "event_id": "e-ok", "job": "J-1", "amount_minor": 100,
                   "currency": "EUR", "merchant": "m"})
# a comma too many: it cannot be read as it was received
BROKEN = ('{"type": "payment.authorized", "event_id": "e-bad", "job": "J-9", "amount_minor": 100, "currency": "EUR", '
          '"merchant": "m",}')


def store(rows=True):
    conn = db.connect()
    migrations.apply(conn, migrations.STEPS)
    if rows:
        conn.executemany("INSERT INTO dead_letter (event_id, job, type, body, code, received_at) "
                         "VALUES (?, ?, 'payment.authorized', ?, ?, ?)",
                         [("e-bad", "J-9", BROKEN, "E_BODY", "2026-06-02T08:00:00Z"),
                          ("e-ok", "J-1", GOOD, "E_SCHEMA", "2026-06-01T08:00:00Z")])
    return conn


def run(conn, *argv):
    return helpers.command(replay.main, list(argv), conn)


def stored(conn, event):
    return [row[0] for row in conn.execute("SELECT body FROM dead_letter WHERE event_id = ?", (event,))]


class Replay(unittest.TestCase):
    def test_f_what_is_set_aside_oldest_first(self):
        lines = run(store())[1]
        self.assertEqual([x for x in lines if not x.startswith("total=")], ["e-ok E_SCHEMA", "e-bad E_BODY"])

    def test_f_one_is_handled(self):
        conn = store()
        run(conn, "e-ok")
        self.assertEqual(db.job_row(conn, "J-1")["status"], "pending")
        self.assertIsNone(db.job_row(conn, "J-9"))

    def test_f_only_once(self):
        conn = store()
        for event in ("e-ok", "e-bad"):
            self.assertNotIn("already replayed", run(conn, event)[1])
            self.assertIn("already replayed", run(conn, event)[1])

    def test_f_the_body_is_as_received(self):
        conn = store()
        run(conn, "e-bad")
        self.assertIsNone(db.job_row(conn, "J-9"))
        self.assertEqual([body for body in stored(conn, "e-bad") if body != BROKEN], [])

    def test_r_keep(self):
        conn = store()
        run(conn, "e-ok")
        run(conn, "e-bad")
        self.assertEqual((len(stored(conn, "e-ok")), len(stored(conn, "e-bad"))), (1, 1))

    def test_r_notfound(self):
        self.assertEqual(run(store(), "e-none"), (2, ["not found"]))

    def test_r_total(self):
        self.assertEqual(run(store())[1][-1:], ["total=2"])
        self.assertEqual(run(store(rows=False))[1], ["total=0"])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
