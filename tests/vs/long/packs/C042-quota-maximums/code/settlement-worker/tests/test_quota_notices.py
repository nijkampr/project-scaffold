import unittest

from settlement_worker.quota_notices import run, store


class NoticesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def fact(self, removal, units):
        self.conn.execute("INSERT INTO facts VALUES (?, 'Q1', 'Sunflower oil 1 l', ?, '2026-01-20')", (removal, units))

    def test_one_notice_for_each_removal(self):
        self.fact("QX-1", 1)
        self.fact("QX-2", -1)
        self.assertEqual(len(run.run(self.conn, "2026-01-21")), 2)
        self.assertEqual([r[0] for r in self.conn.execute("SELECT kind FROM notices ORDER BY id")], ["taken", "back"])
        self.assertEqual(run.run(self.conn, "2026-01-22"), [])

    def test_a_queued_notice_is_sent(self):
        run.queue(self.conn, "Q1", "sorry", None, "2026-01-21")
        self.assertEqual(len(run.run(self.conn, "2026-01-22")), 1)


if __name__ == "__main__":
    unittest.main()
