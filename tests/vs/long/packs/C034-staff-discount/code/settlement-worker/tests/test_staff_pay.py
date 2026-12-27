import unittest

from settlement_worker.staff_pay import send, store
from settlement_worker.staff_room import store as room_store


class StaffPayTest(unittest.TestCase):
    def test_open_credits_are_paid_once(self):
        conn, room = store.connect(":memory:"), room_store.connect(":memory:")
        self.addCleanup(conn.close)
        self.addCleanup(room.close)
        room.execute("INSERT INTO credits VALUES ('SC-1', 'TC1', 'E-1001', 'PP-1', '2026-01-13', 500, 'open', NULL, NULL)")
        self.assertEqual(send.send(conn, room, "2026-01-15"), (1, 500))
        self.assertEqual(send.send(conn, room, "2026-01-22"), (0, 0))


if __name__ == "__main__":
    unittest.main()
