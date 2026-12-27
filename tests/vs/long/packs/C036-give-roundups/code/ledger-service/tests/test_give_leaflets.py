import sqlite3
import unittest

from ledger_service.give_leaflets import leaflets, store


class Leaflets(unittest.TestCase):
    def test_the_charity_of_the_day_of_delivery(self):
        conn = store.connect(":memory:")
        gifts = sqlite3.connect(":memory:")
        gifts.row_factory = sqlite3.Row
        self.addCleanup(conn.close)
        self.addCleanup(gifts.close)
        gifts.executescript("CREATE TABLE turns (from_at, charity); CREATE TABLE gifts (order_no, state, deliver_on);"
                            "INSERT INTO turns VALUES ('2026-01-05T00:00:00Z', 'animal-rest');"
                            "INSERT INTO turns VALUES ('2026-02-02T00:00:00Z', 'play-yard');"
                            "INSERT INTO gifts VALUES ('TC1', 'ok', '2026-02-03');")
        self.assertEqual(leaflets.make(conn, gifts, "2026-02-03"), 1)
        self.assertEqual(conn.execute("SELECT charity FROM leaflets").fetchone()[0], "play-yard")


if __name__ == "__main__":
    unittest.main()
