import unittest

from settlement_worker.slot_fees import collect, run, store


class Fees(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.seq = 0

    def event(self, kind, booking="SL-1", day="2026-02-10", cents=295):
        self.seq += 1
        self.conn.execute("INSERT INTO events VALUES (?, ?, 'DO-1', 'delft', ?, ?, 10, ?, ?)",
                          (self.seq, booking, kind, day, cents, "2026-02-09T10:00:%02dZ" % self.seq))

    def charges(self, day):
        run.run(self.conn, day)
        return [(r["booking"], r["cents"]) for r in self.conn.execute("SELECT * FROM charges ORDER BY id")]

    def test_a_day_that_is_over_is_charged_once(self):
        self.event("booked")
        self.assertEqual(self.charges("2026-02-10"), [])
        self.assertEqual(self.charges("2026-02-11"), [("SL-1", 295)])
        self.assertEqual(self.charges("2026-02-12"), [("SL-1", 295)])

    def test_a_cancelled_one_costs_nothing(self):
        self.event("booked")
        self.event("cancelled")
        self.assertEqual(self.charges("2026-02-11"), [])


class Debit(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def charge(self, ident, state="open", taken=None):
        self.conn.execute("INSERT INTO charges VALUES (?, ?, 'DO-1', 'delft', 295, '2026-02-10', ?, ?)",
                          (ident, "SL-" + ident[3:], state, taken))

    def states(self):
        return [(r["id"], r["state"], r["collected_on"]) for r in self.conn.execute("SELECT * FROM charges ORDER BY id")]

    def test_the_open_charges_are_taken(self):
        self.charge("SF-1")
        self.charge("SF-2")
        self.assertEqual(collect.run(self.conn, "2026-02-11"), 2)
        self.assertEqual(self.states(), [("SF-1", "collected", "2026-02-11"), ("SF-2", "collected", "2026-02-11")])

    def test_what_was_dropped_or_taken_stays(self):
        self.charge("SF-1", "dropped")
        self.charge("SF-2", "collected", "2026-02-04")
        self.assertEqual(collect.run(self.conn, "2026-02-11"), 0)
        self.assertEqual(self.states(), [("SF-1", "dropped", None), ("SF-2", "collected", "2026-02-04")])
