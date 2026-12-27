import datetime as dt
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.quota_limits import store as limit_store
from checkout_api.quota_picks import store as pick_store
from ledger_service.quota_books import store as book_store
from ledger_service.quota_usage import store as usage_store
from settlement_worker.quota_goodwill import store as goodwill_store
from settlement_worker.quota_refunds import store as refund_store

OIL, COFFEE, EGGS = "P-1001", "P-1002", "P-1003"
UT, TI = "utrecht", "tilburg"


def later(day, days):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=days)).isoformat()


def plain(addition):
    """A front door, however it was typed: what the pages and the test of the repo say makes no difference."""
    return "".join(c for c in addition.lower() if c not in " -.")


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

    def sql(self, path, sql, values=()):
        conn = sqlite3.connect(path)
        rows = conn.execute(sql, values).fetchall()
        conn.commit()
        conn.close()
        return rows

    # -- the picking ------------------------------------------------------------------------------

    def picking(self, limits):
        """limits: {(hall, article): units}."""
        self.picks, self.limits, self.number = self.store(pick_store), self.store(limit_store), 0
        for (hall, product), units in limits.items():
            self.sql(self.limits, "INSERT INTO limits VALUES (?, ?, ?, 'buyer')", (hall, product, units))

    def order(self, day, units, product=OIL, hall=UT, postcode="3500AB", house="7", addition="", state="open"):
        self.number += 1
        order = "Q%02d" % self.number
        self.sql(self.picks, "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            order, hall, postcode, house, addition, day, "%sT09:%02d:00Z" % (later(day, -1), self.number), state))
        self.sql(self.picks, "INSERT INTO lines VALUES (?, ?, 'x', ?)", (order, product, units))
        return order

    def pick(self, day):
        helpers.play("checkout-api", self.picks, [[
            "checkout_api.quota_picks", "--store", self.picks, "run", "--day", day, "--limits", self.limits]])

    def off(self):
        """{order: units that came off}."""
        return dict(self.sql(self.picks, "SELECT order_no, SUM(units) FROM removals GROUP BY order_no"))

    def test_cause_flat_every_flat_has_its_own(self):
        self.picking({(UT, OIL): 2})
        for addition in ("1", "2", "12", "", "a", "b"):
            self.order("2026-04-07", 2, addition=addition)
        self.pick("2026-04-07")
        for addition in ("3", "21"):
            self.order("2026-04-08", 2, addition=addition)
        self.pick("2026-04-08")
        self.assertEqual(self.off(), {})

    def test_cause_flat_one_door_however_it_is_typed(self):
        self.picking({(UT, OIL): 2})
        self.order("2026-04-07", 2, addition="2")
        self.order("2026-04-07", 2, addition="b", house="9")
        self.order("2026-04-07", 2, house="11")
        self.pick("2026-04-07")
        same = [self.order("2026-04-08", 1, addition=addition) for addition in ("-2", "2.")]
        same.append(self.order("2026-04-08", 1, addition="B", house="9"))
        same.append(self.order("2026-04-08", 1, house="11"))
        self.order("2026-04-08", 2, addition="2", postcode="3500CD")
        self.order("2026-04-08", 2, addition="2", house="8")
        self.pick("2026-04-08")
        self.assertEqual(self.off(), dict.fromkeys(same, 1))

    def test_cause_week_is_the_day_and_the_six_before_it(self):
        self.picking({(UT, OIL): 2})
        for house, first in (("1", "2026-04-07"), ("2", "2026-04-08")):
            self.order(first, 2, house=house)
            self.pick(first)
        again = self.order("2026-04-14", 2, house="1")
        within = self.order("2026-04-14", 2, house="2")
        self.pick("2026-04-14")
        self.assertEqual(self.off(), {within: 2}, "a week later is a new week, six days later is not: %s" % again)

    def test_cause_week_does_not_start_again_on_a_monday(self):
        self.picking({(UT, OIL): 2})
        self.order("2026-04-11", 2)
        self.pick("2026-04-11")
        monday = self.order("2026-04-13", 1)
        self.pick("2026-04-13")
        self.assertEqual(self.off(), {monday: 1})

    def buyer(self, hall, product, units):
        helpers.play("checkout-api", self.picks, [[
            "checkout_api.quota_limits", "--store", self.limits, "set", "--hall", hall, "--product", product, "--units",
            str(units), "--by", "buyer"]])

    def test_cause_stale_a_maximum_that_was_raised_holds_the_same_week(self):
        self.picking({(UT, OIL): 2, (TI, OIL): 2, (UT, COFFEE): 2})
        for hall, house in ((UT, "1"), (TI, "2")):
            self.order("2026-04-06", 2, hall=hall, house=house)
        self.order("2026-04-06", 2, product=COFFEE, house="3")
        self.pick("2026-04-06")
        self.buyer(TI, OIL, 4)
        self.order("2026-04-08", 4, hall=TI, house="4")
        stays = self.order("2026-04-08", 4, house="5")
        coffee = self.order("2026-04-08", 4, product=COFFEE, house="6")
        self.pick("2026-04-08")
        self.buyer(UT, OIL, 4)
        self.buyer(UT, COFFEE, 3)
        self.order("2026-04-09", 4, house="7")
        one = self.order("2026-04-09", 4, product=COFFEE, house="8")
        self.pick("2026-04-09")
        self.assertEqual(self.off(), {stays: 2, coffee: 2, one: 1})

    def test_cause_stale_a_maximum_that_was_taken_down_holds(self):
        self.picking({(UT, OIL): 4})
        self.order("2026-04-07", 4, house="1")
        self.pick("2026-04-07")
        self.buyer(UT, OIL, 2)
        less = self.order("2026-04-08", 4, house="2")
        self.pick("2026-04-08")
        self.assertEqual(self.off(), {less: 2})

    # -- the money --------------------------------------------------------------------------------

    def test_cause_carry_what_the_desk_puts_back_comes_off_its_own_order(self):
        path = self.store(refund_store)
        self.sql(path, "INSERT INTO prices VALUES ('P-1004', 'Formula', 1399, 0)")
        self.sql(path, "INSERT INTO prices VALUES ('P-1001', 'Oil', 319, 0)")
        facts = (("QX-1", "A", "P-1004", 2), ("QX-2", "B", "P-1001", 1), ("QX-3", "C", "P-1004", 1), ("QX-4", "A", "P-1004", -1),
                 ("QX-5", "C", "P-1004", -1))
        for removal, order, product, units in facts:
            self.sql(path, "INSERT INTO facts VALUES (?, ?, ?, 'x', ?, '2026-04-07')", (removal, order, product, units))
        helpers.play("settlement-worker", path, [["settlement_worker.quota_refunds", "--store", path, "run", "--day",
                                                  "2026-04-08"]])
        self.assertEqual(self.sql(path, "SELECT order_no, SUM(cents) FROM refunds GROUP BY order_no ORDER BY order_no"),
                         [("A", 1399), ("B", 319), ("C", 0)])

    def test_cause_skip_every_row_of_a_night_is_booked(self):
        path = self.store(book_store)
        conn = sqlite3.connect(path)
        rows = [("QF-%d" % n, 100) for n in range(10000, 12900)] + [("TL-%d" % n, 150) for n in range(3000, 3100)]
        conn.executemany("INSERT INTO incoming VALUES (?, 'A', 'zuilen', ?, '2026-04-08', 'picks')", rows)
        conn.commit()
        conn.close()
        helpers.play("ledger-service", path, [["ledger_service.quota_books", "--store", path, "book", "--day", "2026-04-08"]])
        self.assertEqual(sorted(self.sql(path, "SELECT ref, cents FROM entries")), sorted((ref, -cents) for ref, cents in rows))

    # -- the sibling and the neighbour that is fine ----------------------------------------------

    def test_sibling_a_voucher_for_each_front_door(self):
        path = self.store(goodwill_store)
        facts = (("QX-1", "7", "1", "2026-04-07"), ("QX-2", "7", "2", "2026-04-07"), ("QX-3", "7", "-1", "2026-04-09"),
                 ("QX-4", "9", "b", "2026-04-07"), ("QX-5", "9", "B.", "2026-04-13"), ("QX-6", "9", "b", "2026-04-14"),
                 ("QX-7", "7", "21", "2026-04-09"), ("QX-8", "8", "1", "2026-04-09"))
        for removal, house, addition, day in facts:
            self.sql(path, "INSERT INTO facts VALUES (?, 'A', '3500AB', ?, ?, 1, ?)", (removal, house, addition, day))
        helpers.play("settlement-worker", path, [["settlement_worker.quota_goodwill", "--store", path, "run", "--day",
                                                  "2026-04-15"]])
        self.assertEqual(sorted(r for r, in self.sql(path, "SELECT removal FROM goodwill WHERE state = 'given'")),
                         ["QX-1", "QX-2", "QX-4", "QX-6", "QX-7", "QX-8"])

    def test_sibling_the_buyers_count_buildings(self):
        path = self.store(usage_store)
        for order, house, addition in (("A", "1", "1"), ("B", "1", "2"), ("C", "2", "")):
            self.sql(path, "INSERT INTO facts VALUES (?, 'utrecht', '3500AB', ?, ?, 'P-1001', 2, '2026-04-07')",
                     (order, house, addition))
        helpers.play("ledger-service", path, [["ledger_service.quota_usage", "--store", path, "run", "--day", "2026-04-07"]])
        self.assertEqual(self.sql(path, "SELECT units, buildings FROM counts"), [(6, 2)])

    # -- the repair -------------------------------------------------------------------------------

    def test_repair_of_what_was_taken_off_and_the_money(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({
            "": self.check_stays,
            "flat": lambda before, after: (self.check_made_good(before, after, "flat"), self.check_vouchers(before, after)),
            "week": lambda before, after: self.check_made_good(before, after, "week"),
            "stale": lambda before, after: self.check_made_good(before, after, "stale"),
            "carry": self.check_refunds, "skip": self.check_books})

    def rows(self, conn, sql, values=()):
        return [dict(row) for row in conn.execute(sql, values)]

    def keyed(self, conn, table, key):
        return {row[key]: row for row in self.rows(conn, "SELECT * FROM " + table)}

    def owed(self, before):
        """{removal: (units that came off without cause, the faults that can be behind it, order)} from the records as they
        were handed out, and from what the buyers changed, which only the log lines say."""
        picks, limits = before["quota_picks"], before["quota_limits"]
        changes = [line.split(",") for line in helpers.CASE.scene.sheets["changes"].split("\n") if line]
        orders = self.keyed(picks, "orders", "order_no")
        lines = {(row["order_no"], row["product"]): row["units"] for row in self.rows(picks, "SELECT * FROM lines")}
        removals = self.rows(picks, "SELECT * FROM removals")
        of_line, of_building = {}, {}
        for row in removals:
            of_line.setdefault((row["order_no"], row["product"]), []).append(row)
        for (order, product), units in lines.items():
            mine = orders[order]
            of_building.setdefault((mine["postcode"], mine["house"], product), []).append((mine, units))
        today = {(r["hall"], r["product"]): r["units"] for r in self.rows(limits, "SELECT * FROM limits")}

        def limit_at(hall, product, at):
            history = sorted((c for c in changes if (c[0], c[1]) == (hall, product)), key=lambda c: c[2])
            held = [c for c in history if c[2] <= at]
            if held:
                return int(held[-1][3])
            return int(history[0][4]) if history else today.get((hall, product))

        found = {}
        for row in removals:
            if row["units"] <= 0:
                continue
            order, product = orders[row["order_no"]], row["product"]
            line, limit = lines[(row["order_no"], product)], limit_at(row["hall"], product, row["at"])
            had, others, week_before = 0, False, False
            first = later(order["day"], -6)
            for other, units in of_building[(order["postcode"], order["house"], product)]:
                key = lambda o: (o["day"], o["placed_at"], o["order_no"])
                if other["state"] != "picked" or key(other) >= key(order):
                    continue
                same = plain(other["addition"]) == plain(order["addition"])
                others = others or (not same and other["day"] >= later(order["day"], -7))
                week_before = week_before or (same and other["day"] == later(order["day"], -7))
                if same and other["day"] >= first:
                    had += units - sum(x["units"] for x in of_line.get((other["order_no"], product), []) if x["at"] < row["at"])
            right = 0 if limit is None else max(0, min(line, had + line - limit))
            back = -sum(x["units"] for x in of_line[(row["order_no"], product)] if x["of_removal"] == row["id"])
            traits = {name for name, there in (("flat", others), ("week", week_before), ("stale", row["limit_units"] != limit))
                      if there}
            found[row["id"]] = (max(0, row["units"] - back - right), traits, row["order_no"])
        return found

    def check_made_good(self, before, after, fault):
        now = {row["removal"]: row["units"] for row in self.rows(after["quota_picks"], "SELECT * FROM makegoods")}
        for removal, (units, traits, _) in self.owed(before).items():
            if fault in traits:
                self.assertEqual(now.get(removal, 0), units, "%s: made good for %s" % (fault, removal))

    def check_stays(self, before, after):
        """No make-good but for what came off without cause, and one sorry for each order that has one."""
        owed = self.owed(before)
        now = {row["removal"]: row["units"] for row in self.rows(after["quota_picks"], "SELECT * FROM makegoods")}
        traited = {removal for removal, (_, traits, _) in owed.items() if traits}
        self.assertEqual({removal: units for removal, units in now.items() if removal not in traited},
                         {removal: units for removal, (units, _, _) in owed.items() if units and removal not in traited})
        was, notices = (self.keyed(side["quota_notices"], "notices", "id") for side in (before, after))
        for ident, row in was.items():
            self.assertEqual(notices.get(ident), row, "a notice that was sent")
        sorry = [row for ident, row in notices.items() if row["kind"] == "sorry"]
        self.assertEqual(sorted(row["order_no"] for row in sorry),
                         sorted({order for units, _, order in owed.values() if units}))
        for row in sorry:
            self.assertIn(row["ref"], (None, ""), "a sorry is for an order")
            self.assertIn(row["state"], ("queued", "sent"), row["id"])
        for ident, row in notices.items():
            if ident not in was and row["kind"] != "sorry":
                self.assertNotIn(row["ref"], {r["ref"] for r in was.values()}, "told twice")

    def check_refunds(self, before, after):
        old, new = before["quota_refunds"], after["quota_refunds"]
        prices = self.keyed(old, "prices", "product")
        facts = self.keyed(old, "facts", "removal")
        hand = {facts[r]["order_no"] for r in self.keyed(old, "by_hand", "removal")}
        was, now = self.keyed(old, "refunds", "id"), self.keyed(new, "refunds", "id")
        for ident, row in was.items():
            here = now.get(ident, {})
            if row["state"] == "sent":
                self.assertEqual(here, row, "it was sent")
            else:
                self.assertEqual({k: v for k, v in here.items() if k != "cents"}, {k: v for k, v in row.items() if k != "cents"})
        had, have = {}, {}
        for rows, by_order in ((was, had), (now, have)):
            for row in rows.values():
                by_order.setdefault(row["order_no"], []).append(row)
        for order in sorted(set(had) | set(have)):
            kept, mine = had.get(order, []), have.get(order, [])
            if order in hand:
                self.assertEqual(sorted(r["id"] for r in mine), sorted(r["id"] for r in kept), order + " was settled at the till")
                continue
            due = sum(facts[r]["units"] * prices[facts[r]["product"]]["cents"] for r in {x["removal"] for x in kept + mine})
            sent = sum(r["cents"] for r in kept if r["state"] == "sent")
            if due < sent and all(r["state"] == "sent" for r in kept):
                due = sent  # too much went out: we do not take it back
            self.assertEqual(sum(r["cents"] for r in mine), due, order)
            for row in mine:
                if row["id"] not in was:
                    self.assertEqual(row["state"], "open", row["id"])
                    self.assertEqual(facts[row["removal"]]["order_no"], order, row["id"])
                    if kept:
                        self.assertEqual({r["state"] for r in kept}, {"sent"}, "an open one is changed in place: " + order)
                        self.assertIn(row["corrects"], [r["id"] for r in kept], row["id"])

    def check_books(self, before, after):
        old, new = before["quota_books"], after["quota_books"]
        today = helpers.CASE.scene.day(0)
        refunds = self.keyed(after["quota_refunds"], "refunds", "id")
        first = self.keyed(before["quota_refunds"], "refunds", "id")
        closed = {(r["shop"], r["week"]) for r in self.rows(old, "SELECT * FROM statements")}
        shut = lambda row: (row["shop"], later(row["day"], -dt.date.fromisoformat(row["day"]).weekday())) in closed
        was, now = self.keyed(old, "entries", "id"), self.keyed(new, "entries", "id")
        came = self.keyed(old, "incoming", "ref")
        shop_of = {}
        for ident, row in was.items():
            here = now.get(ident, {})
            shop_of[row["ref"]] = row["shop"]
            fixed = [k for k in row if k != "cents" or shut(row) or row["ref"] not in refunds]
            self.assertEqual({k: here.get(k) for k in fixed}, {k: row[k] for k in fixed}, ident)
        orders = {row["order_no"]: row["shop"] for row in self.rows(old, "SELECT * FROM incoming WHERE source = 'picks'")}
        for ident, row in now.items():
            if ident in was:
                continue
            self.assertTrue(row["ref"] in refunds or row["ref"] in came, "an entry for nothing: " + ident)
            self.assertEqual(row["shop"], shop_of.get(row["ref"], came.get(row["ref"], {}).get("shop",
                             orders.get(row["order_no"]))), ident)
            if row["ref"] in shop_of:
                self.assertEqual((row["kind"], row["day"]), ("correction", today), ident)
                self.assertEqual(was.get(row["corrects"], {}).get("ref"), row["ref"], "it corrects another refund or none: " + ident)
            else:
                self.assertEqual((row["kind"], row["day"]), ("refund", today), ident)
        for ref, refund in refunds.items():
            if ref not in first and not refund["corrects"]:
                continue  # made for what came off today: the night books it
            self.assertEqual(sum(r["cents"] for r in now.values() if r["ref"] == ref), -refund["cents"], ref)
        comes = self.keyed(new, "incoming", "ref")
        for ref, row in came.items():
            if ref not in shop_of and ref not in refunds:  # paid at a till and never booked
                self.assertEqual(sum(r["cents"] for r in now.values() if r["ref"] == ref), -row["cents"], ref)
        for ref, row in came.items():
            here = comes.get(ref, {})
            self.assertEqual({k: v for k, v in here.items() if k != "cents"}, {k: v for k, v in row.items() if k != "cents"}, ref)
            self.assertIn(here.get("cents"), (row["cents"], refunds.get(ref, row)["cents"]), ref)
        for ref, row in comes.items():
            if ref not in came:
                refund = refunds.get(ref, {})
                self.assertEqual((row["order_no"], row["cents"], row["shop"], row["source"]),
                                 (refund.get("order_no"), refund.get("cents"), orders.get(refund.get("order_no")), "picks"), ref)

    def check_vouchers(self, before, after):
        old, new = before["quota_goodwill"], after["quota_goodwill"]
        facts = self.keyed(old, "facts", "removal")
        was, now = self.keyed(old, "goodwill", "removal"), self.keyed(new, "goodwill", "removal")
        door = lambda r: (facts[r]["postcode"], facts[r]["house"], plain(facts[r]["addition"]))
        given = [(door(r), facts[r]["day"]) for r, row in was.items() if row["state"] == "given"]
        for removal in sorted(was, key=lambda r: (facts[r]["day"], int(r[3:]))):
            row, state, day = was[removal], was[removal]["state"], facts[removal]["day"]
            if state == "none" and not any(d == door(removal) and later(day, -6) <= on <= day for d, on in given):
                given.append((door(removal), day))
                row = dict(row, state="given", cents=200)
            here = now.get(removal, {})
            self.assertEqual((here.get("order_no"), here.get("state"), here.get("cents")),
                             (row["order_no"], row["state"], row["cents"]), removal)
