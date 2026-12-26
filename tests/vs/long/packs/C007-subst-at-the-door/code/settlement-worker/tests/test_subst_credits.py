import unittest

from settlement_worker.subst_credits import run, send, store


class SubstCreditsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def line(self, rule="any", sub_cents_each=340, difference=50, refused=1):
        self.conn.execute("INSERT INTO picks VALUES ('PK-1', 'GR100001', 1, 1, 290, 1, ?, ?, '2026-01-19T09:00:00Z')",
                          (sub_cents_each, rule))
        self.conn.execute("INSERT INTO refusals VALUES ('DM-1', 'GR100001', 1, ?, '2026-01-20T11:00:00Z')", (refused,))
        if difference:
            self.conn.execute("INSERT INTO differences VALUES ('PD-1', 'PK-1', ?)", (difference,))

    def cents(self):
        run.run(self.conn, "2026-01-20")
        return [r[0] for r in self.conn.execute("SELECT cents FROM credits")]

    def test_all_that_was_paid(self):
        self.line()
        self.assertEqual(self.cents(), [340])
        self.assertEqual(self.cents(), [340])

    def test_a_cheaper_one(self):
        self.line(sub_cents_each=250, difference=-40)
        self.assertEqual(self.cents(), [250])

    def test_sent_once(self):
        self.line()
        self.cents()
        self.assertEqual(send.send(self.conn, "2026-01-21"), (1, 340))
        self.assertEqual(send.send(self.conn, "2026-01-26"), (0, 0))


if __name__ == "__main__":
    unittest.main()
