import unittest

from settlement_worker.wait_points import run, store


class Points(unittest.TestCase):
    def test_a_scan_after_the_window_earns_a_credit(self):
        conn = store.connect(":memory:")
        for ident, scanned in (("PR-1", "18:20"), ("PR-2", "17:40")):
            conn.execute("INSERT INTO ready VALUES (?, 'TD1', 'P-01', '2026-01-20', '17:00', '18:00', ?)",
                         (ident, "2026-01-20T" + scanned + ":00Z"))
        self.assertEqual(len(run.run(conn, "2026-01-21", 10, 250)), 1)
