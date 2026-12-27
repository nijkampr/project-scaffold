import unittest

from checkout_api.piece_scans import intake, store


class Scans(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def send(self, kind, clock, picker="PK-1", msg=None, **rest):
        intake.take(self.conn, dict(rest, kind=kind, picker=picker, at="2026-01-20T%s:00Z" % clock, msg=msg or clock))

    def test_a_scan_counts_in_the_zone_of_the_shift(self):
        self.send("badge", "06:00", gate="chilled")
        self.send("scan", "06:05", order="PO-1", line=1, pieces=6)
        self.assertEqual(tuple(self.conn.execute("SELECT zone, pieces FROM picks").fetchone()), ("chilled", 6))

    def test_a_message_that_comes_again_is_taken_once(self):
        self.send("badge", "06:00", gate="dry")
        for _ in range(2):
            self.send("scan", "06:05", order="PO-1", line=1, pieces=6)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM picks").fetchone()[0], 1)

    def test_a_scan_before_the_badge_is_left_out(self):
        self.send("scan", "05:59", order="PO-1", line=1, pieces=6)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM picks").fetchone()[0], 0)

    def test_a_tote_has_who_closed_it(self):
        self.send("close", "07:00", order="PO-1")
        self.assertEqual(self.conn.execute("SELECT picker FROM totes").fetchone()[0], "PK-1")
