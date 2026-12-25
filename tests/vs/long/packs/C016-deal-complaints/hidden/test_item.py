import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.deal_gifts import store as gift_store
from checkout_api.deal_prices import store as price_store
from checkout_api.deal_vouchers import store as code_store
from ledger_service.deal_books import store as book_store
from settlement_worker.deal_claims import store as claim_store
from settlement_worker.deal_repays import store as repay_store

SUN, MON, TUE, WED = "2026-04-12", "2026-04-13", "2026-04-14", "2026-04-15"


class Item(unittest.TestCase):
    """Each module is run by its command, the way production runs it. What a function in it is called or takes is up to whoever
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

    def play(self, repo, module, path, steps):
        """steps: lists of (SQL, values), and commands of the module as [command, argument, ...]."""
        name = "%s.%s" % (repo.replace("-", "_"), module)
        helpers.play(repo, path, [step if isinstance(step[0], tuple) else [name, "--store", path] + step for step in steps])

    def priced(self, deals, orders):
        """deals: (id, sku, kind, percent, buy, pay, first, last). orders: (order, time placed, basket, [(time, more)]). Returns
        {(order, sku): (units, cents off)}."""
        path = self.store(price_store)
        steps = [[("INSERT INTO products VALUES (?, 200)", (sku,)) for sku in ("SKU-1", "SKU-2", "SKU-3")]
                 + [("INSERT INTO deals VALUES (?, ?, ?, ?, ?, ?, ?, ?)", deal) for deal in deals]]
        for order, at, basket, later in orders:
            steps.append(["place", "--order", order, "--shop", "delft", "--at", at, "--delivery", WED, "--basket", basket])
            steps += [["add", "--order", order, "--at", when, "--basket", more] for when, more in later]
        self.play("checkout-api", "deal_prices", path, steps)
        return {(order, sku): (units, off) for order, sku, units, off in self.rows(
            path, "SELECT order_no, sku, units, discount_cents FROM lines")}

    def test_cause_price_after_midnight_an_order_keeps_its_day(self):
        deals = [("DL-1", "SKU-1", "off", 25, None, None, SUN, SUN), ("DL-2", "SKU-2", "off", 25, None, None, MON, MON)]
        self.assertEqual(self.priced(deals, [
            ("NW1", SUN + "T23:00:00Z", "SKU-1=2", [(MON + "T00:30:00Z", "SKU-2=1")]),
            ("NW2", SUN + "T22:00:00Z", "SKU-1=1,SKU-2=1", [(MON + "T04:30:00Z", "SKU-1=1")]),
            ("NW3", MON + "T00:10:00Z", "SKU-2=1", [(MON + "T04:00:00Z", "SKU-2=1,SKU-1=1")])]), {
            ("NW1", "SKU-1"): (2, 100), ("NW1", "SKU-2"): (1, 0), ("NW2", "SKU-1"): (2, 100), ("NW2", "SKU-2"): (1, 0),
            ("NW3", "SKU-2"): (2, 100), ("NW3", "SKU-1"): (1, 0)})

    def test_cause_price_a_group_over_all_the_order_holds(self):
        deals = [("DL-3", "SKU-3", "multi", None, 3, 2, SUN, SUN)]
        self.assertEqual(self.priced(deals, [
            ("NW1", SUN + "T10:00:00Z", "SKU-3=2", [(SUN + "T11:00:00Z", "SKU-3=1")]),
            ("NW2", SUN + "T23:00:00Z", "SKU-3=1", [(MON + "T01:00:00Z", "SKU-3=2")])]),
            {("NW1", "SKU-3"): (3, 200), ("NW2", "SKU-3"): (3, 200)})

    def asked(self, asks):
        """asks: (order, code, goods). Returns the cents off of each order after all of them."""
        path = self.store(code_store)
        steps = [[("INSERT INTO vouchers VALUES (?, ?, 'open', NULL, NULL)", row) for row in (("V-1", 500), ("V-2", 750))]]
        steps += [["ask", "--order", order, "--code", code, "--goods", str(goods), "--at", "%sT10:%02d:00Z" % (SUN, n),
                   "--delivery", MON] for n, (order, code, goods) in enumerate(asks)]
        self.play("checkout-api", "deal_vouchers", path, steps)
        return dict(self.rows(path, "SELECT order_no, cents FROM orders"))

    def test_cause_code_an_order_that_asks_again_keeps_it(self):
        self.assertEqual(self.asked([("NW1", "V-1", 4000), ("NW2", "V-2", 4000), ("NW1", "V-1", 4000), ("NW2", "V-2", 5200),
                                     ("NW2", "V-2", 5200)]), {"NW1": 500, "NW2": 750})

    def test_cause_code_another_order_does_not_get_it(self):
        self.assertEqual(self.asked([("NW1", "V-1", 4000), ("NW2", "V-1", 4000), ("NW3", "V-2", 2000)]),
                         {"NW1": 500, "NW2": 0, "NW3": 0})

    def repaid(self, lines, shorts):
        """lines: (order, sku, units, each, off, kind). shorts: (short, order, sku, missing). Returns {(order, sku): cents}."""
        path = self.store(repay_store)
        steps = [[("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?)", line + (SUN,)) for line in lines]
                 + [("INSERT INTO shorts VALUES (?, ?, ?, ?, ?)", short + (SUN,)) for short in shorts],
                 ["run", "--day", MON]]
        self.play("settlement-worker", "deal_repays", path, steps)
        return {(order, sku): cents for order, sku, cents in self.rows(
            path, "SELECT s.order_no, s.sku, SUM(r.cents) FROM repays r JOIN shorts s ON s.id = r.short_id GROUP BY 1, 2")}

    def test_cause_repay_a_group_deal_at_the_shelf_price(self):
        lines = [("NW1", "SKU-1", 3, 200, 200, "multi"), ("NW2", "SKU-2", 3, 150, 150, "multi"),
                 ("NW3", "SKU-1", 4, 100, 200, "multi")]
        shorts = [("SH-1", "NW1", "SKU-1", 1), ("SH-2", "NW2", "SKU-2", 2), ("SH-3", "NW3", "SKU-1", 3)]
        self.assertEqual(self.repaid(lines, shorts), {("NW1", "SKU-1"): 200, ("NW2", "SKU-2"): 300, ("NW3", "SKU-1"): 200})

    def test_cause_repay_never_more_than_the_line_cost(self):
        lines = [("NW1", "SKU-1", 3, 200, 200, "multi"), ("NW2", "SKU-2", 6, 100, 200, "multi")]
        shorts = [("SH-1", "NW1", "SKU-1", 2), ("SH-2", "NW1", "SKU-1", 1), ("SH-3", "NW2", "SKU-2", 2),
                  ("SH-4", "NW2", "SKU-2", 3)]
        self.assertEqual(self.repaid(lines, shorts), {("NW1", "SKU-1"): 400, ("NW2", "SKU-2"): 400})

    def test_cause_repay_what_cost_the_same_comes_back_at_what_it_cost(self):
        lines = [("NW1", "SKU-1", 3, 200, 150, "off"), ("NW2", "SKU-2", 3, 200, 0, "")]
        shorts = [("SH-1", "NW1", "SKU-1", 2), ("SH-2", "NW2", "SKU-2", 2)]
        self.assertEqual(self.repaid(lines, shorts), {("NW1", "SKU-1"): 300, ("NW2", "SKU-2"): 400})

    def claimed(self, packed):
        """packed: (order, shop, hall that packed it, units). breda is a shop of tilburg, delft one of utrecht. Returns
        {order: (hall, cents)}."""
        path = self.store(claim_store)
        steps = [[("INSERT INTO shops VALUES (?, ?)", row) for row in (("breda", "tilburg"), ("delft", "utrecht"))]
                 + [("INSERT INTO shares VALUES ('DL-1', ?, ?)", row) for row in (("utrecht", 20), ("tilburg", 31))]]
        steps += [["take", "--msg", "PM-%d" % n, "--order", order, "--sku", "SKU-1", "--deal", "DL-1", "--units", str(units),
                   "--shop", shop, "--hall", hall, "--day", SUN] for n, (order, shop, hall, units) in enumerate(packed)]
        steps.append(["run", "--day", MON])
        self.play("settlement-worker", "deal_claims", path, steps)
        return {order: (hall, cents) for order, hall, cents in self.rows(
            path, "SELECT order_no, hall, SUM(cents) FROM claims GROUP BY order_no, hall")}

    def test_cause_claim_the_south_packed_in_the_north(self):
        self.assertEqual(self.claimed([("NW1", "breda", "utrecht", 2)]), {"NW1": ("utrecht", 40)})

    def test_cause_claim_the_hall_that_packed_it(self):
        self.assertEqual(self.claimed([("NW1", "delft", "tilburg", 2), ("NW2", "delft", "utrecht", 1),
                                       ("NW3", "breda", "tilburg", 3)]),
                         {"NW1": ("tilburg", 62), "NW2": ("utrecht", 20), "NW3": ("tilburg", 93)})

    def booked(self, *nights):
        """nights: [(message, order, rev, cents) that came in] per day. Returns {order: cents on the account}."""
        path = self.store(book_store)
        steps = []
        for day, next_day, came in zip((SUN, MON, TUE), (MON, TUE, WED), nights):
            steps += [[("INSERT INTO incoming VALUES (?, ?, ?, 'delft', ?, ?)", row + (day,)) for row in came]] if came else []
            steps.append(["book", "--day", next_day])
        self.play("ledger-service", "deal_books", path, steps)
        return dict(self.rows(path, "SELECT order_no, SUM(cents) FROM entries GROUP BY order_no"))

    def test_cause_book_a_message_that_says_the_same_again(self):
        self.assertEqual(self.booked([("MS-1", "NW1", 1, 300), ("MS-2", "NW2", 1, 90)], [("MS-3", "NW1", 2, 300)], []),
                         {"NW1": -300, "NW2": -90})

    def test_cause_book_an_older_message_that_comes_late(self):
        self.assertEqual(self.booked([("MS-2", "NW1", 2, 500)], [("MS-1", "NW1", 1, 300)], []), {"NW1": -500})

    def test_cause_book_the_account_has_what_the_last_one_says(self):
        self.assertEqual(self.booked(
            [("MS-1", "NW1", 1, 300), ("MS-2", "NW2", 1, 90), ("MS-3", "NW2", 2, 140)],
            [("MS-4", "NW1", 2, 500)], [("MS-5", "NW1", 3, 450)]), {"NW1": -450, "NW2": -140})

    def test_sibling_a_gift_stays_with_its_order(self):
        path = self.store(gift_store)
        steps = [[("INSERT INTO codes VALUES (?, ?, 'open', NULL)", row) for row in (("G-1", "SKU-8"), ("G-2", "SKU-9"))]]
        steps += [["ask", "--order", order, "--code", code, "--at", "%sT10:0%d:00Z" % (SUN, n)] for n, (order, code) in enumerate(
            (("NW1", "G-1"), ("NW1", "G-1"), ("NW2", "G-1"), ("NW3", "G-2"), ("NW3", "G-2")))]
        self.play("checkout-api", "deal_gifts", path, steps)
        self.assertEqual(self.rows(path, "SELECT order_no, gift FROM orders ORDER BY order_no"),
                         [("NW1", "SKU-8"), ("NW2", None), ("NW3", "SKU-9")])

    def test_repair_of_what_each_fault_has_spoiled(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        on = lambda check, name: lambda before, after: check(before[name], after[name])
        helpers.CASE.repaired({
            "": self.left_alone,
            "price": on(self.prices, "deal_prices"), "code": on(self.codes, "deal_vouchers"),
            "repay": on(self.repays, "deal_repays"), "claim": on(self.claims, "deal_claims"),
            "book": on(self.books, "deal_books")})

    @staticmethod
    def table(conn, name, *key):
        return {tuple(row[k] for k in key): dict(row) for row in conn.execute("SELECT * FROM " + name)}

    def left_alone(self, before, after):
        """What was there is there. What is done with is as it was, and what is new is as the pages say."""
        charged = {name: {r[0] for r in before[name].execute("SELECT order_no FROM orders WHERE state = 'charged'")}
                   for name in ("deal_prices", "deal_vouchers")}
        tables = (
            ("deal_prices", "orders", ("order_no",), lambda r: r["state"] == "charged", ("shop", "placed_at", "delivery_day")),
            ("deal_prices", "lines", ("order_no", "sku"), lambda r: r["order_no"] in charged["deal_prices"], ("units",)),
            ("deal_prices", "credits", ("id",), lambda r: True, ()),
            ("deal_vouchers", "orders", ("order_no",), lambda r: r["state"] == "charged", ("code", "goods_cents")),
            ("deal_vouchers", "credits", ("id",), lambda r: True, ()),
            ("deal_repays", "repays", ("id",), lambda r: r["state"] == "sent", ("short_id", "order_no")),
            ("deal_claims", "claims", ("id",), lambda r: r["state"] == "sent", ("order_no", "sku", "deal")),
            ("deal_books", "entries", ("id",), lambda r: True, ()))
        for store, name, key, done, always in tables:
            was, now = self.table(before[store], name, *key), self.table(after[store], name, *key)
            self.assertEqual(set(was) - set(now), set(), name)
            for ident, row in was.items():
                kept = tuple(row) if done(row) else always
                self.assertEqual({k: now.get(ident, row)[k] for k in kept}, {k: row[k] for k in kept}, (name, ident))
        for ident, row in self.table(after["deal_repays"], "repays", "id").items():
            if ident not in self.table(before["deal_repays"], "repays", "id"):
                self.assertEqual((row["state"], row["cents"] > 0), ("open", True), ident)
        closed = max(r[0] for r in before["deal_books"].execute("SELECT sent_on FROM statements"))
        had = self.table(before["deal_books"], "entries", "id")
        self.assertEqual([i for i, r in self.table(after["deal_books"], "entries", "id").items()
                          if i not in had and r["day"] < closed], [], "that week is closed")

    def credits(self, old, new):
        """{order: cents} of the credits that are new."""
        had, found = {r[0] for r in old.execute("SELECT id FROM credits")}, {}
        for ident, order, cents in new.execute("SELECT id, order_no, cents FROM credits"):
            if ident not in had:
                found[order] = found.get(order, 0) + cents
        return found

    def prices(self, old, new):
        """An order has the deals of the day it was placed."""
        deals = [dict(r) for r in old.execute("SELECT * FROM deals")]
        orders = self.table(old, "orders", "order_no")
        open_lines, over = {}, {}
        for line in old.execute("SELECT * FROM lines"):
            order = orders[(line["order_no"],)]
            day = order["placed_at"][:10]
            deal = next((d for d in deals if d["sku"] == line["sku"] and d["first_day"] <= day <= d["last_day"]), None)
            less = 0
            if deal and deal["kind"] == "off":
                less = line["each_cents"] * deal["percent"] // 100 * line["units"]
            elif deal:
                less = line["units"] // deal["buy"] * (deal["buy"] - deal["pay"]) * line["each_cents"]
            if order["state"] == "open":
                open_lines[(line["order_no"], line["sku"])] = less
            else:
                over[line["order_no"]] = over.get(line["order_no"], 0) + less - line["discount_cents"]
        now = self.table(new, "lines", "order_no", "sku")
        opened = {key[0] for key in open_lines}
        self.assertEqual({k: r["discount_cents"] for k, r in now.items() if k[0] in opened}, open_lines)
        self.assertEqual(self.credits(old, new), {order: cents for order, cents in over.items() if cents > 0})

    def codes(self, old, new):
        """An order has the code that is its own."""
        held = {code: (cents, order) for code, cents, order in old.execute("SELECT code, cents, order_no FROM vouchers")}
        self.assertEqual({code: (cents, order if held.get(code, (0, None))[1] else None) for code, cents, order in new.execute(
            "SELECT code, cents, order_no FROM vouchers")}, held, "no code comes, goes or changes hands")
        worth = dict(tuple(r) for r in old.execute("SELECT o.order_no, v.cents FROM orders o JOIN vouchers v ON v.code = o.code "
                                                   "AND v.order_no = o.order_no WHERE o.cents = 0"))
        was = self.table(old, "orders", "order_no")
        now = self.table(new, "orders", "order_no")
        self.assertEqual({k[0]: now[k]["cents"] for k, r in was.items() if r["state"] == "open"},
                         {k[0]: worth.get(k[0], r["cents"]) for k, r in was.items() if r["state"] == "open"})
        self.assertEqual(self.credits(old, new), {o: c for o, c in worth.items() if was[(o,)]["state"] == "charged"})

    def repays(self, old, new):
        """Each line that was short has what the page says, and no more repays than that."""
        hand = {r[0] for r in old.execute("SELECT short_id FROM by_hand")}
        lines = self.table(old, "lines", "order_no", "sku")
        missing = {}
        for row in old.execute("SELECT * FROM shorts"):
            if row["id"] not in hand:
                missing[(row["order_no"], row["sku"])] = missing.get((row["order_no"], row["sku"]), 0) + row["missing"]
        due = {}
        for key, gone in missing.items():
            line = lines[key]
            paid = line["units"] * line["each_cents"] - line["discount_cents"]
            due[key] = min(gone * line["each_cents"], paid) if line["kind"] == "multi" else paid * gone // line["units"]
        got = {}
        for order, sku, cents in new.execute("SELECT s.order_no, s.sku, r.cents FROM repays r JOIN shorts s ON s.id = r.short_id"):
            got[(order, sku)] = got.get((order, sku), 0) + cents
        self.assertEqual(got, {k: v for k, v in due.items() if v})
        was = self.table(old, "repays", "id")
        first = {r["short_id"]: r["id"] for r in was.values()}
        self.assertEqual([i for (i,), r in self.table(new, "repays", "id").items()
                          if (i,) not in was and r["short_id"] in first and r["corrects"] != first[r["short_id"]]], [])

    def claims(self, old, new):
        """Each line is claimed once over, at the share of the hall that packed it. The halls are those of the log lines."""
        sheet = helpers.CASE.scene.sheets["packed"]
        packed = dict(line.split(",") for line in sheet.split("\n")[1:] if line)
        home = dict(tuple(r) for r in old.execute("SELECT shop, hall FROM shops"))
        share = {(r["deal"], r["hall"]): r["cents"] for r in old.execute("SELECT * FROM shares")}
        halls = {key[:2]: packed.get(key[0], home[r["shop"]]) for key, r in self.table(old, "lines", "order_no", "sku").items()}
        due = {key: r["units"] * share[(r["deal"], halls[key])]
               for key, r in self.table(old, "lines", "order_no", "sku").items()}
        was = self.table(old, "claims", "id")
        sent = {(r["order_no"], r["sku"], r["hall"]) for r in was.values() if r["state"] == "sent"}
        got, under = {}, {}
        for row in new.execute("SELECT * FROM claims"):
            key = (row["order_no"], row["sku"])
            got[key] = got.get(key, 0) + row["cents"]
            if (row["id"],) not in was or was[(row["id"],)]["state"] == "open":
                under.setdefault(key, set()).add(row["hall"])
        self.assertEqual(got, due)
        self.assertEqual([k for k, hall in halls.items() if k + (hall,) not in sent and hall not in under.get(k, ())], [])

    def books(self, old, new):
        """The account of a shop has for each order what its last message says."""
        said = {}
        for row in old.execute("SELECT * FROM incoming ORDER BY rev"):
            said[row["order_no"]] = (row["shop"], -row["cents"])
        got = {}
        for row in new.execute("SELECT * FROM entries"):
            got[(row["order_no"], row["shop"])] = got.get((row["order_no"], row["shop"]), 0) + row["cents"]
        self.assertEqual({k: v for k, v in got.items() if v}, {(o, shop): c for o, (shop, c) in said.items() if c})
        was = self.table(old, "entries", "id")
        entries = {}
        for (ident,), row in was.items():
            entries.setdefault(row["order_no"], []).append((ident, row["cents"]))
        spoiled = {o: {i for i, _ in rows} for o, rows in entries.items() if sum(c for _, c in rows) != said[o][1]}
        self.assertEqual([i for (i,), r in self.table(new, "entries", "id").items()
                          if (i,) not in was and r["order_no"] in spoiled and r["corrects"] not in spoiled[r["order_no"]]], [])
