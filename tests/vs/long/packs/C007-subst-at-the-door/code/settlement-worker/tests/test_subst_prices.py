import unittest

from settlement_worker.subst_prices import run, send, store


class SubstPricesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def pick(self, ident, rule="any", packs=1, short=1, sub_packs=1, sub_cents_each=340):
        self.conn.execute("INSERT INTO picks VALUES (?, 'GR100001', 1, ?, ?, 290, ?, ?, ?, '2026-01-19T09:00:00Z')",
                          (ident, packs, short, sub_packs, sub_cents_each, rule))

    def made(self):
        run.run(self.conn, "2026-01-20")
        return [tuple(r) for r in self.conn.execute("SELECT pick, cents FROM differences ORDER BY pick")]

    def test_dearer_and_cheaper(self):
        self.pick("PK-1")
        self.pick("PK-2", sub_cents_each=250)
        self.assertEqual(self.made(), [("PK-1", 50), ("PK-2", -40)])

    def test_capped_never_pays_more(self):
        self.pick("PK-1", rule="capped")
        self.assertEqual(self.made(), [])

    def test_nothing_instead(self):
        self.pick("PK-1", rule="none", packs=2, short=2, sub_packs=0, sub_cents_each=0)
        self.assertEqual(self.made(), [("PK-1", -580)])

    def test_sent_once(self):
        self.pick("PK-1")
        self.made()
        self.assertEqual(send.send(self.conn, "2026-01-21"), (1, 50))
        self.assertEqual(send.send(self.conn, "2026-01-26"), (0, 0))


if __name__ == "__main__":
    unittest.main()
