import unittest

from checkout_api.stamp_buy import add, store

SETTINGS = {"stamp_cents": 10, "card_stamps": 50}


class StampBuyTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def ask(self, number, amount, account="AC-1", unit="cents", day="2026-01-20"):
        self.conn.execute("INSERT INTO asks VALUES (?, 'TZ1', ?, 'delft', ?, ?, 'app', ?)",
                          ("SA-%d" % number, account, amount, unit, day))

    def cards(self):
        return [(r["stamps"], r["state"]) for r in self.conn.execute("SELECT * FROM cards ORDER BY id")]

    def test_stamps_go_on_a_card(self):
        self.ask(1, 120)
        add.run(self.conn, "2026-01-21", SETTINGS)
        self.assertEqual(self.cards(), [(12, "open")])

    def test_a_full_card_and_the_next(self):
        self.ask(1, 450)
        self.ask(2, 100)
        add.run(self.conn, "2026-01-21", SETTINGS)
        self.assertEqual(self.cards(), [(50, "full"), (5, "open")])

    def test_an_ask_is_handled_once(self):
        self.ask(1, 30)
        add.run(self.conn, "2026-01-21", SETTINGS)
        self.assertEqual(add.run(self.conn, "2026-01-22", SETTINGS), [])


if __name__ == "__main__":
    unittest.main()
