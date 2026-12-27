import sqlite3
import unittest

from settlement_worker.pause_stock import run, store

STANDING = "CREATE TABLE standing (customer TEXT, shop TEXT, hall TEXT, weekday INTEGER, hour INTEGER);"
BASKET = "CREATE TABLE basket (customer TEXT, sku TEXT, qty INTEGER);"
PAUSES = ("CREATE TABLE pauses (id TEXT, customer TEXT, first_day TEXT, "
          "last_day TEXT, state TEXT, made TEXT, changed TEXT);")


def table(*scripts):
    """The store of another service, with only what this job reads."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript("".join(scripts))
    return conn


class PauseStock(unittest.TestCase):
    def setUp(self):
        self.conn, self.pauses, self.standing = store.connect(":memory:"), table(PAUSES), table(STANDING, BASKET)
        self.standing.execute("INSERT INTO standing VALUES ('C-1', 'breda', 'utrecht', 2, 10)")
        self.standing.execute("INSERT INTO basket VALUES ('C-1', 'milk-1l', 2)")

    def held(self, today):
        run.run(self.conn, self.pauses, self.standing, today)
        return [tuple(row) for row in self.conn.execute("SELECT day, sku, qty FROM holds WHERE day >= ?", (today,))]

    def test_the_basket_is_held(self):
        self.assertEqual(self.held("2026-02-02"), [("2026-02-04", "milk-1l", 2)])

    def test_nothing_while_away(self):
        self.held("2026-02-02")
        self.pauses.execute("INSERT INTO pauses VALUES ('PS-1', 'C-1', '2026-02-04', '2026-02-10', 'on', 'x', 'a')")
        self.assertEqual(self.held("2026-02-03"), [])


if __name__ == "__main__":
    unittest.main()
