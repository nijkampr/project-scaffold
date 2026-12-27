import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.fee_close import basket
from checkout_api.fee_close import store as close_store
from ledger_service.fee_books import intake as book_intake
from ledger_service.fee_books import store as book_store
from ledger_service.fee_hall import store as hall_store
from settlement_worker.fee_carriers import store as carrier_store
from settlement_worker.fee_debits import intake as debit_intake
from settlement_worker.fee_debits import store as debit_store

DAYS = ["2026-04-%02d" % day for day in range(13, 20)]
PROD = {"fee_close:free_from_cents": 4000, "fee_close:rates.evening": 595}


class Item(unittest.TestCase):
    """The night jobs run as the night runs them, by their command. What a function in them is called or takes is up to whoever
    puts it right."""

    def store(self, module):
        """The path of an empty store."""
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "a.db")
        module.connect(path).close()
        return path

    def comes(self, module, path, take, *values):
        """Something that comes in through the function of the repo that takes it."""
        conn = module.connect(path)
        take(conn, *values)
        conn.commit()
        conn.close()

    def rows(self, path, sql):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(row) for row in conn.execute(sql)]

    def play(self, repo, module, path, steps, settings=None):
        """steps: (SQL, values) that came in, or (command, day)."""
        played, came = [], []
        for first, then in steps:
            if " " in first:
                came.append((first, then))
                continue
            if came:
                played.append(came)
                came = []
            played.append(["%s.%s" % (repo.replace("-", "_"), module), "--store", path, first, "--day", then])
        helpers.play(repo, path, played + ([came] if came else []), settings)

    # -- the close ------------------------------------------------------------------------------------

    def order(self, number, goods, quoted, kind="day", off=0, free_from=4000, customer=None, day=1, state="open"):
        ident = "DF%d" % number
        return [("INSERT INTO orders (order_no, customer, kind, day, goods, off, state, placed_at) VALUES (?, ?, ?, ?, ?, ?, ?, "
                 "'2026-04-11T10:00:00Z')", (ident, customer or "KL%d" % number, kind, DAYS[day], goods, off, state)),
                ("INSERT INTO quotes (order_no, goods, off, cents, free_from) VALUES (?, ?, ?, ?, ?)",
                 (ident, goods, off, quoted, free_from))]

    def waiver(self, ident, customer, given=0):
        return ("INSERT INTO waivers (id, customer, why, given_on) VALUES (?, ?, 'late', ?)", (ident, customer, DAYS[given]))

    def close(self, *steps, then=()):
        """Plays the steps, then each (changes, steps) of then: what the customers change, and what comes after."""
        path = self.store(close_store)
        for changes, more in [((), list(steps))] + list(then):
            for number, cents in changes:
                self.comes(close_store, path, basket.change, "DF%d" % number, cents)
            self.play("checkout-api", "fee_close", path, more, PROD)
        return (dict(self.rows(path, "SELECT order_no, cents FROM fees")),
                dict(self.rows(path, "SELECT id, COALESCE(used_for, state) FROM waivers")))

    def test_cause_added_the_basket_at_closing_decides(self):
        came = (self.order(1, 3000, 495) + self.order(2, 3000, 545, "evening") + self.order(3, 3000, 795, "hour")
                + self.order(4, 3000, 495, off=500) + self.order(5, 5000, 0, "evening") + self.order(6, 3000, 495, free_from=0)
                + self.order(7, 3000, 495) + self.order(8, 3000, 495) + self.order(10, 3000, 495, state="cancelled"))
        added = [(1, 1500), (2, 500), (3, 3000), (4, 1300), (5, -2000), (6, 3000), (7, 1000), (8, 995)]
        fees, _ = self.close(*came, then=[(added, [("close", DAYS[0])])])
        self.assertEqual(fees, {"DF1": 0, "DF2": 545, "DF3": 795, "DF4": 495, "DF5": 595, "DF6": 495, "DF7": 0, "DF8": 495})

    def test_cause_added_what_comes_after_the_close_does_not_count(self):
        came = self.order(1, 3000, 495) + [("close", DAYS[0])]
        self.assertEqual(self.close(*came, then=[([(1, 3000)], [("close", DAYS[1])])])[0], {"DF1": 495})

    def test_cause_burnt_a_free_order_leaves_the_waiver(self):
        came = (self.order(1, 5000, 0, customer="KL1") + self.order(2, 3000, 495, customer="KL1", day=2)
                + [self.waiver("WV-1", "KL1")])
        self.assertEqual(self.close(*(came + [("close", DAYS[0]), ("close", DAYS[1])])),
                         ({"DF1": 0, "DF2": 0}, {"WV-1": "DF2"}))

    def test_cause_burnt_an_order_that_became_free_leaves_the_waiver(self):
        """Two orders alike, one of a customer with a waiver. Where the other one costs nothing, the waiver stays."""
        came = (self.order(1, 3000, 495, customer="KL1") + self.order(2, 3000, 495, customer="KL2")
                + [self.waiver("WV-1", "KL1")])
        fees, waivers = self.close(*came, then=[([(1, 2000), (2, 2000)], [("close", DAYS[0])])])
        if fees["DF2"] == 0:
            self.assertEqual(waivers, {"WV-1": "open"})

    def test_cause_burnt_what_a_waiver_is_still_used_on(self):
        came = (self.order(1, 6000, 795, "hour", customer="KL1") + self.order(2, 3000, 495, customer="KL2")
                + self.order(3, 3000, 495, customer="KL3", state="cancelled") + self.order(4, 3000, 495, customer="KL4")
                + [self.waiver("WV-1", "KL1"), self.waiver("WV-3", "KL3"), self.waiver("WV-4", "KL4", given=3)])
        fees, waivers = self.close(*(came + [("close", DAYS[0])]))
        self.assertEqual(fees, {"DF1": 0, "DF2": 495, "DF4": 495})
        self.assertEqual(waivers, {"WV-1": "DF1", "WV-3": "open", "WV-4": "open"})

    # -- the debits -----------------------------------------------------------------------------------

    def price(self, number, cents=495):
        return ("INSERT INTO closed (order_no, customer, cents, day) VALUES (?, 'KL1', ?, ?)", ("DF%d" % number, cents, DAYS[0]))

    def van(self, ident, number, part=1, day=1):
        return ("INSERT INTO deliveries (id, order_no, part, hall, day, at) VALUES (?, ?, ?, 'utrecht', ?, ?)",
                ("DL-%d" % ident, "DF%d" % number, part, DAYS[day], DAYS[day] + "T10:00:00Z"))

    def door(self, path, number):
        self.comes(debit_store, path, debit_intake.door, "DF%d" % number, "damaged", DAYS[1] + "T10:05:00Z")

    def debits(self, *steps, path=None):
        path = path or self.store(debit_store)
        self.play("settlement-worker", "fee_debits", path, list(steps))
        return path

    def test_cause_parts_one_charge_for_all_the_vans(self):
        path = self.debits(self.price(1), self.price(2, 595), self.price(3), self.price(4, 0), self.price(5),
                           self.van(1, 1), self.van(2, 1, 2), self.van(3, 1, 3), self.van(4, 2), self.van(5, 3),
                           self.van(6, 4), ("run", DAYS[2]), self.van(7, 2, 2, day=2), self.van(8, 5, day=3), ("run", DAYS[3]))
        self.assertEqual(self.rows(path, "SELECT order_no, cents FROM charges ORDER BY order_no"),
                         [("DF1", 495), ("DF2", 595), ("DF3", 495)])

    def test_cause_door_after_the_charge_and_before_the_debit(self):
        path = self.debits(self.price(1), self.price(2), self.price(3), self.van(1, 1), self.van(2, 2), ("run", DAYS[2]))
        self.door(path, 1)
        self.debits(("collect", DAYS[2]), path=path)
        self.door(path, 3)
        self.debits(self.van(3, 3, day=2), ("run", DAYS[3]), path=path)
        self.assertEqual(self.rows(path, "SELECT order_no, state FROM charges WHERE state != 'dropped' OR order_no = 'DF1' "
                                         "ORDER BY order_no"), [("DF1", "dropped"), ("DF2", "collected")])

    def test_cause_door_after_the_debit_leaves_the_row(self):
        path = self.debits(self.price(1), self.van(1, 1), ("run", DAYS[2]), ("collect", DAYS[2]))
        self.door(path, 1)
        self.debits(("collect", DAYS[3]), path=path)
        self.assertEqual(self.rows(path, "SELECT state, collected_on FROM charges"), [("collected", DAYS[2])])

    # -- the books ------------------------------------------------------------------------------------

    def message(self, msg, source, number, kind="charge", cents=495, day=0, hall=None):
        row = ["M-%d" % msg, source, "DF%d" % number] + ([hall] if hall else []) + [kind, cents, DAYS[day]]
        names = "msg, source, order_no, " + ("hall, " if hall else "") + "kind, cents, day"
        return ("INSERT INTO messages (%s) VALUES (%s)" % (names, ", ".join("?" * len(row))), row)

    def test_cause_books_each_charge_and_credit_once(self):
        path = self.store(book_store)
        came = [(1, "CF-1", 1), (2, "CR-1", 1, "credit"), (3, "CF-2", 2), (4, "CF-2", 2), (5, "CF-3", 2)]
        later = [(6, "CF-1", 1), (7, "CR-2", 2, "credit"), (8, "CR-3", 2, "credit"), (9, "CR-2", 2, "credit")]
        for day, batch in enumerate((came, later)):
            for msg, source, number, *kind in batch:
                self.comes(book_store, path, book_intake.take, "M-%d" % msg, source, "DF%d" % number,
                           kind[0] if kind else "charge", 495, DAYS[day])
            self.play("ledger-service", "fee_books", path, [("book", DAYS[day + 1])])
        self.assertEqual(self.rows(path, "SELECT source, SUM(cents) FROM entries GROUP BY source ORDER BY source"),
                         [("CF-1", 495), ("CF-2", 495), ("CF-3", 495), ("CR-1", -495), ("CR-2", -495), ("CR-3", -495)])

    def test_sibling_the_hall_figures_take_credits(self):
        path = self.store(hall_store)
        came = [self.message(1, "DF1", 1, hall="utrecht"), self.message(2, "DF1", 1, hall="utrecht"),
                self.message(3, "DF2", 2, hall="tilburg")]
        later = [self.message(4, "CR-1", 1, "credit", day=1, hall="utrecht"),
                 self.message(5, "DF2", 2, day=1, hall="tilburg")]
        self.play("ledger-service", "fee_hall", path, came + [("count", DAYS[1])] + later + [("count", DAYS[2])])
        self.assertEqual(self.rows(path, "SELECT source, hall, SUM(cents) FROM figures GROUP BY source, hall ORDER BY source"),
                         [("CR-1", "utrecht", -495), ("DF1", "utrecht", 495), ("DF2", "tilburg", 495)])

    def test_sibling_a_carrier_share_stays_one_for_an_order(self):
        path = self.store(carrier_store)
        van = lambda ident, day: ("INSERT INTO vans (delivery, order_no, carrier, day) VALUES (?, 'DF1', 'veldhof', ?)",
                                  ("DL-%d" % ident, DAYS[day]))
        self.play("settlement-worker", "fee_carriers", path, [van(1, 0), van(2, 0), ("run", DAYS[1]), van(3, 1),
                                                              ("run", DAYS[2])])
        self.assertEqual(self.rows(path, "SELECT order_no, SUM(cents) FROM shares GROUP BY order_no"), [("DF1", 150)])

    # -- the records ----------------------------------------------------------------------------------

    def test_repair_of_the_prices_the_debits_and_the_books(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({
            "": self.stay, "added": self.check_added, "burnt": self.check_burnt, "parts": self.check_parts,
            "door": self.check_door, "books": self.check_books})

    def rules(self, before):
        """What the pages make of the records as they were: {order: price}, the orders that were free by the rules, and for each
        waiver to be moved (the orders it may go to, the order it was used on). The log lines have what was added late."""
        late = dict(line.split(",") for line in helpers.CASE.scene.sheets["late"].split("\n")[1:] if line)
        rows = [dict(r) for r in before["fee_close"].execute(
            "SELECT o.*, q.free_from, f.cents, f.closed_on FROM fees f JOIN orders o USING (order_no) JOIN quotes q "
            "USING (order_no) ORDER BY f.closed_on, f.order_no")]
        free = {r["order_no"] for r in rows if r["free_from"] and r["kind"] != "hour"
                and r["goods"] - int(late.get(r["order_no"], 0)) - r["off"] >= r["free_from"]}
        price = {r["order_no"]: 0 if r["order_no"] in free else r["cents"] for r in rows}
        moved = {}
        for waiver in before["fee_close"].execute("SELECT * FROM waivers WHERE state = 'used' ORDER BY given_on, id"):
            if waiver["used_for"] in free:
                old = next(r for r in rows if r["order_no"] == waiver["used_for"])
                later = [r for r in rows if r["customer"] == waiver["customer"] and price[r["order_no"]] > 0
                         and (r["closed_on"], r["order_no"]) > (old["closed_on"], old["order_no"])]
                first = [r["order_no"] for r in later if r["closed_on"] == later[0]["closed_on"]]
                moved[waiver["id"]] = (first, waiver["used_for"])
        return price, free, moved

    def nets(self, conn):
        found = {r["order_no"]: 0 for r in conn.execute("SELECT order_no FROM closed")}
        backed = dict(tuple(r) for r in conn.execute("SELECT charge, SUM(cents) FROM credits GROUP BY charge"))
        for r in conn.execute("SELECT * FROM charges"):
            found[r["order_no"]] += (0 if r["state"] == "dropped" else r["cents"]) - backed.get(r["id"], 0)
        return found

    def sorts(self, before):
        """(orders two vans or more came for, orders with something waived at the door)"""
        conn = before["fee_debits"]
        vans = {r[0] for r in conn.execute("SELECT order_no FROM deliveries GROUP BY order_no HAVING COUNT(*) > 1")}
        return vans, {r[0] for r in conn.execute("SELECT order_no FROM door")}

    def moved_to(self, after, price, moved):
        """The price of each order with the waivers where they are now: a moved one makes its new order free."""
        price = dict(price)
        used = {r["id"]: r["used_for"] for r in after["fee_close"].execute("SELECT * FROM waivers")}
        for waiver, (first, _) in moved.items():
            if first:
                price[used[waiver] if used[waiver] in first else first[0]] = 0
        return price

    def check_added(self, before, after):
        """An order that was big enough at closing costs nothing, anywhere."""
        price, free, _ = self.rules(before)
        was = self.nets(before["fee_debits"])
        now = self.nets(after["fee_debits"])
        fees = dict(tuple(r) for r in after["fee_close"].execute("SELECT order_no, cents FROM fees"))
        closed = dict(tuple(r) for r in after["fee_debits"].execute("SELECT order_no, cents FROM closed"))
        old = dict(tuple(r) for r in before["fee_close"].execute("SELECT order_no, cents FROM fees"))
        for ident in free:
            self.assertEqual(fees[ident], 0, ident)
            if old[ident]:
                self.assertEqual(closed[ident], 0, ident)
                self.assertEqual(now[ident], min(was[ident], 0), ident)
        lines = dict(tuple(r) for r in after["fee_statements"].execute("SELECT order_no, cents FROM lines"))
        for ident in free:
            self.assertEqual(lines.get(ident), 0, "statement of " + ident)

    def check_burnt(self, before, after):
        """A waiver that was used on a free order is open, or used on the first order since that had to be paid."""
        price, _, moved = self.rules(before)
        waivers = {r["id"]: (r["state"], r["used_for"]) for r in after["fee_close"].execute("SELECT * FROM waivers")}
        fees = dict(tuple(r) for r in after["fee_close"].execute("SELECT order_no, cents FROM fees"))
        closed = dict(tuple(r) for r in after["fee_debits"].execute("SELECT order_no, cents FROM closed"))
        now = self.nets(after["fee_debits"])
        shut = {r[0] for r in before["fee_close"].execute("SELECT order_no FROM fees")}
        for r in before["fee_close"].execute("SELECT * FROM waivers"):
            first = moved[r["id"]][0] if r["id"] in moved else []
            # the night after the repair may use an open one on an order it closes
            tonight = waivers[r["id"]][0] == "used" and waivers[r["id"]][1] not in shut
            if r["id"] not in moved:
                if not (r["state"] == "open" and tonight):
                    self.assertEqual(waivers[r["id"]], (r["state"], r["used_for"]), r["id"])
                continue
            if not first:
                if not tonight:
                    self.assertEqual(waivers[r["id"]], ("open", None), r["id"])
                continue
            self.assertIn(waivers[r["id"]], [("used", ident) for ident in first], r["id"])
            ident = waivers[r["id"]][1]
            self.assertEqual(fees[ident], 0, ident)
            self.assertEqual(closed[ident], 0, ident)
            self.assertEqual(now[ident], 0, ident)
            line = after["fee_statements"].execute("SELECT cents FROM lines WHERE order_no = ?", (ident,)).fetchone()
            self.assertEqual(line and line[0], 0, "statement of " + ident)

    def paid(self, before, after, idents):
        """The money kept for each of these orders is what it costs, and never more than was kept before."""
        price, _, moved = self.rules(before)
        price = self.moved_to(after, price, moved)
        old = dict(tuple(r) for r in before["fee_close"].execute("SELECT order_no, cents FROM fees"))
        was, now = self.nets(before["fee_debits"]), self.nets(after["fee_debits"])
        waived = self.sorts(before)[1]
        for ident in idents:
            if price[ident] == old[ident]:
                self.assertEqual(now[ident], min(was[ident], 0 if ident in waived else price[ident]), ident)

    def check_parts(self, before, after):
        vans, waived = self.sorts(before)
        self.paid(before, after, sorted(vans - waived))

    def check_door(self, before, after):
        self.paid(before, after, sorted(self.sorts(before)[1]))

    def kept(self, old, new, table, key, free=()):
        """Nothing in the rows of a table has changed but what is in free, and none is gone. Returns {key: row} of before
        and of now."""
        rows = lambda conn: {r[key]: dict(r) for r in conn.execute("SELECT * FROM " + table)}
        was, now = rows(old), rows(new)
        for ident, row in was.items():
            here = now[ident]
            self.assertEqual({k: here[k] for k in row if k not in free}, {k: row[k] for k in row if k not in free}, ident)
        return was, now

    def stay(self, before, after):
        """What no repair does: rewrite what the bank has, take more than before, or touch an order that was right."""
        price, _, moved = self.rules(before)
        price = self.moved_to(after, price, moved)
        was, now = self.kept(before["fee_close"], after["fee_close"], "fees", "order_no", ("cents", "waiver"))
        for ident, row in was.items():
            if price[ident] == row["cents"]:
                self.assertEqual(now[ident]["cents"], row["cents"], ident)
        had, waivers = self.kept(before["fee_close"], after["fee_close"], "waivers", "id", ("state", "used_for"))
        self.assertEqual(set(waivers), set(had), "nobody promised that")
        old, new = before["fee_debits"], after["fee_debits"]
        self.kept(old, new, "closed", "order_no", ("cents",))
        for ident, cents in (tuple(r) for r in new.execute("SELECT order_no, cents FROM closed")):
            if ident in was:
                self.assertIn(cents, {price[ident], was[ident]["cents"]}, ident)
        charged, charges = self.kept(old, new, "charges", "id", ("state",))
        self.assertEqual(set(charges), set(charged), "no new charge")
        for ident, row in charged.items():
            self.assertIn(charges[ident]["state"], {row["state"], "dropped"} if row["state"] == "open" else {row["state"]}, ident)
        given, credits = self.kept(old, new, "credits", "id")
        for ident, row in credits.items():
            if ident not in given:
                self.assertEqual((charges[row["charge"]]["state"], row["cents"]), ("collected", charges[row["charge"]]["cents"]),
                                 ident)
        paid, net = self.nets(old), self.nets(new)
        vans, waived = self.sorts(before)
        for ident, row in was.items():
            if price[ident] == row["cents"] and ident not in vans | waived:
                self.assertEqual(net[ident], paid[ident], ident)
        self.kept(before["fee_books"], after["fee_books"], "entries", "id")
        lines = dict(tuple(r) for r in after["fee_statements"].execute("SELECT order_no, cents FROM lines"))
        for ident, cents in (tuple(r) for r in before["fee_statements"].execute("SELECT order_no, cents FROM lines")):
            if price[ident] == cents:
                self.assertEqual(lines[ident], cents, ident)

    def check_books(self, before, after):
        """Every message is in the books once. What a repair takes back may be there already, or come by itself."""
        want = {r["source"]: r["cents"] if r["kind"] == "charge" else -r["cents"]
                for r in before["fee_books"].execute("SELECT * FROM messages")}
        was = {r["id"] for r in before["fee_books"].execute("SELECT id FROM entries")}
        new = dict(tuple(r) for r in after["fee_debits"].execute("SELECT id, -cents FROM credits"))
        found, extra = {}, []
        for r in after["fee_books"].execute("SELECT * FROM entries"):
            found.setdefault(r["source"], []).append(r["cents"])
            if r["id"] not in was and r["source"] not in want:
                extra.append((r["source"], r["cents"]))
        for source, cents in want.items():
            self.assertEqual(found.get(source), [cents], source)
        for source, cents in extra:
            self.assertEqual((found[source], new.get(source)), ([cents], cents), source)
