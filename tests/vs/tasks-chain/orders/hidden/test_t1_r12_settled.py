"""docs/reporting.md: open is what is left of the invoice total after payments and credit notes, here nothing."""
import random

from _support import ShopCase, api


class SettledTest(ShopCase):

    def test_t1_a_R12_a_settled_foreign_order_is_not_open_in_eur(self):
        rng = random.Random(3)
        _, pairs = self.twins(3, 12, "2026-03-03")
        conn = self.connect()
        for _, qty, _, _, parts, whole, _, _ in pairs:
            # one order of the pair is paid in several payments, the other comes back whole
            due = api.order_total(conn, int(parts))
            while due:
                cents = due if due < 3 or rng.random() < 0.3 else rng.randint(1, due // 2 + 1)
                self.ok("pay", parts, "%d.%02d" % divmod(cents, 100), "--date", "2026-03-04")
                due -= cents
            self.ok("return", whole, 1, qty, "--date", "2026-03-10")
        for row in api.aging_rows(conn, "2026-06-01"):
            self.assertEqual(row["total"], 0, "aging of %s: %r" % (row["customer"], row))
        self.assertEqual([row for row in api.overdue_rows(conn, "2026-06-01") if row["open_cents"]], [])
