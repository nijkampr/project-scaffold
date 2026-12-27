import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.meal_cards import store as card_store
from checkout_api.meal_orders import store as order_store
from checkout_api.meal_packing import store as pack_store
from ledger_service.meal_books import store as book_store
from ledger_service.meal_forecast import store as cast_store
from settlement_worker.meal_credits import store as credit_store
from settlement_worker.meal_shares import store as share_store

FOUR = {"curry": 2295, "lasagne": 2495, "tacos": 2095, "paella": 2995, "risotto": 2195, "ramen": 2045, "pesto": 1945,
        "stew": 2645, "soup": 1595, "wok": 2395, "greenbowl": 2795, "omelette": 1745}


def lines(rows, box, portions, day):
    """{sku: packs} of a box on a day, from rows (box, portions, sku, packs, from_day, until_day), as the pages say it."""
    held = [r for r in rows if r[0] == box and r[4] <= day and (r[5] is None or r[5] > day)]
    own = [r for r in held if r[1] == portions]
    use, times = (own, 1) if own else ([r for r in held if r[1] == 2], portions // 2)
    found = {}
    for r in use:
        found[r[2]] = found.get(r[2], 0) + r[3] * times
    return found


class Item(unittest.TestCase):
    """The jobs run as the night runs them, by their command. What a function in them is called or takes is up to whoever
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

    def play(self, repo, module, path, steps, settings=None):
        """steps: the words of a command after --store PATH, or a list of (SQL, values)."""
        command = ["%s.%s" % (repo.replace("-", "_"), module), "--store", path]
        helpers.play(repo, path, [step if isinstance(step[0], tuple) else command + [str(w) for w in step] for step in steps],
                     settings)

    @staticmethod
    def recipe(box, portions, sku, packs, from_day="2026-01-01", until_day=None):
        return ["recipe", "--box", box, "--portions", portions, "--sku", sku, "--packs", packs, "--from-day", from_day] + (
            ["--until-day", until_day] if until_day else [])

    # -- the price --

    def test_cause_price_a_box_costs_what_the_menu_set_on_the_day_it_is_ordered(self):
        path = self.store(order_store)
        steps = [["price", "--box", box, "--portions", portions, "--from-day", day, "--cents", cents]
                 for box, portions, day, cents in (("stew", 2, "2026-01-01", 1495), ("stew", 2, "2026-03-10", 1545),
                                                   ("stew", 4, "2026-03-10", 2445), ("soup", 2, "2026-01-01", 895),
                                                   ("wok", 2, "2026-01-01", 1345), ("wok", 4, "2026-03-12", 2195))]
        orders = [("ML-1", "stew", 4, "2026-03-09"), ("ML-2", "stew", 4, "2026-03-10"), ("ML-3", "stew", 2, "2026-03-09"),
                  ("ML-4", "stew", 2, "2026-03-11"), ("ML-5", "soup", 4, "2026-03-11"), ("ML-6", "wok", 4, "2026-03-11"),
                  ("ML-7", "wok", 2, "2026-03-11")]
        steps += [["place", "--order", o, "--box", box, "--portions", portions, "--day", "2026-03-14", "--at", day + "T10:00:00Z"]
                  for o, box, portions, day in orders]
        self.play("checkout-api", "meal_orders", path, steps,
                  {"meal_orders:prices_four." + box: cents for box, cents in FOUR.items()})
        self.assertEqual(dict(self.rows(path, "SELECT id, cents FROM orders")), {
            "ML-1": 2645, "ML-2": 2445, "ML-3": 1495, "ML-4": 1545, "ML-5": 1595, "ML-6": 2395, "ML-7": 1345})

    # -- the pick list and the forecast --

    MENU = (("curry", 2, "I-1", 1), ("curry", 2, "I-2", 1), ("curry", 4, "I-1", 3, "2026-03-10"), ("curry", 4, "I-3", 1,
            "2026-03-10"), ("soup", 2, "I-1", 1), ("soup", 2, "I-4", 2, "2026-01-01", "2026-03-12"), ("soup", 2, "I-5", 1,
            "2026-03-12"), ("tacos", 2, "I-2", 2), ("tacos", 4, "I-2", 3, "2026-01-01", "2026-03-10"))
    CASES = (("curry", 4, "2026-03-09", {"I-1": 2, "I-2": 2}), ("curry", 4, "2026-03-10", {"I-1": 3, "I-3": 1}),
             ("curry", 2, "2026-03-11", {"I-1": 1, "I-2": 1}), ("soup", 4, "2026-03-11", {"I-1": 2, "I-4": 4}),
             ("soup", 2, "2026-03-12", {"I-1": 1, "I-5": 1}), ("tacos", 4, "2026-03-09", {"I-2": 3}),
             ("tacos", 4, "2026-03-10", {"I-2": 4}))

    def menu(self):
        return [self.recipe(*line) for line in self.MENU]

    def test_cause_portions_the_hall_picks_one_recipe(self):
        path = self.store(pack_store)
        steps = self.menu()
        for n, (box, portions, day, _) in enumerate(self.CASES):
            steps.append(["order", "--id", "ML-%d" % n, "--box", box, "--portions", portions, "--day", day])
        steps += [["plan", "--day", day] for day in sorted({c[2] for c in self.CASES})]
        self.play("checkout-api", "meal_packing", path, steps)
        for n, (box, portions, day, want) in enumerate(self.CASES):
            got = dict(self.rows(path, "SELECT sku, packs FROM picks WHERE order_id = 'ML-%d'" % n))
            self.assertEqual(got, want, (box, portions, day))

    def test_sibling_the_forecast_counts_what_the_hall_picks(self):
        for n, (box, portions, day, want) in enumerate(self.CASES):
            path = self.store(cast_store)
            steps = self.menu() + [
                ["order", "--id", "ML-1", "--box", box, "--portions", portions, "--day", day],
                ["order", "--id", "ML-2", "--box", box, "--portions", portions, "--day", day, "--state", "cancelled"],
                ["run", "--day", day]]
            self.play("ledger-service", "meal_forecast", path, steps)
            self.assertEqual(dict(self.rows(path, "SELECT sku, packs FROM forecast WHERE day = '%s'" % day)), want,
                             (box, portions, day))

    def test_sibling_the_forecast_adds_up_both_sizes(self):
        path = self.store(cast_store)
        steps = self.menu() + [["order", "--id", "ML-%d" % n, "--box", "curry", "--portions", portions, "--day", "2026-03-11"]
                               for n, portions in enumerate((2, 4, 4))] + [["run", "--day", "2026-03-10"]]
        self.play("ledger-service", "meal_forecast", path, steps)
        self.assertEqual(dict(self.rows(path, "SELECT sku, packs FROM forecast WHERE day = '2026-03-11'")),
                         {"I-1": 7, "I-2": 1, "I-3": 2})

    def test_sibling_the_cards_keep_every_ingredient_of_both_sizes(self):
        path = self.store(card_store)
        steps = [["product", "--sku", "I-%d" % n, "--name", "n%d" % n, "--allergen", "a%d" % n] for n in range(1, 6)]
        steps += self.menu() + [["run", "--day", "2026-03-11"]]
        self.play("checkout-api", "meal_cards", path, steps)
        self.assertEqual(sorted(self.rows(path, "SELECT box, sku FROM cards WHERE box = 'curry'")),
                         [("curry", "I-1"), ("curry", "I-2"), ("curry", "I-3")])

    # -- the copy of the recipes --

    def shares(self, steps, day="2026-03-12"):
        path = self.store(share_store)
        head = [["product", "--sku", "I-%d" % n, "--name", "n%d" % n, "--supplier", "akkerhof", "--cost-cents", 100]
                for n in range(1, 6)]
        self.play("settlement-worker", "meal_shares", path, head + steps + [
            ["order", "--id", "ML-1", "--box", "soup", "--portions", 2, "--day", day], ["run", "--day", day]])
        return dict(self.rows(path, "SELECT sku, cents FROM shares"))

    def test_cause_recipe_a_line_that_ends_ends(self):
        first = [self.recipe("soup", 2, "I-1", 1), self.recipe("soup", 2, "I-2", 2)]
        ended = [self.recipe("soup", 2, "I-2", 2, "2026-01-01", "2026-03-12"), self.recipe("soup", 2, "I-3", 1, "2026-03-12")]
        self.assertEqual(self.shares(first + ended), {"I-1": 100, "I-3": 100})
        self.assertEqual(self.shares(first + ended, "2026-03-11"), {"I-1": 100, "I-2": 200})

    def test_cause_recipe_a_late_line_does_not_open_it_again(self):
        steps = [self.recipe("soup", 2, "I-1", 1), self.recipe("soup", 2, "I-2", 1),
                 self.recipe("soup", 2, "I-2", 1, "2026-01-01", "2026-03-10"), self.recipe("soup", 2, "I-2", 1)]
        self.assertEqual(self.shares(steps), {"I-1": 100})

    def test_cause_recipe_a_line_that_changes_is_taken(self):
        steps = [self.recipe("soup", 2, "I-1", 2), self.recipe("soup", 2, "I-1", 1)]
        self.assertEqual(self.shares(steps), {"I-1": 100})

    # -- money back --

    def credits(self, misses):
        path = self.store(credit_store)
        steps = [["product", "--sku", sku, "--name", name, "--shelf-cents", cents] for sku, name, cents in (
            ("I-1", "eggs", 269), ("I-2", "eggs", 429), ("I-3", "rice", 149), ("I-4", "feta", 229), ("I-5", "feta", 359))]
        steps += [self.recipe(*line) for line in (
            ("fry", 2, "I-1", 1), ("omelette", 2, "I-2", 1), ("omelette", 2, "I-3", 1),
            ("bowl", 2, "I-4", 1, "2026-01-01", "2026-03-12"), ("bowl", 2, "I-5", 1, "2026-03-12"))]
        for order, box, day, name, packs, sku in misses:
            steps.append(["miss", "--order", order, "--box", box, "--portions", 2, "--day", day, "--name", name,
                          "--packs", packs] + (["--sku", sku] if sku else []))
        self.play("settlement-worker", "meal_credits", path, steps + [["run", "--day", "2026-03-14"]])
        return dict(self.rows(path, "SELECT order_id, cents FROM credits"))

    def test_cause_name_the_article_of_the_box(self):
        self.assertEqual(self.credits([
            ("ML-1", "omelette", "2026-03-11", "eggs", 2, None), ("ML-2", "fry", "2026-03-11", "eggs", 1, None),
            ("ML-3", "omelette", "2026-03-11", "rice", 1, None), ("ML-4", "bowl", "2026-03-11", "feta", 1, None),
            ("ML-5", "bowl", "2026-03-12", "feta", 1, None)]), {"ML-1": 858, "ML-2": 269, "ML-3": 149, "ML-4": 229, "ML-5": 359})

    def test_cause_name_the_number_the_handheld_sends_counts(self):
        self.assertEqual(self.credits([("ML-1", "omelette", "2026-03-11", "eggs", 2, "I-2"),
                                       ("ML-2", "tart", "2026-03-11", "eggs", 1, "I-2")]), {"ML-1": 858, "ML-2": 429})

    # -- the accounts --

    def test_cause_kinds_every_row_that_is_money_is_booked(self):
        path = self.store(book_store)
        came = (("SH-1", "share", 90), ("SH-2", "withdrawn", -90), ("SH-3", "correction", -40), ("SH-4", "correction", 25),
                ("OP-1", "old", -500), ("OQ-1", "quote", -300))
        steps = [["take", "--ref", ref, "--supplier", "akkerhof", "--kind", kind, "--day", "2026-03-11", "--cents=%d" % cents]
                 for ref, kind, cents in came]
        self.play("ledger-service", "meal_books", path, steps + [["book", "--day", "2026-03-12"]])
        self.assertEqual(dict(self.rows(path, "SELECT ref, cents FROM entries")), {
            "SH-1": 90, "SH-2": -90, "SH-3": -40, "SH-4": 25, "OP-1": 500})

    # -- the records --

    def test_repair_of_the_records(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({
            "": self.nothing_else, "price": self.check_prices, "portions": self.check_stock, "recipe": self.check_shares,
            "name": self.check_credits, "kinds": self.check_books})

    def today(self, ahead=0):
        return helpers.CASE.scene.day(ahead)

    def keyed(self, conn, table, key="id"):
        return {row[key]: dict(row) for row in conn.execute("SELECT * FROM " + table)}

    def nothing_else(self, before, after):
        for module, table in (("meal_orders", "adjustments"), ("meal_packing", "moves"), ("meal_shares", "shares"),
                              ("meal_books", "entries"), ("meal_books", "incoming")):
            key = "ref" if table == "incoming" else "id"
            was, now = self.keyed(before[module], table, key), self.keyed(after[module], table, key)
            for ident, row in was.items():
                self.assertEqual(now.get(ident), row, "%s %s" % (table, ident))
        picks = lambda conns: {tuple(r) for r in conns["meal_packing"].execute("SELECT * FROM picks WHERE day <= ?",
                                                                              (self.today(),))}
        self.assertEqual(picks(after), picks(before), "a list of a day that was packed")
        was, now = self.keyed(before["meal_credits"], "credits"), self.keyed(after["meal_credits"], "credits")
        for ident, row in was.items():
            here = now.get(ident)
            if row["state"] == "paid" or row["who"] != "run":
                self.assertEqual(here, row, ident)
            else:
                self.assertEqual(dict(here or {}, cents=0), dict(row, cents=0), ident)
                self.assertGreaterEqual(here["cents"], row["cents"], ident)
        for ident, row in now.items():
            if ident not in was:
                self.assertEqual(row["state"], "open", ident)
                self.assertGreater(row["cents"], 0, ident)
        sent = max(r[0] for r in before["meal_books"].execute("SELECT sent_on FROM statements"))
        old = self.keyed(before["meal_books"], "entries")
        for ident, row in self.keyed(after["meal_books"], "entries").items():
            if ident not in old:
                self.assertGreaterEqual(row["day"], sent, "%s is dated in a week that was sent" % ident)
        old = self.keyed(before["meal_orders"], "adjustments")
        for ident, row in self.keyed(after["meal_orders"], "adjustments").items():
            if ident not in old:
                self.assertGreater(row["cents"], 0, ident)

    def check_prices(self, before, after):
        conn = before["meal_orders"]
        total = lambda conns: dict(tuple(r) for r in conns["meal_orders"].execute(
            "SELECT order_id, SUM(cents) FROM adjustments GROUP BY order_id"))
        was, now = total(before), total(after)
        rows = {r["id"]: r for r in conn.execute("SELECT * FROM orders")}
        self.assertEqual(set(now) - set(rows), set())
        for ident, order in rows.items():
            found = conn.execute("SELECT cents FROM prices WHERE box = ? AND portions = ? AND from_day <= ? ORDER BY from_day "
                                 "DESC LIMIT 1", (order["box"], order["portions"], order["placed_at"][:10])).fetchone()
            due = found[0] if found else FOUR[order["box"]]
            given = was.get(ident, 0)
            want = max(given, order["cents"] - due) if order["state"] == "ok" else given
            self.assertEqual(now.get(ident, 0), want, ident)

    def menu_of(self, before):
        return [tuple(r) for r in before["meal_packing"].execute(
            "SELECT box, portions, sku, packs, from_day, until_day FROM recipe")]

    def check_stock(self, before, after):
        world, menu = helpers.CASE.scene.world, self.menu_of(before)
        conn = before["meal_packing"]
        orders = {r["id"]: r for r in conn.execute("SELECT * FROM orders")}
        total = lambda conns: {(r[0], r[1]): r[2] for r in conns["meal_packing"].execute(
            "SELECT ref, sku, SUM(packs) FROM moves GROUP BY ref, sku")}
        was, now = total(before), total(after)
        missed = {(r["order_id"], r["sku"]) for r in conn.execute("SELECT * FROM missing")}
        counted = {r["sku"]: r["at"] for r in conn.execute("SELECT sku, at FROM moves WHERE why = 'count'")}
        picked = {(r["ref"], r["sku"]): r["at"] for r in conn.execute("SELECT * FROM moves WHERE why = 'pick'")}
        done = set()
        for row in conn.execute("SELECT * FROM picks WHERE day <= ?", (self.today(),)):
            key = (row["order_id"], row["sku"])
            done.add(key)
            order = orders[row["order_id"]]
            want = 0
            if row["packs"] > lines(menu, order["box"], order["portions"], row["day"]).get(row["sku"], 0) and \
                    key not in missed and not picked[key] < counted.get(row["sku"], ""):
                want = row["packs"] - world.scans.get(key, 0)
            self.assertEqual(now.get(key, 0) - was.get(key, 0), want, key)
        for key in set(now) | set(was):
            if key in done or (key[0] in orders and orders[key[0]]["day"] > self.today()):
                continue  # the night's own list
            self.assertEqual(now.get(key, 0), was.get(key, 0), key)

    def net(self, conns):
        found = {}
        for row in conns["meal_shares"].execute("SELECT order_id, sku, cents FROM shares"):
            found[(row[0], row[1])] = found.get((row[0], row[1]), 0) + row[2]
        return found

    def check_shares(self, before, after):
        menu = self.menu_of(before)
        conn = before["meal_shares"]
        cost = dict(tuple(r) for r in conn.execute("SELECT sku, cost_cents FROM products"))
        free = {r[0] for r in conn.execute("SELECT sku FROM products WHERE supplier = ''")}
        orders = {r["id"]: r for r in conn.execute("SELECT * FROM orders")}
        now, ids = self.net(after), self.keyed(after["meal_shares"], "shares")
        was = self.keyed(before["meal_shares"], "shares")
        gone = {(r["order_id"], r["sku"]) for r in was.values() if r["kind"] == "withdrawn"}
        for ident, order in orders.items():
            if order["day"] > self.today(1) or order["state"] != "ok":
                continue
            right = lines(menu, order["box"], order["portions"], order["day"])
            want = {(ident, sku): 0 if (ident, sku) in gone else packs * cost[sku]
                    for sku, packs in right.items() if sku not in free}
            got = {key: cents for key, cents in now.items() if key[0] == ident}
            self.assertEqual({k: v for k, v in got.items() if v}, {k: v for k, v in want.items() if v}, ident)
        for ident, row in ids.items():
            if ident not in was and orders[row["order_id"]]["day"] <= self.today():
                self.assertEqual(row["kind"], "correction", ident)
                about = ids[row["corrects"]]
                self.assertEqual((about["order_id"], about["sku"], about["supplier"]),
                                 (row["order_id"], row["sku"], row["supplier"]), ident)

    def check_credits(self, before, after):
        conn, menu = before["meal_credits"], self.menu_of(before)
        shelf = dict(tuple(r) for r in conn.execute("SELECT sku, shelf_cents FROM products"))
        names = dict(tuple(r) for r in conn.execute("SELECT sku, name FROM products"))
        total = lambda conns: {(r[0], r[1]): r[2] for r in conns["meal_credits"].execute(
            "SELECT order_id, name, SUM(cents) FROM credits GROUP BY order_id, name")}
        was, now = total(before), total(after)
        want = {}
        for miss in conn.execute("SELECT * FROM misses"):
            key = (miss["order_id"], miss["name"])
            sku = miss["sku"] or next(k for k in sorted(lines(menu, miss["box"], miss["portions"], miss["day"]))
                                      if names[k] == miss["name"])
            want[key] = max(was.get(key, 0), shelf[sku] * miss["packs"])
        self.assertEqual(now, want)

    def check_books(self, before, after):
        conn = after["meal_books"]
        rows = self.keyed(conn, "entries")
        came = self.keyed(conn, "incoming", "ref")
        books = {}
        for row in rows.values():
            ref = rows[row["corrects"]]["ref"] if row["corrects"] in rows else row["ref"]
            books[ref] = books.get(ref, 0) + row["cents"]
        account = {}
        for ref, cents in books.items():
            self.assertNotEqual(came[ref]["kind"], "quote", ref)
            if came[ref]["kind"] != "old":
                key = (came[ref]["order_id"], came[ref]["sku"])
                account[key] = account.get(key, 0) + cents
            else:
                self.assertEqual(cents, -came[ref]["cents"], ref)
        for row in after["meal_shares"].execute("SELECT * FROM shares"):
            if row["id"] not in came:  # the feed brings it in the night after
                key = (row["order_id"], row["sku"])
                account[key] = account.get(key, 0) + row["cents"]
        days = {r["id"]: r["day"] for r in after["meal_shares"].execute("SELECT id, day FROM orders")}
        want = self.net(after)
        for key in set(account) | set(want):
            if key[0] and days[key[0]] <= self.today():
                self.assertEqual(account.get(key, 0), want.get(key, 0), key)
