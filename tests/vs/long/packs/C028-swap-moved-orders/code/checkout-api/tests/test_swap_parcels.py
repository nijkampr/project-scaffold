import unittest

from checkout_api.swap_parcels import lists, store


class SwapParcelsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_a_list_takes_the_parcels_of_its_hall(self):
        self.conn.execute("INSERT INTO parcels VALUES ('PA-1', 'SO-1', 'dry', '3511AB-1', 'utr', '2026-01-21', 'due')")
        self.conn.execute("INSERT INTO parcels VALUES ('PA-2', 'SO-2', 'dry', '2011AB-1', 'hlm', '2026-01-21', 'due')")
        self.assertEqual(lists.list_day(self.conn, "2026-01-21", "utr"), ["PA-1"])
        self.assertEqual(lists.list_day(self.conn, "2026-01-21", "utr"), [])


if __name__ == "__main__":
    unittest.main()
