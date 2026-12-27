import unittest

from checkout_api.wait_arrivals import store, take


class Arrivals(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def tap(self, msg, tapped, at):
        take.take(self.conn, {"msg": msg, "drop": "DL-1", "tapped": tapped, "at": at})

    def test_the_first_tap_counts(self):
        self.tap("WT-1", "2026-01-20T14:02:00Z", "2026-01-20T14:02:01Z")
        self.tap("WT-2", "2026-01-20T14:09:00Z", "2026-01-20T14:09:01Z")
        self.assertEqual(self.conn.execute("SELECT msg, arrived FROM arrivals").fetchall()[0]["msg"], "WT-1")
