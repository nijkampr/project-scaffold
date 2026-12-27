import unittest

from checkout_api.staff_list import notice, store


class StaffListTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        notice.take(self.conn, {"staff": "E-1001", "kind": "joins", "shop": "assen", "at": "2026-01-05T09:00:00Z"})

    def row(self):
        return tuple(self.conn.execute("SELECT state, last_day FROM staff").fetchone())

    def test_joins_and_leaves(self):
        self.assertEqual(self.row(), ("active", None))
        notice.take(self.conn, {"staff": "E-1001", "kind": "leaves", "shop": "assen", "at": "2026-01-30T17:00:00Z"})
        self.assertEqual(self.row(), ("left", "2026-01-30"))


if __name__ == "__main__":
    unittest.main()
