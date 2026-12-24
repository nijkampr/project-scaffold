import inspect
import unittest

import helpers
from ledger_service.crate_books import book
from ledger_service.crate_books import store as book_store
from ledger_service.crate_counts import count
from ledger_service.crate_counts import store as count_store
from settlement_worker.crate_refunds import run
from settlement_worker.crate_refunds import store as refund_store
from settlement_worker.pallet_returns import credit
from settlement_worker.pallet_returns import store as pallet_store

OLD, NEW = {"big": 250, "small": 150}, {"big": 300, "small": 120}
FEE = 15  # what the setting of production says
DAYS = ["2026-04-%02d" % day for day in range(10, 18)]


def call(function, conn, day, more):
    """The nightly run, whether or not it still takes the rates or the fee."""
    takes = [p for p in inspect.signature(function).parameters.values() if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
    return function(conn, day, more) if len(takes) > 2 else function(conn, day)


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
            call(run.run, conn, day, rates)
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
            call(book.run, conn, day, fee)
        return sorted(tuple(r) for r in conn.execute("SELECT ref, kind, shop, SUM(cents) FROM entries WHERE kind != 'charge' "
                                                     "GROUP BY ref, kind, shop"))

    def test_cause_the_shop_that_charged(self):
        self.assertEqual(self.booked([("RF-1", "TC1", "P-05"), ("RF-2", "TC2", "P-02"), ("RF-3", "TC1", "P-02")]), [
            ("RF-1", "refund", "delft", -250), ("RF-2", "refund", "assen", -250), ("RF-3", "refund", "delft", -250)])

    def test_cause_an_order_without_a_charge(self):
        self.assertEqual(self.booked([("RF-1", "W-1", "P-05")]), [("RF-1", "refund", "breda", -250)])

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

    def same(self, old, new, table):
        """No row of a table is gone or changed. A column may have come with it, and a row."""
        names = [r[1] for r in old.execute("PRAGMA table_info(%s)" % table)]
        sql = "SELECT %s FROM %s" % (", ".join(names), table)
        self.assertEqual(set(map(tuple, old.execute(sql))) - set(map(tuple, new.execute(sql))), set(), table)

    def check(self, before, after):
        self.check_refunds(before["crate_refunds"], after["crate_refunds"])
        self.check_books(before["crate_books"], after["crate_books"], after["crate_refunds"])
        for module, table in (("crate_deposits", "deposits"), ("pallet_returns", "arrivals"), ("pallet_returns", "credits"),
                              ("crate_counts", "movements"), ("crate_counts", "counts")):
            old, new = before[module], after[module]
            self.same(old, new, table)
            many = "SELECT COUNT(*) FROM " + table
            self.assertEqual(old.execute(many).fetchone()[0], new.execute(many).fetchone()[0], table)

    def check_refunds(self, old, new):
        for table in ("deposits", "returns", "by_hand", "write_offs"):
            self.same(old, new, table)
        rows = lambda conn: {r["id"]: r for r in conn.execute("SELECT * FROM refunds")}
        was, now = rows(old), rows(new)
        self.assertEqual(set(was) - set(now), set())
        for ident, row in was.items():
            if row["state"] == "sent":
                self.assertEqual([now[ident][k] for k in row.keys()], list(row), "it was sent")
            else:
                self.assertEqual((now[ident]["return_id"], now[ident]["state"]), (row["return_id"], "open"))
        got, sent = {}, set()
        for ident, row in now.items():
            self.assertGreater(row["cents"], 0, ident)
            if ident not in was:
                self.assertEqual(row["state"], "open", ident)
            elif row["state"] == "sent":
                sent.add(row["return_id"])
            got[row["return_id"]] = got.get(row["return_id"], 0) + row["cents"]
        for row in new.execute("SELECT refund, cents FROM write_offs"):
            back = now[row["refund"]]["return_id"]
            self.assertIn(back, sent, "nothing was sent for it")
            got[back] -= row["cents"]
        hand = {r[0] for r in old.execute("SELECT return_id FROM by_hand")}
        today = old.execute("SELECT MAX(made_on) FROM refunds").fetchone()[0]
        for row in old.execute("SELECT r.*, d.cents_each FROM returns r JOIN deposits d USING (order_no, size)"):
            each = OLD[row["size"]] if row["cents_each"] is None else row["cents_each"]
            due = 0 if row["state"] == "damaged" or row["id"] in hand else row["crates"] * each
            if row["at"] >= today and row["id"] not in got:
                continue  # its turn is tonight
            self.assertEqual(got.get(row["id"], 0), due, row["id"])

    def check_books(self, old, new, refunds):
        """However they got there: each refund that is in the books is there at the amount it has now, with its fee, on the
        account of the shop that charged the order, or the shop of the point for an order without a charge. An entry of
        a closed week is as it was. New refunds may be in the books already; if not, they come by themselves."""
        for table in ("points", "statements"):
            self.same(old, new, table)
        rows = lambda conn, table, key: {r[key]: dict(r) for r in conn.execute("SELECT * FROM " + table)}
        paid = {r["id"]: dict(r) for r in refunds.execute("SELECT f.id, f.cents, r.order_no, r.point FROM refunds f "
                                                          "JOIN returns r ON r.id = f.return_id")}
        came, comes = rows(old, "incoming", "ref"), rows(new, "incoming", "ref")
        self.assertEqual(set(came) - set(comes), set())
        for ref, row in comes.items():
            self.assertIn(ref, paid, "no such refund")
            self.assertEqual((row["order_no"], row["point"]), (paid[ref]["order_no"], paid[ref]["point"]), ref)
            self.assertIn(row["cents"], {paid[ref]["cents"], came.get(ref, paid[ref])["cents"]}, ref)
            self.assertEqual(row["day"], came.get(ref, row)["day"], ref)
        was, now = rows(old, "entries", "id"), rows(new, "entries", "id")
        self.assertEqual(set(was) - set(now), set())
        open_from = max(r[0] for r in old.execute("SELECT sent_on FROM statements"))
        owner = {r["point"]: r["shop"] for r in old.execute("SELECT * FROM points")}
        charged = {r["order_no"]: r["shop"] for r in was.values() if r["kind"] == "charge"}
        account, fees = {}, {r["ref"]: r["cents"] for r in was.values() if r["kind"] == "fee"}
        for ident, row in now.items():
            ref = row["ref"]
            if ident in was:
                fixed = ("kind", "ref", "order_no", "day") + (("shop", "cents") if row["day"] < open_from else ())
                self.assertEqual([row[k] for k in fixed], [was[ident][k] for k in fixed], ident)
            else:
                self.assertGreaterEqual(row["day"], open_from, "that week is closed")
                if row["corrects"]:
                    self.assertIn(row["corrects"], was, "it corrects nothing")
                    ref = was[row["corrects"]]["ref"]
                else:
                    self.assertIn(row["kind"], ("refund", "fee"), ident)
                    self.assertTrue(ref in paid and ref not in came, "it is in the books already, or no refund")
                    if row["kind"] == "fee":
                        self.assertEqual(row["cents"], -FEE, ident)
                        fees[ref] = row["cents"]
            shops = account.setdefault(ref, {})
            shops[row["shop"]] = shops.get(row["shop"], 0) + row["cents"]
        charges = {r["ref"]: r for r in was.values() if r["kind"] == "charge"}
        for ref, shops in account.items():
            if ref in charges:
                right = {charges[ref]["shop"]: charges[ref]["cents"]}
            else:
                shop = charged.get(paid[ref]["order_no"]) or owner[paid[ref]["point"]]
                right = {shop: fees.get(ref, 0) - paid[ref]["cents"]}
            self.assertEqual({k: v for k, v in shops.items() if v}, right, ref)
