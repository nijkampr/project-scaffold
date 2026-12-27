import unittest

from checkout_api.staff_list import store as list_store
from checkout_api.staff_prices import price, store


class StaffPricesTest(unittest.TestCase):
    def setUp(self):
        self.conn, self.people = store.connect(":memory:"), list_store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.addCleanup(self.people.close)
        self.people.execute("INSERT INTO staff VALUES ('E-1001', 'assen', 'active', NULL, '2026-01-05')")

    def priced(self, order, groups, **more):
        lines = [{"sku": "SKU-%s-%d" % (group, n), "group": group, "cents": 500} for n, group in enumerate(groups)]
        return price.price(self.conn, self.people, dict({"order": order, "at": "2026-01-19T10:00:00Z", "lines": lines}, **more))

    def test_what_counts(self):
        rows = self.priced("TC1", ["DAIRY", "ALC", "TOB", "INF"], staff="E-1001")
        self.assertEqual([row["eligible"] for row in rows], [1, 0, 0, 0])
        self.assertEqual([row["entitled"] for row in rows], [1, 1, 1, 1])

    def test_an_order_of_a_customer(self):
        self.assertEqual(self.priced("TC2", ["DAIRY"]), [])


if __name__ == "__main__":
    unittest.main()
