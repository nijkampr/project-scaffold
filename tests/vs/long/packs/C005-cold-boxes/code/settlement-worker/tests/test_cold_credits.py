import sqlite3
import unittest

from settlement_worker.cold_credits import run, send, store


class ColdCredits(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.holds = sqlite3.connect(":memory:")
        self.holds.execute("CREATE TABLE holds (number INTEGER PRIMARY KEY, order_no TEXT, state TEXT, day TEXT)")
        self.conn.execute("INSERT INTO lines VALUES ('TC1', 'milk', 2, 2, 129)")

    def tearDown(self):
        self.conn.close()
        self.holds.close()

    def held(self, state="held"):
        self.holds.execute("INSERT INTO holds VALUES (1, 'TC1', ?, '2026-01-20')", (state,))

    def cents(self):
        return [r["cents"] for r in self.conn.execute("SELECT cents FROM credits")]

    def test_a_hold_gives_a_credit_once(self):
        self.held()
        run.run(self.conn, self.holds, "2026-01-21")
        run.run(self.conn, self.holds, "2026-01-22")
        self.assertEqual(self.cents(), [258])

    def test_a_released_hold_calls_off_the_open_credit(self):
        self.held()
        run.run(self.conn, self.holds, "2026-01-21")
        self.holds.execute("UPDATE holds SET state = 'released'")
        run.run(self.conn, self.holds, "2026-01-22")
        self.assertEqual(self.conn.execute("SELECT state FROM credits").fetchone()[0], "cancelled")

    def test_open_credits_are_sent_once(self):
        self.held()
        run.run(self.conn, self.holds, "2026-01-21")
        self.assertEqual((send.send(self.conn, "2026-01-23"), send.send(self.conn, "2026-01-27")), (1, 0))


if __name__ == "__main__":
    unittest.main()
