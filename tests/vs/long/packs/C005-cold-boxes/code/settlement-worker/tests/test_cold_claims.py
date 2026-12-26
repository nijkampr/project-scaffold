import sqlite3
import unittest

from settlement_worker.cold_claims import run, send, store


class ColdClaims(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.holds = sqlite3.connect(":memory:")
        self.holds.execute("CREATE TABLE holds (number INTEGER PRIMARY KEY, order_no TEXT, state TEXT, hot_from TEXT, day TEXT)")
        self.conn.execute("INSERT INTO goods VALUES ('TC1', 800)")
        self.conn.execute("INSERT INTO legs VALUES ('TC1', 1, 'veldhof', '2026-01-20T07:30:00Z', '2026-01-20T09:00:00Z')")
        self.holds.execute("INSERT INTO holds VALUES (1, 'TC1', 'held', '2026-01-20T08:00:00Z', '2026-01-20')")

    def tearDown(self):
        self.conn.close()
        self.holds.close()

    def lines(self):
        return [tuple(r) for r in self.conn.execute("SELECT carrier, cents, kind, state FROM claims ORDER BY id")]

    def test_a_hold_is_claimed_once(self):
        run.run(self.conn, self.holds, "2026-01-21")
        run.run(self.conn, self.holds, "2026-01-22")
        self.assertEqual(self.lines(), [("veldhof", 800, "claim", "open")])

    def test_a_sent_claim_of_a_released_hold_is_withdrawn_once(self):
        run.run(self.conn, self.holds, "2026-01-21")
        send.send(self.conn, "2026-01-26")
        self.holds.execute("UPDATE holds SET state = 'released'")
        run.run(self.conn, self.holds, "2026-01-27")
        run.run(self.conn, self.holds, "2026-01-28")
        self.assertEqual(self.lines(), [("veldhof", 800, "claim", "sent"), ("veldhof", -800, "withdrawal", "open")])


if __name__ == "__main__":
    unittest.main()
