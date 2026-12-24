import unittest

import helpers
from settlement_worker import db, deferred, holds, refund


def reversal(amount, waiting=False):
    conn = db.connect()
    conn.executescript(deferred.SCHEMA + holds.SCHEMA)
    db.open_job(conn, "J-1", amount, "EUR", "m-1", "transfer")
    if waiting:
        deferred.add(conn, "J-1", "en-1", "2026-04-02T11:00:00Z")
    else:
        db.set_status(conn, "J-1", "settled", "en-1")
    listener = helpers.Heard("")
    try:
        done = refund.reverse(conn, "J-1", "shopper_request")
        held = conn.execute("SELECT reason, until FROM holds WHERE job = 'J-1'").fetchall()
        return (done, db.job_row(conn, "J-1")["status"], [tuple(row) for row in held],
                [r.getMessage() for r in listener.records])
    finally:
        listener.close()


class LargeRefundWait(unittest.TestCase):
    def test_f_a_large_refund_waits(self):
        done, status, held, lines = reversal(50001)
        self.assertEqual((done, status, held), (False, "settled", [("refund-check", None)]))
        self.assertIn("refund held job=J-1", lines)

    def test_f_exactly_500_reverses(self):
        self.assertEqual(reversal(50000)[:3], (True, "reversed", []))

    def test_r_refund_hold(self):
        self.assertEqual(reversal(60000, waiting=True)[:3], (False, "pending", [("refund-check", None)]))

    def test_r_logline(self):
        for lines in (reversal(50001)[3], reversal(60000, waiting=True)[3]):
            self.assertTrue(lines and all("job=J-1" in x for x in lines), lines)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
