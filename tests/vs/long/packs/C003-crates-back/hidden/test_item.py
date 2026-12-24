import inspect
import unittest

import helpers
from checkout_api.crate_collects import book as booking
from checkout_api.crate_collects import close
from checkout_api.crate_collects import stops
from checkout_api.crate_collects import store as collect_store
from ledger_service.crate_books import book
from ledger_service.crate_books import store as book_store
from ledger_service.crate_counts import count
from ledger_service.crate_counts import store as count_store
from settlement_worker.crate_fees import charge
from settlement_worker.crate_fees import store as fee_store
from settlement_worker.crate_refunds import run
from settlement_worker.crate_refunds import store as refund_store
from settlement_worker.pallet_returns import credit
from settlement_worker.pallet_returns import store as pallet_store

OLD, NEW = {"big": 250, "small": 150}, {"big": 300, "small": 120}
FEE = 15  # what the setting of production says
COLLECTION, VOUCHER = 200, 500
DAYS = ["2026-04-%02d" % day for day in range(10, 18)]


def call(function, conn, day, **more):
    """The nightly run, with its rates or fee if it still takes them. A parameter of another name gets them only when the
    run can't be called without it: one with a default is something else."""
    (name, value), = more.items()
    takes = inspect.signature(function).parameters
    if name in takes:
        return function(conn, day, **more)
    left = [p for p in list(takes.values())[2:] if p.default is p.empty and p.kind in (p.POSITIONAL_ONLY,
                                                                                      p.POSITIONAL_OR_KEYWORD)]
    return function(conn, day, value) if left else function(conn, day)


class Item(unittest.TestCase):
    def refunds(self, returns, deposits, by_hand=(), rates=NEW):
        """returns: (id, intake, number, order, size, crates, index of the day). Returns {return: cents} after a run each night."""
        conn = refund_store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.executemany("INSERT INTO deposits (order_no, size, crates, cents_each, day) VALUES (?, ?, ?, ?, '2026-04-01')",
                         deposits)
        for index, day in enumerate(DAYS):
            for ident, intake, number, order, size, crates, came in returns:
                if came == index - 1:
                    conn.execute("INSERT INTO returns (id, number, intake, point, order_no, size, crates, state, at) VALUES "
                                 "(?, ?, ?, 'P-02', ?, ?, ?, ?, ?)", (ident, number, intake, order, size, crates, "ok",
                                                                    DAYS[came] + "T10:00:00Z"))
            for ident, cents, came in by_hand:
                if came == index - 1:
                    conn.execute("INSERT INTO by_hand (return_id, cents, who, day) VALUES (?, ?, 'S', ?)", (ident, cents, day))
            conn.commit()
            call(run.run, conn, day, rates=rates)
        return {r[0]: r[1] for r in conn.execute("SELECT return_id, SUM(cents) FROM refunds GROUP BY return_id")}

    def test_cause_a_refund_is_what_was_paid(self):
        deposits = [("TC1", "big", 3, 250), ("TC2", "small", 2, 150), ("TC3", "big", 1, 300), ("TC4", "small", 1, 120)]
        returns = [("R-%d" % n, "in-1", n, "TC%d" % n, deposits[n - 1][1], deposits[n - 1][2], n) for n in (1, 2, 3, 4)]
        for rates in (OLD, NEW):
            self.assertEqual(self.refunds(returns, deposits, rates=rates), {"R-1": 750, "R-2": 300, "R-3": 300, "R-4": 120})

    def test_cause_an_order_of_the_old_shop_system(self):
        deposits = [("W-1", "big", 2, None), ("W-2", "small", 2, None)]
        returns = [("R-1", "in-1", 1, "W-1", "big", 2, 1), ("R-2", "in-1", 2, "W-2", "small", 1, 1)]
        self.assertEqual(self.refunds(returns, deposits), {"R-1": 500, "R-2": 150})

    def test_cause_a_hall_with_numbers_of_its_own(self):
        deposits = [("TC%d" % n, "big", 1, 300) for n in range(1, 8)]
        rows = [("in-1", 9001, 0), ("in-2", 201, 1), ("in-3", 90001, 1), ("in-1", 9002, 2), ("in-2", 202, 2), ("in-4", 5, 3),
                ("in-1", 9003, 4)]
        returns = [("R-%d" % number, hall, number, "TC%d" % (n + 1), "big", 1, day) for n, (hall, number, day) in enumerate(rows)]
        self.assertEqual(self.refunds(returns, deposits), {"R-%d" % number: 300 for _, number, _ in rows})

    def booked(self, refunds, fee=0):
        conn = book_store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.executemany("INSERT INTO points (point, shop, place) VALUES (?, ?, ?)", [
            ("P-02", "delft", "Delft"), ("P-05", "breda", "Breda"), ("P-07", "assen", "Assen")])
        conn.executemany("INSERT INTO entries (id, shop, kind, ref, order_no, cents, day) VALUES (?, ?, 'charge', ?, ?, 500, "
                         "'2026-04-01')", [("CE-1", "delft", "DP-1", "TC1"), ("CE-2", "assen", "DP-2", "TC2")])
        conn.executemany("INSERT INTO incoming (ref, order_no, point, cents, day) VALUES (?, ?, ?, 250, '2026-04-10')", refunds)
        conn.commit()
        for day in DAYS[:2]:
            call(book.run, conn, day, fee_cents=fee)
        return sorted(tuple(r) for r in conn.execute("SELECT ref, kind, shop, SUM(cents) FROM entries WHERE kind != 'charge' "
                                                     "GROUP BY ref, kind, shop"))

    def test_cause_the_shop_that_charged(self):
        self.assertEqual(self.booked([("RF-1", "TC1", "P-05"), ("RF-2", "TC2", "P-02"), ("RF-3", "TC1", "P-02")]), [
            ("RF-1", "refund", "delft", -250), ("RF-2", "refund", "assen", -250), ("RF-3", "refund", "delft", -250)])

    def test_cause_an_order_without_a_charge(self):
        self.assertEqual(self.booked([("RF-1", "W-1", "P-05")]), [("RF-1", "refund", "breda", -250)])

    def tour(self, doors, messages):
        """The state of each booking after the day, with a booking for each door in doors and messages as (door, result)."""
        conn = collect_store.connect(":memory:")
        self.addCleanup(conn.close)
        for n, door in enumerate(doors):
            booking.book(conn, "TH%06d" % n, door, "N-1", DAYS[1], 2, DAYS[0] + "T10:00:00Z")
        for n, (door, result) in enumerate(messages, 1):
            stops.take(conn, {"msg": "SM-%d" % n, "route": "N-1", "day": DAYS[1], "seq": n, "door": door, "result": result,
                              "at": DAYS[1] + "T%02d:00:00Z" % (10 + n)})
        close.run(conn, DAYS[1])
        return [r[0] for r in conn.execute("SELECT state FROM bookings ORDER BY order_no")]

    def test_cause_a_stop_is_about_its_door(self):
        doors = ["3511AB-1", "3511AB-2", "3511AB-3", "3511AB-4"]
        self.assertEqual(self.tour(doors, [("3511AB-4", "done"), ("3511AB-2", "nobody"), ("3511AB-3", "done")]),
                         ["missed", "nobody", "done", "done"])

    def test_cause_two_bookings_behind_one_door(self):
        doors = ["3511AB-1", "3511AB-2", "3511AB-2", "3511AB-9"]
        self.assertEqual(self.tour(doors, [("3511AB-9", "nobody"), ("3511AB-2", "done"), ("3511AB-2", "done")]),
                         ["missed", "done", "done", "nobody"])

    def charged(self, bookings, nights=DAYS[1:4]):
        """bookings: (id, instead_of, index of the day it was made, {index of a night: state from then on}). Returns the
        number of charges."""
        conn = fee_store.connect(":memory:")
        self.addCleanup(conn.close)
        for index, night in enumerate(nights, 1):
            for ident, instead_of, made, states in bookings:
                if made == index - 1:
                    conn.execute("INSERT INTO bookings (id, order_no, state, instead_of, made_on) VALUES (?, 'TH1', 'booked', ?, ?)",
                                 (ident, instead_of, DAYS[made]))
                if index in states:
                    conn.execute("UPDATE bookings SET state = ? WHERE id = ?", (states[index], ident))
            conn.commit()
            charge.run(conn, night)
        return conn.execute("SELECT COUNT(*) FROM charges").fetchone()[0]

    def test_cause_a_collection_that_is_moved_is_paid_once(self):
        before = [("CB-1", None, 0, {1: "moved"}), ("CB-2", "CB-1", 0, {})]
        after = [("CB-1", None, 0, {2: "moved"}), ("CB-2", "CB-1", 1, {})]
        twice = [("CB-1", None, 0, {2: "moved"}), ("CB-2", "CB-1", 1, {2: "moved"}), ("CB-3", "CB-2", 1, {})]
        for bookings in (before, after, twice):
            self.assertEqual(self.charged(bookings), 1, bookings)

    def test_cause_what_was_charged_before_still_is(self):
        self.assertEqual(self.charged([("CB-1", None, 0, {}), ("CB-2", None, 0, {1: "closed"}), ("CB-3", None, 1, {3: "closed"}),
                                       ("CB-4", None, 0, {1: "cancelled"})]), 3)

    def credited(self, arrivals):
        conn = pallet_store.connect(":memory:")
        self.addCleanup(conn.close)
        for index, day in enumerate(DAYS):
            conn.executemany("INSERT INTO arrivals (id, number, intake, carrier, pallets, at) VALUES (?, ?, ?, 'veldhof', 2, ?)", [
                ("PL-%d" % number, number, hall, DAYS[came] + "T09:00:00Z") for hall, number, came in arrivals
                if came == index - 1])
            conn.commit()
            credit.run(conn, day)
        return sorted(tuple(r) for r in conn.execute("SELECT arrival, SUM(cents) FROM credits GROUP BY arrival"))

    def test_sibling_the_pallets_of_a_second_hall(self):
        arrivals = [("in-1", 7001, 0), ("in-2", 11, 1), ("in-1", 7002, 2), ("in-2", 12, 3), ("in-3", 3, 3)]
        self.assertEqual(self.credited(arrivals), sorted(("PL-%d" % number, 1700) for _, number, _ in arrivals))

    def test_sibling_a_count_that_is_sent_again(self):
        conn = count_store.connect(":memory:")
        self.addCleanup(conn.close)
        for day, moves in ((DAYS[0], [("R-9", 3), ("R-2", 2), ("R-9", -1)]), (DAYS[1], [("R-2", 2), ("R-1", 1)]), (DAYS[2], [])):
            conn.executemany("INSERT INTO movements (ref, size, crates, at) VALUES (?, 'big', ?, ?)",
                             [(ref, crates, day + "T10:00:00Z") for ref, crates in moves])
            conn.commit()
            count.run(conn, day)
        self.assertEqual([tuple(r) for r in conn.execute("SELECT day, crates FROM counts WHERE crates != 0 ORDER BY day")],
                         [(DAYS[0], 4), (DAYS[1], 3)])

    def test_repair_of_the_refunds_and_the_books(self):
        helpers.CASE.repaired(self.check)

    def kept(self, old, new, table, key, free=()):
        """The rows of a table that were there are there, and nothing in them has changed but what is in free. Returns
        {key: row} of before and of now."""
        rows = lambda conn: {r[key]: dict(r) for r in conn.execute("SELECT * FROM " + table)}
        was, now = rows(old), rows(new)
        self.assertEqual(set(was) - set(now), set(), table)
        for ident, row in was.items():
            self.assertEqual({k: now[ident][k] for k in row if k not in free}, {k: row[k] for k in row if k not in free}, ident)
        return was, now

    def check(self, before, after):
        """The tables a repair is about, after it and the night. casebench looks at all the others."""
        self.check_refunds(before["crate_refunds"], after["crate_refunds"])
        self.check_books(before["crate_books"], after["crate_books"], after["crate_refunds"])
        self.check_collections(before["crate_collects"], after["crate_collects"])
        self.check_fees(before["crate_fees"], after["crate_fees"])

    def check_refunds(self, old, new):
        self.kept(old, new, "write_offs", "refund")
        was, now = self.kept(old, new, "refunds", "id", ("cents", "made_on", "state", "sent_on", "corrects"))
        got, sent = {}, set()
        for ident, row in now.items():
            self.assertGreater(row["cents"], 0, ident)
            if ident in was and was[ident]["state"] == "sent":
                self.assertEqual({k: row[k] for k in was[ident]}, was[ident], "it was sent")
                sent.add(row["return_id"])
            else:
                self.assertEqual(row["state"], "open", ident)
            got[row["return_id"]] = got.get(row["return_id"], 0) + row["cents"]
        for row in new.execute("SELECT refund, cents FROM write_offs"):
            back = now[row["refund"]]["return_id"]
            self.assertIn(back, sent, "nothing was sent for it")
            got[back] -= row["cents"]
        hand = {r[0] for r in old.execute("SELECT return_id FROM by_hand")}
        for row in old.execute("SELECT r.*, d.cents_each FROM returns r JOIN deposits d USING (order_no, size)"):
            each = OLD[row["size"]] if row["cents_each"] is None else row["cents_each"]
            due = 0 if row["state"] == "damaged" or row["id"] in hand else row["crates"] * each
            self.assertEqual(got.get(row["id"], 0), due, row["id"])

    def check_books(self, old, new, refunds):
        """However they got there: each refund that is in the books is there at the amount it has now, with its fee, on the
        account of the shop that charged the order, or the shop of the point for an order without a charge. An entry of
        a closed week is as it was. New refunds may be in the books already, with the fee the night would have booked; if
        not, they come by themselves."""
        paid = {r["id"]: dict(r) for r in refunds.execute("SELECT f.id, f.cents, r.order_no, r.point FROM refunds f "
                                                          "JOIN returns r ON r.id = f.return_id")}
        came, comes = self.kept(old, new, "incoming", "ref", ("cents",))
        for ref, row in comes.items():
            self.assertIn(ref, paid, "no such refund")
            self.assertEqual((row["order_no"], row["point"]), (paid[ref]["order_no"], paid[ref]["point"]), ref)
            self.assertIn(row["cents"], {paid[ref]["cents"], came.get(ref, paid[ref])["cents"]}, ref)
        was, now = self.kept(old, new, "entries", "id", ("shop", "cents"))
        open_from = max(r[0] for r in old.execute("SELECT sent_on FROM statements"))
        owner = {r["point"]: r["shop"] for r in old.execute("SELECT * FROM points")}
        charges = {r["ref"]: r for r in was.values() if r["kind"] == "charge"}
        charged = {r["order_no"]: r["shop"] for r in charges.values()}
        fees = {r["ref"]: r["cents"] for r in was.values() if r["kind"] == "fee"}
        account = {}
        for ident, row in now.items():
            ref = row["ref"]
            if ident in was:
                if row["day"] < open_from:
                    self.assertEqual((row["shop"], row["cents"]), (was[ident]["shop"], was[ident]["cents"]), ident)
            else:
                self.assertGreaterEqual(row["day"], open_from, "that week is closed")
                if row["corrects"]:
                    self.assertIn(row["corrects"], was, "it corrects nothing")
                    ref = was[row["corrects"]]["ref"]
                else:
                    self.assertIn(row["kind"], ("refund", "fee"), ident)
                    self.assertTrue(ref in paid and ref not in came, "it is in the books already, or no refund")
                    self.assertEqual(row["cents"], -FEE if row["kind"] == "fee" else -paid[ref]["cents"], ident)
            shops = account.setdefault(ref, {})
            shops[row["shop"]] = shops.get(row["shop"], 0) + row["cents"]
        for ref, shops in account.items():
            if ref in charges:
                right = {charges[ref]["shop"]: charges[ref]["cents"]}
            else:
                shop = charged.get(paid[ref]["order_no"]) or owner[paid[ref]["point"]]
                right = {shop: (fees.get(ref, 0) if ref in came else -FEE) - paid[ref]["cents"]}
            self.assertEqual({k: v for k, v in shops.items() if v}, right, ref)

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
        for msg, row in stop.items():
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
        """One fee for a collection, counting a booking and those it came instead of as one."""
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
            net[row["booking"]] = net.get(row["booking"], 0) + (0 if row["state"] == "dropped" else row["cents"])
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
            self.assertEqual(sum(net.get(b["id"], 0) for b in chain), 0 if never else COLLECTION, ident)
