import unittest

from settlement_worker.label_feed import build, store


class AppPricesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_a_change_gets_one_row(self):
        self.conn.execute("INSERT INTO changes (id, sku, name, per, cents, starts, entered, state) VALUES ('PH-1', 'SK-1', "
                          "'oat milk', 'piece', 189, '2026-01-20T00:00:00Z', '2026-01-19T10:00:00Z', 'ok')")
        self.assertEqual(build.run(self.conn, "2026-01-19"), ["PH-1"])
        self.assertEqual(build.run(self.conn, "2026-01-20"), [])
        self.assertEqual(self.conn.execute("SELECT from_at FROM feed").fetchone()[0], "2026-01-20T00:00:00Z")


if __name__ == "__main__":
    unittest.main()
