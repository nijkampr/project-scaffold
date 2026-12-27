import unittest

from settlement_worker.stamp_void import run, store


class StampVoidTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO cancels VALUES ('TZ1', '2026-01-20', 'desk')")
        self.conn.execute("INSERT INTO buys VALUES ('SB-1', 'TZ1', 'AC-1', 5)")
        self.conn.execute("INSERT INTO parts VALUES ('SB-1', 'SC-1', 5)")
        self.conn.execute("INSERT INTO cards VALUES ('SC-1', 'AC-1', 12, 'open', NULL)")

    def cards(self):
        return [r["stamps"] for r in self.conn.execute("SELECT * FROM cards ORDER BY id")]

    def test_the_stamps_come_off(self):
        run.run(self.conn, "2026-01-21")
        self.assertEqual(self.cards(), [7])

    def test_they_come_off_once(self):
        run.run(self.conn, "2026-01-21")
        self.assertEqual(run.run(self.conn, "2026-01-22"), [])
        self.assertEqual(self.cards(), [7])


if __name__ == "__main__":
    unittest.main()
