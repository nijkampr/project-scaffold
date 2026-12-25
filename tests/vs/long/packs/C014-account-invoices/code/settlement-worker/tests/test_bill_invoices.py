import unittest

from settlement_worker.bill_invoices import run, store


class BillInvoices(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.conn.execute("INSERT INTO accounts VALUES ('BA-1', 15)")

    def line(self, ident, day, kind="goods"):
        self.conn.execute("INSERT INTO lines VALUES (?, 'TB1', 'BA-1', 'coffee', 2, 300, ?, ?)", (ident, day, kind))

    def on(self, invoice):
        return [r["line"] for r in self.conn.execute("SELECT line FROM invoice_lines WHERE invoice = ? ORDER BY line", (invoice,))]

    def test_an_invoice_on_the_invoice_day(self):
        self.line("BL-1", "2026-01-02")
        self.line("BL-2", "2026-01-15")
        self.assertEqual(run.run(self.conn, "2026-01-14"), [])
        self.assertEqual(run.run(self.conn, "2026-01-15"), ["INV-1"])
        self.assertEqual(self.on("INV-1"), ["BL-1"])
        self.assertEqual(run.run(self.conn, "2026-01-15"), [])

    def test_the_next_one_goes_on_from_there(self):
        self.line("BL-1", "2026-01-02")
        run.run(self.conn, "2026-01-15")
        self.line("BL-2", "2026-01-15")
        self.assertEqual(self.on(run.run(self.conn, "2026-02-15")[0]), ["BL-2"])

    def test_an_adjustment_is_on_the_next_one(self):
        self.line("BL-1", "2026-01-02")
        self.conn.execute("INSERT INTO adjustments VALUES ('AD-1', 'BA-1', 'BL-0', -100, '2026-01-10', 'support', NULL)")
        run.run(self.conn, "2026-01-15")
        self.assertEqual(self.conn.execute("SELECT cents FROM invoices").fetchone()[0], 500)


if __name__ == "__main__":
    unittest.main()
