import unittest

from settlement_worker.wait_charges import invoice, run, store


class Charges(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def late(self, drop, carrier, minutes):
        self.conn.execute("INSERT INTO lates VALUES (?, 'TD1', ?, 'utr', 'U-01', '2026-01-20', ?)", (drop, carrier, minutes))

    def test_a_carrier_pays_for_a_late_drop(self):
        self.late("DL-1", "brandts", 30)
        self.late("DL-2", "own", 30)
        self.assertEqual(len(run.run(self.conn, "2026-01-21", 10, 350)), 1)

    def test_the_invoice_takes_the_open_ones(self):
        self.late("DL-1", "brandts", 30)
        run.run(self.conn, "2026-01-21", 10, 350)
        self.assertEqual(invoice.invoice(self.conn, "2026-01-26"), 1)
