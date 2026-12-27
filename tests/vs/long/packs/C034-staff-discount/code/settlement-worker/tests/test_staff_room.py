import unittest

from settlement_worker.staff_room import run, store

RATE = 20


class StaffRoomTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO periods VALUES ('PP-1', '2026-01-05', '2026-02-01')")
        self.conn.execute("INSERT INTO periods VALUES ('PP-2', '2026-02-02', '2026-03-01')")

    def order(self, order_no, cents, placed="2026-01-12T10:00:00Z", received="2026-01-13T11:00:00Z"):
        self.conn.execute("INSERT INTO orders VALUES (?, 'E-1001', ?, 1)", (order_no, placed))
        for number, value in enumerate(cents, 1):
            self.conn.execute("INSERT INTO lines VALUES (?, ?, ?, ?, 1)", (order_no, number, "SKU-%d" % number, value))
        self.conn.execute("INSERT INTO handovers (order_no, part, hall, received_at) VALUES (?, 1, 'h1', ?)",
                          (order_no, received))

    def back(self, ident, order_no, line=1, at="2026-01-13T15:00:00Z"):
        self.conn.execute("INSERT INTO returns VALUES (?, ?, ?, ?)", (ident, order_no, line, at))

    def credits(self):
        return [tuple(row) for row in self.conn.execute("SELECT order_no, period, day, cents FROM credits ORDER BY id")]

    def givebacks(self):
        return self.conn.execute("SELECT COALESCE(SUM(cents), 0) FROM givebacks").fetchone()[0]

    def test_a_credit_up_to_the_ceiling(self):
        self.order("TC1", [15000])
        self.order("TC2", [15000])
        run.run(self.conn, "2026-01-14", RATE)
        self.assertEqual([row[3] for row in self.credits()], [3000, 0])
        self.assertEqual(run.run(self.conn, "2026-01-15", RATE), (0, 0))

    def test_what_came_back_frees_room(self):
        self.order("TC1", [1000, 2000])
        self.back("SR-1", "TC1", line=2)
        run.run(self.conn, "2026-01-14", RATE)
        self.assertEqual(self.givebacks(), 400)


if __name__ == "__main__":
    unittest.main()
