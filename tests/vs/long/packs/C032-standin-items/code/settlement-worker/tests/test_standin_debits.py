import unittest

from settlement_worker.standin_debits import run, store


class StandinDebits(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.conn.execute("INSERT INTO deliveries VALUES ('SO1', '2026-01-20')")

    def line(self, pick="SP-1", sub_cents=329, ok=1, state="in"):
        self.conn.execute("INSERT INTO lines (pick, order_no, line, packs, short, cents_each, sub_qty, sub_cents, ok, state) "
                          "VALUES (?, 'SO1', 1, 2, 1, 299, 1, ?, ?, ?)", (pick, sub_cents, ok, state))

    def cents(self):
        run.run(self.conn, "2026-01-20")
        return [r["cents"] for r in self.conn.execute("SELECT cents FROM debits ORDER BY pick")]

    def test_a_cheaper_one_costs_its_own_price(self):
        self.line(sub_cents=250)
        self.assertEqual(self.cents(), [250])

    def test_a_dearer_one_costs_what_was_ordered(self):
        self.line()
        self.assertEqual(self.cents(), [299])

    def test_not_allowed_or_not_in_the_tote_costs_nothing(self):
        self.line(ok=0)
        self.line("SP-2", state="replaced")
        self.assertEqual(self.cents(), [])
