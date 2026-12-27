import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.give_ups import doors, offer
from checkout_api.give_ups import store as gift_store
from ledger_service.give_books import store as book_store
from ledger_service.give_leaflets import store as leaflet_store
from settlement_worker.give_backs import store as back_store
from settlement_worker.give_matches import store as match_store
from settlement_worker.give_payouts import store as payout_store


class Item(unittest.TestCase):
    """The jobs of a night run as the night runs them, by their command. The checkout has no job: its two ways in are called."""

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

    def change(self, path, *statements):
        conn = sqlite3.connect(path)
        for sql, values in statements:
            conn.execute(sql, values)
        conn.commit()
        conn.close()

    def night(self, repo, module, command, path, day, *more):
        helpers.play(repo, path, [["%s.%s" % (repo.replace("-", "_"), module), "--store", path, command, "--day", day] + list(more)])

    def calendar(self, path, months, turns):
        self.change(path, *[("INSERT INTO months VALUES (?, ?)", row) for row in months],
                    *[("INSERT INTO turns VALUES (?, ?, 'x')", row) for row in turns])

    def checkout(self, months, turns):
        path = self.store(gift_store)
        self.calendar(path, months, turns)
        conn = gift_store.connect(path)
        self.addCleanup(conn.close)
        return path, conn

    def take(self, conn, order, ticked, at, step=100, total=1210):
        offer.take(conn, {"order": order, "shop": "delft", "total_cents": total, "step": step, "ticked_at": ticked, "at": at,
                          "deliver_on": at[:10]})
        conn.commit()
        return conn.execute("SELECT charity FROM gifts WHERE order_no = ?", (order,)).fetchone()[0]

    def test_cause_screen_a_charity_that_steps_down_in_a_month(self):
        path, conn = self.checkout([("2027-03-01", "2027-03-28"), ("2027-03-29", "2027-04-25"), ("2027-05-03", "2027-05-30")], [
            ("2027-03-01T00:00:00Z", "animal-rest"), ("2027-03-29T00:00:00Z", "reading-friends"),
            ("2027-05-03T00:00:00Z", "animal-rest"), ("2027-05-12T12:00:00Z", "meal-table")])
        t = "2027-03-%02dT%s:00Z"
        may = "2027-05-12T%s:00Z"
        got = [self.take(conn, "TC1", t % (2, "09:00"), t % (2, "09:05"))]
        self.change(path, ("INSERT INTO turns VALUES ('2027-03-10T14:00:00Z', 'meal-table', 'x')", ()))
        got += [self.take(conn, "TC2", t % (10, "14:01"), t % (10, "14:05")),
                self.take(conn, "TC3", t % (10, "13:30"), t % (10, "15:00")),  # shown before the change
                self.take(conn, "TC4", t % (10, "13:59"), t % (11, "08:00")),  # shown the day before
                self.take(conn, "TC5", t % (12, "09:00"), t % (12, "09:05"), step=500)]
        self.change(path, ("INSERT INTO turns VALUES ('2027-03-18T08:00:00Z', 'play-yard', 'x')", ()))
        got += [self.take(conn, "TC6", t % (18, "09:00"), t % (18, "09:05")),  # a second change
                self.take(conn, "TC7", "2027-03-28T23:00:00Z", "2027-03-29T07:00:00Z"),
                self.take(conn, "TC8", "2027-03-30T09:00:00Z", "2027-03-30T09:05:00Z"),
                # a change before the first order that the process takes in the month
                self.take(conn, "TC9", may % "13:00", may % "13:05"), self.take(conn, "TC10", may % "11:00", may % "13:10")]
        self.assertEqual(got, ["animal-rest", "meal-table", "animal-rest", "animal-rest", "meal-table", "play-yard", "play-yard",
                               "reading-friends", "meal-table", "animal-rest"])

    def test_cause_fiver_the_step_that_was_chosen_counts_at_the_door(self):
        path, conn = self.checkout([("2027-07-05", "2027-08-01")], [("2027-07-05T00:00:00Z", "animal-rest")])
        for order, step in (("TC1", 500), ("TC2", 100), ("TC3", 500), ("TC4", 500), ("TC5", 500)):
            self.take(conn, order, "2027-07-07T09:00:00Z", "2027-07-07T09:05:00Z", step=step, total=4210)
        offer.cancel(conn, "TC5")
        for order, total in (("TC1", 3910), ("TC2", 3910), ("TC3", 3000), ("TC4", 3910), ("TC4", 3720), ("TC5", 3910),
                             ("TC9", 100)):
            doors.correct(conn, {"order": order, "total_cents": total, "at": "2027-07-07T20:00:00Z"})
        conn.commit()
        self.assertEqual(self.rows(path, "SELECT order_no, total_cents, door_cents, cents FROM gifts ORDER BY order_no"), [
            ("TC1", 4210, 3910, 90), ("TC2", 4210, 3910, 90), ("TC3", 4210, 3000, 0), ("TC4", 4210, 3720, 280),
            ("TC5", 4210, None, 290)])

    def gifts(self, path, rows):
        """rows: (order, charity, step, total, door, cents, state, day placed, day delivered)."""
        self.change(path, *[("INSERT INTO gifts VALUES (?, 'delft', ?, ?, ?, ?, ?, ?, ?, ?)",
                             (o, c, step, total, door, cents, state, placed + "T10:00:00Z", came))
                            for o, c, step, total, door, cents, state, placed, came in rows])

    def month_world(self):
        """A store of the checkout with two months and a change of charity in the second."""
        path = self.store(gift_store)
        self.calendar(path, [("2027-01-04", "2027-01-31"), ("2027-02-01", "2027-02-28")], [
            ("2027-01-04T00:00:00Z", "animal-rest"), ("2027-02-01T00:00:00Z", "reading-friends"),
            ("2027-02-10T12:00:00Z", "meal-table")])
        self.gifts(path, [
            ("TC1", "animal-rest", 100, 990, None, 10, "ok", "2027-01-20", "2027-01-20"),
            ("TC2", "animal-rest", 100, 980, None, 20, "ok", "2027-01-28", "2027-02-02"),
            ("TC3", "reading-friends", 100, 970, None, 30, "ok", "2027-02-09", "2027-02-12"),
            ("TC4", "meal-table", 500, 960, None, 40, "ok", "2027-02-11", "2027-02-11"),
            ("TC5", "reading-friends", 100, 950, None, 50, "cancelled", "2027-02-02", "2027-02-05"),
            ("TC6", "reading-friends", 100, 940, None, 60, "ok", "2027-02-11", "2027-02-12"),
            ("W-1", "", 100, 930, None, 70, "ok", "2027-02-03", "2027-02-03"),
            ("W-2", "", 100, 920, None, 80, "ok", "2027-02-12", "2027-02-12")])
        return path

    def test_cause_ahead_each_gift_to_its_own_charity(self):
        gifts, path = self.month_world(), self.store(payout_store)
        for day in ("2027-02-01", "2027-03-01", "2027-03-02"):
            self.night("settlement-worker", "give_payouts", "run", path, day, "--gifts", gifts)
        lines = self.rows(path, "SELECT l.order_no, p.month, p.charity, l.cents FROM lines l JOIN payouts p ON p.id = l.payout "
                                "ORDER BY l.order_no")
        sums = self.rows(path, "SELECT month, charity, SUM(cents) FROM payouts GROUP BY month, charity ORDER BY 1, 2")
        self.assertEqual((lines, sums), ([
            ("TC1", "2027-01-04", "animal-rest", 10), ("TC2", "2027-02-01", "animal-rest", 20),
            ("TC3", "2027-02-01", "reading-friends", 30), ("TC4", "2027-02-01", "meal-table", 40),
            ("TC6", "2027-02-01", "reading-friends", 60), ("W-1", "2027-02-01", "reading-friends", 70),
            ("W-2", "2027-02-01", "meal-table", 80)], [
            ("2027-01-04", "animal-rest", 10), ("2027-02-01", "animal-rest", 20), ("2027-02-01", "meal-table", 120),
            ("2027-02-01", "reading-friends", 160)]))

    def test_cause_whole_all_of_what_was_charged(self):
        gifts, path = self.store(gift_store), self.store(back_store)
        day = "2027-01-11"
        self.gifts(gifts, [(order, "animal-rest", step, total, door, cents, state, day, day) for order, step, total, door, cents,
                           state in (("TC1", 100, 3000, 2700, 40, "ok"), ("TC2", 100, 3000, 2700, 41, "ok"),
                                     ("TC3", 100, 3000, 2700, 42, "ok"), ("TC4", 500, 3210, None, 290, "ok"),
                                     ("TC5", 100, 3000, None, 44, "ok"), ("TC6", 100, 3000, 2700, 45, "ok"),
                                     ("TC7", 100, 3000, None, 46, "cancelled"), ("TC8", 100, 3000, None, 0, "ok"),
                                     ("TC9", 500, 3210, 2710, 290, "ok"))])
        refund = "INSERT INTO refunds VALUES (?, ?, ?, 'goods', ?)"
        self.change(path, *[(refund, (ident, order, cents, on)) for ident, order, cents, on in (
            ("RG-1", "TC1", 2700, day), ("RG-2", "TC2", 1500, day), ("RG-4", "TC3", 2699, day), ("RG-5", "TC4", 3210, day),
            ("RG-6", "TC5", 2999, day), ("RG-7", "TC6", 3000, day), ("RG-8", "TC7", 3000, day), ("RG-9", "TC8", 3000, day),
            ("RG-10", "TC9", 2000, day))])
        self.night("settlement-worker", "give_backs", "run", path, "2027-01-12", "--gifts", gifts)
        self.change(path, (refund, ("RG-3", "TC2", 1200, "2027-01-12")), (refund, ("RG-11", "TC9", 710, "2027-01-12")))
        for on in ("2027-01-13", "2027-01-14"):
            self.night("settlement-worker", "give_backs", "run", path, on, "--gifts", gifts)
        self.assertEqual(self.rows(path, "SELECT order_no, COUNT(*), SUM(cents) FROM backs GROUP BY order_no ORDER BY order_no"), [
            ("TC1", 1, 40), ("TC2", 1, 41), ("TC4", 1, 290), ("TC6", 1, 45), ("TC9", 1, 290)])

    def test_cause_late_the_books_follow_a_gift_that_changes(self):
        gifts, path = self.store(gift_store), self.store(book_store)
        self.calendar(gifts, [("2027-01-04", "2027-01-31")], [("2027-01-04T00:00:00Z", "animal-rest")])
        self.gifts(gifts, [(order, charity, 100, 1000, None, cents, "ok", "2027-01-11", "2027-01-15") for order, charity, cents in (
            ("TC1", "animal-rest", 40), ("TC2", "animal-rest", 41), ("TC3", "animal-rest", 0), ("TC4", "animal-rest", 43),
            ("TC5", "animal-rest", 44), ("TC6", "animal-rest", 45), ("W-1", "", 46))])
        book = lambda day: self.night("ledger-service", "give_books", "book", path, day, "--gifts", gifts)
        book("2027-01-12")
        first = self.rows(path, "SELECT * FROM entries ORDER BY id")
        set_cents = "UPDATE gifts SET cents = ?, door_cents = 900 WHERE order_no = ?"
        self.change(gifts, (set_cents, (90, "TC1")), (set_cents, (0, "TC2")), (set_cents, (55, "TC3")),
                    ("UPDATE gifts SET charity = 'meal-table' WHERE order_no = 'TC4'", ()),
                    ("UPDATE gifts SET state = 'cancelled' WHERE order_no = 'TC5'", ()))
        book("2027-01-16")
        self.change(gifts, (set_cents, (20, "TC1")))
        book("2027-01-17")
        book("2027-01-18")
        held = self.rows(path, "SELECT order_no, charity, SUM(cents) FROM entries GROUP BY order_no, charity HAVING SUM(cents) != 0 "
                               "ORDER BY order_no, charity")
        totals = self.rows(path, "SELECT charity, cents FROM totals WHERE cents != 0 ORDER BY charity")
        self.assertEqual((held, totals), ([
            ("TC1", "animal-rest", 20), ("TC3", "animal-rest", 55), ("TC4", "meal-table", 43), ("TC6", "animal-rest", 45),
            ("W-1", "animal-rest", 46)], [("animal-rest", 166), ("meal-table", 43)]))
        kept = {row[0]: row for row in self.rows(path, "SELECT * FROM entries")}
        self.assertEqual([kept.get(row[0]) for row in first], first, "an entry is never changed")

    def test_sibling_a_match_goes_by_the_charity_of_the_gift(self):
        gifts = self.month_world()
        for charity, want in (("reading-friends", [("TC3", 30), ("TC6", 60), ("W-1", 70)]),
                              ("animal-rest", [("TC2", 20)]), ("meal-table", [("TC4", 40), ("W-2", 80)])):
            path = self.store(match_store)
            self.night("settlement-worker", "give_matches", "match", path, "2027-03-02", "--month", "2027-02-01", "--charity",
                       charity, "--gifts", gifts)
            self.assertEqual(self.rows(path, "SELECT order_no, cents FROM matches ORDER BY order_no"), want, charity)

    def test_sibling_the_leaflets_go_by_the_day_of_delivery(self):
        gifts, path = self.month_world(), self.store(leaflet_store)
        self.night("ledger-service", "give_leaflets", "make", path, "2027-02-02", "--gifts", gifts)
        self.assertEqual(self.rows(path, "SELECT order_no, charity FROM leaflets"), [("TC2", "reading-friends")])

    def test_repair_of_the_round_ups(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({
            "": self.stays, "screen": self.check_screen, "ahead": self.check_paid, "whole": self.check_backs,
            "fiver": self.check_door, "late": self.check_books})

    # -- what is right, worked out from the records as they were handed out ---------------------------

    def table(self, conn, name, key):
        return {tuple(row[k] for k in key): dict(row) for row in conn.execute("SELECT * FROM " + name)}

    def gifts_of(self, before):
        """{order: row} with the charity the customer saw, which is in the log lines, and the gift of what he was charged."""
        shown = dict(line.split(",") for line in helpers.CASE.scene.sheets["ticked"].split("\n")[1:] if line)
        turns = [tuple(row) for row in before["give_ups"].execute("SELECT from_at, charity FROM turns ORDER BY from_at")]
        found = {}
        for (order,), row in self.table(before["give_ups"], "gifts", ("order_no",)).items():
            if row["charity"]:
                row["right"] = row["charity"] = shown.get(order, row["charity"])
            else:
                row["right"] = [name for at, name in turns if at <= row["placed_at"][:10] + "T23:59:59Z"][-1]
            if row["door_cents"] is not None and row["state"] == "ok":
                row["cents"] = -row["door_cents"] % row["step"]
            found[order] = row
        return found

    def stays(self, before, after):
        """No record is taken out, and what was written stays as it was."""
        for module, name, key, free in (("give_ups", "gifts", ("order_no",), ("charity", "cents")),
                                        ("give_payouts", "payouts", ("id",), ()), ("give_payouts", "lines", ("payout", "order_no"), ()),
                                        ("give_payouts", "adjustments", ("id",), ()), ("give_thanks", "messages", ("id",), ()),
                                        ("give_backs", "backs", ("id",), ()), ("give_books", "entries", ("id",), ())):
            was, now = self.table(before[module], name, key), self.table(after[module], name, key)
            self.assertEqual(set(was) - set(now), set(), name)
            for ident, row in was.items():
                if ident not in now:
                    continue  # said above
                self.assertEqual({k: now[ident][k] for k in row if k not in free}, {k: row[k] for k in row if k not in free},
                                 "%s %s" % (name, ident))
        self.assertEqual(set(self.table(after["give_ups"], "gifts", ("order_no",))),
                         set(self.table(before["give_ups"], "gifts", ("order_no",))), "no order was placed")
        books = after["give_books"]
        summed = sorted(tuple(row) for row in books.execute("SELECT charity, SUM(cents) FROM entries GROUP BY charity"))
        self.assertEqual(sorted(tuple(row) for row in books.execute("SELECT charity, cents FROM totals")), summed, "totals")
        old = set(self.table(before["give_backs"], "backs", ("id",)))
        for ident, row in self.table(after["give_backs"], "backs", ("id",)).items():
            self.assertTrue(ident in old or row["state"] == "open", "nothing was sent for it")

    def check_screen(self, before, after):
        now = self.table(after["give_ups"], "gifts", ("order_no",))
        for order, row in self.gifts_of(before).items():
            self.assertEqual(now[(order,)]["charity"], row["charity"], order)

    def check_door(self, before, after):
        now = self.table(after["give_ups"], "gifts", ("order_no",))
        for order, row in self.gifts_of(before).items():
            self.assertEqual(now[(order,)]["cents"], row["cents"], order)

    def check_paid(self, before, after):
        """For each paid month, each order is at its own charity, and whoever was told another one has one more message."""
        gifts, payouts = self.gifts_of(before), after["give_payouts"]
        paid, got = {}, {}
        for payout, order, cents, month, charity in payouts.execute(
                "SELECT l.payout, l.order_no, l.cents, p.month, p.charity FROM lines l JOIN payouts p ON p.id = l.payout"):
            paid[(month, order, gifts[order]["right"])] = cents
            got[(month, order, charity)] = got.get((month, order, charity), 0) + cents
        for row in payouts.execute("SELECT * FROM adjustments"):
            key = (row["month"], row["order_no"], row["charity"])
            got[key] = got.get(key, 0) + row["cents"]
        self.assertEqual({k: v for k, v in got.items() if v}, paid)
        was = self.table(before["give_thanks"], "messages", ("order_no",))
        said = {}
        for row in after["give_thanks"].execute("SELECT * FROM messages"):
            said.setdefault(row["order_no"], []).append((row["kind"], row["charity"], row["cents"]))
        for (order,), row in was.items():
            want = (gifts[order]["right"], row["cents"])
            first = ("thanks", row["charity"], row["cents"])
            more = [] if (row["charity"], row["cents"]) == want else [("correction",) + want]
            self.assertEqual(sorted(said[order]), sorted([first] + more), order)
        self.assertEqual(set(said), {order for (order,) in was}, "a month that is not paid has no message")

    def check_backs(self, before, after):
        gifts = self.gifts_of(before)
        refunded = dict(tuple(row) for row in before["give_backs"].execute(
            "SELECT order_no, SUM(cents) FROM refunds GROUP BY order_no"))
        want = {(row["order_no"],): (1, row["cents"]) for row in self.table(before["give_backs"], "backs", ("id",)).values()}
        for order, cents in refunded.items():
            row = gifts.get(order)
            if row and row["state"] == "ok" and row["cents"] and cents >= (
                    row["total_cents"] if row["door_cents"] is None else row["door_cents"]):
                want.setdefault((order,), (1, row["cents"]))
        got = {(row[0],): (row[1], row[2]) for row in after["give_backs"].execute(
            "SELECT order_no, COUNT(*), SUM(cents) FROM backs GROUP BY order_no")}
        self.assertEqual(got, want)

    def check_books(self, before, after):
        """The books say what the checkout says after the repair. Whether that is right is for the other checks."""
        turns = [tuple(row) for row in before["give_ups"].execute("SELECT from_at, charity FROM turns ORDER BY from_at")]
        want = {}
        for row in after["give_ups"].execute("SELECT * FROM gifts"):
            charity = row["charity"] or [name for at, name in turns if at <= row["placed_at"][:10] + "T23:59:59Z"][-1]
            if row["state"] == "ok" and row["cents"]:
                want[(row["order_no"], charity)] = row["cents"]
        got = {(row[0], row[1]): row[2] for row in after["give_books"].execute(
            "SELECT order_no, charity, SUM(cents) FROM entries GROUP BY order_no, charity") if row[2]}
        today = helpers.CASE.scene.day(0)  # an order of today is booked by the night, which may not have run yet
        fresh = {row[0] for row in after["give_ups"].execute("SELECT order_no FROM gifts WHERE substr(placed_at, 1, 10) >= ?",
                                                              (today,))}
        off = sorted(k for k in set(got) | set(want) if k[0] not in fresh and got.get(k) != want.get(k))
        self.assertEqual([(k, got.get(k), want.get(k)) for k in off[:9]], [], "%d entries are off" % len(off))
        self.assertEqual(set(got.items()) - set(want.items()), set(), "of today too, what is booked is right")
