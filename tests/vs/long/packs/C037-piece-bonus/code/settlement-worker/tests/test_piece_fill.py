import unittest

from settlement_worker.piece_fill import intake, run, store

CENTS = {"dry": 6, "chilled": 8, "frozen": 11}


class Fill(unittest.TestCase):
    def test_the_first_gate_is_the_shift(self):
        conn = store.connect(":memory:")
        for n, (kind, rest) in enumerate((("badge", {"gate": "dry"}), ("cases", {"cases": 10}),
                                          ("badge", {"gate": "frozen"}), ("cases", {"cases": 5}))):
            intake.take(conn, dict(rest, kind=kind, filler="FL-1", msg="m%d" % n, at="2026-01-20T0%d:00:00Z" % n))
        self.assertEqual(run.run(conn, "2026-01-21", CENTS), 1)
        self.assertEqual(tuple(conn.execute("SELECT zone, cents FROM pay").fetchone()), ("dry", 90))
        self.assertEqual(run.run(conn, "2026-01-22", CENTS), 0)
