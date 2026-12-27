import unittest

from checkout_api.deposit_door import intake, store


class DepositDoorTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def send(self, msg, count=6, order="DG100001", kind="can", **more):
        return intake.take(self.conn, dict({"msg": msg, "device": "HH-1", "order": order, "card": "KL-000001", "kind": kind,
                                            "count": count, "at": "2026-01-20T10:00:00Z"}, **more))

    def taken(self):
        return [tuple(r) for r in self.conn.execute("SELECT msg, count FROM handins WHERE state = 'taken' ORDER BY msg")]

    def test_a_count(self):
        self.send("EM-1")
        self.send("EM-2", kind="glass")
        self.assertEqual(self.taken(), [("EM-1", 6), ("EM-2", 6)])

    def test_a_message_that_comes_twice(self):
        self.assertEqual(self.send("EM-1"), self.send("EM-1"))
        self.assertEqual(self.taken(), [("EM-1", 6)])

    def test_a_count_again_takes_the_place(self):
        self.send("EM-1")
        self.send("EM-2", count=8)
        self.assertEqual(self.taken(), [("EM-2", 8)])

    def test_an_entry_taken_off(self):
        self.send("EM-1")
        intake.take(self.conn, {"msg": "EM-2", "void": "EM-1"})
        self.assertEqual(self.taken(), [])

if __name__ == "__main__":
    unittest.main()
