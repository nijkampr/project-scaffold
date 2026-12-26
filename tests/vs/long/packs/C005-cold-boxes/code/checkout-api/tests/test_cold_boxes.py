import unittest

from checkout_api.cold_boxes import scan, store
from checkout_api.cold_boxes.__main__ import close


class ColdBoxes(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def tearDown(self):
        self.conn.close()

    def test_a_box_that_is_back_has_its_last_order(self):
        scan.out(self.conn, "SC-1", "KB-01", "TC1", "2026-01-20T07:00:00Z")
        self.assertEqual(scan.back(self.conn, "SC-2", "KB-01", "2026-01-20T11:00:00Z"), "TC1")
        self.assertEqual(close(self.conn, "2026-01-20"), [])

    def test_a_box_that_stays_out(self):
        scan.out(self.conn, "SC-1", "KB-01", "TC1", "2026-01-20T07:00:00Z")
        self.assertEqual(close(self.conn, "2026-01-20"), ["KB-01"])


if __name__ == "__main__":
    unittest.main()
