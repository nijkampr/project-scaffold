import unittest

from ledger_service.staff_payroll import book, store
from settlement_worker.staff_room import store as room_store


class StaffPayrollTest(unittest.TestCase):
    def setUp(self):
        self.conn, self.room = store.connect(":memory:"), room_store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.addCleanup(self.room.close)
        self.room.execute("INSERT INTO periods VALUES ('PP-1', '2026-01-05', '2026-02-01', 4000)")

    def credit(self, ident, order_no, cents):
        self.room.execute("INSERT INTO credits VALUES (?, ?, 'E-1001', 'PP-1', '2026-01-13', ?, 'open', NULL, NULL)",
                          (ident, order_no, cents))

    def test_a_report_after_the_period(self):
        self.credit("SC-1", "TC1", 500)
        self.assertEqual(book.run(self.conn, self.room, "2026-01-14"), 0)
        self.assertEqual(book.run(self.conn, self.room, "2026-02-05"), 1)
        self.assertEqual(self.conn.execute("SELECT cents FROM reports").fetchone()[0], 500)


if __name__ == "__main__":
    unittest.main()
