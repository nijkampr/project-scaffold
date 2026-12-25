import unittest

from checkout_api.weigh_picks import store, take


class Picks(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.conn.execute("INSERT INTO lines VALUES ('WL-1', 'TW1', 1000)")

    def reading(self, msg, grams):
        return take.take(self.conn, {"msg": msg, "line": "WL-1", "order": "TW1", "hall": "utrecht", "scale": 2,
                                     "grams": grams, "at": "2026-01-20T09:00:00Z"})

    def test_every_bag_has_its_reading(self):
        self.reading("WM-1", 500)
        self.reading("WM-2", 480)
        self.assertEqual(self.conn.execute("SELECT SUM(grams) FROM readings").fetchone()[0], 980)

    def test_a_reading_without_weight_is_not_kept(self):
        self.assertFalse(self.reading("WM-1", 0))


if __name__ == "__main__":
    unittest.main()
