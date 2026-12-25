import json
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.takeback_door import store as door_store
from checkout_api.takeback_signal import store as signal_store
from ledger_service.takeback_books import store as book_store
from ledger_service.takeback_hall import store as hall_store
from ledger_service.takeback_stock import store as stock_store
from settlement_worker.takeback_claims import store as claim_store
from settlement_worker.takeback_refunds import store as refund_store

DAYS = ["2026-04-%02d" % day for day in range(13, 21)]
BAD = ("damaged", "faulty")


def share(cents, qty, pieces):
    return -(-cents * qty // (pieces or 1))


def vat_of(cents, percent):
    return (2 * cents * percent + 100 + percent) // (2 * (100 + percent))


def rows_of(conn, sql):
    return [dict(row) for row in conn.execute(sql)]


class Item(unittest.TestCase):
    """The jobs run by their commands. What a function in them is called or takes is up to whoever puts it right."""

    def store(self, module):
        """The path of an empty store."""
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "a.db")
        module.connect(path).close()
        return path

    def rows(self, path, sql):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(row) for row in conn.execute(sql)]

    def gateway(self, repo, module, path, files):
        """Hands the files of messages to the command of the module, one after the other."""
        folder = tempfile.TemporaryDirectory(prefix="case-inbox.")
        self.addCleanup(folder.cleanup)
        steps = []
        for number, messages in enumerate(files):
            inbox = os.path.join(folder.name, "%d.jsonl" % number)
            with open(inbox, "w", encoding="utf-8") as handle:
                handle.write("".join(json.dumps(one) + "\n" for one in messages))
            steps.append(["%s.%s" % (repo.replace("-", "_"), module), "--store", path, "take", "--file", inbox])
        helpers.play(repo, path, steps)

    def night(self, repo, module, command, path, nights):
        """nights: [(day, [(SQL, values) of what came in before it]), ...]."""
        steps = []
        for day, came in nights:
            steps += [came, ["%s.%s" % (repo.replace("-", "_"), module), "--store", path, command, "--day", day]]
        helpers.play(repo, path, steps)

    def sendings(self, key):
        """Files of messages: a press that comes again with a new number, at once and in a later file, the same count of
        another device, and the next press for the same thing."""
        def message(number, device, press):
            return {"msg": "XM-%d" % number, key: device, "press": press, "order": "OR2000001", "visit": "OR2000001",
                    "sku": "A-101", "qty": 1, "reason": "damaged", "carrier": "veldhof", "day": DAYS[0], "app": "4",
                    "kind": "new", "at": DAYS[0] + "T11:%02d:00Z" % number}
        return [[message(1, "H-01", 5), message(2, "H-01", 5), message(3, "H-02", 5)],
                [message(4, "H-01", 6), message(5, "H-01", 5)]]

    def test_cause_twice_a_press_that_is_sent_again(self):
        path = self.store(door_store)
        self.gateway("checkout-api", "takeback_door", path, self.sendings("handheld"))
        self.assertEqual(self.rows(path, "SELECT msg FROM handbacks WHERE state = 'taken' ORDER BY msg"),
                         [("XM-1",), ("XM-3",), ("XM-4",)])

    def test_cause_pieces_a_share_of_what_the_line_cost(self):
        path = self.store(refund_store)
        lines = [("OR1", "A-101", 240, 1), ("OR1", "M-201", 539, 6), ("OR2", "M-201", 539, 6), ("OR3", "M-201", 600, 6),
                 ("OR4", "M-204", 1055, 12), ("OS-1", "A-101", 250, None)]
        handed = [("OR1", "A-101", 2), ("OR1", "M-201", 1), ("OR2", "M-201", 6), ("OR3", "M-201", 2), ("OR4", "M-204", 5),
                  ("OS-1", "A-101", 2)]
        came = [("INSERT INTO lines VALUES (?, ?, ?, ?, ?)", row + (DAYS[0],)) for row in lines]
        came += [("INSERT INTO handbacks VALUES (?, ?, ?, ?, 'unwanted', ?, ?, 'taken')",
                  ("GB-%d" % n, order, sku, qty, DAYS[0], DAYS[0] + "T11:00:00Z"))
                 for n, (order, sku, qty) in enumerate(handed, 1)]
        self.night("settlement-worker", "takeback_refunds", "run", path, [(DAYS[1], came)])
        self.assertEqual(dict(self.rows(path, "SELECT handback, cents FROM refunds")),
                         {"GB-1": 480, "GB-2": 90, "GB-3": 539, "GB-4": 200, "GB-5": 440, "GB-6": 500})

    def test_cause_later_a_carrier_answers_for_what_is_shown_as_it_arrives(self):
        path = self.store(claim_store)
        # (reason, order, order of the visit, day delivered, day handed over)
        handed = [("damaged", "OR1", "OR1", 1, 1), ("damaged", "OR2", "OR2", 0, 1), ("damaged", "OR3", "OR9", 0, 1),
                  ("damaged", "OR4", "OR8", 0, 4), ("faulty", "OR5", "OR7", 0, 4), ("wrong", "OR6", "OR6", 1, 1)]
        came = [("INSERT INTO costs VALUES ('A-101', 'Molenhoek', 90)", ())]
        came += [("INSERT INTO handbacks VALUES (?, ?, ?, 'A-101', 2, ?, 'brandts', ?, ?, ?, 'taken')",
                  ("GB-%d" % n, order, visit, reason, DAYS[delivered], DAYS[day], DAYS[day] + "T11:00:00Z"))
                 for n, (reason, order, visit, delivered, day) in enumerate(handed, 1)]
        self.night("settlement-worker", "takeback_claims", "run", path, [(DAYS[5], came)])
        self.assertEqual(self.rows(path, "SELECT handback, name, cents FROM claims ORDER BY handback"),
                         [("GB-1", "brandts", 180), ("GB-2", "brandts", 180), ("GB-5", "Molenhoek", 180)])

    def test_cause_shelf_word_that_comes_after_the_sort(self):
        path = self.store(stock_store)
        # (scan, order, sku, number): all scanned on the first evening
        scans = [("HS-1", "OR1", "A-101", 2), ("HS-2", "OR2", "A-101", 1), ("HS-3", "OR3", "A-101", 1),
                 ("HS-4", "OR4", "A-101", 1), ("HS-5", "OR5", "A-101", 1), ("HS-6", "OR1", "A-102", 1),
                 ("HS-7", "OR6", "A-101", 1)]
        # the night before which the word of the driver is there: (order, sku, number, reason)
        words = {0: [("OR5", "A-101", 1, "damaged")], 1: [("OR2", "A-101", 1, "faulty"), ("OR3", "A-101", 1, "unwanted")],
                 4: [("OR1", "A-101", 2, "damaged")]}
        nights = []
        for index in range(7):
            came = [("INSERT INTO scans VALUES (?, ?, ?, ?, ?, ?)", row + (DAYS[0], DAYS[0] + "T20:00:00Z"))
                    for row in scans if index == 0]
            came += [("INSERT INTO reasons VALUES (?, ?, ?, ?, ?, ?, ?)",
                      ("GB-" + order, order, sku, qty, reason, DAYS[0], DAYS[index] + "T12:00:00Z"))
                     for order, sku, qty, reason in words.get(index, ())]
            nights.append((DAYS[index], came))
        self.night("ledger-service", "takeback_stock", "sort", path, nights[:1])
        first = self.piles(path)
        self.night("ledger-service", "takeback_stock", "sort", path, nights[1:])
        here, gone = lambda qty: (qty, 0), lambda qty: (0, qty)
        self.assertEqual((first.get("HS-4"), self.piles(path)), (here(1), {
            "HS-1": gone(2), "HS-2": gone(1), "HS-3": here(1), "HS-4": here(1), "HS-5": gone(1), "HS-6": here(1),
            "HS-7": here(1)}))

    def piles(self, path):
        """{scan: (number on the shelf, number in the bin)}"""
        return {scan: (shelf, gone) for scan, shelf, gone in self.rows(
            path, "SELECT scan, SUM(CASE kind WHEN 'restock' THEN qty ELSE 0 END), "
                  "SUM(CASE kind WHEN 'writeoff' THEN qty ELSE 0 END) FROM moves GROUP BY scan")}

    def test_cause_vat_at_the_rate_of_the_thing(self):
        path = self.store(book_store)
        came = [("INSERT INTO products VALUES (?, 'x', ?)", row) for row in (("A-102", 9), ("H-301", 21))]
        came += [("INSERT INTO orders VALUES (?, ?)", row) for row in (("OR1", "delft"), ("OR2", "breda"))]
        came += [("INSERT INTO incoming VALUES (?, ?, ?, ?, ?)", row + (DAYS[0],)) for row in (
            ("GR-1", "OR1", "A-102", 189), ("GR-2", "OR2", "H-301", 899), ("GR-3", "OR1", "Z-999", 218))]
        self.night("ledger-service", "takeback_books", "book", path, [(DAYS[1], came), (DAYS[2], [])])
        self.assertEqual(self.rows(path, "SELECT ref, shop, cents, vat FROM entries ORDER BY ref"),
                         [("GR-1", "delft", -189, -16), ("GR-2", "breda", -899, -156), ("GR-3", "delft", -218, -18)])

    def test_sibling_a_scan_that_is_sent_again(self):
        path = self.store(hall_store)
        self.gateway("ledger-service", "takeback_hall", path, self.sendings("scanner"))
        self.assertEqual(self.rows(path, "SELECT msg FROM scans ORDER BY msg"), [("XM-1",), ("XM-3",), ("XM-4",)])

    def test_sibling_the_signal_counts_every_sending(self):
        path = self.store(signal_store)
        first, second = self.sendings("handheld")
        self.gateway("checkout-api", "takeback_signal", path, [first, second, first])
        self.assertEqual(self.rows(path, "SELECT handheld, sendings FROM counts ORDER BY handheld"), [("H-01", 4), ("H-02", 1)])

    def test_repair_of_what_was_spoiled(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({"": self.kept, "twice": self.twice, "pieces": self.pieces, "later": self.later,
                               "shelf": self.shelf, "vat": self.vat})

    def facts(self, before):
        """What is true of each hand-back, from the records as handed out and the presses of the log lines."""
        doubles = set(helpers.CASE.scene.sheets["doubles"].split("\n")[1:])
        door = {row["id"]: row for row in rows_of(before["takeback_door"], "SELECT * FROM handbacks")}
        refund = {row["handback"]: row["id"] for row in rows_of(before["takeback_refunds"], "SELECT * FROM refunds")}
        return door, {ident for ident, row in door.items() if row["msg"] in doubles}, refund

    def money(self, after):
        """What each hand-back has cost or brought by now: {hand-back: cents of refunds}, {hand-back: cents of claims},
        {refund: (cents, vat) on the account}."""
        refunds, claims, books = {}, {}, {}
        for row in rows_of(after["takeback_refunds"], "SELECT f.*, w.cents off FROM refunds f LEFT JOIN write_offs w ON "
                                                      "w.refund = f.id"):
            refunds[row["handback"]] = (0 if row["state"] == "dropped" else row["cents"]) - (row["off"] or 0)
        for row in rows_of(after["takeback_claims"], "SELECT c.*, k.cents off FROM claims c LEFT JOIN credits k ON "
                                                     "k.claim = c.id"):
            claims[row["handback"]] = (0 if row["state"] == "dropped" else row["cents"]) - (row["off"] or 0)
        for row in rows_of(after["takeback_books"], "SELECT ref, SUM(cents) cents, SUM(vat) vat FROM entries GROUP BY ref"):
            books[row["ref"]] = (row["cents"], row["vat"])
        return refunds, claims, books

    def twice(self, before, after):
        door, doubles, refund = self.facts(before)
        self.assertEqual({row["id"]: row["state"] for row in rows_of(after["takeback_door"], "SELECT * FROM handbacks")},
                         {ident: "double" if ident in doubles else "taken" for ident in door})
        refunds, claims, books = self.money(after)
        self.assertEqual({i: (refunds.get(i, 0), claims.get(i, 0), books.get(refund.get(i), (0, 0))) for i in doubles},
                         dict.fromkeys(doubles, (0, 0, (0, 0))))

    def pieces(self, before, after):
        door, doubles, refund = self.facts(before)
        lines = {(row["order_no"], row["sku"]): row for row in rows_of(before["takeback_refunds"], "SELECT * FROM lines")}
        due = {}
        for ident in set(refund) - doubles:
            line = lines[(door[ident]["order_no"], door[ident]["sku"])]
            due[ident] = share(line["cents"], door[ident]["qty"], line["pieces"])
        refunds, _, books = self.money(after)
        self.assertEqual({i: (refunds.get(i, 0), books.get(refund[i], (0, 0))[0]) for i in due},
                         {i: (cents, -cents) for i, cents in due.items()})

    def later(self, before, after):
        door, doubles, _ = self.facts(before)
        cost = {row["sku"]: row["cents"] for row in rows_of(before["takeback_claims"], "SELECT * FROM costs")}
        due = {}
        for ident in set(door) - doubles:
            row = door[ident]
            charged = row["reason"] == "faulty" or (row["reason"] == "damaged" and row["visit_no"] == row["order_no"])
            due[ident] = cost[row["sku"]] * row["qty"] if charged else 0
        claims = self.money(after)[1]
        self.assertEqual({i: claims.get(i, 0) for i in due}, due)

    def shelf(self, before, after):
        said = {}
        for row in rows_of(before["takeback_stock"], "SELECT * FROM reasons"):
            said.setdefault((row["order_no"], row["sku"]), set()).add(row["reason"])
        due = {}
        for row in rows_of(before["takeback_stock"], "SELECT * FROM scans"):
            bad = said.get((row["order_no"], row["sku"]), set()) & set(BAD)
            due[row["id"]] = (0, row["qty"]) if bad else (row["qty"], 0)
        found = {}
        for row in rows_of(after["takeback_stock"], "SELECT * FROM moves"):
            piles = found.setdefault(row["scan"], [0, 0])
            piles[row["kind"] == "writeoff"] += row["qty"]
        # A scan the hall counted twice may be moved like any other or left alone: a count by hand replaces it.
        twice = set(helpers.CASE.scene.sheets["hall_doubles"].split("\n")[1:])
        had = {scan: tuple(piles) for scan, piles in found.items()}
        self.assertEqual(had, {scan: piles for scan, piles in due.items() if scan not in twice or scan in had})

    def vat(self, before, after):
        door, doubles, refund = self.facts(before)
        rate = {row["sku"]: row["vat"] for row in rows_of(before["takeback_books"], "SELECT * FROM products")}
        books = self.money(after)[2]
        right = {}
        for ident in set(refund) - doubles:
            cents = books.get(refund[ident], (0, 0))[0]
            right[ident] = -vat_of(-cents, rate[door[ident]["sku"]])
        self.assertEqual({i: books.get(refund[i], (0, 0))[1] for i in right}, right)

    def kept(self, before, after):
        """However they got there: nothing is gone or made up, what went out is as it was, and so is a closed week."""
        def both(module, table, key):
            return [{row[key]: row for row in rows_of(stores[module], "SELECT * FROM " + table)} for stores in (before, after)]

        def same(was, now, free):
            self.assertEqual({i: {k: now.get(i, {}).get(k) for k in row if k not in free} for i, row in was.items()},
                             {i: {k: v for k, v in row.items() if k not in free} for i, row in was.items()})

        for module, table, key, free in (("takeback_door", "handbacks", "id", ("state",)),
                                         ("takeback_refunds", "handbacks", "id", ("state",)),
                                         ("takeback_claims", "handbacks", "id", ("state",)),
                                         ("takeback_refunds", "refunds", "id", ("cents", "state", "sent_on")),
                                         ("takeback_claims", "claims", "id", ("state", "sent_on"))):
            was, now = both(module, table, key)
            self.assertEqual(set(now), set(was), table)
            same(was, now, free)
        for module, table, money in (("takeback_refunds", "refunds", "write_offs"), ("takeback_claims", "claims", "credits")):
            was, now = both(module, table, "id")
            sent = {i: row for i, row in was.items() if row["state"] == "sent"}
            same(sent, now, ())
            self.assertEqual({row["state"] for i, row in now.items() if i not in sent} - {"open", "dropped"}, set(), table)
            had, has = both(module, money, "refund" if table == "refunds" else "claim")
            same(had, has, ())
            self.assertEqual({i for i, row in has.items() if i not in had and (i not in sent or row["cents"] <= 0)}, set(), money)
        for module, table in (("takeback_stock", "moves"), ("takeback_books", "incoming")):
            was, now = both(module, table, "id" if table == "moves" else "ref")
            same(was, now, ("cents",) if table == "incoming" else ())
        was, now = both("takeback_books", "entries", "id")
        open_from = max(row["sent_on"] for row in rows_of(before["takeback_books"], "SELECT * FROM statements"))
        same({i: row for i, row in was.items() if row["day"] < open_from}, now, ())
        same(was, now, ("cents", "vat"))
        added = [(row, was.get(row["corrects"])) for i, row in now.items() if i not in was]
        self.assertEqual([row["id"] for row, old in added if not old or row["day"] < open_from or
                          (row["shop"], row["ref"]) != (old["shop"], old["ref"])], [])
