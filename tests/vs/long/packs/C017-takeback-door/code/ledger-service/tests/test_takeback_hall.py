import unittest

from ledger_service.takeback_hall import scan, store

class HallTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def send(self, msg, sku="A-101", press=1, **more):
        message = {"msg": msg, "scanner": "S-1", "press": press, "order": "OR2000001", "sku": sku, "qty": 1,
                   "day": "2026-01-27", "at": "2026-01-27T20:00:00Z"}
        return scan.take(self.conn, dict(message, **more))

    def test_each_scan_gets_an_id(self):
        self.assertEqual([self.send("HM-1"), self.send("HM-2", "A-102", 2)], ["HS-1", "HS-2"])

    def test_a_message_that_comes_twice(self):
        self.assertEqual([self.send("HM-1"), self.send("HM-1")], ["HS-1", None])


if __name__ == "__main__":
    unittest.main()
