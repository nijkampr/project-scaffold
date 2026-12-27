import unittest

from settlement_worker.wait_credits import run, send, store


class Credits(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def delivery(self, drop, order, arrived, day="2026-01-20", ends="15:00"):
        self.conn.execute("INSERT INTO deliveries VALUES (?, ?, 'delft', ?, 'utr', 'U-01', 'brandts', '14:00', ?, ?)",
                          (drop, order, day, ends, day + "T" + arrived + ":00Z"))

    def made(self, day="2026-01-21"):
        return run.run(self.conn, day, 10, 500)

    def test_a_late_one_earns_a_credit(self):
        self.delivery("DL-1", "TD1", "15:11")
        self.delivery("DL-2", "TD2", "15:10")
        self.assertEqual(len(self.made()), 1)

    def test_what_is_open_goes_out_once(self):
        self.delivery("DL-1", "TD1", "15:30")
        self.made()
        self.assertEqual((send.send(self.conn, "2026-01-23"), send.send(self.conn, "2026-01-27")), (1, 0))
