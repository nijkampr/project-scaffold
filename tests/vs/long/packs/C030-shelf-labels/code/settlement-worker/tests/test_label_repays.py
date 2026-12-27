import unittest

from settlement_worker.label_repays import send, store


class MoneyBackTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_open_rows_go_once(self):
        self.conn.execute("INSERT INTO repays VALUES ('RP-1', 'TL-1', 'leiden', 'PY-1', 30, 'open', '2026-01-20', NULL, NULL)")
        self.assertEqual(send.send(self.conn, "2026-01-22"), (1, 30))
        self.assertEqual(send.send(self.conn, "2026-01-27"), (0, 0))

    def test_ids_go_on(self):
        self.conn.execute("INSERT INTO repays VALUES ('RP-9', 'TL-1', 'leiden', 'PY-1', 30, 'open', '2026-01-20', NULL, NULL)")
        self.assertEqual(store.next_id(self.conn), "RP-10")


if __name__ == "__main__":
    unittest.main()
