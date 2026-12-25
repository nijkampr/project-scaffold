import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.crate_collects import book as booking
from checkout_api.crate_collects import stops
from checkout_api.crate_collects import store as collect_store
from ledger_service.crate_books import store as book_store
from ledger_service.crate_counts import store as count_store
from settlement_worker.crate_fees import store as fee_store
from settlement_worker.crate_refunds import store as refund_store
from settlement_worker.pallet_returns import store as pallet_store

OLD, NEW = {"big": 250, "small": 150}, {"big": 300, "small": 120}
FEE = 15  # what the setting of production says
COLLECTION, VOUCHER = 200, 500
DAYS = ["2026-04-%02d" % day for day in range(10, 18)]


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

    def rows(self, path, sql):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(row) for row in conn.execute(sql)]

    def night(self, repo, module, command, path, nights, settings=None):
        """nights: [(day, [(SQL, values) of what came in before it]), ...]."""
        steps = []
        for day, came in nights:
            steps += [came, ["%s.%s" % (repo.replace("-", "_"), module), "--store", path, command, "--day", day]]
        helpers.play(repo, path, steps, settings)

    def refunds(self, returns, deposits, rates=NEW):
        """returns: (id, intake, number, order, size, crates, index of the day, state). Returns {return: cents} after a run each
        night."""
        path = self.store(refund_store)
        paid = [("INSERT INTO deposits (order_no, size, crates, cents_each, day) VALUES (?, ?, ?, ?, '2026-04-01')", row)
                for row in deposits]
        nights = [(day, paid * (not index) + [
            ("INSERT INTO returns (id, number, intake, point, order_no, size, crates, state, at) VALUES (?, ?, ?, 'P-02', ?, ?, ?, "
             "?, ?)", (ident, number, intake, order, size, crates, state, DAYS[came] + "T10:00:00Z"))
            for ident, intake, number, order, size, crates, came, state in returns if came == index - 1])
            for index, day in enumerate(DAYS)]
        self.night("settlement-worker", "crate_refunds", "run", path, nights, {
            "crate_refunds:cents_per_crate." + size: cents for size, cents in rates.items()})
        return dict(self.rows(path, "SELECT return_id, SUM(cents) FROM refunds GROUP BY return_id"))

    def test_cause_amount_a_refund_is_what_was_paid(self):
        deposits = [("TC1", "big", 3, 250), ("TC2", "small", 2, 150), ("TC3", "big", 1, 300), ("TC4", "small", 1, 120),
                    ("TC5", "big", 1, 250), ("TC5", "small", 4, 150)]
        returns = [("R-%d" % n, "in-1", n, order, size, crates, n, "ok") for n, (order, size, crates, _) in enumerate(deposits, 1)]
        for rates in (OLD, NEW):
            self.assertEqual(self.refunds(returns, deposits, rates), {
                "R-1": 750, "R-2": 300, "R-3": 300, "R-4": 120, "R-5": 250, "R-6": 600})

    def test_cause_amount_an_order_of_the_old_shop_system(self):
        deposits = [("W-1", "big", 2, None), ("W-2", "small", 2, None)]
        returns = [("R-1", "in-1", 1, "W-1", "big", 2, 1, "ok"), ("R-2", "in-1", 2, "W-2", "small", 1, 1, "ok")]
        self.assertEqual(self.refunds(returns, deposits), {"R-1": 500, "R-2": 150})

    def test_cause_hall_one_with_numbers_of_its_own(self):
        deposits = [("TC%d" % n, "big", 1, 300) for n in range(1, 9)]
        rows = [("in-1", 9001, 0), ("in-2", 201, 1), ("in-3", 90001, 1), ("in-1", 9002, 2), ("in-2", 202, 2), ("in-4", 5, 3),
                ("in-1", 9003, 4)]
        returns = [("R-%d" % number, hall, number, "TC%d" % (n + 1), "big", 1, day, "ok")
                   for n, (hall, number, day) in enumerate(rows)] + [("R-203", "in-2", 203, "TC8", "big", 1, 3, "damaged")]
        self.assertEqual(self.refunds(returns, deposits), {"R-%d" % number: 300 for _, number, _ in rows})

    def booked(self, refunds):
        path = self.store(book_store)
        came = [("INSERT INTO points (point, shop, place) VALUES (?, ?, ?)", row) for row in (
            ("P-02", "delft", "Delft"), ("P-05", "breda", "Breda"), ("P-07", "assen", "Assen"))]
        came += [("INSERT INTO entries (id, shop, kind, ref, order_no, cents, day) VALUES (?, ?, ?, ?, ?, ?, '2026-04-01')", row)
                 for row in (("CE-1", "breda", "refund", "RF-0", "TC1", -250), ("CE-2", "delft", "charge", "DP-1", "TC1", 500),
                             ("CE-3", "assen", "charge", "DP-2", "TC2", 500), ("CE-4", "delft", "refund", "RF-X", "W-1", -250))]
        came += [("INSERT INTO incoming (ref, order_no, point, cents, day) VALUES (?, ?, ?, 250, '2026-04-10')", row)
                 for row in refunds]
        came += [("INSERT INTO incoming (ref, order_no, point, cents, day) VALUES (?, ?, ?, 250, '2026-04-01')", row)
                 for row in (("RF-0", "TC1", "P-05"), ("RF-X", "W-1", "P-02"))]
        self.night("ledger-service", "crate_books", "book", path, [(DAYS[0], came), (DAYS[1], [])])
        return self.rows(path, "SELECT ref, kind, shop, SUM(cents) FROM entries WHERE kind = 'refund' AND id NOT IN ('CE-1', "
                               "'CE-4') GROUP BY ref, kind, shop ORDER BY ref")

    def test_cause_shop_the_one_that_charged(self):
        self.assertEqual(self.booked([("RF-1", "TC1", "P-05"), ("RF-2", "TC2", "P-02"), ("RF-3", "TC1", "P-02")]), [
            ("RF-1", "refund", "delft", -250), ("RF-2", "refund", "assen", -250), ("RF-3", "refund", "delft", -250)])

    def test_cause_shop_an_order_without_a_charge(self):
        self.assertEqual(self.booked([("RF-1", "W-1", "P-05"), ("RF-2", "W-2", "P-07")]), [
            ("RF-1", "refund", "breda", -250), ("RF-2", "refund", "assen", -250)])

    def tour(self, bookings, messages):
        """The state of each booking after the second day. bookings: (door, route, index of the day, state), messages of that
        day: (route, door, result)."""
        path = self.store(collect_store)
        conn = collect_store.connect(path)
        for n, (door, route, day, state) in enumerate(bookings):
            ident = booking.book(conn, "TH%06d" % n, door, route, DAYS[day], 2, DAYS[0] + "T10:00:00Z")
            conn.execute("UPDATE bookings SET state = ? WHERE id = ?", (state, ident))
            conn.commit()
        seqs = {}
        for n, (route, door, result) in enumerate(messages, 1):
            seqs[route] = seqs.get(route, 0) + 1
            stops.take(conn, {"msg": "SM-%d" % n, "route": route, "day": DAYS[1], "seq": seqs[route], "door": door,
                              "result": result, "at": DAYS[1] + "T%02d:00:00Z" % (10 + n)})
        conn.commit()
        conn.close()
        self.night("checkout-api", "crate_collects", "close", path, [(DAYS[1], [])])
        return [state for state, in self.rows(path, "SELECT state FROM bookings ORDER BY order_no")]

    def test_cause_door_two_bookings_behind_one(self):
        doors = [(door, "N-1", 1, "booked") for door in ("3511AB-1", "3511AB-2", "3511AB-2", "3511AB-9")]
        self.assertEqual(self.tour(doors, [("N-1", "3511AB-9", "nobody"), ("N-1", "3511AB-2", "done"), ("N-1", "3511AB-2", "done")]),
                         ["missed", "done", "done", "nobody"])

    def test_cause_door_a_stop_is_about_its_door(self):
        """And not about another booking behind it that was made before: one for another day, one of another driver, or one that
        was called off or moved."""
        for other in (("3511AB-2", "N-1", 4, "booked"), ("3511AB-2", "S-1", 1, "booked"), ("3511AB-2", "N-1", 1, "cancelled"),
                      ("3511AB-2", "N-1", 1, "moved")):
            bookings = [("3511AB-1", "N-1", 1, "booked"), other, ("3511AB-2", "N-1", 1, "booked")]
            left = "missed" if other[1] == "S-1" else other[3]
            self.assertEqual(self.tour(bookings, [("N-1", "3511AB-2", "done"), ("N-1", "3511AB-1", "nobody")]),
                             ["nobody", left, "done"], other)

    def test_cause_door_with_nothing_booked(self):
        """The message fits no booking, so it is not about whoever is at that place in the list."""
        doors = [(door, "N-1", 1, "booked") for door in ("3511AB-1", "3511AB-2")]
        self.assertEqual(self.tour(doors, [("N-1", "3511AB-7", "done")]), ["missed", "missed"])

    def charged(self, bookings):
        """bookings: (id, order, instead_of, index of the day it was made, {index of a night: state from then on}). Returns the
        ids of the bookings that were charged after three nights."""
        path = self.store(fee_store)
        nights = [(DAYS[index], [
            ("INSERT INTO bookings (id, order_no, state, instead_of, made_on) VALUES (?, ?, 'booked', ?, ?)",
             (ident, order, instead_of, DAYS[made])) for ident, order, instead_of, made, _ in bookings if made == index - 1] + [
            ("UPDATE bookings SET state = ? WHERE id = ?", (states[index], ident)) for ident, _, _, _, states in bookings
            if index in states]) for index in (1, 2, 3)]
        self.night("settlement-worker", "crate_fees", "charge", path, nights)
        return self.rows(path, "SELECT order_no, SUM(cents) FROM charges GROUP BY order_no ORDER BY order_no")

    def test_cause_twice_a_collection_that_is_moved_is_paid_once(self):
        before = [("CB-1", "TH1", None, 0, {1: "moved"}), ("CB-2", "TH1", "CB-1", 0, {})]
        after = [("CB-1", "TH1", None, 0, {2: "moved"}), ("CB-2", "TH1", "CB-1", 1, {})]
        twice = [("CB-1", "TH1", None, 0, {2: "moved"}), ("CB-2", "TH1", "CB-1", 1, {2: "moved"}), ("CB-3", "TH1", "CB-2", 1, {})]
        late = [("CB-1", "TH1", None, 0, {2: "moved"}), ("CB-2", "TH1", "CB-1", 1, {2: "cancelled"})]
        for bookings in (before, after, twice, late):
            self.assertEqual(self.charged(bookings), [("TH1", COLLECTION)], bookings)

    def test_cause_twice_what_is_called_off_before_its_first_night_is_free(self):
        self.assertEqual(self.charged([
            ("CB-1", "TH1", None, 0, {1: "moved"}), ("CB-2", "TH1", "CB-1", 0, {1: "cancelled"}),
            ("CB-3", "TH2", None, 0, {1: "cancelled"}), ("CB-4", "TH3", None, 1, {3: "cancelled"})]), [("TH3", COLLECTION)])

    def test_cause_twice_what_was_charged_before_still_is(self):
        self.assertEqual(self.charged([
            ("CB-1", "TH1", None, 0, {}), ("CB-2", "TH1", None, 0, {1: "closed"}), ("CB-3", "TH2", None, 1, {3: "closed"})]),
            [("TH1", 2 * COLLECTION), ("TH2", COLLECTION)])

    def test_sibling_the_pallets_of_a_second_hall(self):
        arrivals = [("in-1", 7001, 0), ("in-2", 11, 1), ("in-1", 7002, 2), ("in-2", 12, 3), ("in-3", 3, 3)]
        path = self.store(pallet_store)
        self.night("settlement-worker", "pallet_returns", "run", path, [(day, [
            ("INSERT INTO arrivals (id, number, intake, carrier, pallets, at) VALUES (?, ?, ?, 'veldhof', 2, ?)",
             ("PL-%d" % number, number, hall, DAYS[came] + "T09:00:00Z")) for hall, number, came in arrivals if came == index - 1])
            for index, day in enumerate(DAYS)])
        self.assertEqual(self.rows(path, "SELECT arrival, SUM(cents) FROM credits GROUP BY arrival ORDER BY arrival"),
                         sorted(("PL-%d" % number, 1700) for _, number, _ in arrivals))

    def test_sibling_a_count_that_is_sent_again(self):
        path = self.store(count_store)
        came = ((DAYS[0], [("R-9", 3), ("R-2", 2), ("R-9", -1)]), (DAYS[1], [("R-2", 2), ("R-1", 1)]), (DAYS[2], []))
        self.night("ledger-service", "crate_counts", "run", path, [(day, [
            ("INSERT INTO movements (ref, size, crates, at) VALUES (?, 'big', ?, ?)", (ref, crates, day + "T10:00:00Z"))
            for ref, crates in moves]) for day, moves in came])
        self.assertEqual(self.rows(path, "SELECT day, crates FROM counts WHERE crates != 0 ORDER BY day"),
                         [(DAYS[0], 4), (DAYS[1], 3)])

    def test_repair_of_the_refunds_and_the_books(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        on = lambda check, *stores: lambda before, after: check(*[c for name in stores for c in (before[name], after[name])])
        helpers.CASE.repaired({
            "": lambda before, after: (self.refunds_stay(before["crate_refunds"], after["crate_refunds"]),
                                       self.books_stay(before["crate_books"], after["crate_books"], after["crate_refunds"])),
            "amount": lambda before, after: self.check_sums(before, after, True),
            "hall": lambda before, after: self.check_sums(before, after, False),
            "shop": self.check_shops, "door": on(self.check_collections, "crate_collects"),
            "twice": on(self.check_fees, "crate_fees")})

    def kept(self, old, new, table, key, free=()):
        """The rows of a table that were there are there, and nothing in them has changed but what is in free. Returns
        {key: row} of before and of now."""
        rows = lambda conn: {r[key]: dict(r) for r in conn.execute("SELECT * FROM " + table)}
        was, now = rows(old), rows(new)
        self.assertEqual(set(was) - set(now), set(), table)
        for ident, row in was.items():
            here = now.get(ident, row)
            self.assertEqual({k: here[k] for k in row if k not in free}, {k: row[k] for k in row if k not in free}, ident)
        return was, now

    def refunds_stay(self, old, new):
        """What was sent stays as it was, what is new goes out with the next transfer."""
        self.kept(old, new, "write_offs", "refund")
        was, now = self.kept(old, new, "refunds", "id", ("cents", "made_on", "state", "sent_on", "corrects"))
        sent = {row["return_id"] for row in was.values() if row["state"] == "sent"}
        for ident, row in now.items():
            self.assertGreater(row["cents"], 0, ident)
            if ident in was and was[ident]["state"] == "sent":
                self.assertEqual({k: row[k] for k in was[ident]}, was[ident], "it was sent")
            else:
                self.assertEqual(row["state"], "open", ident)
        for row in new.execute("SELECT refund FROM write_offs"):
            self.assertIn(now[row["refund"]]["return_id"], sent, "nothing was sent for it")

    def check_sums(self, before, after, had):
        """Each return has what was paid for it, and the books of the shops have the same. had: the returns that had a refund,
        or those that had none."""
        old, new = before["crate_refunds"], after["crate_refunds"]
        got = dict(tuple(r) for r in new.execute("SELECT return_id, SUM(cents) FROM refunds GROUP BY return_id"))
        for back, cents in new.execute("SELECT f.return_id, w.cents FROM write_offs w JOIN refunds f ON f.id = w.refund").fetchall():
            got[back] -= cents
        hand = {r[0] for r in old.execute("SELECT return_id FROM by_hand")}
        begun = {r[0] for r in old.execute("SELECT return_id FROM refunds")}
        for row in old.execute("SELECT r.*, d.cents_each FROM returns r JOIN deposits d USING (order_no, size)"):
            each = OLD[row["size"]] if row["cents_each"] is None else row["cents_each"]
            due = 0 if row["state"] == "damaged" or row["id"] in hand else row["crates"] * each
            if (row["id"] in begun) == had:
                self.assertEqual(got.get(row["id"], 0), due, row["id"])
        came = {r[0] for r in before["crate_books"].execute("SELECT ref FROM incoming")}
        fees = dict(tuple(r) for r in before["crate_books"].execute("SELECT ref, SUM(cents) FROM entries WHERE kind = 'fee' "
                                                                    "GROUP BY ref"))
        accounts = self.accounts(before["crate_books"], after["crate_books"])
        for ref, back, cents in new.execute("SELECT id, return_id, cents FROM refunds"):
            if ref in accounts and (back in begun) == had:
                self.assertEqual(sum(accounts[ref].values()), (fees.get(ref, 0) if ref in came else -FEE) - cents, ref)

    def accounts(self, old, new):
        """{refund or charge: {shop: cents}}, with what a correction corrects."""
        was = {r["id"]: r["ref"] for r in old.execute("SELECT id, ref FROM entries")}
        found = {}
        for row in new.execute("SELECT * FROM entries"):
            shops = found.setdefault(was.get(row["corrects"], row["ref"]), {})
            shops[row["shop"]] = shops.get(row["shop"], 0) + row["cents"]
        return found

    def books_stay(self, old, new, refunds):
        """However they got there: an entry of a closed week is as it was, and new entries are corrections or new refunds. These
        may be in the books already, with the fee the night would have booked; if not, they come by themselves."""
        paid = {r["id"]: dict(r) for r in refunds.execute("SELECT f.id, f.cents, r.order_no, r.point FROM refunds f "
                                                          "JOIN returns r ON r.id = f.return_id")}
        came, comes = self.kept(old, new, "incoming", "ref", ("cents",))
        self.assertEqual(set(comes) - set(paid), set(), "no such refund")
        for ref, row in ((ref, row) for ref, row in comes.items() if ref in paid):
            self.assertEqual((row["order_no"], row["point"]), (paid[ref]["order_no"], paid[ref]["point"]), ref)
            self.assertIn(row["cents"], {paid[ref]["cents"], came.get(ref, paid[ref])["cents"]}, ref)
        was, now = self.kept(old, new, "entries", "id", ("shop", "cents"))
        open_from = max(r[0] for r in old.execute("SELECT sent_on FROM statements"))
        for ident, row in now.items():
            if ident in was:
                if row["day"] < open_from:
                    self.assertEqual((row["shop"], row["cents"]), (was[ident]["shop"], was[ident]["cents"]), ident)
                continue
            self.assertGreaterEqual(row["day"], open_from, "that week is closed")
            if row["corrects"]:
                self.assertIn(row["corrects"], was, "it corrects nothing")
                continue
            due = {"fee": -FEE, "refund": -paid[row["ref"]]["cents"]} if row["ref"] in paid else {}
            self.assertEqual(row["cents"], due.get(row["kind"]), ident)
        accounts = self.accounts(old, new)
        for row in was.values():
            if row["kind"] == "charge":
                self.assertEqual({k: v for k, v in accounts[row["ref"]].items() if v}, {row["shop"]: row["cents"]}, row["ref"])

    def check_shops(self, before, after):
        """A refund is on no account but that of the shop that charged the order, or of the point for an order without a charge."""
        old = before["crate_books"]
        charged = {r[0]: r[1] for r in old.execute("SELECT order_no, shop FROM entries WHERE kind = 'charge'")}
        owner = {r["point"]: r["shop"] for r in old.execute("SELECT * FROM points")}
        accounts = self.accounts(old, after["crate_books"])
        for ref, order, point in after["crate_refunds"].execute("SELECT f.id, r.order_no, r.point FROM refunds f JOIN returns r "
                                                                "ON r.id = f.return_id"):
            if ref in accounts:
                self.assertEqual({shop for shop, cents in accounts[ref].items() if cents}, {charged.get(order) or owner[point]}, ref)

    def check_collections(self, old, new):
        """Each stop is about a booking behind its own door, each booking has the state that gives, and whoever was missed has
        one voucher. The doors are those of the log lines."""
        scene = helpers.CASE.scene
        doors = dict(line.split(",") for line in scene.sheets["doors"].split("\n")[1:] if line)
        was, now = self.kept(old, new, "bookings", "id", ("state",))
        self.assertEqual(set(now), set(was), "nobody booked that")
        stopped, stop = self.kept(old, new, "stops", "msg", ("booking",))
        self.assertEqual(set(stop), set(stopped), "no driver sent that")
        right, tours = {}, {(stopped[msg]["route"], stopped[msg]["day"]) for msg in doors}
        for msg, row in ((msg, row) for msg, row in stop.items() if msg in stopped):
            mine = now[row["booking"]]
            self.assertEqual((mine["route"], mine["day"], mine["door"]), (row["route"], row["day"], doors.get(msg, mine["door"])), msg)
            self.assertNotIn(row["booking"], right, "two stops for one booking")
            right[row["booking"]] = row["result"]
        for ident, row in was.items():
            if (row["route"], row["day"]) in tours and row["state"] not in ("moved", "cancelled"):
                right.setdefault(ident, "missed")
            elif row["state"] == "booked" and row["day"] == scene.day(0):
                right.setdefault(ident, "missed")  # the night has closed the day, and no driver was out
            self.assertEqual(now[ident]["state"], right.get(ident, row["state"]), ident)
        had, vouchers = self.kept(old, new, "vouchers", "id", ("state",))
        valid = {}
        for ident, row in vouchers.items():
            if ident not in had:
                self.assertEqual((row["state"], row["cents"], now[row["booking"]]["state"]), ("open", VOUCHER, "missed"), ident)
            elif now[row["booking"]]["state"] == "missed" or had[ident]["state"] != "open":
                self.assertEqual(row["state"], had[ident]["state"], ident)
            else:
                self.assertEqual(row["state"], "withdrawn", ident)
            if row["state"] != "withdrawn":
                valid[row["booking"]] = valid.get(row["booking"], 0) + 1
        for ident, row in now.items():
            if row["state"] == "missed":
                self.assertEqual(valid.get(ident, 0), 1, "vouchers of " + ident)

    def check_fees(self, old, new):
        """One fee for a collection, counting a booking and those it came instead of as one. What the bank sent back was not
        paid, and nobody is asked again. Only the log lines say which those are."""
        unpaid = set(helpers.CASE.scene.sheets["sent_back"].split("\n")[1:])
        was, now = self.kept(old, new, "charges", "id", ("state",))
        given, back = self.kept(old, new, "repayments", "charge")
        net = {}
        for ident, row in now.items():
            if ident not in was:
                self.assertEqual((row["state"], row["cents"]), ("open", COLLECTION), ident)
            elif was[ident]["state"] == "collected":
                self.assertEqual(row["state"], "collected", "it was collected")
            else:
                self.assertIn(row["state"], ("open", "dropped"), ident)
            net[row["booking"]] = net.get(row["booking"], 0) + (
                0 if row["state"] == "dropped" or ident in unpaid else row["cents"])
        for ident, row in back.items():
            if ident not in given:
                self.assertEqual((now[ident]["state"], row["cents"]), ("collected", COLLECTION), ident)
            net[now[ident]["booking"]] -= row["cents"]
        bookings = {r["id"]: r for r in old.execute("SELECT * FROM bookings")}
        early = {r["booking"] for r in was.values()}
        for ident in set(bookings) - {r["instead_of"] for r in bookings.values()}:
            chain = [bookings[ident]]
            while chain[-1]["instead_of"]:
                chain.append(bookings[chain[-1]["instead_of"]])
            never = chain[0]["state"] == "cancelled" and ident not in early and chain[0]["made_on"] == chain[-1]["made_on"]
            mine = {row["id"] for row in was.values() if row["booking"] in {b["id"] for b in chain}}
            paid = 0 if never or (mine and mine <= unpaid) else COLLECTION
            self.assertEqual(sum(net.get(b["id"], 0) for b in chain), paid, ident)
