import unittest

from ledger_service.vat_books import book, store
from checkout_api.vat_counter import store as counter_store
from checkout_api.vat_desk import store as desk_store
from checkout_api.vat_receipts import store as receipt_store
from settlement_worker.vat_refunds import store as refund_store


class BooksTest(unittest.TestCase):
    def setUp(self):
        self.conns = [kind.connect(":memory:") for kind in (store, receipt_store, counter_store, desk_store, refund_store)]
        for conn in self.conns:
            self.addCleanup(conn.close)
        self.conn, self.receipts, self.counter, self.desk, self.refunds = self.conns

    def run_book(self):
        return book.run(self.conn, "2026-01-21", *self.conns[1:])

    def booked(self):
        return [tuple(r) for r in self.conn.execute("SELECT ref, percent, cents, vat FROM entries ORDER BY id")]

    def test_a_sale_and_a_refund(self):
        self.receipts.execute("INSERT INTO lines VALUES ('VL-1', 'VR-1', 'TV1', 'delft', 'P-2', 1, 605, 21, 105, "
                              "'2026-01-20')")
        self.refunds.execute("INSERT INTO refunds VALUES ('VF-1', 'VL-1', 'TV1', 'delft', 'refund', 21, 121, 21, "
                             "'2026-01-20', NULL)")
        self.run_book()
        self.assertEqual(self.booked(), [("VF-1", 21, -121, -21), ("VR-1", 21, 605, 105)])
        self.assertEqual(self.run_book(), [])

if __name__ == "__main__":
    unittest.main()
