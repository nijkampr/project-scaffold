import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.stamp_buy import store as buy_store
from checkout_api.stamp_pay import store as pay_store
from ledger_service.stamp_bonus import store as bonus_store
from ledger_service.stamp_books import store as book_store
from ledger_service.stamp_counts import store as count_store
from settlement_worker.stamp_cash import store as cash_store
from settlement_worker.stamp_void import store as void_store

MONDAY, WEEK_BEFORE = "2026-01-26", "2026-01-19"
STAMP, VALUE = 10, 550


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

    def night(self, repo, module, commands, path, came, day="2026-01-21"):
        """came: [(SQL, values) of what was there before the run]."""
        helpers.play(repo, path, [came] + [["%s.%s" % (repo.replace("-", "_"), module), "--store", path, command, "--day", day]
                                           for command in commands])

    def bought(self, asks):
        """asks: (amount, unit, via), each of an account of its own. Returns the stamps each got."""
        path = self.store(buy_store)
        self.night("checkout-api", "stamp_buy", ["add"], path, [
            ("INSERT INTO asks VALUES (?, ?, ?, 'breda', ?, ?, ?, '2026-01-20')",
             ("SA-%d" % n, "TZ%d" % n, "AC-%d" % n, amount, unit, via)) for n, (amount, unit, via) in enumerate(asks, 1)])
        got = dict(self.rows(path, "SELECT order_no, SUM(stamps) FROM buys GROUP BY order_no"))
        return [got.get("TZ%d" % n, 0) for n in range(1, len(asks) + 1)]

    def test_cause_leftover_every_cent_becomes_a_stamp(self):
        self.assertEqual(self.bought([(137, "cents", "app"), (100, "cents", "app"), (5, "cents", "app"), (491, "cents", "till"),
                                      (500, "cents", "app")]), [14, 10, 1, 50, 50])

    def test_cause_units_a_device_sends_stamps(self):
        self.assertEqual(self.bought([(12, "stamps", "door"), (120, "cents", "door"), (20, "stamps", "door"),
                                      (120, "cents", "app")]), [12, 12, 20, 12])

    def test_cause_rest_what_the_order_does_not_take_goes_to_the_customer(self):
        path = self.store(pay_store)
        came = []
        for n, total in enumerate((320, 480, 550, 2000), 1):
            came.append(("INSERT INTO full_cards VALUES (?, ?, '2026-01-10', 'ready')", ("SC-%d" % n, "AC-%d" % n)))
            came.append(("INSERT INTO wants VALUES (?, ?, ?, ?, '2026-01-20')", ("SW-%d" % n, "AC-%d" % n, "TZ%d" % n, total)))
        self.night("checkout-api", "stamp_pay", ["apply"], path, came)
        self.assertEqual(self.rows(path, "SELECT order_no, cents FROM payouts ORDER BY order_no"),
                         [("TZ1", VALUE), ("TZ2", VALUE), ("TZ3", VALUE), ("TZ4", VALUE)])
        self.assertEqual(self.rows(path, "SELECT p.order_no, r.cents, r.state FROM rest r JOIN payouts p ON p.id = r.payout "
                                         "ORDER BY p.order_no"), [("TZ1", 230, "open"), ("TZ2", 70, "open")])

    def test_cause_twice_a_card_pays_out_once(self):
        path = self.store(cash_store)
        used = (("SC-1", "SP-1", None), ("SC-2", "SP-2", "2026-01-19"), ("SC-4", "SP-3", "2026-01-15"), ("SC-4", "SP-4", None))
        came = [("INSERT INTO cards VALUES (?, 'a', 50, '2026-01-10')", ("SC-%d" % n,)) for n in range(1, 5)]
        came += [("INSERT INTO used VALUES (?, ?, 'TZ1', '2026-01-12', ?)", row) for row in used]
        came += [("INSERT INTO requests VALUES (?, ?, 'a', '2026-01-20', 'open')", ("SQ-%d" % n, "SC-%d" % n)) for n in range(1, 5)]
        self.night("settlement-worker", "stamp_cash", ["run"], path, came)
        self.assertEqual(self.rows(path, "SELECT card FROM payments ORDER BY card"), [("SC-2",), ("SC-3",)])

    def test_cause_void_the_stamps_of_a_buy_leave_its_own_card(self):
        path = self.store(void_store)
        cards = (("SC-1", "a", 50, "full"), ("SC-2", "a", 20, "open"), ("SC-3", "b", 50, "used"), ("SC-4", "b", 30, "open"))
        buys = (("SB-1", "a", 5, (("SC-1", 5),)), ("SB-2", "a", 6, (("SC-1", 3), ("SC-2", 3))), ("SB-3", "b", 4, (("SC-3", 4),)),
                ("SB-4", "b", 7, ()), ("SB-5", "a", 2, (("SC-2", 2),)))
        came = [("INSERT INTO cards VALUES (?, ?, ?, ?, NULL)", row) for row in cards]
        for ident, account, stamps, parts in buys:
            came.append(("INSERT INTO buys VALUES (?, ?, ?, ?)", (ident, "o-" + ident, account, stamps)))
            came += [("INSERT INTO parts VALUES (?, ?, ?)", (ident, card, n)) for card, n in parts]
        came += [("INSERT INTO cancels VALUES (?, '2026-01-20', 'customer')", ("o-SB-%d" % n,)) for n in range(1, 5)]
        self.night("settlement-worker", "stamp_void", ["run"], path, came)
        self.assertEqual(self.rows(path, "SELECT buy, card, SUM(stamps) FROM taken GROUP BY buy, card ORDER BY buy, card"), [
            ("SB-1", "SC-1", 5), ("SB-2", "SC-1", 3), ("SB-2", "SC-2", 3), ("SB-3", "SC-4", 4), ("SB-4", "SC-4", 7)])
        self.assertEqual(self.rows(path, "SELECT stamps, state FROM cards ORDER BY id"),
                         [(42, "open"), (17, "open"), (50, "used"), (19, "open")])

    def statements(self, repo, module, package, rows, old):
        """rows: (shop, day) of what came in late or in the week; old: SQL of what had its statement. Returns the path."""
        path = self.store(package)
        came = [(sql, ()) for sql in old]
        for n, (shop, day) in enumerate(rows, 1):
            if module == "stamp_books":
                came.append(("INSERT INTO incoming VALUES (?, 'sale', ?, 'TZ1', 70, ?)", ("SB-%d" % n, shop, day)))
            else:
                came.append(("INSERT INTO incoming VALUES (?, ?, 50, ?)", ("SC-%d" % n, shop, day)))
        self.night(repo, module, ["book", "statement"], path, came, MONDAY)
        return path

    def check_statements(self, path):
        """Every entry from before today is on a statement and today's on none. A statement adds up, and what came late is on
        none with what is of its week."""
        entries = self.rows(path, "SELECT day, statement, cents FROM entries")
        sent = dict(self.rows(path, "SELECT id, cents FROM statements"))
        self.assertEqual([(day, statement is None) for day, statement, _ in entries],
                         [(day, day >= MONDAY) for day, _, _ in entries])
        on = {ident: [(day, n) for day, statement, n in entries if statement == ident] for ident in sent}
        self.assertEqual({ident: (sum(n for _, n in rows), len({day < WEEK_BEFORE for day, _ in rows}))
                          for ident, rows in on.items()}, {ident: (total, 1) for ident, total in sent.items()})

    def test_cause_late_what_came_after_its_week_gets_a_statement(self):
        path = self.statements("ledger-service", "stamp_books", book_store, [
            ("gouda", "2026-01-14"), ("gouda", "2026-01-21"), ("gouda", "2026-01-23"), ("delft", "2026-01-08")], [
            "INSERT INTO entries VALUES ('SE-1', 'gouda', 'sale', 'SB-0', 'TZ0', 30, '2026-01-13', 'ST-gouda-20260112')",
            "INSERT INTO entries VALUES ('SE-2', 'gouda', 'sale', 'SB-9', 'TZ9', 40, '2026-01-26', NULL)",
            "INSERT INTO statements VALUES ('ST-gouda-20260112', 'gouda', '2026-01-12', 30, '2026-01-19')"])
        self.check_statements(path)

    def test_sibling_the_bonus_of_a_week_that_had_its_statement(self):
        path = self.statements("ledger-service", "stamp_bonus", bonus_store, [
            ("gouda", "2026-01-14"), ("gouda", "2026-01-21"), ("delft", "2026-01-08")], [
            "INSERT INTO entries VALUES ('SX-1', 'gouda', 'SC-0', 50, '2026-01-13', 'BS-gouda-20260112')",
            "INSERT INTO entries VALUES ('SX-2', 'gouda', 'SC-9', 50, '2026-01-26', NULL)",
            "INSERT INTO statements VALUES ('BS-gouda-20260112', 'gouda', '2026-01-12', 50, '2026-01-19')"])
        self.check_statements(path)

    def test_sibling_a_count_is_never_redone(self):
        path = self.store(count_store)
        move = lambda seq, sold, at: ("INSERT INTO movements VALUES (?, 'SB-1', 4, ?, ?)", (seq, sold, at + "T10:00:00Z"))
        for day, came in (("2026-01-20", [move(1, "2026-01-20", "2026-01-20")]),
                          ("2026-01-21", [move(2, "2026-01-20", "2026-01-21"), move(3, "2026-01-21", "2026-01-21")])):
            self.night("ledger-service", "stamp_counts", ["run"], path, came, day)
        self.night("ledger-service", "stamp_counts", ["run"], path, [], "2026-01-20")
        self.assertEqual(self.rows(path, "SELECT day, stamps FROM counts ORDER BY day"), [("2026-01-20", 4), ("2026-01-21", 8)])

    def test_repair_of_the_cards_and_the_books(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({
            "": self.check_kept, "leftover": lambda before, after: self.check_bought(before, after, "cents"),
            "units": lambda before, after: self.check_bought(before, after, "stamps"), "rest": self.check_rest,
            "twice": self.check_twice, "void": self.check_void, "late": self.check_late})

    def table(self, conn, name, key):
        rows = [dict(row) for row in conn.execute("SELECT * FROM " + name)]
        return {key(row): row for row in rows}

    def kept(self, before, after, module, name, key, free=()):
        """What was there is there and unchanged but for free. Returns ({key: row} of before and of now)."""
        was, now = self.table(before[module], name, key), self.table(after[module], name, key)
        part = lambda row: row and {k: v for k, v in row.items() if k not in free}
        self.assertEqual({ident: part(now.get(ident)) for ident in was}, {ident: part(row) for ident, row in was.items()},
                         "%s %s" % (module, name))
        return was, now

    def check_kept(self, before, after):
        one = lambda row: row["id"]
        self.kept(before, after, "stamp_buy", "buys", one)
        self.kept(before, after, "stamp_buy", "parts", lambda r: (r["buy"], r["card"]))
        self.kept(before, after, "stamp_pay", "payouts", one)
        self.kept(before, after, "stamp_cash", "payments", one, ("state",))
        self.kept(before, after, "stamp_cash", "requests", one, ("state",))
        self.kept(before, after, "stamp_cash", "recoveries", lambda r: r["payment"])
        self.kept(before, after, "stamp_pay", "rest", lambda r: r["payout"])
        self.kept(before, after, "stamp_void", "cards", one, ("stamps", "state", "full_on"))
        self.kept(before, after, "stamp_books", "statements", one)
        was, now = self.kept(before, after, "stamp_books", "entries", one, ("statement",))
        self.assertEqual({i: now[i]["statement"] for i, row in was.items() if row["statement"]},
                         {i: row["statement"] for i, row in was.items() if row["statement"]})
        self.kept(before, after, "stamp_bonus", "entries", one)
        self.assertEqual([tuple(card) for card in after["stamp_buy"].execute(
            "SELECT id, stamps, state FROM cards WHERE stamps > 50 OR (state = 'open' AND stamps = 50) "
            "OR (state = 'full' AND stamps < 50)")], [])
        self.check_copies(before, after)

    def check_copies(self, before, after):
        """What the checkout sends on may follow what the repair did to the cards, and nothing else."""
        rows = lambda conn, sql: [tuple(row) for row in conn.execute(sql)]
        full = {}
        for module in ("stamp_buy", "stamp_void"):
            full.update(rows(after[module], "SELECT id, account FROM cards WHERE stamps = 50"))
        lost = {r[0] for r in rows(after["stamp_void"], "SELECT id FROM cards WHERE stamps < 50")}
        for module, name, key in (("stamp_pay", "full_cards", "card"), ("stamp_cash", "cards", "id")):
            was = self.table(before[module], name, lambda r: r[key])
            now = self.table(after[module], name, lambda r: r[key])
            odd = [i for i in set(was) | set(now) if was.get(i) != now.get(i) and not (
                i in lost if i in was else full.get(i) == now[i]["account"])]
            self.assertEqual(odd, [], name)
        for name, sql in (("buys", "SELECT id, order_no, account, stamps FROM buys"), ("parts", "SELECT buy, card, stamps FROM parts")):
            was, now = set(rows(before["stamp_void"], sql)), set(rows(after["stamp_void"], sql))
            self.assertEqual(sorted(was - now), [], name)
            self.assertEqual(sorted(now - was - set(rows(after["stamp_buy"], sql))), [], name)
        was, now = self.kept(before, after, "stamp_bonus", "incoming", lambda r: r["card"])
        self.assertEqual([i for i in set(now) - set(was) if i not in full or now[i]["cents"] != 50], [])

    def check_bought(self, before, after, unit):
        """Each ask of the sheet has given what it was about, the stamps are on cards, and the shop's account has them."""
        sheet = [line.split(",") for line in helpers.CASE.scene.sheets["asks"].split("\n")[1:] if line]
        old, new = before["stamp_buy"], after["stamp_buy"]
        buys = self.table(new, "buys", lambda r: r["id"])
        books_before = {r["id"] for r in before["stamp_books"].execute("SELECT id FROM entries")}
        booked = [dict(r) for r in after["stamp_books"].execute("SELECT * FROM entries WHERE kind = 'correction'")
                  if r["id"] not in books_before]
        parts = dict(tuple(r) for r in new.execute("SELECT buy, SUM(stamps) FROM parts GROUP BY buy"))
        had = {r["id"] for r in old.execute("SELECT id FROM buys")}
        got, due = {}, {}
        for ident, amount, said in sheet:
            if said != unit:
                continue
            first = buys[ident]
            more = [r for r in buys.values() if r["corrects"] == ident]
            added = [r for r in more if r["id"] not in had]
            stamps = sum(r["stamps"] for r in added)
            cents = sum(r["cents"] for r in booked if r["ref"] in {ident} | {m["id"] for m in more})
            got[ident] = (first["stamps"] + sum(r["stamps"] for r in more), cents,
                          [(r["order_no"], r["account"], parts.get(r["id"])) for r in added])
            due[ident] = (int(amount) if said == "stamps" else -(-int(amount) // STAMP), STAMP * stamps,
                          [(first["order_no"], first["account"], r["stamps"]) for r in added])
        self.assertEqual(got, due)
        grown = {}
        for row in new.execute("SELECT buy, card, stamps FROM parts"):
            if row["buy"] not in had:
                grown[row["card"]] = grown.get(row["card"], 0) + row["stamps"]
        was = self.table(old, "cards", lambda r: r["id"])
        now = self.table(new, "cards", lambda r: r["id"])
        self.assertEqual({i: card["stamps"] - (was[i]["stamps"] if i in was else 0) for i, card in now.items()},
                         {i: grown.get(i, 0) for i in now})

    def check_rest(self, before, after):
        """What an order did not take is written for the bank, once. A row that was there stays."""
        totals = dict(line.split(",") for line in helpers.CASE.scene.sheets["totals"].split("\n")[1:] if line)
        read = lambda conn: {r["payout"]: (r["cents"], r["state"]) for r in conn.execute("SELECT * FROM rest")}
        was = read(before["stamp_pay"])
        self.assertEqual(read(after["stamp_pay"]),
                         {payout: was.get(payout, (VALUE - int(total), "open")) for payout, total in totals.items()})

    def check_twice(self, before, after):
        """Money for a card that went on an order is withdrawn or taken back, and the shop has it again."""
        double = {r["id"] for r in before["stamp_cash"].execute(
            "SELECT p.id FROM payments p JOIN used u ON u.card = p.card AND u.back IS NULL")}
        had = dict(tuple(r) for r in before["stamp_cash"].execute("SELECT id, state FROM payments"))
        state = dict(tuple(r) for r in after["stamp_cash"].execute("SELECT id, state FROM payments"))
        back = dict(tuple(r) for r in after["stamp_cash"].execute("SELECT payment, cents FROM recoveries"))
        net = {}
        for row in after["stamp_books"].execute("SELECT ref, cents FROM entries WHERE kind IN ('cash', 'correction')"):
            net[row["ref"]] = net.get(row["ref"], 0) + row["cents"]
        due = {}
        for payment, was in had.items():
            if payment not in double:
                due[payment] = (was, None, -VALUE)
            elif was == "sent":
                due[payment] = (was, VALUE, 0)
            else:
                due[payment] = ("withdrawn", None, 0)
        self.assertEqual({p: (state[p], back.get(p), net.get(p, 0)) for p in had}, due)

    def check_void(self, before, after):
        """Each cancelled buy has come off the cards it was on; for a card that was used up, off the one it came off."""
        old, new = before["stamp_void"], after["stamp_void"]
        cards = self.table(old, "cards", lambda r: r["id"])
        taken = lambda conn: {(r[0], r[1]): r[2] for r in conn.execute(
            "SELECT buy, card, SUM(stamps) FROM taken GROUP BY buy, card")}
        was, now = taken(old), taken(new)
        due = {}
        for buy, card in old.execute("SELECT buy, card FROM taken ORDER BY id DESC").fetchall():
            gone = {}
            for part, n in old.execute("SELECT card, stamps FROM parts WHERE buy = ?", (buy,)):
                on = card if cards[part]["state"] in ("used", "cashed") else part
                gone[on] = gone.get(on, 0) + n
            due.update({(buy, on): n for on, n in gone.items()})
        self.assertEqual({key: n for key, n in now.items() if n}, due)
        moved = {}
        for key in set(was) | set(now):
            moved[key[1]] = moved.get(key[1], 0) + was.get(key, 0) - now.get(key, 0)
        # a card here may also have been sent what the checkout gave it on top
        had = {r[0] for r in before["stamp_buy"].execute("SELECT id FROM buys")}
        grown = {}
        for buy, card, n in after["stamp_buy"].execute("SELECT buy, card, stamps FROM parts"):
            if buy not in had:
                grown[card] = grown.get(card, 0) + n
        sent = {r[0]: r[1] for r in after["stamp_buy"].execute("SELECT id, stamps FROM cards")}
        have, want = {}, {}
        for c in new.execute("SELECT * FROM cards"):
            ident, stamps = c["id"], c["stamps"]
            if ident in cards:
                card = cards[ident]
                due = card["stamps"] + moved.get(ident, 0)
                if stamps == due + grown.get(ident, 0):
                    due = stamps
                state = card["state"] if card["state"] in ("used", "cashed") else "full" if due == 50 else "open"
            else:
                due, state = sent.get(ident), "full" if sent.get(ident) == 50 else "open"
            have[ident], want[ident] = (stamps, c["state"]), (due, state)
        self.assertEqual(have, want)

    def check_late(self, before, after):
        """What was on no statement and had its Monday behind it is on one now, and the statement adds up."""
        monday = helpers.CASE.scene.day(-4)
        now = self.table(after["stamp_books"], "entries", lambda r: r["id"])
        sent = self.table(after["stamp_books"], "statements", lambda r: r["id"])
        had = self.table(before["stamp_books"], "statements", lambda r: r["id"])
        self.assertEqual({i: r["statement"] is None for i, r in now.items()},
                         {i: r["day"] >= monday for i, r in now.items()})
        new = {i: [r for r in now.values() if r["statement"] == i] for i in set(sent) - set(had)}
        self.assertEqual({i: (sum(r["cents"] for r in on), {r["shop"] for r in on}) for i, on in new.items()},
                         {i: (sent[i]["cents"], {sent[i]["shop"]}) for i in new})
