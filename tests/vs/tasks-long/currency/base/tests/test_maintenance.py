from _support import ShopCase

from shop import api


class MaintenanceTests(ShopCase):

    def test_books_of_a_busy_shop_are_consistent(self):
        order = self.confirmed((("TEA", 4), ("MUG", 3)))
        self.run_ok("pay", order, "10.00", "--date", "2026-03-04")
        self.run_ok("return", order, "2", "2", "--date", "2026-03-05")
        self.confirmed((("MUG", 1),))
        conn = api.connect(self.db)
        self.addCleanup(conn.close)
        self.assertEqual(api.verify_books(conn), [])

    def test_old_drafts_are_cancelled(self):
        old = self.draft(date="2026-01-05")
        new = self.draft(date="2026-03-05")
        conn = api.connect(self.db)
        self.addCleanup(conn.close)
        self.assertEqual(api.purge_drafts(conn, "2026-02-01"), [int(old)])
        self.assertIn("(cancelled)", self.run_ok("order", "show", old))
        self.assertIn("(draft)", self.run_ok("order", "show", new))

    def test_init_twice_keeps_the_records(self):
        order = self.draft()
        self.run_ok("init")
        self.assertIn("(draft)", self.run_ok("order", "show", order))
