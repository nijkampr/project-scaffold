import unittest

from settlement_worker.deal_repays import run, send, store


class DealRepaysTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def short(self, kind, off, missing, units=3):
        self.conn.execute("INSERT INTO lines VALUES ('NW1', 'SKU-1', ?, 200, ?, ?, '2026-01-20')", (units, off, kind))
        self.conn.execute("INSERT INTO shorts VALUES ('SH-1', 'NW1', 'SKU-1', ?, '2026-01-20')", (missing,))
        run.run(self.conn, "2026-01-21", store.next_id)
        return [tuple(r) for r in self.conn.execute("SELECT cents, state FROM repays")]

    def test_without_a_deal(self):
        self.assertEqual(self.short("", 0, 2), [(400, "open")])

    def test_open_ones_are_sent_once(self):
        self.short("", 0, 1)
        self.assertEqual(send.send(self.conn, "2026-01-22"), (1, 200))
        self.assertEqual(send.send(self.conn, "2026-01-22"), (0, 0))
