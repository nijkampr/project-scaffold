import os
import re
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.bill_orders import store as order_store
from ledger_service.bill_books import store as book_store
from ledger_service.bill_rebates import store as rebate_store
from settlement_worker.bill_cards import store as card_store
from settlement_worker.bill_invoices import store as invoice_store
from settlement_worker.bill_payments import store as payment_store


class Item(unittest.TestCase):
    """The jobs run as they are run at night, by their command. What a function in them is called or takes is up to whoever
    puts it right."""

    def store(self, module):
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "a.db")
        module.connect(path).close()
        return path

    def rows(self, path, sql):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(row) for row in conn.execute(sql)]

    def play(self, repo, module, command, path, nights):
        """nights: [(day, [(SQL, values) of what came in before it]), ...]."""
        steps = []
        for day, came in nights:
            steps += [came, ["%s.%s" % (repo.replace("-", "_"), module), "--store", path, command, "--day", day]]
        helpers.play(repo, path, steps)

    def test_cause_price_the_one_agreed_for_the_day_of_delivery(self):
        path = self.store(order_store)
        came = [("INSERT INTO agreements VALUES (?, ?, ?, ?, ?, ?)", row) for row in (
            ("AG-1", "BA-1", "coffee", 1000, "2026-04-01", "2026-03-01"),
            ("AG-2", "BA-1", "coffee", 1100, "2026-04-14", "2026-04-10"),
            ("AG-3", "BA-2", "coffee", 900, "2026-04-01", "2026-03-01"),
            ("AG-4", "BA-1", "eggs", 400, "2026-04-05", "2026-04-01"),
            ("AG-5", "BA-1", "eggs", 380, "2026-04-02", "2026-04-12"),
            ("AG-6", "BA-2", "eggs", 410, "2026-04-05", "2026-04-02"),
            ("AG-7", "BA-2", "eggs", 430, "2026-04-05", "2026-04-11"),
            ("AG-8", "BA-2", "coffee", 950, "2026-04-20", "2026-04-11"))]
        wanted = (("BL-1", "BA-1", "coffee", "2026-04-13", 1000), ("BL-2", "BA-1", "coffee", "2026-04-14", 1100),
                  ("BL-3", "BA-2", "coffee", "2026-04-14", 900), ("BL-4", "BA-1", "eggs", "2026-04-13", 400),
                  ("BL-5", "BA-2", "eggs", "2026-04-13", 430))
        came += [("INSERT INTO lines VALUES (?, 'TB1', ?, ?, 2, 'goods', ?, 'ordered', NULL)", row[:4]) for row in wanted]
        self.play("checkout-api", "bill_orders", "price", path, [("2026-04-13", came), ("2026-04-14", [])])
        self.assertEqual(self.rows(path, "SELECT id, cents_each FROM lines ORDER BY id"), [(x[0], x[4]) for x in wanted])

    def test_cause_period_every_delivery_is_invoiced_once(self):
        path = self.store(invoice_store)
        came = [("INSERT INTO accounts VALUES (?, ?)", row) for row in (("BA-1", 10), ("BA-2", 20), ("BA-3", 15), ("BA-4", 15))]
        came += [("INSERT INTO invoices VALUES (?, ?, ?, ?, ?, 600, ?)", row) for row in (
            ("INV-1", "BA-1", "month", "2026-02-20", "2026-03-20", "2026-03-20"),
            ("INV-2", "BA-2", "month", "2026-02-10", "2026-03-10", "2026-03-10"),
            ("INV-3", "BA-4", "month", "2026-02-15", "2026-03-15", "2026-03-15"),
            ("INV-4", "BA-4", "event", "2026-04-04", "2026-04-05", "2026-04-05"))]
        lines = (("BL-1", "BA-1", "2026-03-19", "goods"), ("BL-2", "BA-1", "2026-03-20", "goods"),
                 ("BL-3", "BA-1", "2026-04-09", "goods"), ("BL-4", "BA-2", "2026-03-10", "goods"),
                 ("BL-5", "BA-2", "2026-04-19", "goods"), ("BL-6", "BA-3", "2026-02-01", "goods"),
                 ("BL-7", "BA-3", "2026-03-20", "goods"), ("BL-8", "BA-4", "2026-03-20", "goods"),
                 ("BL-9", "BA-4", "2026-04-04", "event"))
        came += [("INSERT INTO lines VALUES (?, 'TB1', ?, 'coffee', 1, 300, ?, ?)", row) for row in lines]
        came += [("INSERT INTO invoice_lines VALUES (?, ?, 300)", row) for row in (("INV-1", "BL-1"), ("INV-4", "BL-9"))]
        self.play("settlement-worker", "bill_invoices", "run", path,
                  [("2026-04-10", came), ("2026-04-15", []), ("2026-04-20", [])])
        self.assertEqual(self.rows(path, "SELECT i.account, l.line FROM invoice_lines l JOIN invoices i ON i.id = l.invoice "
                                         "WHERE i.id NOT IN ('INV-1', 'INV-4') ORDER BY l.line"),
                         [("BA-1", "BL-2"), ("BA-1", "BL-3"), ("BA-2", "BL-4"), ("BA-2", "BL-5"), ("BA-3", "BL-7"),
                          ("BA-4", "BL-8")])

    def bank(self, items, files):
        """items: (invoice, cents). files: (day, name, [(ref, cents, text)]). Returns {invoice: cents that are on it}."""
        path = self.store(payment_store)
        sent = [("INSERT INTO open_items VALUES (?, 'BA-1', ?, '2026-04-01')", row) for row in items]
        nights = [(day, sent * (not index) + [("INSERT INTO inbox VALUES (?, ?, ?, 'BA-1', ?, ?, ?)",
                                              (name, line, ref, cents, text, day))
                                             for line, (ref, cents, text) in enumerate(rows, 1)])
                  for index, (day, name, rows) in enumerate(files)]
        self.play("settlement-worker", "bill_payments", "take", path, nights)
        return dict(self.rows(path, "SELECT invoice, SUM(cents) FROM allocations GROUP BY invoice HAVING SUM(cents) != 0"))

    def test_cause_twice_a_transfer_is_taken_once(self):
        noon = [("TR1", 500, "INV-1"), ("TR2", 300, "INV-2"), ("", 200, "INV-3")]
        self.assertEqual(self.bank([("INV-1", 500), ("INV-2", 600), ("INV-3", 400), ("INV-4", 700)], [
            ("2026-04-10", "mt-1", noon),
            ("2026-04-10", "mt-2", [("TR1", 500, "INV-1"), ("TR3", 300, "INV-2"), ("", 200, "INV-3")]),
            ("2026-04-11", "mt-3", [("TR2", 300, "INV-2"), ("TR4", 700, "INV-4")]),
            ("2026-04-12", "mt-1", noon)]), {"INV-1": 500, "INV-2": 600, "INV-3": 400, "INV-4": 700})

    def test_cause_several_each_invoice_it_names_gets_its_part(self):
        items = [("INV-1", 500), ("INV-2", 700), ("INV-3", 300), ("INV-4", 900), ("INV-5", 600), ("INV-6", 450)]
        self.assertEqual(self.bank(items, [
            ("2026-04-10", "mt-1", [("TR1", 1200, "INV-1 INV-2"), ("TR2", 1200, "betaling INV-3 en INV-4, dank"),
                                    ("TR3", 200, "INV-5")]),
            ("2026-04-11", "mt-2", [("TR4", 850, "INV-5, INV-6")])]), dict(items))

    def test_cause_books_every_invoice_is_in_them(self):
        path = self.store(book_store)
        came = lambda *rows: [("INSERT INTO incoming (invoice, account, cents, issued_on, replaces) VALUES (?, ?, ?, ?, ?)", row)
                              for row in rows]
        self.play("ledger-service", "bill_books", "book", path, [
            ("2026-04-10", came(("INV-1", "BA-1", 500, "2026-04-10", None), ("INV-3", "BA-2", 600, "2026-04-10", None))),
            ("2026-04-12", came(("INV-2", "BA-1", 200, "2026-04-12", None))),
            ("2026-04-13", came(("INV-4", "BA-2", 650, "2026-04-13", "INV-3"), ("INV-5", "BA-1", 250, "2026-04-13", "INV-2"))),
            ("2026-04-14", [])])
        self.assertEqual(self.rows(path, "SELECT ref, SUM(cents) FROM entries GROUP BY ref HAVING SUM(cents) != 0 ORDER BY ref"),
                         [("INV-1", 500), ("INV-4", 650), ("INV-5", 250)])

    def test_sibling_a_card_payment_is_taken_once(self):
        path = self.store(card_store)
        noon = [("PP1", "INV-1", 500), ("PP2", "INV-2", 300)]
        files = (("2026-04-10", "cp-1", noon), ("2026-04-10", "cp-2", [("PP3", "INV-2", 300)] + noon),
                 ("2026-04-11", "cp-3", [("PP4", "INV-3", 100)]), ("2026-04-12", "cp-1", noon))
        self.play("settlement-worker", "bill_cards", "take", path, [(day, [
            ("INSERT INTO card_inbox VALUES (?, ?, ?, ?, ?, ?)", (name, line, ref, invoice, cents, day))
            for line, (ref, invoice, cents) in enumerate(rows, 1)]) for day, name, rows in files])
        self.assertEqual(self.rows(path, "SELECT invoice, SUM(cents) FROM receipts GROUP BY invoice ORDER BY invoice"),
                         [("INV-1", 500), ("INV-2", 600), ("INV-3", 100)])

    def test_sibling_a_rebate_is_over_one_calendar_month(self):
        path = self.store(rebate_store)
        came = [("INSERT INTO rebates VALUES ('BA-1', '2026-01', 70000, 1400)", ())]
        came += [("INSERT INTO deliveries VALUES (?, 'BA-1', ?, ?)", row) for row in (
            ("BL-1", 90000, "2026-02-10"), ("BL-2", 40000, "2026-03-01"), ("BL-3", 20000, "2026-03-31"),
            ("BL-4", 30000, "2026-04-01"))]
        self.play("ledger-service", "bill_rebates", "run", path, [("2026-04-01", came)])
        self.assertEqual(self.rows(path, "SELECT month, turnover FROM rebates ORDER BY month"),
                         [("2026-01", 70000), ("2026-03", 60000)])

    def test_repair_of_the_invoices_payments_and_books(self):
        helpers.CASE.repaired({
            "": self.check_kept,
            "price": lambda before, after: (self.check_prices(before, after), self.check_billed(before, after, True)),
            "period": lambda before, after: self.check_billed(before, after, False),
            "twice": lambda before, after: self.check_paid(before, after, True),
            "several": lambda before, after: (self.check_paid(before, after, False), self.check_fees(before, after)),
            "books": self.check_books})

    def table(self, conn, sql):
        return [dict(row) for row in conn.execute(sql)]

    def kept(self, before, after, module, table, keys, free=()):
        """The rows of a table that were there are there, and nothing in them has changed but what is in free. Returns
        ({key: row} of before, of now)."""
        rows = lambda stores: {tuple(row[k] for k in keys): row
                               for row in self.table(stores[module], "SELECT * FROM " + table)}
        was, now = rows(before), rows(after)
        for key, row in was.items():
            self.assertEqual({k: now[key][k] for k in row if k not in free}, {k: v for k, v in row.items() if k not in free},
                             (table, key))
        return was, now

    def check_kept(self, before, after):
        self.kept(before, after, "bill_invoices", "invoices", ("id",))
        self.kept(before, after, "bill_invoices", "invoice_lines", ("invoice", "line"))
        was, _ = self.kept(before, after, "bill_invoices", "adjustments", ("id",), ("invoice",))
        for row in was.values():
            if row["invoice"]:
                self.assertEqual(after["bill_invoices"].execute("SELECT invoice FROM adjustments WHERE id = ?",
                                                                (row["id"],)).fetchone()[0], row["invoice"], row["id"])
        self.kept(before, after, "bill_payments", "fee_credits", ("fee",))
        twice = {tuple(x) for x in before["bill_cards"].execute(
            "SELECT invoice, cents FROM receipts GROUP BY invoice, cents, day HAVING COUNT(*) > 1")}
        cards = lambda stores: {row["id"]: row for row in self.table(stores["bill_cards"], "SELECT * FROM receipts")}
        now = cards(after)
        for ident, row in cards(before).items():
            if (row["invoice"], row["cents"]) not in twice:
                self.assertEqual({k: now.get(ident, {}).get(k) for k in row}, row, ident)

    def agreed(self, before, line):
        """The agreement that holds for the day the line is delivered."""
        rows = before["bill_orders"].execute(
            "SELECT cents FROM agreements WHERE account = ? AND product = ? AND from_day <= ? ORDER BY from_day DESC, "
            "entered_on DESC, id DESC", (line["account"], line["product"], line["deliver_on"])).fetchone()
        return rows[0]

    def check_prices(self, before, after):
        was, now = self.kept(before, after, "bill_orders", "lines", ("id",), ("cents_each",))
        for key, line in was.items():
            if line["cents_each"] is not None and line["state"] == "ordered":
                self.assertEqual(now[key]["cents_each"], self.agreed(before, line), key)

    def check_billed(self, before, after, mispriced):
        """What a line has cost in the end, or will: once, at the agreed price. mispriced: the lines that had another price,
        or all the others."""
        was, inv = before["bill_invoices"], after["bill_invoices"]
        ordered = {row["id"]: row for row in self.table(before["bill_orders"], "SELECT * FROM lines")}
        upto = dict(tuple(r) for r in was.execute("SELECT account, MAX(upto_day) FROM invoices WHERE kind = 'month' "
                                                  "GROUP BY account"))
        invoiced, extra = {}, {}
        for line, cents in inv.execute("SELECT line, cents FROM invoice_lines"):
            invoiced[line] = invoiced.get(line, 0) + cents
        for line, cents in inv.execute("SELECT line, cents FROM adjustments WHERE line IS NOT NULL"):
            extra[line] = extra.get(line, 0) + cents
        now = {row["id"]: row for row in self.table(inv, "SELECT * FROM lines")}
        for row in self.table(was, "SELECT * FROM lines"):
            line = ordered[row["id"]]
            if (line["cents_each"] != self.agreed(before, line)) != mispriced:
                continue
            billed = invoiced.get(row["id"])
            if billed is None:
                to_come = row["kind"] == "event" or row["delivered_on"] >= upto.get(row["account"], "")
                billed = row["qty"] * now[row["id"]]["cents_each"] if to_come else 0
            self.assertEqual(billed + extra.get(row["id"], 0), row["qty"] * self.agreed(before, line), row["id"])
        old = {row["id"] for row in self.table(was, "SELECT id FROM adjustments")}
        for row in self.table(inv, "SELECT * FROM adjustments"):
            if row["id"] not in old:
                self.assertEqual(row["account"], ordered.get(row["line"], {}).get("account"), "whose is " + row["id"])

    def transfers(self, before):
        """(the payments as they were handed out, the ids of those that came a second time). The bank's references are in
        the log lines only."""
        refs = dict(line.split(",") for line in helpers.CASE.scene.sheets["refs"].split("\n")[1:] if line)
        rows = self.table(before["bill_payments"], "SELECT * FROM payments ORDER BY day, id")
        seen, again = {}, set()
        for row in rows:
            ref = refs.get(row["id"], "-")
            if ref != "-":
                if ref in seen:
                    again.add(row["id"])
                seen.setdefault(ref, []).append(row["id"])
        return rows, again, [ids for ids in seen.values() if len(ids) > 1]

    def right_paid(self, before):
        """{invoice: [(day, cents)]} as it should be."""
        rows, again, _ = self.transfers(before)
        left = dict(tuple(r) for r in before["bill_payments"].execute("SELECT invoice, cents FROM open_items"))
        found = {invoice: [] for invoice in left}
        for row in rows:
            rest = 0 if row["id"] in again else row["cents"]
            for invoice in re.findall(r"INV-\d+", row["text"]):
                part = min(left.get(invoice, 0), rest)
                if part:
                    left[invoice] -= part
                    rest -= part
                    found[invoice].append((row["day"], part))
        return found

    def check_paid(self, before, after, doubled):
        """What is on each invoice. doubled: those a second copy named, or all the others."""
        rows, again, groups = self.transfers(before)
        named = {name for row in rows if row["id"] in again for name in re.findall(r"INV-\d+", row["text"])}
        now = dict(tuple(r) for r in after["bill_payments"].execute("SELECT invoice, SUM(cents) FROM allocations "
                                                                   "GROUP BY invoice"))
        for invoice, parts in self.right_paid(before).items():
            if (invoice in named) == doubled:
                self.assertEqual(now.get(invoice, 0), sum(cents for _, cents in parts), invoice)
        _, payments = self.kept(before, after, "bill_payments", "payments", ("id",), ("state",))
        self.kept(before, after, "bill_payments", "allocations", ("id",))
        if not doubled:
            return
        for ids in groups:
            self.assertEqual(sum(payments[(ident,)]["state"] != "double" for ident in ids), 1, ids)
        copies = {ident for ids in groups for ident in ids}
        for key, row in payments.items():
            if key[0] not in copies:
                self.assertEqual(row["state"], "taken", key)
        for ident, cents in after["bill_payments"].execute("SELECT payment, SUM(cents) FROM allocations GROUP BY payment"):
            self.assertLessEqual(cents, 0 if payments[(ident,)]["state"] == "double" else payments[(ident,)]["cents"], ident)

    def check_fees(self, before, after):
        """A late fee for what was not paid when it was made, one for an invoice, and no other."""
        was, now = self.kept(before, after, "bill_payments", "fees", ("id",), ("state",))
        credit = dict(tuple(r) for r in after["bill_payments"].execute("SELECT fee, cents FROM fee_credits"))
        items = {r["invoice"]: r for r in self.table(before["bill_payments"], "SELECT * FROM open_items")}
        paid = self.right_paid(before)
        for key, row in now.items():
            item = items[row["invoice"]]
            unpaid = sum(cents for day, cents in paid[row["invoice"]] if day < row["day"]) < item["cents"]
            if key in was:
                self.assertEqual((0 if row["state"] == "withdrawn" else row["cents"]) - credit.get(row["id"], 0),
                                 row["cents"] if unpaid else 0, row["id"])
                if was[key]["state"] == "billed":
                    self.assertEqual(row["state"], "billed", row["id"])
            else:
                self.assertTrue(unpaid, "a new fee for what is paid: " + row["id"])
        invoices = [row["invoice"] for row in now.values()]
        self.assertEqual(len(invoices), len(set(invoices)), "two fees for one invoice")

    def check_books(self, before, after):
        came, _ = self.kept(before, after, "bill_books", "incoming", ("invoice",), ("booked",))
        self.kept(before, after, "bill_books", "entries", ("id",), ("ref", "cents", "day", "month"))
        booked = dict(tuple(r) for r in after["bill_books"].execute("SELECT ref, SUM(cents) FROM entries GROUP BY ref"))
        for (invoice,), row in came.items():
            total = booked.pop(invoice, 0)
            self.assertEqual(total, row["cents"], invoice)
        self.assertEqual({ref: cents for ref, cents in booked.items() if cents}, {}, "no such invoice")
