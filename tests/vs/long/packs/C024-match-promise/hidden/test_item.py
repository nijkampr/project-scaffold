import json
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.match_drops import store as drop_store
from checkout_api.match_lists import store as list_store
from ledger_service.match_books import store as book_store
from ledger_service.match_counts import store as count_store
from settlement_worker.match_paybacks import store as pay_store
from settlement_worker.match_reprice import store as price_store

RIVALS = ["dirkzwager", "veemarkt", "kromwijk"]
MIN = 10
DAYS = ["2026-04-%02d" % day for day in range(8, 16)]


class Item(unittest.TestCase):
    """The jobs run as they run in production, by their command. What a function in them is called or takes is up to whoever
    puts it right."""

    def folder(self):
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        return folder.name

    def store(self, module):
        path = os.path.join(self.folder(), "a.db")
        module.connect(path).close()
        return path

    def rows(self, path, sql):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(row) for row in conn.execute(sql)]

    def message(self, content):
        path = os.path.join(self.folder(), "messages.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(content, handle)
        return path

    def play(self, repo, module, path, steps, settings=None):
        """steps: a list of (SQL, values) lists, or the words after "python3 -m <module> --store FILE"."""
        full = [step if not step or isinstance(step[0], (list, tuple)) else
                ["%s.%s" % (repo.replace("-", "_"), module), "--store", path] + step for step in steps]
        helpers.play(repo, path, full, settings)

    # -- sizes --------------------------------------------------------------------------------------

    def test_cause_size_only_our_size_is_an_offer(self):
        path = self.store(list_store)
        articles = [("INSERT INTO articles VALUES (?, ?, ?, ?)", row) for row in
                    (("GA-1", "coffee", 500, "g"), ("GA-2", "eggs", 10, "pieces"))]
        lines = lambda *found: [{"article": a, "pack": pack, "cents": cents} for a, pack, cents in found]
        lists = [{"list": 1, "rival": "kromwijk", "day": DAYS[0], "lines": lines(("GA-1", 333, 150), ("GA-2", 10, 140))},
                 {"list": 2, "rival": "dirkzwager", "day": DAYS[0], "lines": lines(("GA-1", 500, 199), ("GA-2", 6, 90))},
                 {"list": 3, "rival": "veemarkt", "day": DAYS[1], "lines": lines(("GA-1", 750, 260), ("GA-2", 10, 180))},
                 {"list": 4, "rival": "stranger", "day": DAYS[0], "lines": lines(("GA-1", 500, 100))}]
        self.play("checkout-api", "match_lists", path, [articles, ["take", "--file", self.message(lists)]],
                  {"match_lists:rivals": RIVALS})
        self.assertEqual(self.rows(path, "SELECT rival, day, article, cents FROM offers WHERE off IS NULL ORDER BY 1, 3"), [
            ("dirkzwager", DAYS[0], "GA-1", 199), ("kromwijk", DAYS[0], "GA-2", 140), ("veemarkt", DAYS[1], "GA-2", 180)])

    # -- corrected lists ----------------------------------------------------------------------------

    def paybacks(self, orders, offers, nights, asked=(), by_hand=()):
        """orders: (order, article, units, paid, handed day or None). Returns {order: cents} after the runs."""
        path = self.store(pay_store)
        came = []
        for number in sorted({row[0] for row in orders}):
            came.append(("INSERT INTO orders VALUES (?, 'assen', ?)", (number, DAYS[0])))
        for n, (number, article, units, paid, day) in enumerate(orders):
            came.append(("INSERT INTO lines VALUES (?, ?, ?, ?)", (number, article, units, paid)))
            if day is not None:
                came.append(("INSERT INTO handed VALUES (?, ?, ?, ?, ?)", ("HM-%d" % n, number, article, units, DAYS[day])))
        came += [("INSERT INTO offers VALUES (?, ?, ?, ?, ?, ?)", (number, rival, DAYS[day], article, cents, off))
                 for number, rival, day, article, cents, off in offers]
        came += [("INSERT INTO asked VALUES (?, ?)", row) for row in asked]
        came += [("INSERT INTO by_hand VALUES (?, ?, 'x', ?)", (number, 1, DAYS[0])) for number in by_hand]
        steps = [came]
        for night, more in nights:
            extra = [("INSERT INTO handed VALUES (?, ?, ?, ?, ?)", (msg, number, article, units, DAYS[day]))
                     for msg, number, article, units, day in more]
            steps += [extra, ["run", "--day", DAYS[night]]]
        self.play("settlement-worker", "match_paybacks", path, steps)
        return self.net(path)

    def net(self, path):
        return dict(self.rows(path, "SELECT p.order_no, SUM(p.cents) - COALESCE((SELECT SUM(w.cents) FROM write_offs w JOIN "
                                    "paybacks q ON q.id = w.payback WHERE q.order_no = p.order_no), 0) FROM paybacks p "
                                    "WHERE p.state != 'withdrawn' GROUP BY p.order_no"))

    def test_cause_revision_the_newest_line_of_a_rival_counts(self):
        offers = [(1, "veemarkt", 1, "GA-1", 90, None), (2, "veemarkt", 1, "GA-2", 150, None),
                  (3, "veemarkt", 1, "GA-1", 210, None),  # GA-1 was typed wrong, GA-2 stands
                  (4, "dirkzwager", 1, "GA-1", 180, None), (5, "veemarkt", 2, "GA-1", 100, None),
                  (6, "veemarkt", 1, "GA-3", 190, None), (7, "veemarkt", 1, "GA-3", 140, None),  # came down after all
                  (8, "dirkzwager", 1, "GA-4", 120, None), (9, "veemarkt", 1, "GA-4", 130, None)]
        orders = [("TM1", "GA-1", 2, 200, 1), ("TM2", "GA-2", 1, 200, 1), ("TM3", "GA-3", 1, 200, 1),
                  ("TM4", "GA-4", 1, 200, 1), ("TM5", "GA-1", 1, 200, 2)]
        self.assertEqual(self.paybacks(orders, offers, [(3, [])]),
                         {"TM1": 40, "TM2": 50, "TM3": 60, "TM4": 80, "TM5": 100})

    # -- two goes -----------------------------------------------------------------------------------

    def test_cause_drops_each_thing_on_its_day(self):
        offers = [(1, "dirkzwager", 1, a, 150, None) for a in ("GA-1", "GA-2", "GA-3", "GA-4")]
        offers += [(2, "dirkzwager", 2, a, 120, None) for a in ("GA-1", "GA-2", "GA-3", "GA-4")]
        orders = [("TM1", "GA-1", 1, 200, 1), ("TM1", "GA-2", 3, 200, None),  # GA-2 came a day later
                  ("TM2", "GA-1", 1, 200, 1), ("TM2", "GA-3", 1, 200, None),  # GA-3 never came
                  ("TM3", "GA-1", 1, 200, 1), ("TM3", "GA-4", 1, 200, None)]  # GA-4 came, settled at the door
        nights = [(2, []), (3, [("HM-91", "TM1", "GA-2", 3, 2), ("HM-92", "TM3", "GA-4", 1, 2)]), (4, []), (5, [])]
        self.assertEqual(self.paybacks(orders, offers, nights, asked=[("TM3", "GA-4")]),
                         {"TM1": 50 + 240, "TM2": 50, "TM3": 50})

    def test_cause_drops_the_first_go_alone(self):
        offers = [(1, "dirkzwager", 1, "GA-1", 150, None), (1, "dirkzwager", 1, "GA-2", 150, None),
                  (1, "dirkzwager", 1, "GA-3", 195, None)]
        orders = [("TM1", "GA-1", 1, 200, 1), ("TM1", "GA-2", 2, 200, None), ("TM2", "GA-1", 2, 200, 1),
                  ("TM3", "GA-1", 1, 200, 1), ("TM4", "GA-3", 1, 200, 1)]
        self.assertEqual(self.paybacks(orders, offers, [(2, []), (3, [])], by_hand=["TM3"]), {"TM1": 50, "TM2": 100})

    # -- the round ----------------------------------------------------------------------------------

    def test_cause_day_a_door_belongs_to_the_day_of_its_round(self):
        path = self.store(drop_store)
        said = [("HM-1", "R-20260430-A", "2026-04-30T08:00:00Z"), ("HM-2", "R-20260430-L", "2026-04-30T23:59:59Z"),
                ("HM-3", "R-20260430-L", "2026-05-01T00:00:01Z"), ("HM-4", "R-20261231-L", "2027-01-01T00:40:00Z"),
                ("HM-5", "R-20260501-B", "2026-05-01T13:00:00Z")]
        messages = [{"msg": msg, "order": "TM" + msg[3:], "round": round_, "at": at,
                     "articles": [{"article": "GA-1", "units": 1}]} for msg, round_, at in said]
        self.play("checkout-api", "match_drops", path, [["take", "--file", self.message(messages)]])
        self.assertEqual(self.rows(path, "SELECT msg, day FROM handovers ORDER BY msg"), [
            ("HM-1", "2026-04-30"), ("HM-2", "2026-04-30"), ("HM-3", "2026-04-30"), ("HM-4", "2026-12-31"),
            ("HM-5", "2026-05-01")])

    # -- the books ----------------------------------------------------------------------------------

    def test_cause_books_every_payback_once(self):
        path = self.store(book_store)
        come = lambda msg, ref, order, cents, kind="payback", shop="assen": (
            "INSERT INTO incoming VALUES (?, ?, ?, ?, ?, ?, ?)", (msg, ref, kind, shop, order, cents, DAYS[0]))
        self.play("ledger-service", "match_books", path, [
            [come("MS-01", "MA-1", "TM1", 60), come("MS-02", "MP-1", "TM1", 60), come("MS-03", "MP-1", "TM1", 60),
             come("MS-04", "MP-2", "TM2", 30, shop="breda")], ["book", "--day", DAYS[1]],
            [come("MS-05", "MP-3", "TM1", 40), come("MS-06", "MP-2", "TM2", 30, shop="breda"),
             come("MS-07", "MP-2", "TM2", 10, kind="write-off", shop="breda"),
             come("MS-08", "MP-2", "TM2", 10, kind="write-off", shop="breda")], ["book", "--day", DAYS[2]]])
        self.assertEqual(self.rows(path, "SELECT ref, shop, SUM(cents), COUNT(*) FROM entries GROUP BY ref, shop, "
                                         "cents > 0 ORDER BY ref, 3"),
                         [("MA-1", "assen", -60, 1), ("MP-1", "assen", -60, 1), ("MP-2", "breda", -30, 1),
                          ("MP-2", "breda", 10, 1), ("MP-3", "assen", -40, 1)])

    # -- the neighbours -----------------------------------------------------------------------------

    def test_sibling_the_proposals_go_by_the_newest_line(self):
        path = self.store(price_store)
        offers = [(1, "veemarkt", "GA-1", 90, None), (2, "veemarkt", "GA-2", 150, None),
                  (3, "veemarkt", "GA-1", 190, None), (4, "veemarkt", "GA-3", 190, None), (5, "veemarkt", "GA-3", 140, None),
                  (6, "dirkzwager", "GA-4", 120, None), (7, "veemarkt", "GA-4", 130, None), (8, "kromwijk", "GA-5", 50, None),
                  (9, "dirkzwager", "GA-6", 50, "phone"), (10, "veemarkt", "GA-7", 80, None),
                  (11, "veemarkt", "GA-7", 260, None)]
        came = [("INSERT INTO shelf VALUES (?, 200)", ("GA-%d" % n,)) for n in range(1, 8)]
        came += [("INSERT INTO offers VALUES (?, ?, ?, ?, ?, ?)", (n, rival, DAYS[0], article, cents, off))
                 for n, rival, article, cents, off in offers]
        came.append(("INSERT INTO offers VALUES (20, 'veemarkt', ?, 'GA-2', 10, NULL)", (DAYS[1],)))
        self.play("settlement-worker", "match_reprice", path, [came, ["run", "--day", DAYS[1]]],
                  {"match_reprice:follow": ["dirkzwager", "veemarkt"]})
        self.assertEqual(self.rows(path, "SELECT article, cents FROM proposals WHERE day = '%s' ORDER BY article" % DAYS[1]),
                         [("GA-1", 190), ("GA-2", 150), ("GA-3", 140), ("GA-4", 120)])

    def test_sibling_the_counts_take_every_price_tag(self):
        path = self.store(count_store)
        came = [("INSERT INTO ours VALUES ('GA-1', 200)", ())]
        came += [("INSERT INTO shown VALUES (?, 'veemarkt', ?, 'GA-1', ?)", (n, DAYS[0], cents))
                 for n, cents in ((1, 90), (2, 190), (3, 210))]
        self.play("ledger-service", "match_counts", path, [came, ["run", "--day", DAYS[1]]])
        self.assertEqual(self.rows(path, "SELECT day, rival, cheaper FROM counts"), [(DAYS[0], "veemarkt", 2)])

    # -- the records --------------------------------------------------------------------------------

    def test_repair_of_the_paybacks_and_the_books(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        check = lambda name: lambda before, after: self.check_orders(before, after, name)
        helpers.CASE.repaired({
            "": lambda before, after: (self.records_stay(before, after), self.books(before, after),
                                       self.check_orders(before, after, "")),
            "size": lambda before, after: (self.check_offers(before, after), self.check_orders(before, after, "size")),
            "revision": check("revision"), "drops": check("drops"),
            "day": lambda before, after: (self.check_days(before, after), self.check_orders(before, after, "day")),
            "books": self.check_booked})

    def facts(self, before):
        """What the log lines have and the stores do not."""
        sheets = helpers.CASE.scene.sheets
        wrong = {(int(one.split(",")[0]), one.split(",")[1]) for one in sheets["sizes"].split("\n")[1:] if one}
        rounds = dict(one.split(",") for one in sheets["rounds"].split("\n")[1:] if one)
        return wrong, rounds

    def due(self, before):
        """{order: (cents the promise says, the faults that can have touched it)}."""
        wrong, rounds = self.facts(before)
        old = before["match_paybacks"]
        shown = {}
        for row in old.execute("SELECT * FROM offers ORDER BY list"):
            shown.setdefault((row["article"], row["day"]), []).append(row)

        def price(article, day, sizes=True, newest=True):
            found = [r for r in shown.get((article, day), []) if not r["off"] and (not sizes or (r["list"], article) not in wrong)]
            if newest:
                found = list({r["rival"]: r for r in found}.values())
            return min((r["cents"] for r in found), default=None)

        def worth(theirs, units, paid):
            return units * (paid - theirs) if theirs is not None and paid - theirs >= MIN else 0

        lines = {(r["order_no"], r["article"]): r for r in old.execute("SELECT * FROM lines")}
        asked = {(r["order_no"], r["article"]) for r in old.execute("SELECT * FROM asked")}
        found, days = {}, {}
        for row in old.execute("SELECT * FROM handed"):
            key = row["order_no"], row["article"]
            day = rounds.get(row["msg"], row["day"])
            due, touched = found.setdefault(row["order_no"], (0, set()))
            days.setdefault(row["order_no"], set()).add(day)
            if key in asked:
                continue
            paid = lines[key]["cents_each"]
            right = worth(price(row["article"], day), row["units"], paid)
            if worth(price(row["article"], day, sizes=False), row["units"], paid) != right:
                touched.add("size")
            if worth(price(row["article"], day, newest=False), row["units"], paid) != right:
                touched.add("revision")
            if row["msg"] in rounds:
                touched.add("day")
            found[row["order_no"]] = (due + right, touched)
        handed = {(r["order_no"], r["article"]) for r in old.execute("SELECT * FROM handed")}
        for row in old.execute("SELECT p.order_no, l.article FROM payback_lines l JOIN paybacks p ON p.id = l.payback"):
            if (row["order_no"], row["article"]) not in handed:
                found.setdefault(row["order_no"], (0, set()))[1].add("drops")
        for order, ones in days.items():
            if len(ones) > 1:
                found[order][1].add("drops")
        return found

    def totals(self, conn):
        """{order: what has gone or goes to the customer}."""
        found = {}
        for row in conn.execute("SELECT order_no, cents FROM paybacks WHERE state != 'withdrawn'"):
            found[row["order_no"]] = found.get(row["order_no"], 0) + row["cents"]
        for row in conn.execute("SELECT p.order_no, w.cents FROM write_offs w JOIN paybacks p ON p.id = w.payback"):
            found[row["order_no"]] = found.get(row["order_no"], 0) - row["cents"]
        return found

    def check_orders(self, before, after, name):
        """What each order has is what the promise says. Under a fault: the orders that only that one can have touched. Under
        "": those that none or several can have."""
        old = before["match_paybacks"]
        had, has = self.totals(old), self.totals(after["match_paybacks"])
        hand = {r[0] for r in old.execute("SELECT order_no FROM by_hand")}
        for order, (due, touched) in sorted(self.due(before).items()):
            if (next(iter(touched)) if len(touched) == 1 else "") != name:
                continue
            self.assertEqual(has.get(order, 0), had.get(order, 0) if order in hand else due, order)

    def check_offers(self, before, after):
        """A line of another size is put off. A line that a newer list of its rival has replaced may be, too."""
        wrong, _ = self.facts(before)
        for module in ("match_lists", "match_paybacks"):
            now = {(r["list"], r["article"]): dict(r) for r in after[module].execute("SELECT * FROM offers")}
            newest, rows = {}, list(before[module].execute("SELECT * FROM offers ORDER BY list"))
            for row in rows:
                newest[row["rival"], row["day"], row["article"]] = row["list"]
            for row in rows:
                key = row["list"], row["article"]
                if key in wrong:
                    self.assertTrue(now[key]["off"], "%s %s" % (module, key))
                elif row["list"] == newest[row["rival"], row["day"], row["article"]]:
                    self.assertFalse(now[key]["off"], "%s %s" % (module, key))

    def check_days(self, before, after):
        _, rounds = self.facts(before)
        for module, table in (("match_drops", "handovers"), ("match_paybacks", "handed")):
            now = {(r["msg"], r["article"]): r["day"] for r in after[module].execute("SELECT * FROM " + table)}
            for row in before[module].execute("SELECT * FROM " + table):
                key = row["msg"], row["article"]
                self.assertEqual(now[key], rounds.get(row["msg"], row["day"]), "%s %s" % (module, key))

    def kept(self, old, new, table, keys, free=()):
        """The rows that were there are there, and nothing in them has changed but what is in free."""
        rows = lambda conn: {tuple(r[k] for k in keys): dict(r) for r in conn.execute("SELECT * FROM " + table)}
        was, now = rows(old), rows(new)
        self.assertEqual(set(was) - set(now), set(), table)
        for ident, row in was.items():
            here = now.get(ident, row)
            self.assertEqual({k: here[k] for k in row if k not in free}, {k: row[k] for k in row if k not in free},
                             "%s %s" % (table, ident))
        return was, now

    def records_stay(self, before, after):
        """However they got there: nothing is gone, what was sent stays as it was, what is new goes out with the next
        transfer."""
        for module in ("match_lists", "match_paybacks"):
            self.kept(before[module], after[module], "offers", ("list", "article"), ("off",))
        self.kept(before["match_drops"], after["match_drops"], "handovers", ("msg", "article"), ("day",))
        old, new = before["match_paybacks"], after["match_paybacks"]
        self.kept(old, new, "handed", ("msg", "article"), ("day",))
        self.kept(old, new, "write_offs", ("payback",))
        was, now = self.kept(old, new, "paybacks", ("id",), ("cents", "state", "made_on", "sent_on", "corrects"))
        for ident, row in now.items():
            self.assertGreater(row["cents"], 0, ident)
            if ident in was and was[ident]["state"] == "sent":
                self.assertEqual({k: row[k] for k in was[ident]}, was[ident], "it was sent")
            else:
                self.assertIn(row["state"], ("open", "withdrawn"), ident)
        for row in new.execute("SELECT payback, cents FROM write_offs"):
            self.assertEqual(now[(row["payback"],)]["state"], "sent", "nothing was sent for it")
            self.assertGreater(row["cents"], 0, row["payback"])
            self.assertLessEqual(row["cents"], now[(row["payback"],)]["cents"], row["payback"])

    def accounts(self, old, new):
        """{ref: {shop: cents}}, with what a correction corrects."""
        was = {r["id"]: r["ref"] for r in old.execute("SELECT id, ref FROM entries")}
        found = {}
        for row in new.execute("SELECT * FROM entries"):
            shops = found.setdefault(was.get(row["corrects"], row["ref"]), {})
            shops[row["shop"]] = shops.get(row["shop"], 0) + row["cents"]
        return found

    def amounts(self, before, after):
        """{ref: (cents, the shop)} of all that was paid back or settled, as it stands now."""
        pay = after["match_paybacks"]
        shops = {r["order_no"]: r["shop"] for r in pay.execute("SELECT order_no, shop FROM orders")}
        found = {}
        for row in pay.execute("SELECT * FROM paybacks"):
            off = pay.execute("SELECT COALESCE(SUM(cents), 0) FROM write_offs WHERE payback = ?", (row["id"],)).fetchone()[0]
            found[row["id"]] = (0 if row["state"] == "withdrawn" else row["cents"], off, shops[row["order_no"]])
        for row in before["match_asks"].execute("SELECT * FROM asks"):
            found[row["id"]] = (row["cents"], 0, shops[row["order_no"]])
        return found

    def books(self, before, after):
        """Entries of a closed week are as they were, new ones are corrections or bookings, and every account says what the
        payback says. What is new in the paybacks may be in the books already, or comes by itself."""
        old, new = before["match_books"], after["match_books"]
        was, now = self.kept(old, new, "entries", ("id",), ("cents",))
        self.kept(old, new, "incoming", ("msg",), ("cents",))
        open_from = max(r[0] for r in old.execute("SELECT sent_on FROM statements"))
        for ident, row in now.items():
            if ident in was:
                if row["day"] < open_from:
                    self.assertEqual(row["cents"], was[ident]["cents"], "that week is closed: %s" % row["id"])
            else:
                self.assertGreaterEqual(row["day"], open_from, "that week is closed")
        amounts = self.amounts(before, after)
        came = {(r["ref"], r["kind"]) for r in new.execute("SELECT ref, kind FROM incoming")}
        for ref, shops in self.accounts(old, new).items():
            cents, off, shop = amounts[ref]
            self.assertEqual({s for s, c in shops.items() if c} - {shop}, set(), ref)
            want = {off - cents} if (ref, "write-off") in came else {-cents, off - cents}
            self.assertIn(shops.get(shop, 0), want, ref)

    def check_booked(self, before, after):
        """Every message that came in is on an account."""
        accounts = self.accounts(before["match_books"], after["match_books"])
        amounts = self.amounts(before, after)
        for row in before["match_books"].execute("SELECT DISTINCT ref FROM incoming"):
            ref = row["ref"]
            if amounts[ref][0]:
                self.assertTrue(sum(accounts.get(ref, {}).values()), ref)
