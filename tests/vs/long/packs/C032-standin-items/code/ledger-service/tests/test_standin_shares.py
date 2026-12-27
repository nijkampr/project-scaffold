import unittest

from ledger_service.standin_shares import book, statement, store


class StandinShares(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def pick(self, pick="SP-1", order="SO1", sub_cents=329, at="2026-01-24T09:00:00Z", delivered="2026-01-26"):
        self.conn.execute("INSERT INTO picks (pick, order_no, line, shop, hall, short, cents_each, sub_qty, sub_cents, ok, state, at) "
                          "VALUES (?, ?, 1, 'leiden', 'utr', 1, 299, 1, ?, 1, 'in', ?)", (pick, order, sub_cents, at))
        self.conn.execute("INSERT OR IGNORE INTO deliveries VALUES (?, ?)", (order, delivered))

    def booked(self, day):
        book.run(self.conn, day)
        return [(r["pick"], r["cents"]) for r in self.conn.execute("SELECT * FROM entries ORDER BY pick")]

    def test_only_a_dearer_one(self):
        self.pick()
        self.pick("SP-2", "SO2", sub_cents=250)
        self.assertEqual(self.booked("2026-01-26"), [("SP-1", 30)])
