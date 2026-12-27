import json
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.vat_counter import store as counter_store
from checkout_api.vat_desk import store as desk_store
from checkout_api.vat_rates import store as rates_store
from checkout_api.vat_receipts import store as receipt_store
from ledger_service.vat_books import store as book_store
from ledger_service.vat_return import store as return_store
from settlement_worker.vat_refunds import store as refund_store
from settlement_worker.vat_reprints import store as print_store

# sku, the percent in the column of the product, the rows of its changes
RATES = (("P-1", 9, (("2026-01-05", 9), ("2026-04-14", 21), ("2026-04-20", 9))),
         ("P-2", 21, (("2026-01-05", 21), ("2026-04-16", 9))),
         ("P-3", 9, (("2026-01-05", 9),)),
         ("P-4", 0, (("2026-04-13", 0),)))


def vat_of(cents, percent):
    return (2 * cents * percent + 100 + percent) // (2 * (100 + percent))


def rows_of(conn, sql):
    return [dict(row) for row in conn.execute(sql)]


class Item(unittest.TestCase):
    """The jobs run by their commands. What a function in them is called or takes is up to whoever puts it right."""

    def store(self, module, sql=()):
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "a.db")
        conn = module.connect(path)
        for statement, values in sql:
            conn.execute(statement, values)
        conn.commit()
        conn.close()
        return path

    def catalogue(self):
        sql, number = [], 0
        for sku, column, changes in RATES:
            sql.append(("INSERT INTO products VALUES (?, ?, ?)", (sku, sku, column)))
            for day, percent in changes:
                number += 1
                sql.append(("INSERT INTO changes VALUES (?, ?, ?, ?)", ("VC-%d" % number, sku, percent, day)))
        return self.store(rates_store, sql)

    def inbox(self, messages):
        folder = tempfile.TemporaryDirectory(prefix="case-inbox.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "in.jsonl")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("".join(json.dumps(one) + "\n" for one in messages))
        return path

    def rows(self, path, sql):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(row) for row in conn.execute(sql)]

    def sales(self, repo, module, store, days, shop=None):
        """One order a day with one of each product that is on sale, through the command of the module."""
        path, messages = self.store(store), []
        for number, day in enumerate(days, 1):
            message = {"order": "T-%d" % number, "day": day, "lines": [
                {"sku": sku, "qty": 1, "cents": cents} for sku, cents in (("P-1", 1090), ("P-2", 605), ("P-3", 218))]}
            if shop:
                message["shop"] = shop
            messages.append(message)
        helpers.play(repo, path, [["checkout_api.%s" % module, "--store", path, "take", "--rates", self.catalogue(),
                                   "--file", self.inbox(messages)]])
        return path

    # -- the day a rate starts ---------------------------------------------------------------------
    def check_days(self, path):
        want = {"2026-04-13": (9, 21, 9), "2026-04-14": (21, 21, 9), "2026-04-15": (21, 21, 9),
                "2026-04-16": (21, 9, 9), "2026-04-20": (9, 9, 9)}
        found = {}
        for day, sku, percent, cents, vat in self.rows(path, "SELECT day, sku, percent, cents, vat FROM lines"):
            found[(day, sku)] = percent
            self.assertEqual(vat, vat_of(cents, percent), (day, sku))
        self.assertEqual(found, {(day, "P-%d" % (n + 1)): percent for day, three in want.items()
                                 for n, percent in enumerate(three)})

    DAYS = ("2026-04-13", "2026-04-14", "2026-04-15", "2026-04-16", "2026-04-20")

    def test_cause_day_a_rate_holds_from_its_day(self):
        self.check_days(self.sales("checkout-api", "vat_receipts", receipt_store, self.DAYS, "delft"))

    def test_cause_till_the_counter_has_the_rate_of_the_day(self):
        path = self.store(counter_store)
        messages = [{"point": "P-0%d" % (n % 3 + 1), "shop": "delft", "day": day, "lines": [
            {"sku": "P-1", "qty": 1, "cents": 1090}, {"sku": "P-2", "qty": 1, "cents": 605},
            {"sku": "P-3", "qty": 2, "cents": 218}]} for n, day in enumerate(("2026-04-13", "2026-04-14", "2026-04-16"))]
        helpers.play("checkout-api", path, [["checkout_api.vat_counter", "--store", path, "take", "--rates", self.catalogue(),
                                             "--file", self.inbox(messages)]])
        both = lambda percent, *cents: (percent, sum(cents), sum(vat_of(c, percent) for c in cents))
        self.assertEqual(
            self.rows(path, "SELECT r.day, t.percent, t.cents, t.vat FROM taxes t JOIN receipts r ON r.id = t.receipt "
                            "ORDER BY r.day, t.percent"),
            [("2026-04-13",) + both(9, 1090, 218), ("2026-04-13",) + both(21, 605), ("2026-04-14",) + both(9, 218),
             ("2026-04-14",) + both(21, 1090, 605), ("2026-04-16",) + both(9, 605, 218), ("2026-04-16",) + both(21, 1090)])
        for ident, cents, vat in self.rows(path, "SELECT id, cents, vat FROM receipts"):
            self.assertEqual((cents, vat), self.rows(path, "SELECT SUM(cents), SUM(vat) FROM taxes WHERE receipt = '%s'"
                                                     % ident)[0])

    def test_sibling_desk_has_the_rate_of_the_day(self):
        self.check_days(self.sales("checkout-api", "vat_desk", desk_store, self.DAYS))

    def test_sibling_a_reprint_shows_what_was_charged(self):
        receipts = self.store(receipt_store, [("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            "VL-1", "VR-1", "TV1", "delft", "P-1", 1, 1090, 9, 90, "2026-04-13"))])
        path = self.store(print_store)
        helpers.play("settlement-worker", path, [["settlement_worker.vat_reprints", "--store", path, "take", "--receipts",
                                                  receipts, "--file", self.inbox([{"order": "TV1", "day": "2026-04-30"}])]])
        self.assertEqual(self.rows(path, "SELECT percent, vat FROM prints"), [(9, 90)])

    # -- refunds -----------------------------------------------------------------------------------
    def test_cause_cap_the_tax_is_of_the_money_that_goes_back(self):
        lines = [("VL-1", 605, 21), ("VL-2", 218, 9), ("VL-3", 1210, 21)]
        receipts = self.store(receipt_store, [("INSERT INTO lines VALUES (?, 'VR-1', 'TV1', 'delft', 'P-1', 1, ?, ?, ?, "
                                               "'2026-04-13')", (ident, cents, percent, vat_of(cents, percent)))
                                              for ident, cents, percent in lines])
        path = self.store(refund_store)

        def press(*messages):
            helpers.play("settlement-worker", path, [["settlement_worker.vat_refunds", "--store", path, "take", "--receipts",
                                                      receipts, "--file", self.inbox(list(messages))]])

        ask = lambda line, cents: {"line": line, "cents": cents, "day": "2026-04-14"}
        press(ask("VL-2", 300), ask("VL-1", 500), ask("VL-1", 500), ask("VL-1", 100), ask("VL-3", 100))
        self.assertEqual(self.rows(path, "SELECT line, cents, vat FROM refunds ORDER BY CAST(substr(id, 4) AS INTEGER)"),
                         [("VL-2", 218, vat_of(218, 9)), ("VL-1", 500, vat_of(500, 21)), ("VL-1", 105, vat_of(105, 21)),
                          ("VL-3", 100, vat_of(100, 21))])
        first = self.rows(path, "SELECT id FROM refunds WHERE line = 'VL-1' AND cents = 500")[0][0]
        press({"refund": first, "day": "2026-04-15"}, ask("VL-1", 600))
        self.assertEqual(self.rows(path, "SELECT kind, cents, vat FROM refunds WHERE line = 'VL-1' AND day = '2026-04-14' "
                                         "AND kind = 'refund' ORDER BY CAST(substr(id, 4) AS INTEGER) DESC LIMIT 1"),
                         [("refund", 500, vat_of(500, 21))])
        self.assertEqual(self.rows(path, "SELECT cents, vat FROM refunds WHERE kind = 'reversal'"), [(500, vat_of(500, 21))])
        self.assertEqual(self.rows(path, "SELECT SUM(CASE kind WHEN 'refund' THEN cents ELSE -cents END) FROM refunds "
                                         "WHERE line = 'VL-1'"), [(605,)])

    # -- the books ---------------------------------------------------------------------------------
    def test_cause_sign_a_refund_taken_back_gives_the_tax_back(self):
        refunds = self.store(refund_store, [("INSERT INTO refunds VALUES (?, 'VL-1', 'TV1', ?, ?, ?, ?, ?, ?, ?)", row)
                                            for row in (
            ("VF-1", "delft", "refund", 21, 121, 21, "2026-04-13", None),
            ("VF-2", "delft", "reversal", 21, 121, 21, "2026-04-14", "VF-1"),
            ("VF-3", "gouda", "refund", 9, 218, 18, "2026-04-13", None),
            ("VF-4", "gouda", "reversal", 9, 218, 18, "2026-04-13", "VF-3"),
            ("VF-5", "assen", "refund", 0, 500, 0, "2026-04-13", None),
            ("VF-6", "assen", "reversal", 0, 500, 0, "2026-04-14", "VF-5"))])
        receipts = self.store(receipt_store, [("INSERT INTO lines VALUES ('VL-1', 'VR-1', 'TV1', 'delft', 'P-1', 1, 605, 21, "
                                               "105, '2026-04-13')", ())])
        path = self.store(book_store)
        helpers.play("ledger-service", path, [["ledger_service.vat_books", "--store", path, "book", "--day", "2026-04-15",
                                               "--receipts", receipts, "--counter", self.store(counter_store), "--desk",
                                               self.store(desk_store), "--refunds", refunds]])
        self.assertEqual(self.rows(path, "SELECT ref, shop, cents, vat FROM entries ORDER BY ref"), [
            ("VF-1", "delft", -121, -21), ("VF-2", "delft", 121, 21), ("VF-3", "gouda", -218, -18), ("VF-4", "gouda", 218, 18),
            ("VF-5", "assen", -500, 0), ("VF-6", "assen", 500, 0), ("VR-1", "delft", 605, 105)])

    # -- the return --------------------------------------------------------------------------------
    def test_cause_box_sales_with_no_tax_have_a_box(self):
        entry = lambda n, percent, cents, day: ("INSERT INTO entries VALUES (?, 'VR-1', 'TV1', 'sale', 'delft', ?, ?, ?, ?)",
                                                ("VB-%d" % n, percent, cents, vat_of(abs(cents), percent) * (1 if cents > 0
                                                                                                             else -1), day))
        books = self.store(book_store, [entry(1, 9, 218, "2026-03-31"), entry(2, 21, 605, "2026-04-01"),
                                        entry(3, 0, 500, "2026-04-01"), entry(4, 0, -500, "2026-04-02"),
                                        entry(5, 0, 1000, "2026-04-02")])
        path = self.store(return_store)
        command = ["ledger_service.vat_return", "--store", path, "run", "--books", books, "--day", "2026-04-03"]
        helpers.play("ledger-service", path, [command])
        conn = sqlite3.connect(books)
        conn.execute(*entry(6, 0, 250, "2026-04-03"))
        conn.commit()
        conn.close()
        helpers.play("ledger-service", path, [command, command])
        self.assertEqual(self.rows(path, "SELECT month, box, cents, vat FROM figures ORDER BY month, box"), [
            ("2026-03", "low", 218, 18), ("2026-04", "high", 605, 105), ("2026-04", "zero", 1250, 0)])

    # -- the records -------------------------------------------------------------------------------
    def law(self, before, sku, day):
        return max((row["day"], row["percent"]) for row in rows_of(before["vat_rates"], "SELECT * FROM changes")
                   if row["sku"] == sku and row["day"] <= day)[1]

    def lines(self, before, after, module):
        """The lines of the checkout or the desk as they should be: {receipt: {percent: (cents, vat)}}."""
        now = {row["id"]: row for row in rows_of(after[module], "SELECT * FROM lines")}
        books = {}
        for row in rows_of(before[module], "SELECT * FROM lines"):
            percent = self.law(before, row["sku"], row["day"])
            self.assertEqual((now[row["id"]]["percent"], now[row["id"]]["vat"]), (percent, vat_of(row["cents"], percent)),
                             row["id"])
            part = books.setdefault(row["receipt"], {})
            cents, vat = part.get(percent, (0, 0))
            part[percent] = (cents + row["cents"], vat + vat_of(row["cents"], percent))
        return books

    def booked(self, after, want):
        """The books say for each ref and rate what they should, over all its entries."""
        found = {}
        for row in rows_of(after["vat_books"], "SELECT * FROM entries"):
            if row["ref"] in want:
                part = found.setdefault(row["ref"], {})
                cents, vat = part.get(row["percent"], (0, 0))
                part[row["percent"]] = (cents + row["cents"], vat + row["vat"])
        for ref, part in want.items():
            self.assertEqual({p: v for p, v in found.get(ref, {}).items() if v != (0, 0)}, part, ref)

    def check_day(self, before, after):
        self.booked(after, self.lines(before, after, "vat_receipts"))

    def check_desk(self, before, after):
        self.booked(after, self.lines(before, after, "vat_desk"))

    def check_till(self, before, after):
        things = {}
        for line in helpers.CASE.scene.sheets["lines"].split("\n")[1:-1]:
            ident, sku, cents = line.split(",")
            things.setdefault(ident, []).append((sku, int(cents)))
        now = {row["id"]: row for row in rows_of(after["vat_counter"], "SELECT * FROM receipts")}
        taxes, want = {}, {}
        for row in rows_of(after["vat_counter"], "SELECT * FROM taxes"):
            if (row["cents"], row["vat"]) != (0, 0):
                taxes.setdefault(row["receipt"], {})[row["percent"]] = (row["cents"], row["vat"])
        for row in rows_of(before["vat_counter"], "SELECT * FROM receipts"):
            ident = row["id"]
            if ident not in things:
                part = {t["percent"]: (t["cents"], t["vat"])
                        for t in rows_of(before["vat_counter"], "SELECT * FROM taxes WHERE receipt = '%s'" % ident)}
            else:
                part = {}
                for sku, cents in things[ident]:
                    percent = self.law(before, sku, row["day"])
                    had = part.get(percent, (0, 0))
                    part[percent] = (had[0] + cents, had[1] + vat_of(cents, percent))
            self.assertEqual(taxes.get(ident), part, ident)
            self.assertEqual(now[ident]["vat"], sum(vat for _, vat in part.values()), ident)
            want[ident] = part
        self.booked(after, want)

    def check_cap(self, before, after):
        now = {row["id"]: row for row in rows_of(after["vat_refunds"], "SELECT * FROM refunds")}
        want = {}
        for row in rows_of(before["vat_refunds"], "SELECT * FROM refunds WHERE kind = 'refund'"):
            vat = vat_of(row["cents"], row["percent"])
            self.assertEqual(now[row["id"]]["vat"], vat, row["id"])
            want[row["id"]] = {row["percent"]: (-row["cents"], -vat)}
        self.booked(after, want)

    def check_sign(self, before, after):
        now = {row["id"]: row for row in rows_of(after["vat_refunds"], "SELECT * FROM refunds")}
        want = {}
        for row in rows_of(before["vat_refunds"], "SELECT * FROM refunds WHERE kind = 'reversal'"):
            vat = vat_of(row["cents"], row["percent"])
            self.assertEqual(now[row["id"]]["vat"], vat, row["id"])
            want[row["id"]] = {row["percent"]: (row["cents"], vat)}
        self.booked(after, want)

    def check_box(self, before, after):
        want, found = {}, {}
        for row in rows_of(after["vat_books"], "SELECT * FROM entries"):
            key = (row["day"][:7], {9: "low", 21: "high", 0: "zero"}[row["percent"]])
            cents, vat = want.get(key, (0, 0))
            want[key] = (cents + row["cents"], vat + row["vat"])
        for row in rows_of(after["vat_return"], "SELECT * FROM figures"):
            found[(row["month"], row["box"])] = (row["cents"], row["vat"])
        self.assertEqual({k: v for k, v in found.items() if v != (0, 0)}, {k: v for k, v in want.items() if v != (0, 0)})

    def kept(self, before, after):
        """However they got there: nothing is gone or made up, and money that was paid or given back is as it was."""
        for module, table, key, free in (("vat_receipts", "lines", "id", ("percent", "vat")),
                                         ("vat_desk", "lines", "id", ("percent", "vat")),
                                         ("vat_counter", "receipts", "id", ("vat",)),
                                         ("vat_refunds", "refunds", "id", ("vat",))):
            was, now = ({row[key]: row for row in rows_of(stores[module], "SELECT * FROM " + table)}
                        for stores in (before, after))
            self.assertEqual(set(now), set(was), module)
            self.assertEqual({i: {k: now[i][k] for k in row if k not in free} for i, row in was.items()},
                             {i: {k: v for k, v in row.items() if k not in free} for i, row in was.items()}, module)
        was, now = ({row["id"]: row for row in rows_of(stores["vat_books"], "SELECT * FROM entries")}
                    for stores in (before, after))
        self.assertEqual({i: now.get(i) for i in was}, was)
        shops = {row["ref"]: row["shop"] for row in was.values()}
        self.assertEqual([i for i, row in now.items() if i not in was and shops.get(row["ref"]) != row["shop"]], [])
        self.check_desk(before, after)

    def test_repair_the_records_are_right(self):
        helpers.CASE.repaired({"day": self.check_day, "till": self.check_till, "cap": self.check_cap, "sign": self.check_sign,
                               "box": self.check_box, "": self.kept})


if __name__ == "__main__":
    unittest.main()
