import unittest

from settlement_worker.shelf_picks import store, take


class ShelfPicksTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO lots VALUES ('LT-1', 'yoghurt', 'utrecht', '2026-02-07', 40, '2026-02-01')")

    def scan(self, **more):
        message = {"msg": "SM-1", "line": "OL-1", "parcel": "PB-1", "lot": "LT-1", "packs": 2, "bb": "2026-02-07",
                   "at": "2026-02-02T06:00:00Z"}
        take.take(self.conn, dict(message, **more))

    def dates(self):
        return [row["bb"] for row in self.conn.execute("SELECT bb FROM scans ORDER BY id")]

    def test_a_scan_is_kept(self):
        self.scan()
        self.assertEqual(self.dates(), ["2026-02-07"])


if __name__ == "__main__":
    unittest.main()
