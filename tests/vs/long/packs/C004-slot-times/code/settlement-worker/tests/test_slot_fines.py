import unittest

from settlement_worker.slot_fines import run, store


class Fines(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.conn.execute("INSERT INTO rounds VALUES ('SL-1', 'veldhof', '2026-02-10', 18)")
        self.conn.execute("INSERT INTO inbox VALUES (1, 'DM-1', 'SL-1', 1, '2026-02-10T19:40:00Z', '2026-02-10T19:40:00Z')")

    def test_a_late_van(self):
        self.assertEqual(run.run(self.conn, "2026-02-11", 750), 1)

    def test_no_fine_while_it_is_off(self):
        self.assertEqual(run.run(self.conn, "2026-02-11", 0), 0)
