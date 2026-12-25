import datetime
import json
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.loyal_earn import store as earn_store
from checkout_api.loyal_spend import store as spend_store
from ledger_service.loyal_books import store as book_store
from ledger_service.loyal_letters import store as letter_store
from settlement_worker.loyal_expiry import store as expiry_store
from settlement_worker.loyal_returns import store as return_store
from settlement_worker.loyal_vouchers import store as voucher_store

CAMPAIGN = {"loyal_earn:double_from": "2026-04-08", "loyal_earn:double_not": "venlo",
            "loyal_earn:double_days": "wednesday,saturday"}
LEAST = {"loyal_spend:min_points": 100}
YEAR_AGO = "2025-04-10"  # a year before the run of 2026-04-10


class Item(unittest.TestCase):
    """The jobs run as they run in production, by their command. What a function in them is called or takes is up to whoever
    puts it right."""

    def store(self, module):
        """The path of an empty store."""
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "a.db")
        module.connect(path).close()
        return path

    def messages(self, path, lines):
        name = path + ".%d.jsonl" % len(os.listdir(os.path.dirname(path)))
        with open(name, "w", encoding="utf-8") as handle:
            handle.write("".join(json.dumps(line) + "\n" for line in lines))
        return name

    def rows(self, path, sql):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(row) for row in conn.execute(sql)]

    def play(self, repo, module, path, commands, settings=None):
        """commands: ("feed", [messages]), ("run", day) or a list of (SQL, values)."""
        steps = []
        for one in commands:
            if isinstance(one, list):
                steps.append(one)
                continue
            what, given = one
            words = ["--file", self.messages(path, given)] if what == "feed" else ["--day", given]
            steps.append(["%s.%s" % (repo.replace("-", "_"), module), "--store", path, what] + words)
        helpers.play(repo, path, steps, settings)

    # -- parts ------------------------------------------------------------------------------------

    def delivery(self, order, part=1, pointed=2550, day="2026-04-09", shop="delft", account="LA-1"):
        return {"order": order, "part": part, "account": account, "shop": shop, "cents": pointed + 300,
                "pointed_cents": pointed, "at": day + "T12:00:00Z"}

    def test_cause_parts_every_delivery_of_an_order_gives_its_points_once(self):
        path = self.store(earn_store)
        first = [self.delivery("TY1"), self.delivery("TY1", 2, 1299), self.delivery("TY1"), self.delivery("TY1", 2, 1299),
                 self.delivery("TY2"), self.delivery("TY3", account=""), self.delivery("TY3", 2, account=""),
                 self.delivery("TY4", day="2026-04-11"), self.delivery("TY5", shop="venlo", day="2026-04-11"),
                 self.delivery("TY6", 2, 900)]
        later = [self.delivery("TY4", 2, 2550, "2026-04-11"), self.delivery("TY5", 2, 2550, "2026-04-11", "venlo"),
                 self.delivery("TY6", 1, 900), self.delivery("TY2", 2), self.delivery("TY2", 3), self.delivery("TY2", 2)]
        self.play("checkout-api", "loyal_earn", path, [("feed", first), ("feed", later)], CAMPAIGN)
        self.assertEqual(self.rows(path, "SELECT order_no, COUNT(*), SUM(points) FROM grants GROUP BY order_no "
                                         "ORDER BY order_no"),
                         [("TY1", 2, 37), ("TY2", 3, 75), ("TY4", 2, 100), ("TY5", 2, 50), ("TY6", 2, 18)])

    # -- retry ------------------------------------------------------------------------------------

    def ask(self, req, cart, press, points=200, account="LA-1"):
        found = {"req": req, "account": account, "cart": cart, "points": points, "at": "2026-04-09T12:00:00Z"}
        return dict(found, press=press) if press else found

    def test_cause_retry_a_press_spends_once(self):
        path = self.store(spend_store)
        first = [self.ask("RQ-1", "CA-1", "tap-1"), self.ask("RQ-2", "CA-1", "tap-1"), self.ask("RQ-3", "CA-1", "tap-2"),
                 self.ask("RQ-4", "CA-2", "tap-1"), self.ask("RQ-5", "CA-3", None, 100), self.ask("RQ-5", "CA-3", None, 100),
                 self.ask("RQ-6", "CA-3", None, 100), self.ask("RQ-7", "CA-4", "tap-1", 50)]
        later = [self.ask("RQ-8", "CA-1", "tap-1"), self.ask("RQ-9", "CA-2", "tap-1"), self.ask("RQ-10", "CA-2", "tap-2", 300)]
        self.play("checkout-api", "loyal_spend", path, [("feed", first), ("feed", later)], LEAST)
        self.assertEqual(self.rows(path, "SELECT cart, SUM(points - COALESCE((SELECT g.points FROM givebacks g "
                                         "WHERE g.spend = spends.id), 0)) FROM spends GROUP BY cart ORDER BY cart"),
                         [("CA-1", 400), ("CA-2", 500), ("CA-3", 200)])

    # -- door -------------------------------------------------------------------------------------

    def given(self, order, points=60, cents=3000, day="2026-04-09", account="LA-1"):
        return {"kind": "given", "order": order, "account": account, "points": points, "cents": cents,
                "at": day + "T19:00:00Z"}

    def back(self, ident, order, how="door", cents=1000, day="2026-04-09", account="LA-1"):
        return {"kind": "return", "id": ident, "order": order, "account": account, "cents": cents, "how": how,
                "at": day + "T12:00:00Z"}

    def test_cause_door_the_points_go_back_when_the_goods_came_first(self):
        path = self.store(return_store)
        withdraw = lambda ident: {"kind": "withdraw", "id": ident, "at": "2026-04-09T12:05:00Z"}
        first = [self.back("RT-1", "TY1"), self.back("RT-2", "TY2", account=""), self.back("RT-3", "TY3"), withdraw("RT-3"),
                 self.given("TY1"), self.given("TY3"), self.back("RT-4", "TY4"), self.given("TY4"), withdraw("RT-4"),
                 self.given("TY5", 45), self.back("RT-5", "TY5", "hall"), self.back("RT-6", "TY6", cents=1500)]
        self.play("settlement-worker", "loyal_returns", path, [
            ("feed", first), ("run", "2026-04-10"), ("feed", [self.given("TY6", day="2026-04-11")]), ("run", "2026-04-12"),
            ("run", "2026-04-13")])
        self.assertEqual(self.rows(path, "SELECT return_id, SUM(points) FROM takes GROUP BY return_id ORDER BY return_id"),
                         [("RT-1", 20), ("RT-5", 15), ("RT-6", 30)])
        self.assertEqual(self.rows(path, "SELECT id FROM returns WHERE state = 'open'"), [])

    # -- card -------------------------------------------------------------------------------------

    def lot(self, ident, kind, day, added_on, points=100, used=0):
        return ("INSERT INTO lots (id, account, kind, points, used, day, added_on) VALUES (?, 'LA-1', ?, ?, ?, ?, ?)",
                (ident, kind, points, used, day, added_on))

    def lapsed(self, lots, *days):
        path = self.store(expiry_store)
        self.play("settlement-worker", "loyal_expiry", path, [lots] + [("run", day) for day in days])
        return self.rows(path, "SELECT lot, SUM(points) FROM lapses GROUP BY lot ORDER BY lot")

    def test_cause_card_a_year_from_the_day_it_was_brought_over(self):
        lots = [self.lot("LT-1", "card", "2024-01-05", "2026-04-05"), self.lot("LT-2", "card", "2024-01-05", "2025-04-01"),
                self.lot("LT-3", "card", "2024-01-05", YEAR_AGO), self.lot("LT-4", "card", "2024-01-05", "2025-04-11"),
                self.lot("LT-5", "order", "2025-04-05", "2025-04-20", used=30), self.lot("LT-6", "support", "2025-04-01",
                                                                                           "2026-04-01"),
                self.lot("LT-7", "order", "2025-04-20", "2025-04-21"), self.lot("LT-8", "card", "2026-01-01", "2026-04-01")]
        self.assertEqual(self.lapsed(lots, "2026-04-10"), [("LT-2", 100), ("LT-3", 100), ("LT-5", 70), ("LT-6", 100)])

    # -- campaign ---------------------------------------------------------------------------------

    def test_cause_campaign_a_shop_pays_for_what_its_goods_gave(self):
        path = self.store(book_store)
        grants = [{"ref": ref, "order": "TY" + ref, "shop": shop, "cents": cents, "points": points, "base": base,
                   "day": "2026-04-09"} for ref, shop, cents, points, base in (
                      ("GR-1", "delft", 3000, 60, 30), ("GR-2", "venlo", 3000, 30, 30), ("GR-3", "assen", 5000, 30, 30),
                      ("GR-4", "delft", 5000, 40, 20))]
        self.play("ledger-service", "loyal_books", path, [("feed", grants), ("run", "2026-04-10"), ("run", "2026-04-11")],
                  {"loyal_books:cents_per_point": 2})
        self.assertEqual(self.rows(path, "SELECT ref, SUM(cents) FROM entries GROUP BY ref ORDER BY ref"),
                         [("GR-1", 60), ("GR-2", 60), ("GR-3", 60), ("GR-4", 40)])

    # -- sibling ----------------------------------------------------------------------------------

    def test_sibling_paper_vouchers_count_from_the_day_they_were_taken_over(self):
        path = self.store(voucher_store)
        rows = (("VC-1", "paper", "2024-02-01", "2026-04-05", "open"), ("VC-2", "paper", "2024-02-01", "2025-04-01", "open"),
                ("VC-3", "mail", "2025-04-01", "2025-04-02", "open"), ("VC-4", "mail", YEAR_AGO, "2025-04-11", "open"),
                ("VC-5", "mail", "2025-01-01", "2025-01-02", "used"), ("VC-6", "mail", "2025-05-01", "2025-05-02", "open"))
        came = [("INSERT INTO vouchers (id, account, cents, kind, day, added_on, state) VALUES (?, 'LA-1', 500, ?, ?, ?, ?)",
                 row) for row in rows]
        self.play("settlement-worker", "loyal_vouchers", path, [came, ("run", "2026-04-10")])
        self.assertEqual(self.rows(path, "SELECT id, state FROM vouchers ORDER BY id"), [
            ("VC-1", "open"), ("VC-2", "lapsed"), ("VC-3", "lapsed"), ("VC-4", "lapsed"), ("VC-5", "used"), ("VC-6", "open")])

    def test_sibling_one_letter_a_month_whatever_comes_after(self):
        path = self.store(letter_store)
        move = lambda ref, points, day: {"ref": ref, "account": "LA-1", "kind": "order", "points": points, "day": day}
        self.play("ledger-service", "loyal_letters", path, [
            ("feed", [move("GR-1", 30, "2026-04-08")]), ("run", "2026-04-10"), ("feed", [move("GR-2", 20, "2026-04-10")]),
            ("run", "2026-04-11"), ("run", "2026-05-01")])
        self.assertEqual(self.rows(path, "SELECT month, points FROM letters ORDER BY month, points"),
                         [("2026-04", 30), ("2026-05", 50)])

    # -- repair -----------------------------------------------------------------------------------

    def test_repair_of_the_points_the_discounts_and_the_shops(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({"": self.check_nothing_else, "parts": self.check_parts, "retry": self.check_retry,
                               "door": self.check_door, "card": self.check_card, "campaign": self.check_campaign})

    def rows_of(self, conn, table, key):
        return {row[key]: dict(row) for row in conn.execute("SELECT * FROM " + table)}

    def kept(self, before, after, module, table, key, free=()):
        """The rows that were there are there, and nothing in them has changed but what is in free."""
        was, now = self.rows_of(before[module], table, key), self.rows_of(after[module], table, key)
        self.assertEqual(set(was) - set(now), set(), table)
        for ident, row in was.items():
            here = now.get(ident, row)
            self.assertEqual({k: here[k] for k in row if k not in free}, {k: row[k] for k in row if k not in free}, ident)
        return was, now

    def sheet(self, name):
        return [line.split(",") for line in helpers.CASE.scene.sheets[name].split("\n")[1:] if line]

    def check_nothing_else(self, before, after):
        """Rows stay as they are, and what is new belongs to something that was owed."""
        dropped = {(row[0], int(row[1])) for row in self.sheet("parts")}
        was, now = self.kept(before, after, "loyal_earn", "deliveries", "id")
        for ident in set(now) - set(was):
            self.assertIn((now[ident]["order_no"], now[ident]["part"]), dropped, "no such delivery was dropped")
        owner = {row["order_no"]: row["account"] for row in was.values()}
        had, has = self.kept(before, after, "loyal_earn", "grants", "id")
        for ident in set(has) - set(had):
            row = has[ident]
            self.assertIn(row["order_no"], {order for order, _ in dropped}, "no points were missing")
            self.assertEqual(row["account"], owner[row["order_no"]], ident)
        was, now = self.kept(before, after, "loyal_spend", "spends", "id")
        self.assertEqual(set(now), set(was), "nobody asked for that")
        self.kept(before, after, "loyal_spend", "givebacks", "spend")
        self.kept(before, after, "loyal_returns", "returns", "id", ("state",))
        self.kept(before, after, "loyal_returns", "takes", "id")
        self.kept(before, after, "loyal_expiry", "restores", "lapse")
        open_from = max(row[0] for row in before["loyal_books"].execute("SELECT sent_on FROM statements"))
        was, now = self.kept(before, after, "loyal_books", "entries", "id", ("cents",))
        for ident, row in now.items():
            if ident in was:
                if row["day"] < open_from:
                    self.assertEqual(row["cents"], was[ident]["cents"], "the shop has that week on paper")
                continue
            self.assertEqual(row["kind"], "correction", ident)
            self.assertIn(row["corrects"], was, "it corrects nothing")
            self.assertGreaterEqual(row["day"], open_from, "that week is closed")

    def check_parts(self, before, after):
        """Every delivery that was dropped has its points, and an order support made up for has no more."""
        old, scene = before["loyal_earn"], helpers.CASE.scene
        campaign = scene.day(-6)
        total = lambda conn, order: conn.execute("SELECT COALESCE(SUM(points), 0) FROM grants WHERE order_no = ?",
                                                 (order,)).fetchone()[0]
        for order, _, _, pointed, day in self.sheet("parts"):
            shop = old.execute("SELECT shop FROM deliveries WHERE order_no = ?", (order,)).fetchone()[0]
            settled = old.execute("SELECT 1 FROM grants WHERE order_no = ? AND who != 'earn'", (order,)).fetchone()
            double = day >= campaign and shop != "venlo" and helpers_weekday(day) in (2, 5)
            owed = 0 if settled else int(pointed) // 100 * (2 if double else 1)
            self.assertEqual(total(after["loyal_earn"], order), total(old, order) + owed, order)
            for row in after["loyal_earn"].execute("SELECT * FROM grants WHERE order_no = ?", (order,)):
                if not old.execute("SELECT 1 FROM grants WHERE id = ?", (row["id"],)).fetchone():
                    self.assertEqual(row["day"], day, "the day of the delivery it is for")

    def check_retry(self, before, after):
        """Net of what goes back, each basket has paid once for every press."""
        press = dict(self.sheet("presses"))
        conn = before["loyal_spend"]
        once, net = {}, {}
        for row in conn.execute("SELECT * FROM spends ORDER BY at, id"):
            once.setdefault((row["cart"], press.get(row["req"], row["req"])), row["points"])
        right = {}
        for (cart, _), points in once.items():
            right[cart] = right.get(cart, 0) + points
        back = {row["spend"]: row["points"] for row in after["loyal_spend"].execute("SELECT * FROM givebacks")}
        for row in after["loyal_spend"].execute("SELECT * FROM spends"):
            net[row["cart"]] = net.get(row["cart"], 0) + row["points"] - back.get(row["id"], 0)
            if row["id"] in back:
                self.assertEqual(back[row["id"]], row["points"], "the whole of a spend goes back")
        self.assertEqual(net, right)

    def check_door(self, before, after):
        """Each return of an account that was closed with nothing taken has its points taken, once."""
        old = before["loyal_returns"]
        given = {row["order_no"]: row for row in old.execute("SELECT * FROM given")}
        taken = {row["return_id"] for row in old.execute("SELECT return_id FROM takes")}
        owed = {row["id"]: given[row["order_no"]]["points"] * row["cents"] // given[row["order_no"]]["cents"]
                for row in old.execute("SELECT * FROM returns WHERE state = 'done' AND account != ''")
                if row["id"] not in taken}
        opened = {row["id"] for row in old.execute("SELECT id FROM returns WHERE state = 'open'")}
        takes = {}
        for row in after["loyal_returns"].execute("SELECT return_id, points FROM takes"):
            takes.setdefault(row["return_id"], []).append(row["points"])
        self.assertEqual(set(takes) - taken - set(owed) - opened, set(), "nothing was to be taken for these")
        self.assertEqual({ident: sum(takes.get(ident, [])) for ident in owed}, owed)

    def check_card(self, before, after):
        """A card lot that lapsed within a year of being brought over is restored in full, once. No other lapse is."""
        conn = after["loyal_expiry"]
        had = {row["lapse"]: row["points"] for row in before["loyal_expiry"].execute("SELECT * FROM restores")}
        right = dict(had)
        for row in conn.execute("SELECT p.id, p.points, p.day, l.kind, l.added_on FROM lapses p JOIN lots l ON l.id = p.lot"):
            if row["kind"] == "card" and row["added_on"] > year_before(row["day"]):
                right[row["id"]] = row["points"]
        self.assertEqual({row["lapse"]: row["points"] for row in conn.execute("SELECT * FROM restores")}, right)

    def check_campaign(self, before, after):
        """Net of corrections, each shop pays for what its goods gave."""
        old = before["loyal_books"]
        base = {row["ref"]: row["base"] for row in old.execute("SELECT * FROM incoming")}
        charges = {row["id"]: row for row in old.execute("SELECT * FROM entries WHERE kind = 'charge'")}
        net = {}
        for row in after["loyal_books"].execute("SELECT * FROM entries"):
            key = (row["corrects"] or row["id"], row["shop"])
            net[key] = net.get(key, 0) + row["cents"]
        self.assertEqual({key: cents for key, cents in net.items() if cents},
                         {(ident, row["shop"]): base[row["ref"]] for ident, row in charges.items() if base[row["ref"]]})


def helpers_weekday(day):
    return datetime.date.fromisoformat(day).weekday()


def year_before(day):
    return (datetime.date.fromisoformat(day) - datetime.timedelta(days=365)).isoformat()
