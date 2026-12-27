import datetime as dt
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.swap_moves import run as moves
from checkout_api.swap_moves import store as moves_store
from checkout_api.swap_parcels import store as parcel_store
from ledger_service.swap_receipts import store as receipt_store
from settlement_worker.swap_carriers import store as carrier_store
from settlement_worker.swap_charges import store as charge_store

PRICE = {"A": 150, "B": 250, "C": 400}
LIST_AT = {"utr": "22:00", "hlm": "18:00"}
DAY, EVE = "2026-03-20", "2026-03-19"


class Item(unittest.TestCase):
    """The jobs run as the night runs them, by their command. What a function in them is called or takes is up to whoever
    puts it right; a change comes in through receive(), as the app sends it."""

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

    def write(self, path, sql, *many):
        conn = sqlite3.connect(path)
        for values in many:
            conn.execute(sql, values)
        conn.commit()
        conn.close()

    def command(self, repo, module, path, *steps, settings=None):
        helpers.play(repo, path, [["%s.%s" % (repo.replace("-", "_"), module), "--store", path] + list(step) for step in steps],
                     settings)

    # -- the changes that come in ---------------------------------------------------------------

    def applied(self, orders, messages, areas=()):
        """orders: {order: (hall, door, zone)}. messages: (order, door, asked, got), in the order they come in; a run after each.
        Returns ([(state, zone) of each message], {order: (door, zone, hall)})."""
        path = self.store(moves_store)
        self.write(path, "INSERT INTO areas (prefix, zone, hall, since) VALUES (?, ?, ?, ?)",
                   *([("3511", "A", "utr", "2026-01-01"), ("3512", "B", "utr", "2026-01-01"), ("2011", "A", "hlm", "2026-01-01")]
                     + list(areas)))
        self.write(path, "INSERT INTO orders (order_no, day, ordered_door, ordered_zone, ordered_hall, door, zone, hall, "
                         "paid_cents, ordered_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '2026-03-10T09:00:00Z')",
                   *[(order, DAY, door, zone, hall, door, zone, hall, PRICE[zone]) for order, (hall, door, zone) in orders.items()])
        for n, (order, door, asked, got) in enumerate(messages, 1):
            conn = moves_store.connect(path)
            moves.receive(conn, {"msg": "SW-%d" % n, "order": order, "door": door, "asked_at": asked, "got_at": got})
            conn.close()
            self.command("checkout-api", "swap_moves", path, ("apply", "--at", got))
        said = dict((msg, (state, zone)) for msg, state, zone in self.rows(path, "SELECT msg, state, zone FROM moves"))
        return ([said["SW-%d" % n] for n in range(1, len(messages) + 1)],
                {o: (d, z, h) for o, d, z, h in self.rows(path, "SELECT order_no, door, zone, hall FROM orders")})

    def test_cause_zone_the_most_of_a_postcode(self):
        areas = [("3511X", "C", "utr", "2026-03-15"), ("3512G", "A", "utr", "2026-03-15")]
        orders = {n: ("utr", "3511AB-1", "A") for n in ("SO-1", "SO-2", "SO-3", "SO-4")}
        at = lambda day, time: "%sT%s:00Z" % (day, time)
        said, now = self.applied(orders, [
            ("SO-1", "3511XS-2", at("2026-03-17", "10:00"), at("2026-03-17", "10:00")),
            ("SO-2", "3512GL-3", at("2026-03-17", "10:05"), at("2026-03-17", "10:05")),
            ("SO-3", "3512AB-4", at("2026-03-17", "10:10"), at("2026-03-17", "10:10")),
            ("SO-4", "3511XS-6", at("2026-03-13", "10:00"), at("2026-03-13", "10:00"))], areas)
        self.assertEqual(([zone for _, zone in said], [now[o][1] for o in ("SO-1", "SO-2", "SO-3", "SO-4")]),
                         (["C", "A", "B", "A"], ["C", "A", "B", "A"]))

    def test_cause_back_to_the_door_of_the_order(self):
        at = lambda time: "2026-03-17T%s:00Z" % time
        orders = {n: ("utr", "3511AB-1", "A") for n in ("SO-1", "SO-2", "SO-3", "SO-4")}
        _, now = self.applied(orders, [
            (order, door, at(time), at(time)) for order, door, time in (
                ("SO-1", "3512CR-2", "09:00"), ("SO-1", "3511AB-1", "09:30"), ("SO-2", "3512CR-3", "09:05"),
                ("SO-2", "3511GL-4", "09:35"), ("SO-2", "3511AB-1", "09:55"), ("SO-3", "3511AB-1", "10:00"),
                ("SO-4", "3512KM-6", "10:05"), ("SO-4", "3512KM-6", "10:25"))])
        self.assertEqual({o: now[o][:2] for o in now}, {
            "SO-1": ("3511AB-1", "A"), "SO-2": ("3511AB-1", "A"), "SO-3": ("3511AB-1", "A"), "SO-4": ("3512KM-6", "B")})

    def test_cause_late_after_the_list_of_its_hall(self):
        at = lambda time: "%sT%s:00Z" % (EVE, time)
        orders = {"SO-1": ("utr", "3511AB-1", "A"), "SO-2": ("hlm", "2011AB-1", "A"), "SO-3": ("hlm", "2011AB-2", "A"),
                  "SO-4": ("hlm", "2011AB-3", "A"), "SO-5": ("utr", "3511AB-5", "A"), "SO-6": ("utr", "3511AB-6", "A")}
        said, now = self.applied(orders, [
            (order, door, at(time), at(time)) for order, door, time in (
                ("SO-2", "2011CR-4", "17:50"), ("SO-3", "2011CR-5", "18:10"), ("SO-4", "3511CR-6", "19:00"),
                ("SO-5", "2011CR-7", "19:30"), ("SO-1", "3511CR-8", "21:40"), ("SO-6", "3511CR-9", "22:10"))])
        self.assertEqual(([state for state, _ in said], [now["SO-%d" % n][0] for n in range(1, 7)]), (
            ["done", "late", "late", "done", "done", "late"],
            ["3511CR-8", "2011CR-4", "2011AB-2", "2011AB-3", "2011CR-7", "3511AB-6"]))

    # -- the parcels ----------------------------------------------------------------------------

    def test_cause_parcel_every_one_that_is_on_no_list(self):
        orders, path = self.store(moves_store), self.store(parcel_store)
        self.write(orders, "INSERT INTO orders (order_no, day, ordered_door, ordered_zone, ordered_hall, door, zone, hall, "
                           "paid_cents, ordered_at) VALUES (?, ?, 'x', 'A', 'utr', ?, 'A', ?, 150, 'x')",
                   ("SO-1", DAY, "3511CR-9", "utr"), ("SO-2", DAY, "2011CR-9", "hlm"), ("SO-3", DAY, "3511GL-9", "utr"))
        self.write(orders, "INSERT INTO moves (id, msg, order_no, from_door, door, zone, hall, state, taken_at) VALUES "
                           "(?, ?, ?, 'x', ?, 'A', 'utr', 'done', '2026-03-17T10:00:00Z')",
                   ("MV-1", "SW-1", "SO-1", "3511CR-9"), ("MV-2", "SW-2", "SO-2", "2011CR-9"))
        self.write(path, "INSERT INTO parcels (id, order_no, kind, door, hall, day, state) VALUES (?, ?, ?, 'old', 'utr', ?, ?)",
                   ("PA-1", "SO-1", "dry", DAY, "due"), ("PA-2", "SO-1", "frozen", DAY, "due"), ("PA-3", "SO-2", "dry", DAY, "listed"),
                   ("PA-4", "SO-2", "frozen", DAY, "due"), ("PA-5", "SO-3", "dry", DAY, "due"))
        self.command("checkout-api", "swap_parcels", path, ("list", "--day", "2026-03-30", "--hall", "utr", "--orders", orders))
        self.assertEqual({i: (d, h) for i, d, h in self.rows(path, "SELECT id, door, hall FROM parcels")}, {
            "PA-1": ("3511CR-9", "utr"), "PA-2": ("3511CR-9", "utr"), "PA-3": ("old", "utr"), "PA-4": ("2011CR-9", "hlm"),
            "PA-5": ("old", "utr")})

    # -- the money ------------------------------------------------------------------------------

    def charged(self, paid, nights, hand=(), written=()):
        """One order that paid a zone. nights: [[zones of the changes taken before that night's run]]. Returns the cents the
        customer paid in the end for the changes."""
        orders, path = self.store(moves_store), self.store(charge_store)
        self.write(orders, "INSERT INTO orders (order_no, day, ordered_door, ordered_zone, ordered_hall, door, zone, hall, "
                           "paid_cents, ordered_at) VALUES ('SO-1', ?, 'a', ?, 'utr', 'a', ?, 'utr', ?, 'x')",
                   (DAY, paid, paid, PRICE[paid]))
        number = 0
        for night, zones in enumerate(nights):
            for n, zone in enumerate(zones):
                number += 1
                self.write(orders, "INSERT INTO moves (id, msg, order_no, from_door, door, zone, hall, state, taken_at) VALUES "
                                   "(?, ?, 'SO-1', 'x', ?, ?, 'utr', 'done', ?)",
                           ("MV-%d" % number, "SW-%d" % number, zone, zone, "2026-03-%02dT1%d:00:00Z" % (10 + night, n)))
                self.write(orders, "UPDATE orders SET door = ?, zone = ?", (zone, zone))
            self.command("settlement-worker", "swap_charges", path, ("run", "--day", "2026-03-%02d" % (11 + night), "--orders", orders))
            if not night:
                if hand:
                    self.write(path, "INSERT INTO by_hand VALUES ('SO-1', ?, 'x', '2026-03-11')", hand)
                if written:
                    self.write(path, "INSERT INTO write_offs SELECT id, ?, '2026-03-11' FROM charges LIMIT 1", written)
        return self.rows(path, "SELECT (SELECT COALESCE(SUM(cents), 0) FROM charges) - (SELECT COALESCE(SUM(cents), 0) FROM "
                               "write_offs) - (SELECT COALESCE(SUM(cents), 0) FROM by_hand)")[0][0]

    def test_cause_chain_the_difference_to_what_was_paid(self):
        self.assertEqual([self.charged("A", [["C"], ["B"]]), self.charged("A", [["C"], ["A"], ["A"]]),
                          self.charged("C", [["A", "B"]]), self.charged("A", [["B", "C"], ["C"]])], [100, 0, -150, 250])

    def test_cause_chain_what_the_desk_gave_back_counts(self):
        self.assertEqual((self.charged("A", [["C"], ["A"]], hand=(250,)), self.charged("A", [["C"], ["B"]], written=(250,))),
                         (0, 100))

    # -- the receipts ---------------------------------------------------------------------------

    def test_cause_receipt_the_invoice_address_stays(self):
        orders, path = self.store(moves_store), self.store(receipt_store)
        self.write(orders, "INSERT INTO orders (order_no, day, ordered_door, ordered_zone, ordered_hall, door, zone, hall, "
                           "paid_cents, ordered_at, bill_door) VALUES (?, ?, 'first', 'A', 'utr', ?, 'A', 'utr', 150, 'x', ?)",
                   ("SO-1", DAY, "new", "firm"), ("SO-2", DAY, "new", None), ("SO-3", DAY, "first", "firm"),
                   ("SO-4", DAY, "first", None))
        self.write(orders, "INSERT INTO moves (id, msg, order_no, from_door, door, zone, hall, state, taken_at) VALUES "
                           "(?, ?, ?, 'first', 'new', 'A', 'utr', 'done', '2026-03-17T10:00:00Z')",
                   ("MV-1", "SW-1", "SO-1"), ("MV-2", "SW-2", "SO-2"))
        self.command("ledger-service", "swap_receipts", path, ("make", "--day", "2026-03-21", "--orders", orders))
        self.assertEqual(dict(self.rows(path, "SELECT order_no, door FROM receipts")),
                         {"SO-1": "firm", "SO-2": "new", "SO-3": "firm", "SO-4": "first"})

    # -- the carriers ---------------------------------------------------------------------------

    def test_sibling_the_carrier_of_a_part_of_a_district(self):
        orders, path = self.store(moves_store), self.store(carrier_store)
        self.write(path, "INSERT INTO carriers VALUES (?, ?, ?)", ("3513", "veerkamp", "2026-01-01"),
                   ("3513K", "polderpost", "2026-03-15"), ("2012", "duinrit", "2026-01-01"))
        for day, doors in (("2026-03-13", ("3513KM-1",)), ("2026-03-17", ("3513KM-2", "3513AB-3", "2012KM-4"))):
            self.write(orders, "INSERT INTO moves (id, msg, order_no, from_door, door, zone, hall, state, taken_at) VALUES "
                               "(?, ?, 'SO-1', 'x', ?, 'A', 'utr', 'done', ?)",
                       *[(door, door, door, day + "T10:00:00Z") for door in doors])
            self.command("settlement-worker", "swap_carriers", path,
                         ("run", "--day", "2026-03-%02d" % (int(day[-2:]) + 1), "--orders", orders))
        self.assertEqual(dict(self.rows(path, "SELECT move, carrier FROM notices")), {
            "3513KM-1": "veerkamp", "3513KM-2": "polderpost", "3513AB-3": "veerkamp", "2012KM-4": "duinrit"})

    # -- the records ----------------------------------------------------------------------------

    def truth(self, before):
        """{order: what it should be}, from the records as they were handed out and what only the log lines hold, and {fault: its
        orders}."""
        scene = helpers.CASE.scene
        came_back = set(scene.sheets["came_back"].split("\n")[1:]) - {""}
        conn = before["swap_moves"]
        areas = [tuple(r) for r in conn.execute("SELECT prefix, zone, hall, since FROM areas")]
        changes = {}
        for row in conn.execute("SELECT m.*, i.got_at FROM moves m JOIN inbox i USING (msg) ORDER BY i.got_at, m.msg"):
            changes.setdefault(row["order_no"], []).append(dict(row))
        parcels = {}
        for row in before["swap_parcels"].execute("SELECT * FROM parcels"):
            parcels.setdefault(row["order_no"], []).append(dict(row))
        found, spoiled = {}, {name: set() for name in ("zone", "back", "late", "parcel", "chain", "receipt")}
        for row in conn.execute("SELECT * FROM orders"):
            order, no = dict(row), row["order_no"]
            now = (row["ordered_door"], row["ordered_zone"], row["ordered_hall"])
            last, done = "", 0
            eve = (dt.date.fromisoformat(row["day"]) - dt.timedelta(days=1)).isoformat()
            for change in changes.get(no, []):
                code = change["door"].split("-")[0]
                _, zone, hall = max((len(p), z, h) for p, z, h, since in areas
                                    if code.startswith(p) and since <= change["got_at"][:10])
                done += change["state"] == "done"
                when = change["asked_at"]
                if change["state"] == "done" and zone != change["zone"]:
                    spoiled["zone"].add(no)
                if change["got_at"] >= "%sT%s:00Z" % (eve, LIST_AT[now[2]]):
                    if change["state"] == "done":
                        spoiled["late"].add(no)
                elif when >= last:
                    if change["door"] != now[0]:
                        if change["state"] == "same":
                            spoiled["back"].add(no)
                        now = (change["door"], zone, hall)
                    last = when
            order.update(door_right=now[0], zone_right=now[1], hall_right=now[2], due=PRICE[now[1]] - row["paid_cents"],
                         moved=no in changes, parcels=parcels.get(no, []))
            found[no] = order
            if len(parcels.get(no, [])) > 1 and no in changes:
                spoiled["parcel"].add(no)
            if done > 1 and no not in spoiled["back"] | spoiled["late"] | spoiled["zone"]:
                spoiled["chain"].add(no)
            if row["bill_door"] and done:
                spoiled["receipt"].add(no)
        return found, spoiled, came_back

    def money(self, order, before, after, came_back):
        """What the customer paid for the changes of an order is what they cost, and what came back is not paid out."""
        no, new = order["order_no"], after["swap_charges"]
        rows = {r["id"]: dict(r) for r in new.execute("SELECT * FROM charges WHERE order_no = ?", (no,))}
        was = {r["id"]: dict(r) for r in before["swap_charges"].execute("SELECT * FROM charges WHERE order_no = ?", (no,))}
        off = {i: c for i, c in new.execute("SELECT charge, cents FROM write_offs") if i in rows}
        hand = sum(c for c, in new.execute("SELECT cents FROM by_hand WHERE order_no = ?", (no,)))
        self.assertEqual(sum(r["cents"] for r in rows.values()) - sum(off.values()) - hand, order["due"], "charges of " + no)
        back = set(was) & came_back
        for ident in off:
            self.assertIn(ident, came_back, "written off, but it did not come back: " + no)
        if back:
            paid_out = sum(r["cents"] for i, r in rows.items() if i not in was and r["cents"] < 0)
            self.assertEqual(paid_out, min(0, order["due"]), "paid back what never came in: " + no)
        for ident, row in rows.items():
            if ident not in was:
                self.assertEqual(row["hall"], order["ordered_hall"], "the hall of " + ident)
        booked = sum(c for c, in after["swap_books"].execute("SELECT cents FROM entries WHERE order_no = ?", (no,)))
        self.assertEqual(booked, sum(r["cents"] for r in rows.values()) - sum(off.values()), "books of " + no)

    def address(self, order, after):
        """Today's and the coming days say where the order should go; a day gone by may keep what it said."""
        today = helpers.CASE.scene.day(0)
        got = tuple(after["swap_moves"].execute("SELECT door, zone, hall FROM orders WHERE order_no = ?",
                                                (order["order_no"],)).fetchone())
        right = (order["door_right"], order["zone_right"], order["hall_right"])
        if order["day"] >= today:
            self.assertEqual(got, right, "the address of " + order["order_no"])
        else:
            self.assertIn(got, (right, (order["door"], order["zone"], order["hall"])), "the address of " + order["order_no"])

    def packed(self, order, after):
        """What is on no list goes where the order goes, what is on one stays as it was."""
        today = helpers.CASE.scene.day(0)
        now = {r["id"]: r for r in after["swap_parcels"].execute("SELECT * FROM parcels WHERE order_no = ?", (order["order_no"],))}
        for parcel in order["parcels"]:
            right = (parcel["door"], parcel["hall"]) if parcel["state"] == "listed" else (order["door_right"], order["hall_right"])
            if parcel["state"] == "listed" or order["day"] > today:
                self.assertEqual((now[parcel["id"]]["door"], now[parcel["id"]]["hall"]), right, parcel["id"])

    def receipt(self, order, before, after):
        """One receipt counts, at the right address; a right one is left alone."""
        no = order["order_no"]
        if order["day"] > helpers.CASE.scene.day(0):
            return
        rows = list(after["swap_receipts"].execute("SELECT * FROM receipts WHERE order_no = ?", (no,)))
        named = {r["corrects"] for r in rows}
        counts = [r["door"] for r in rows if r["id"] not in named]
        right = order["bill_door"] or order["door_right"]
        self.assertEqual(counts, [right], "the receipt of " + no)
        was = [r["door"] for r in before["swap_receipts"].execute("SELECT door FROM receipts WHERE order_no = ?", (no,))]
        if was == [right]:
            self.assertEqual(len(rows), 1, "a right receipt was made again: " + no)

    def of_orders(self, names, before, after, *what):
        for no in sorted(names):
            order = self.found[no]
            if "address" in what:
                self.address(order, after)
            if "packed" in what:
                self.packed(order, after)
            if "money" in what and (order["moved"] or order["due"]):
                self.money(order, before, after, self.came_back)
            if "receipt" in what:
                self.receipt(order, before, after)

    def stays(self, before, after):
        """Nothing is removed, and what happened is as it was."""
        def kept(module, table, key, free=()):
            rows = lambda conn: {r[key]: dict(r) for r in conn[module].execute("SELECT * FROM " + table)}
            was, now = rows(before), rows(after)
            self.assertEqual(set(was) - set(now), set(), table)
            for ident in sorted(set(was) & set(now)):
                row = was[ident]
                loose = free(row) if callable(free) else free
                self.assertEqual({k: now[ident][k] for k in row if k not in loose},
                                 {k: row[k] for k in row if k not in loose}, "%s %s" % (table, ident))

        kept("swap_moves", "moves", "id", ("state", "zone", "hall", "asked_at"))
        kept("swap_moves", "orders", "order_no", ("door", "zone", "hall"))
        kept("swap_parcels", "parcels", "id", lambda row: ("state", "door", "hall") if row["state"] == "due" else ())
        kept("swap_charges", "charges", "id", lambda row: ("cents",) if row["state"] == "open" else ())
        kept("swap_charges", "write_offs", "charge")
        kept("swap_books", "entries", "id")
        kept("swap_receipts", "receipts", "id", lambda row: ("door",) if row["state"] == "open" else ())

    def test_repair_of_the_orders_the_money_and_the_receipts(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        def prepared(before):
            if not hasattr(self, "found"):
                self.found, self.spoiled, self.came_back = self.truth(before)
            return self.found, self.spoiled

        def of(fault, *what):
            def check(before, after):
                _, spoiled = prepared(before)
                self.of_orders(spoiled[fault], before, after, *what)
            return check

        def rest(before, after):
            found, spoiled = prepared(before)
            self.stays(before, after)
            self.of_orders(set(found) - set().union(*spoiled.values()), before, after, "address", "packed", "money", "receipt")

        helpers.CASE.repaired({
            "": rest, "zone": of("zone", "address", "money", "receipt"), "back": of("back", "address", "packed", "money", "receipt"),
            "late": of("late", "address", "money", "receipt"), "parcel": of("parcel", "packed"),
            "chain": of("chain", "money"), "receipt": of("receipt", "receipt")})
