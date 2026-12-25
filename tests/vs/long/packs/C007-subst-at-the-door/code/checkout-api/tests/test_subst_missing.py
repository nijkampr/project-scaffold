import unittest

from checkout_api.subst_missing import missing, store


class SubstMissingTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_a_missing_pack_is_kept_once(self):
        message = {"msg": "MM-1", "device": "DV-01", "tap": 3, "order_no": "GR100001", "line": 2, "packs": 1,
                   "at": "2026-01-28T11:00:00Z"}
        self.assertEqual(missing.take(self.conn, message), "MM-1")
        self.assertIsNone(missing.take(self.conn, message))


if __name__ == "__main__":
    unittest.main()
