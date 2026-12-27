import unittest

from settlement_worker.vat_reprints import reprint, store
from checkout_api.vat_receipts import store as receipt_store


class ReprintTest(unittest.TestCase):
    def test_what_was_charged(self):
        conn, receipts = store.connect(":memory:"), receipt_store.connect(":memory:")
        self.addCleanup(conn.close)
        self.addCleanup(receipts.close)
        receipts.execute("INSERT INTO lines VALUES ('VL-1', 'VR-1', 'TV1', 'delft', 'P-2', 1, 605, 21, 105, "
                         "'2026-01-19')")
        self.assertEqual(reprint.print_again(conn, receipts, {"order": "TV1", "day": "2026-01-30"}), ["VP-1"])
        self.assertEqual(tuple(conn.execute("SELECT percent, vat FROM prints").fetchone()), (21, 105))

if __name__ == "__main__":
    unittest.main()
