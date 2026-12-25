import unittest

from settlement_worker.weigh_settles import run, store


class Settles(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def line(self, ident="WL-1", order="TW1", price=2000, asked=500):
        self.conn.execute("INSERT INTO lines VALUES (?, ?, 'delft', 'cherries', ?)", (ident, order, price))
        self.conn.execute("INSERT INTO estimates VALUES (?, ?, ?, '2026-01-19T10:00:00Z')",
                          (ident, asked, run.cents_for(price, asked)))

    def weigh(self, msg, grams, line="WL-1", day="2026-01-20"):
        self.conn.execute("INSERT INTO readings VALUES (?, ?, 'TW1', 'utrecht', 2, ?, ?)",
                          (msg, line, grams, day + "T09:00:00Z"))

    def cents(self):
        return [row[0] for row in self.conn.execute("SELECT cents FROM settlements ORDER BY id")]

    def test_what_is_less_comes_back(self):
        self.line()
        self.weigh("WM-1", 450)
        run.run(self.conn, "2026-01-21", 100)
        self.assertEqual(self.cents(), [-100])

    def test_never_more_than_a_tenth_on_top(self):
        self.line()
        self.weigh("WM-1", 700)
        run.run(self.conn, "2026-01-21", 100)
        self.assertEqual(self.cents(), [100])

    def test_a_line_is_settled_once(self):
        self.line()
        self.weigh("WM-1", 500)
        run.run(self.conn, "2026-01-21", 100)
        self.assertEqual(run.run(self.conn, "2026-01-22", 100), [])

    def test_a_line_paid_from_the_till(self):
        self.line()
        self.weigh("WM-1", 400)
        self.conn.execute("INSERT INTO by_hand VALUES ('WL-1', 200, 'Sanne de Wit', '2026-01-21')")
        self.assertEqual(run.run(self.conn, "2026-01-22", 100), [])


if __name__ == "__main__":
    unittest.main()
