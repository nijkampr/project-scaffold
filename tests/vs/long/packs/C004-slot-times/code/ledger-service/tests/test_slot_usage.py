import unittest

from ledger_service.slot_usage import count, store


class Usage(unittest.TestCase):
    def test_a_booking_that_is_scanned_again(self):
        conn = store.connect(":memory:")
        for seq, booking in enumerate(("SL-1", "SL-2", "SL-1"), 1):
            conn.execute("INSERT INTO scans VALUES (?, ?, 'amersfoort', '2026-02-10', 3, '2026-02-10T09:00:00Z')",
                         (seq, booking))
        count.run(conn, "2026-02-11")
        self.assertEqual(conn.execute("SELECT deliveries FROM loads").fetchone()[0], 2)
