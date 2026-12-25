import unittest

from checkout_api.subst_door import door, store


class SubstDoorTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def message(self, msg, tap=1):
        return {"msg": msg, "device": "DV-01", "tap": tap, "order_no": "GR100001", "line": 1, "packs": 1,
                "at": "2026-01-20T11:00:00Z"}

    def test_a_refusal_is_kept(self):
        self.assertEqual(door.take(self.conn, self.message("DM-1")), "DM-1")
        self.assertIsNone(door.take(self.conn, self.message("DM-1")))

    def test_one_pack_and_then_another(self):
        door.take(self.conn, self.message("DM-1", 1))
        door.take(self.conn, self.message("DM-2", 2))
        self.assertEqual(self.conn.execute("SELECT SUM(packs) FROM refusals").fetchone()[0], 2)


if __name__ == "__main__":
    unittest.main()
