import unittest

from checkout_api.gift_loads import loads, store


class GiftLoadsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def put(self, msg="LM-1", code="GC-001234"):
        return loads.take(self.conn, {"msg": msg, "code": code, "cents": 1000, "at": "2026-02-20T10:00:00Z"})

    def test_however_it_is_typed(self):
        for n, code in enumerate(("GC-001234", "gc 001234", "1234")):
            self.put("LM-%d" % n, code)
        self.assertEqual({row["card"] for row in self.conn.execute("SELECT card FROM loads")}, {"GC-001234"})

    def test_once_per_message(self):
        self.assertIsNotNone(self.put())
        self.assertIsNone(self.put())


if __name__ == "__main__":
    unittest.main()
