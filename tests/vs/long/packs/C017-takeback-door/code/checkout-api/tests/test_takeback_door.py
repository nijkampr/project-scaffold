import unittest

from checkout_api.takeback_door import intake, store

class IntakeTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def send(self, msg, sku="A-101", press=1, **more):
        message = {"msg": msg, "handheld": "H-01", "press": press, "order": "OR2000001", "visit": "OR2000001", "sku": sku,
                   "qty": 1, "reason": "damaged", "carrier": "veldhof", "day": "2026-01-27", "at": "2026-01-27T11:00:00Z"}
        return intake.take(self.conn, dict(message, **more))

    def test_each_thing_gets_an_id(self):
        self.assertEqual([self.send("DM-1"), self.send("DM-2", "A-102", 2)], ["GB-1", "GB-2"])

    def test_a_message_that_comes_twice(self):
        self.assertEqual([self.send("DM-1"), self.send("DM-1")], ["GB-1", None])


if __name__ == "__main__":
    unittest.main()
