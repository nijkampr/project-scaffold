import unittest

from settlement_worker.bill_payments import remind, store, take


class BillPayments(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        for n, cents in ((1, 500), (2, 700)):
            self.conn.execute("INSERT INTO open_items VALUES (?, 'BA-1', ?, '2026-01-01')", ("INV-%d" % n, cents))

    def bank(self, line, text="INV-1", cents=500, ref=None, file="mt-1"):
        self.conn.execute("INSERT INTO inbox VALUES (?, ?, ?, 'BA-1', ?, ?, '2026-01-05')",
                          (file, line, "TR%d" % line if ref is None else ref, cents, text))

    def paid(self):
        return [tuple(r) for r in self.conn.execute("SELECT invoice, SUM(cents) FROM allocations GROUP BY invoice")]

    def test_a_transfer_pays_the_invoice_it_names(self):
        self.bank(1)
        take.run(self.conn, "2026-01-05")
        self.assertEqual(self.paid(), [("INV-1", 500)])
        self.assertEqual(take.run(self.conn, "2026-01-05"), [])

    def test_a_line_that_is_read_again_is_taken_once(self):
        self.bank(1)
        take.run(self.conn, "2026-01-05")
        self.bank(1)
        self.assertEqual(take.run(self.conn, "2026-01-05"), [])

    def test_one_reminder_for_what_is_not_paid(self):
        self.bank(1)
        take.run(self.conn, "2026-01-05")
        self.assertEqual(remind.run(self.conn, "2026-01-14", 750, 14), [])
        self.assertEqual(len(remind.run(self.conn, "2026-01-15", 750, 14)), 1)
        self.assertEqual(remind.run(self.conn, "2026-01-16", 750, 14), [])


if __name__ == "__main__":
    unittest.main()
