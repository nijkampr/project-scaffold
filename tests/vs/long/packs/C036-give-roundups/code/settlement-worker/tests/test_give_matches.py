import sqlite3
import unittest

from settlement_worker.give_matches import match, store


class Matches(unittest.TestCase):
    def test_a_match_doubles_the_gifts_of_the_month(self):
        conn = store.connect(":memory:")
        gifts = sqlite3.connect(":memory:")
        gifts.row_factory = sqlite3.Row
        self.addCleanup(conn.close)
        self.addCleanup(gifts.close)
        gifts.executescript("CREATE TABLE months (first_day, last_day); CREATE TABLE turns (from_at, charity);"
                            "CREATE TABLE gifts (order_no, charity, cents, state, placed_at, deliver_on);"
                            "INSERT INTO months VALUES ('2026-01-05', '2026-02-01');"
                            "INSERT INTO turns VALUES ('2026-01-05T00:00:00Z', 'animal-rest');"
                            "INSERT INTO gifts VALUES ('TC1', 'animal-rest', 40, 'ok', '2026-01-07T09:00:00Z', '2026-01-07');"
                            "INSERT INTO gifts VALUES ('TC2', 'animal-rest', 50, 'cancelled', '2026-01-07T09:00:00Z', '2026-01-07');")
        self.assertEqual(match.match(conn, gifts, "2026-01-05", "animal-rest", "2026-02-05"), 40)
        self.assertEqual(match.match(conn, gifts, "2026-01-05", "animal-rest", "2026-02-06"), 0)


if __name__ == "__main__":
    unittest.main()
