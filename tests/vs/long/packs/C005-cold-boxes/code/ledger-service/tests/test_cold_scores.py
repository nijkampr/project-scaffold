import sqlite3
import unittest

from ledger_service.cold_scores import store
from ledger_service.cold_scores.__main__ import count


class ColdScores(unittest.TestCase):
    def test_a_share_per_hall(self):
        conn, holds = store.connect(":memory:"), sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        self.addCleanup(holds.close)
        holds.executescript("CREATE TABLE packings (order_no, hall, day); CREATE TABLE readings (order_no, temp);"
                            "INSERT INTO packings VALUES ('TC1', 'h-1', '2026-01-20');"
                            "INSERT INTO readings VALUES ('TC1', 40), ('TC1', 95);")
        count(conn, holds, "2026-01-20")
        self.assertEqual([tuple(r) for r in conn.execute("SELECT * FROM scores")], [("2026-01-20", "h-1", 2, 1)])


if __name__ == "__main__":
    unittest.main()
