import unittest

from ledger_service.park_lease import book, store


class LeaseTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.executemany("INSERT INTO vans VALUES (?, ?, 4200)", [("VA-101-K", "veldhof"), ("PO-201-K", "")])

    def test_a_day_is_booked_to_the_carrier_of_the_van(self):
        self.conn.executemany("INSERT INTO days VALUES (?, '2026-01-27', 'brandts')", [("VA-101-K",), ("PO-201-K",)])
        self.assertEqual(book.run(self.conn, "2026-01-28"), ["PL-1"])
        self.assertEqual(self.conn.execute("SELECT account FROM entries").fetchone()[0], "veldhof")
        self.assertEqual(book.run(self.conn, "2026-01-29"), [])


if __name__ == "__main__":
    unittest.main()
