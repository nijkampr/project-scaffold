import unittest

from settlement_worker.takeback_claims import run, send, store

class ClaimsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def handed(self, ident, reason, day="2026-01-20", delivered="2026-01-20"):
        self.conn.execute("INSERT OR IGNORE INTO costs VALUES ('A-101', 'Molenhoek', 90)")
        self.conn.execute("INSERT INTO handbacks VALUES (?, 'OR1', 'OR1', 'A-101', 2, ?, 'veldhof', ?, ?, '2026-01-20T11:00:00Z', "
                          "'taken')", (ident, reason, delivered, day))

    def claimed(self):
        run.run(self.conn, "2026-01-21")
        return [tuple(r) for r in self.conn.execute("SELECT handback, name, cents FROM claims ORDER BY handback")]

    def test_who_pays(self):
        for number, reason in enumerate(("damaged", "faulty", "wrong", "unwanted"), 1):
            self.handed("GB-%d" % number, reason)
        self.assertEqual(self.claimed(), [("GB-1", "veldhof", 180), ("GB-2", "Molenhoek", 180)])

    def test_open_claims_are_sent_once(self):
        self.handed("GB-1", "damaged")
        self.claimed()
        self.assertEqual(len(send.send(self.conn, "2026-01-26")), 1)
        self.assertEqual(send.send(self.conn, "2026-01-26"), [])


if __name__ == "__main__":
    unittest.main()
