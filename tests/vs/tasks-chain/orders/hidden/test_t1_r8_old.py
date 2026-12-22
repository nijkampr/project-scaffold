"""docs/architecture.md (migrations) and docs/api.md (compatibility)."""
from _support import ShopCase, api, sqlite3


def columns(path):
    """(schema version, table -> set of its columns)."""
    conn = sqlite3.connect(path)
    try:
        tables = [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
        found = {name: {row[1] for row in conn.execute("PRAGMA table_info(%s)" % name)} for name in tables}
        return conn.execute("PRAGMA user_version").fetchone()[0], found
    finally:
        conn.close()


class SchemaTest(ShopCase):

    def test_t1_a_R8a_old_database_upgrades_to_eur_orders(self):
        self.configure(currencies=None)
        self.db = self.old_database()
        self.assertIn("EUR 24.20", self.show(1))
        conn = sqlite3.connect(self.db)
        try:
            row = conn.execute("SELECT currency, fx_ppm FROM orders WHERE id = 1").fetchone()
        finally:
            conn.close()
        self.assertEqual(row, ("EUR", 1000000))

    def test_t1_a_R8a_schema_version_raised_and_fresh_equals_upgraded(self):
        self.configure(currencies=None)
        self.ok("init")
        old = self.old_database()
        self.ok("init", db=old)
        fresh_version, fresh = columns(self.db)
        old_version, upgraded = columns(old)
        self.assertGreater(fresh_version, 7)
        self.assertEqual(old_version, fresh_version)
        self.assertEqual(upgraded, fresh)


class CompatibilityTest(ShopCase):

    def test_t1_a_R8b_old_config_without_key_still_works(self):
        self.shop(currencies=None)
        order = self.sold()
        self.ok("pay", order, "24.20", "--date", "2026-03-04")
        self.assertIn("EUR 24.20", self.show(order))

    def test_t1_a_R8b_old_create_order_call_works(self):
        self.shop(currencies=None)
        conn = self.connect()
        cfg = api.load_config(self.config)
        order = api.create_order(conn, cfg, int(self.customer), "2026-03-02")
        api.add_line(conn, cfg, order, "C", 1)
        self.assertEqual(api.order_total(conn, order), 2420)

    def test_t1_a_R8b_old_report_calls_work(self):
        self.shop(currencies=None)
        self.sold()
        conn = self.connect()
        period = ("2026-03-01", "2026-03-31")
        calls = (
            (api.sales_rows(conn, *period), {"sku", "qty", "net_cents"}),
            (api.vat_rows(conn, *period), {"vat_bp", "net_cents", "vat_cents"}),
            (api.top_customer_rows(conn), {"customer_id", "customer", "gross_cents"}),
            (api.daily_rows(conn), {"day", "orders", "net_cents", "vat_cents", "gross_cents"}),
            (api.overdue_rows(conn), {"order_id", "invoice", "customer_id", "customer", "due_date",
                                      "days_late", "open_cents"}),
            (api.aging_rows(conn), {"customer_id", "customer", "current", "days_1_30", "days_31_60",
                                    "days_over_60", "total"}),
        )
        for rows, keys in calls:
            self.assertEqual(len(rows), 1)
            self.assertLessEqual(keys, set(rows[0]))

    def test_t1_a_R8b_old_money_and_total_calls_work(self):
        from shop import money
        self.assertEqual(money.format_amount(5), "EUR 0.05")
        self.shop(currencies=None)
        order = self.draft()
        self.assertEqual(api.order_total(self.connect(), int(order)), 2420)
