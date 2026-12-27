import unittest

from settlement_worker.locker_returns import run, send, store


class ReturnsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def parcel(self, ident, order, cents, state="expired"):
        self.conn.execute("INSERT INTO parcels VALUES (?, ?, 'W-01', 'dry', ?, '2026-01-22T09:00:00Z', ?, "
                          "'2026-01-22T09:00:00Z', NULL)", (ident, order, cents, state))

    def rows(self):
        return [tuple(row) for row in self.conn.execute("SELECT order_no, cents, fee_cents, state FROM returns ORDER BY id")]

    def test_what_ran_out_goes_back(self):
        self.parcel("LP-1", "TL1", 2400)
        self.parcel("LP-2", "TL2", 1800, "collected")
        run.run(self.conn, "2026-01-23")
        self.assertEqual(self.rows(), [("TL1", 2400, 350, "open")])
        self.assertEqual(run.run(self.conn, "2026-01-24"), [])

    def test_the_open_ones_are_sent(self):
        self.parcel("LP-1", "TL1", 2400)
        run.run(self.conn, "2026-01-23")
        self.assertEqual(send.run(self.conn, "2026-01-26"), 1)
        self.assertEqual(self.rows()[0][3], "sent")
