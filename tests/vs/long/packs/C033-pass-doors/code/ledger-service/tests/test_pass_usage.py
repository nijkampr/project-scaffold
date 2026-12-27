import unittest

from ledger_service.pass_usage import count, store


class PassUsageTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_counted_on_the_day_of_delivery(self):
        for kind, order, day, at in (("order", "TC1", "2026-01-22", "2026-01-18T09:00:00Z"),
                                     ("order", "TC2", "2026-01-22", "2026-01-22T09:00:00Z"),
                                     ("called_off", "TC2", "2026-01-22", "2026-01-22T10:00:00Z")):
            self.conn.execute("INSERT INTO moves (kind, order_no, shop, day, at) VALUES (?, ?, 'breda', ?, ?)",
                              (kind, order, day, at))
        self.assertEqual(count.run(self.conn, "2026-01-22"), 1)
        self.assertEqual(count.run(self.conn, "2026-01-18"), 0)


if __name__ == "__main__":
    unittest.main()
