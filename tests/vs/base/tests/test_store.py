import os
import tempfile
import unittest

from parcel import store


class StoreTest(unittest.TestCase):
    def test_add_and_list(self):
        with tempfile.TemporaryDirectory() as d:
            conn = store.connect(os.path.join(d, "o.db"))
            self.assertEqual(conn.execute("PRAGMA user_version").fetchone()[0], 2)
            oid = store.add_order(conn, "2026-03-01", 500, 1, 450)
            self.assertEqual(store.orders(conn), [
                {"id": oid, "created": "2026-03-01", "weight_g": 500, "zone": 1, "price_cents": 450}])
            conn.close()


if __name__ == "__main__":
    unittest.main()
