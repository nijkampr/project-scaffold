import unittest

from checkout_api.standin_door import door, store


class StandinDoor(unittest.TestCase):
    def test_a_scan_that_comes_twice(self):
        conn = store.connect(":memory:")
        message = {"msg": "SD-1", "pick": "SP-1", "order_no": "SO100001", "packs": 1, "reason": "refused",
                   "at": "2026-01-20T17:00:00Z"}
        door.take(conn, message)
        door.take(conn, message)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM refusals").fetchone()[0], 1)
