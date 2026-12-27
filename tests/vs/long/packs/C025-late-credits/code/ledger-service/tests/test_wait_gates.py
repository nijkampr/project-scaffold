import unittest

from ledger_service.wait_gates import count, store


class Gates(unittest.TestCase):
    def test_the_minutes_from_in_to_out(self):
        conn = store.connect(":memory:")
        for msg, kind, at in (("GM-1", "in", "13:40"), ("GM-2", "out", "14:05")):
            count.take(conn, {"msg": msg, "kind": kind, "route": "U-01", "hall": "utr", "day": "2026-01-20",
                              "at": "2026-01-20T" + at + ":00Z"})
        count.run(conn, "2026-01-21")
        self.assertEqual(conn.execute("SELECT vans, minutes FROM room").fetchone()[:], (1, 25))
