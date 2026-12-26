import unittest

from settlement_worker.slot_late import run, send, store


class Late(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.conn.execute("INSERT INTO slots VALUES ('SL-1', 'DO-1', 'delft', '2026-02-10', 18, 395)")
        self.seq = 0

    def drop(self, clock):
        self.seq += 1
        self.conn.execute("INSERT INTO inbox VALUES (?, ?, 'SL-1', 1, ?, ?)", (
            self.seq, "DM-%d" % self.seq, "2026-02-10T%s:00Z" % clock, "2026-02-10T%s:00Z" % clock))

    def credits(self):
        run.run(self.conn, "2026-02-11", 15)
        return [r["cents"] for r in self.conn.execute("SELECT cents FROM credits")]

    def test_a_quarter_of_an_hour_is_no_delay(self):
        self.drop("19:15")
        self.assertEqual(self.credits(), [])

    def test_later_than_that_gets_the_fee_back(self):
        self.drop("19:16")
        self.assertEqual(self.credits(), [395])


class Transfer(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def credit(self, ident, state="open", sent_on=None, who="late"):
        self.conn.execute("INSERT INTO credits VALUES (?, ?, 'DO-1', 'delft', 295, ?, '2026-02-10', ?, ?)",
                          (ident, "SL-" + ident[3:], state, sent_on, who))

    def states(self):
        return [(r["id"], r["state"], r["sent_on"]) for r in self.conn.execute("SELECT * FROM credits ORDER BY id")]

    def test_the_open_credits_go_out(self):
        self.credit("SC-1")
        self.credit("SC-2", who="Femke de Boer")
        self.assertEqual(send.send(self.conn, "2026-02-12"), 2)
        self.assertEqual(self.states(), [("SC-1", "sent", "2026-02-12"), ("SC-2", "sent", "2026-02-12")])

    def test_a_credit_goes_out_once(self):
        self.credit("SC-1", "sent", "2026-02-10")
        self.credit("SC-2", "dropped")
        self.assertEqual(send.send(self.conn, "2026-02-12"), 0)
        self.assertEqual(self.states(), [("SC-1", "sent", "2026-02-10"), ("SC-2", "dropped", None)])
