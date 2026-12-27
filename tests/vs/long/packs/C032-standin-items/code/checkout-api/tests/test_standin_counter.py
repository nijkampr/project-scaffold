import unittest

from checkout_api.standin_counter import counter, store


class StandinCounter(unittest.TestCase):
    def test_a_dearer_one_costs_what_was_ordered(self):
        conn = store.connect(":memory:")
        conn.execute("INSERT INTO lines (pick, order_no, packs, short, cents_each, sub_qty, sub_cents) "
                     "VALUES ('SP-1', 'PO1', 1, 1, 299, 1, 329)")
        self.assertEqual(counter.settle(conn, "PO1", "2026-01-20"), 299)
