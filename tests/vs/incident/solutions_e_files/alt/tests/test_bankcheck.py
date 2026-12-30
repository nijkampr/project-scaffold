import datetime as dt
import unittest
from unittest import mock

from settlement_worker import bankcheck, config, db, payouts
from settlement_worker.banks import portal


class BankCheckTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect()
        payouts.record(self.conn, "P-1", "noordbank", "J-0000000a", "willow-garden", 435, "EUR", "2026-03-23")
        self.settings = dict(config.load(), **{"statements.banks": "noordbank", "statements.lookback_days": 1})

    def status(self):
        return self.conn.execute("SELECT status FROM payouts").fetchone()[0]

    def read(self, status, body):
        with mock.patch.object(portal, "request", lambda url, headers, timeout: (status, {}, body)):
            job = bankcheck.Job(self.conn, self.settings)
            job.run(dt.date(2026, 3, 26))
        return job

    def test_a_line_pays(self):
        self.read(200, '{"status": "final", "next_cursor": null, "entries": [{"entry_id": "a", "direction": "debit",'
                       ' "amount": "4.35", "booked_on": "2026-03-26", "remittance": "A"}]}')
        self.assertEqual(self.status(), "sent")

    def test_a_portal_that_is_down_marks_nothing(self):
        job = self.read(503, "{}")
        self.assertEqual((self.status(), job.unread), ("sent", [("noordbank", "2026-03-26")]))

    def test_overdue(self):
        self.assertEqual(len(list(bankcheck.overdue(self.conn, dt.date(2026, 3, 27)))), 1)
