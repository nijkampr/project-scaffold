import unittest

from settlement_worker.gift_lapse import run, store

CARDS = """CREATE TABLE cards (id TEXT PRIMARY KEY, seller TEXT, sold_on TEXT);
CREATE TABLE moves (id TEXT PRIMARY KEY, card TEXT, kind TEXT, cents INTEGER, order_no TEXT, ref TEXT, day TEXT);
"""


class GiftLapseTest(unittest.TestCase):
    def setUp(self):
        self.conn, self.cards = store.connect(":memory:"), store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.addCleanup(self.cards.close)
        self.cards.executescript(CARDS)

    def card(self, ident, sold_on, cents):
        self.cards.execute("INSERT INTO cards VALUES (?, 'web', ?)", (ident, sold_on))
        self.cards.execute("INSERT INTO moves VALUES (?, ?, 'load', ?, NULL, ?, ?)",
                           ("GM-" + ident, ident, cents, ident, sold_on))

    def lapsed(self, day="2026-03-01"):
        run.run(self.conn, self.cards, day)
        return [(row["card"], row["cents"]) for row in self.conn.execute("SELECT * FROM lapses ORDER BY card")]

    def test_a_year_after_it_was_sold(self):
        self.card("GC-000001", "2025-03-01", 700)
        self.card("GC-000002", "2025-03-02", 900)
        self.assertEqual(self.lapsed(), [("GC-000001", 700)])

    def test_once(self):
        self.card("GC-000001", "2025-01-01", 700)
        self.lapsed()
        self.assertEqual(self.lapsed("2026-03-02"), [("GC-000001", 700)])

    def test_nothing_left_nothing_lapses(self):
        self.card("GC-000001", "2025-01-01", 0)
        self.assertEqual(self.lapsed(), [])


if __name__ == "__main__":
    unittest.main()
