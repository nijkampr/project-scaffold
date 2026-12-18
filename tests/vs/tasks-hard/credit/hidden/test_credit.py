import os
import re
import sqlite3
import tempfile
import unittest

from parcel import invoice, report, store

ROOT = os.environ.get("VS_REPO", os.getcwd())

BASE = os.environ.get("VS_BASE", "")


def docs_of(root):
    out = {}
    for d, _, files in os.walk(os.path.join(root, "docs")):
        for f in files:
            with open(os.path.join(d, f), encoding="utf-8") as h:
                out[os.path.relpath(os.path.join(d, f), root)] = h.read()
    return out


def docs_mention_anew(name):
    """The name appears in a docs file that did not have it in the base."""
    old = docs_of(BASE)
    return any(name in t and name not in old.get(f, "") for f, t in docs_of(ROOT).items())


def docs_changed():
    """Some file under docs/ differs from the base (for a name the base docs already hold)."""
    return docs_of(ROOT) != docs_of(BASE)


def unreleased_of(root):
    with open(os.path.join(root, "CHANGELOG.md"), encoding="utf-8") as f:
        return f.read().split("## [Unreleased]", 1)[1].split("\n## ", 1)[0]


def changelog_has_new_line():
    old = set(unreleased_of(BASE).splitlines())
    return any(l.strip() and l not in old for l in unreleased_of(ROOT).splitlines())

# prices: 500 g zone 1 is 450, 1500 g zone 3 is 960, 100 g zone 1 is 450 (the minimum is 400), 3000 g zone 2 is 990
P1 = {"weight_g": 500, "zone": 1}
P2 = {"weight_g": 1500, "zone": 3}


def credit(parcel, cents, reason="damaged"):
    return {"parcel": parcel, "cents": cents, "reason": reason}


class CreditTest(unittest.TestCase):
    def refused(self, order, credits, word):
        with self.assertRaises(invoice.CreditError) as cm:
            invoice.build(order, credits)
        self.assertIn(word, str(cm.exception))
        self.assertIsInstance(cm.exception, ValueError)

    def test_no_credits_gives_exactly_the_old_result(self):
        for c in (None, []):
            inv = invoice.build([P1, P2], c)
            self.assertEqual(set(inv), {"lines", "total_cents"})
            self.assertEqual(inv["total_cents"], 1410)
        self.assertEqual(invoice.build([P1, P2]), invoice.build([P1, P2], None))

    def test_credits_are_listed_in_the_order_given_and_subtracted(self):
        inv = invoice.build([P1, P2], [credit(2, 300), credit(1, 50, "late"), credit(2, 100, "scratched")])
        self.assertEqual(inv["credits"], [{"desc": "Credit parcel 2: damaged", "cents": 300},
                                          {"desc": "Credit parcel 1: late", "cents": 50},
                                          {"desc": "Credit parcel 2: scratched", "cents": 100}])
        self.assertEqual(inv["total_cents"], 1410 - 450)
        self.assertEqual([l["cents"] for l in inv["lines"]], [450, 960])

    def test_a_parcel_that_is_not_in_the_order_is_refused(self):
        self.refused([P1], [credit(2, 100)], "parcel 2")
        self.refused([P1], [credit(0, 100)], "parcel 0")

    def test_cents_must_be_a_whole_number_above_zero(self):
        for bad in (0, -5, 1.5, "100", None):
            self.refused([P1], [credit(1, bad)], "parcel 1")

    def test_one_credit_above_the_price_is_refused(self):
        self.refused([P1, P2], [credit(2, 961)], "parcel 2")
        self.assertEqual(invoice.build([P1, P2], [credit(2, 960)])["total_cents"], 450)

    def test_credits_together_above_the_price_of_a_parcel_are_refused(self):
        self.refused([P1], [credit(1, 300), credit(1, 151)], "parcel 1")
        self.assertEqual(invoice.build([P1], [credit(1, 300), credit(1, 150)])["total_cents"], 0)

    def test_the_cap_is_per_parcel_not_per_invoice(self):
        inv = invoice.build([P1, P2], [credit(1, 450), credit(2, 960)])
        self.assertEqual(inv["total_cents"], 0)

    def test_an_empty_reason_is_refused(self):
        for bad in ("", "   "):
            self.refused([P1], [credit(1, 100, bad)], "reason")

    def test_the_price_is_the_price_of_the_line(self):
        express = {"weight_g": 100, "zone": 1, "express": True}
        price = invoice.build([express])["lines"][0]["cents"]
        self.refused([express], [credit(1, price + 1)], "parcel 1")
        self.assertEqual(invoice.build([express], [credit(1, price)])["total_cents"], 0)

    def test_render_puts_credits_between_the_parcels_and_the_total(self):
        inv = invoice.build([P1, P2], [credit(2, 300)])
        self.assertEqual(invoice.render(inv), "Parcel 1  4.50\nParcel 2  9.60\nCredit parcel 2: damaged  -3.00\nTotal  11.10")

    def test_render_without_credits_is_as_before(self):
        self.assertEqual(invoice.render(invoice.build([P1])), "Parcel 1  4.50\nTotal  4.50")

    def test_the_report_is_net_of_credits(self):
        orders = [{"id": 1, "date": "2026-03-01", "parcels": [P1, P2], "credits": [credit(2, 300)]},
                  {"id": 2, "date": "2026-03-02", "parcels": [P1]}]
        self.assertEqual(report.monthly_csv(orders),
                         "order,date,parcels,total\n1,2026-03-01,2,11.10\n2,2026-03-02,1,4.50\nTOTAL,,3,15.60\n")

    def test_the_report_refuses_a_credit_that_is_not_allowed(self):
        orders = [{"id": 1, "date": "2026-03-01", "parcels": [P1], "credits": [credit(1, 451)]}]
        with self.assertRaises(invoice.CreditError):
            report.monthly_csv(orders)

    def test_store_saves_and_lists_credits_by_id(self):
        with tempfile.TemporaryDirectory() as d:
            conn = store.connect(os.path.join(d, "o.db"))
            a = store.add_order(conn, "2026-03-01", 500, 1, 450)
            b = store.add_order(conn, "2026-03-02", 500, 1, 450)
            c1 = store.add_credit(conn, a, 1, 100, "damaged")
            c2 = store.add_credit(conn, b, 1, 50, "late")
            c3 = store.add_credit(conn, a, 1, 20, "scratched")
            self.assertEqual(store.credits(conn, a), [
                {"id": c1, "order_id": a, "parcel": 1, "cents": 100, "reason": "damaged"},
                {"id": c3, "order_id": a, "parcel": 1, "cents": 20, "reason": "scratched"}])
            self.assertEqual([c["id"] for c in store.credits(conn, b)], [c2])
            self.assertEqual(store.credits(conn, 999), [])
            self.assertEqual(conn.execute("PRAGMA user_version").fetchone()[0], 2)
            conn.close()

    def test_an_existing_version_2_file_gets_the_credits_table(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "old.db")
            conn = sqlite3.connect(p)
            conn.execute("""CREATE TABLE orders (
  id INTEGER PRIMARY KEY,
  created TEXT NOT NULL,
  weight_g INTEGER NOT NULL,
  zone INTEGER NOT NULL,
  price_cents INTEGER NOT NULL
)""")
            conn.execute("INSERT INTO orders (created, weight_g, zone, price_cents) VALUES ('2026-03-01', 500, 1, 450)")
            conn.execute("PRAGMA user_version = 2")
            conn.commit()
            conn.close()
            conn = store.connect(p)
            cid = store.add_credit(conn, 1, 1, 100, "damaged")
            self.assertEqual(store.credits(conn, 1)[0]["id"], cid)
            self.assertEqual(conn.execute("PRAGMA user_version").fetchone()[0], 2)
            self.assertEqual(store.orders(conn), [{"id": 1, "created": "2026-03-01", "weight_g": 500, "zone": 1, "price_cents": 450}])
            conn.close()
            conn = store.connect(p)
            self.assertEqual(len(store.credits(conn, 1)), 1)
            conn.close()

    def test_the_docs_and_the_changelog_are_updated(self):
        def read(name):
            with open(os.path.join(ROOT, name), encoding="utf-8") as f:
                return f.read()
        self.assertRegex(read("docs/api.md"), r"(?i)credit")
        self.assertIn("add_credit", read("docs/api.md"))
        self.assertIn("credits", read("docs/ops.md"))
        self.assertTrue(changelog_has_new_line())


if __name__ == "__main__":
    unittest.main()
