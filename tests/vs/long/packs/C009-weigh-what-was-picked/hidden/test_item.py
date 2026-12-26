import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.weigh_picks import store as pick_store
from checkout_api.weigh_picks import take
from ledger_service.weigh_books import store as book_store
from ledger_service.weigh_fees import store as fee_store
from ledger_service.weigh_stock import store as stock_store
from settlement_worker.weigh_growers import store as grower_store
from settlement_worker.weigh_settles import store as settle_store

DAYS = ["2026-04-%02d" % day for day in range(13, 18)]
OVER, SHORT, VOUCHER = 100, 800, 100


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

    def night(self, repo, module, command, path, nights):
        """nights: [(day, [(SQL, values) of what came in before it]), ...]."""
        steps = []
        for day, came in nights:
            steps += [came, ["%s.%s" % (repo.replace("-", "_"), module), "--store", path, command, "--day", day]]
        helpers.play(repo, path, steps)

    # -- the settlement ----------------------------------------------------------------------------

    def line(self, ident, order, asked, *changes):
        """A line at 1000 cents a kilo, so that a cent is a gram. changes: the weights asked for after the first."""
        came = [("INSERT INTO lines (id, order_no, shop, product, price) VALUES (?, ?, 'delft', 'gouda', 1000)", (ident, order))]
        came += [("INSERT INTO estimates (line, grams, cents, at) VALUES (?, ?, ?, ?)",
                  (ident, grams, grams, "2026-04-10T%02d:00:00Z" % (9 + n))) for n, grams in enumerate((asked,) + changes)]
        return came

    def weighed(self, msg, line, hall, scale, grams, day=0, clock="09:00:00"):
        return [("INSERT INTO readings (msg, line, order_no, hall, scale, grams, at) VALUES (?, ?, 'x', ?, ?, ?, ?)",
                 (msg, line, hall, scale, grams, "%sT%sZ" % (DAYS[day], clock)))]

    def checked(self, hall, scale, off, clock, day=0):
        return [("INSERT INTO checks (hall, bench, at, off_grams) VALUES (?, ?, ?, ?)",
                 (hall, scale, "%sT%sZ" % (DAYS[day], clock), off))]

    def settled(self, *nights):
        """nights: what came in before each night. Returns {line: (settlements, cents)} after them."""
        path = self.store(settle_store)
        self.night("settlement-worker", "weigh_settles", "run", path,
                   [(DAYS[n + 1], came) for n, came in enumerate(nights)])
        return {line: (many, cents) for line, many, cents in self.rows(
            path, "SELECT line, COUNT(*), SUM(cents) FROM settlements GROUP BY line")}

    def test_cause_check_the_scale_of_the_hall(self):
        came = []
        for n, (hall, grams) in enumerate((("utrecht", 500), ("tilburg", 470), ("utrecht", 480), ("tilburg", 480)), 1):
            came += self.line("WL-%d" % n, "TW%d" % n, 500)
        came += self.checked("utrecht", 2, 20, "05:30:00") + self.checked("tilburg", 2, -10, "06:00:00")
        came += self.checked("utrecht", 3, -8, "06:10:00") + self.checked("tilburg", 3, 12, "05:40:00")
        came += self.checked("utrecht", 2, 24, "11:00:00")  # after the readings
        came += self.weighed("WM-1", "WL-1", "utrecht", 2, 500) + self.weighed("WM-2", "WL-2", "tilburg", 2, 470)
        came += self.weighed("WM-3", "WL-3", "utrecht", 3, 480) + self.weighed("WM-4", "WL-4", "tilburg", 3, 480)
        self.assertEqual(self.settled(came), {"WL-1": (1, -20), "WL-2": (1, -20), "WL-3": (1, -12), "WL-4": (1, -32)})

    def test_cause_check_of_the_day_and_of_no_other_hall(self):
        first = self.line("WL-1", "TW1", 500) + self.line("WL-2", "TW2", 500)
        first += self.checked("utrecht", 1, 12, "06:00:00") + self.checked("tilburg", 4, 18, "06:30:00")
        second = self.checked("utrecht", 1, -12, "06:00:00", day=1) + self.weighed("WM-1", "WL-1", "utrecht", 1, 480, day=1)
        second += self.weighed("WM-2", "WL-2", "utrecht", 4, 480, day=1)  # this bench was not checked yet
        self.assertEqual(self.settled(first, second), {"WL-1": (1, -8), "WL-2": (1, -20)})

    def test_cause_change_the_estimate_as_it_was_last(self):
        came = self.line("WL-1", "TW1", 500, 1000, 750) + self.line("WL-2", "TW1", 1000, 500)
        came += self.line("WL-3", "TW2", 500, 1000) + self.line("WL-4", "TW3", 1000, 500) + self.line("WL-5", "TW3", 500)
        for n, (line, grams) in enumerate((("WL-1", 740), ("WL-2", 540), ("WL-3", 1090), ("WL-4", 600), ("WL-5", 490)), 1):
            came += self.weighed("WM-%d" % n, line, "utrecht", 1, grams)
        self.assertEqual(self.settled(came), {"WL-1": (1, -10), "WL-2": (1, 40), "WL-3": (1, 90), "WL-4": (1, 50),
                                              "WL-5": (1, -10)})

    def test_cause_split_a_line_picked_later_is_settled(self):
        first = self.line("WL-1", "TW1", 500) + self.line("WL-2", "TW1", 500) + self.line("WL-3", "TW1", 500)
        first += self.line("WL-4", "TW2", 500) + self.weighed("WM-1", "WL-1", "utrecht", 1, 450)
        first += self.weighed("WM-4", "WL-4", "utrecht", 1, 440)
        later = self.weighed("WM-2", "WL-2", "tilburg", 1, 430, day=1) + self.weighed("WM-3", "WL-3", "tilburg", 1, 400, day=1)
        later.append(("INSERT INTO by_hand (line, cents, who, day) VALUES ('WL-3', 100, 'x', ?)", (DAYS[1],)))
        sent = [("UPDATE settlements SET state = 'done', done_on = ?", (DAYS[1],))]
        self.assertEqual(self.settled(first, sent + later, []), {"WL-1": (1, -50), "WL-2": (1, -70), "WL-4": (1, -60)})

    # -- the picking -------------------------------------------------------------------------------

    def test_cause_tray_a_reading_is_what_the_goods_weighed(self):
        path = self.store(pick_store)
        conn = pick_store.connect(path)
        for n, asked in enumerate((1000, 500, 1000, 1000), 1):
            conn.execute("INSERT INTO lines (id, order_no, grams) VALUES (?, ?, ?)", ("WL-%d" % n, "TW%d" % n, asked))
        sent = (("WM-1", "WL-1", "tilburg", 1050, 50), ("WM-2", "WL-2", "utrecht", 500, None),
                ("WM-3", "WL-3", "utrecht", 835, 70), ("WM-4", "WL-4", "tilburg", 810, None))
        for msg, line, hall, grams, tare in sent + sent[:1]:
            message = {"msg": msg, "line": line, "order": "TW" + line[3:], "hall": hall, "scale": 1, "grams": grams,
                       "at": DAYS[0] + "T09:00:00Z"}
            if tare:
                message["tare"] = tare
            take.take(conn, message)
        conn.commit()
        conn.close()
        self.night("checkout-api", "weigh_picks", "close", path, [(DAYS[0], [])])
        self.assertEqual(self.rows(path, "SELECT msg, grams FROM readings ORDER BY msg"),
                         [("WM-1", 1000), ("WM-2", 500), ("WM-3", 765), ("WM-4", 810)])
        self.assertEqual(self.rows(path, "SELECT line FROM vouchers"), [("WL-3",)])

    # -- the books ---------------------------------------------------------------------------------

    def test_cause_cap_the_books_take_the_amount_of_the_settlement(self):
        path = self.store(book_store)
        came = [("INSERT INTO incoming (ref, line, order_no, shop, price, grams, estimate, cents, day) "
                 "VALUES (?, ?, ?, ?, 1000, ?, ?, ?, ?)", row + (DAYS[0],)) for row in (
                     ("WS-1", "WL-1", "TW1", "delft", 1300, 1000, 100), ("WS-2", "WL-2", "TW2", "breda", 480, 500, -20),
                     ("WS-3", "WL-2", "TW2", "breda", 440, 500, -40), ("WS-4", "WL-3", "TW3", "assen", 700, 500, 50))]
        self.night("ledger-service", "weigh_books", "book", path, [(DAYS[1], came), (DAYS[2], [])])
        self.assertEqual(self.rows(path, "SELECT ref, shop, SUM(cents), MAX(grams), COUNT(*) FROM entries GROUP BY ref, shop "
                                         "ORDER BY ref"),
                         [("WS-1", "delft", 100, 1300, 1), ("WS-2", "breda", -20, 480, 1), ("WS-3", "breda", -40, 440, 1),
                          ("WS-4", "assen", 50, 700, 1)])

    # -- the neighbours ----------------------------------------------------------------------------

    def test_sibling_the_growers_by_the_check_of_their_hall(self):
        path = self.store(grower_store)
        came = [("INSERT INTO checks (hall, bench, at, off_grams) VALUES (?, ?, ?, ?)",
                 (hall, scale, "%sT%sZ" % (DAYS[0], clock), off)) for hall, scale, clock, off in (
                     ("utrecht", 1, "04:40:00", 20), ("tilburg", 1, "04:50:00", -10), ("tilburg", 2, "04:30:00", 10),
                     ("utrecht", 2, "04:45:00", -20), ("utrecht", 1, "12:00:00", 40))]
        came += [("INSERT INTO deliveries (id, hall, scale, grower, price, grams, at) VALUES (?, ?, ?, 'x', 1000, 100000, ?)",
                  (ident, hall, scale, DAYS[0] + "T08:00:00Z")) for ident, hall, scale in (
                      ("GD-1", "utrecht", 1), ("GD-2", "tilburg", 1), ("GD-3", "tilburg", 2), ("GD-4", "utrecht", 2),
                      ("GD-5", "tilburg", 3))]
        self.night("settlement-worker", "weigh_growers", "pay", path, [(DAYS[1], came)])
        self.assertEqual(self.rows(path, "SELECT delivery, cents FROM payments ORDER BY delivery"),
                         [("GD-1", 99980), ("GD-2", 100010), ("GD-3", 99990), ("GD-4", 100020), ("GD-5", 100000)])

    def test_sibling_one_fee_for_an_order(self):
        path = self.store(fee_store)
        came = lambda *refs: [("INSERT INTO settled (ref, order_no, shop, day) VALUES (?, ?, 'delft', ?)", (ref, order, DAYS[day]))
                              for ref, order, day in refs]
        self.night("ledger-service", "weigh_fees", "run", path, [
            (DAYS[0], came(("WS-1", "TW1", 0), ("WS-2", "TW1", 0))), (DAYS[1], came(("WS-3", "TW1", 1), ("WS-4", "TW2", 1)))])
        self.assertEqual(self.rows(path, "SELECT order_no, SUM(cents) FROM fees GROUP BY order_no ORDER BY order_no"),
                         [("TW1", 8), ("TW2", 8)])

    def test_sibling_the_stock_counts_all_that_left(self):
        path = self.store(stock_store)
        came = [("INSERT INTO movements (ref, hall, grams, at) VALUES (?, ?, ?, ?)", (ref, hall, grams, DAYS[0] + "T09:00:00Z"))
                for ref, hall, grams in (("WM-1", "utrecht", 1300), ("WM-2", "utrecht", 700), ("WM-3", "tilburg", 540))]
        self.night("ledger-service", "weigh_stock", "count", path, [(DAYS[0], came)])
        self.assertEqual(self.rows(path, "SELECT hall, grams FROM counts ORDER BY hall"), [("tilburg", 540), ("utrecht", 2000)])

    # -- the records -------------------------------------------------------------------------------

    def test_repair_of_the_records(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({
            "": self.check_kept,
            "tray": self.check_tray,
            "check": lambda before, after: self.check_lines(before, after, "check"),
            "change": lambda before, after: self.check_lines(before, after, "change"),
            "split": lambda before, after: self.check_lines(before, after, "split"),
            "cap": self.check_books})

    def truth(self, before):
        """{line: (order, grams, cents, faults)} of the weighed lines that are not closed by hand, and the tray of each
        reading, which only the log lines have."""
        trays = {row.split(",")[0]: int(row.split(",")[2]) for row in helpers.CASE.scene.sheets["tares"].split("\n")[1:] if row}
        conn = before["weigh_settles"]
        checks = [tuple(r) for r in conn.execute("SELECT at, hall, bench, off_grams FROM checks ORDER BY at")]
        estimates = {}
        for row in conn.execute("SELECT line, cents FROM estimates ORDER BY at"):
            estimates.setdefault(row["line"], []).append(row["cents"])
        readings = {}
        for row in conn.execute("SELECT * FROM readings"):
            readings.setdefault(row["line"], []).append(row)
        hand = {r[0] for r in conn.execute("SELECT line FROM by_hand")}
        begun = {r[0] for r in conn.execute("SELECT line FROM settlements")}
        found = {}
        for row in conn.execute("SELECT * FROM lines"):
            mine = readings.get(row["id"])
            if not mine or row["id"] in hand:
                continue
            grams, faults = 0, set()
            for one in mine:
                own = [c[3] for c in checks if c[1:3] == (one["hall"], one["scale"]) and c[0] <= one["at"]]
                seen = [c[3] for c in checks if c[2] == one["scale"] and c[0] <= one["at"]]
                off = own[-1] if own else 0
                grams += one["grams"] - trays.get(one["msg"], 0) - off
                if off != (seen[-1] if seen else 0):
                    faults.add("check")
            asked = estimates[row["id"]]
            if len(set(asked)) > 1 and asked[0] != asked[-1]:
                faults.add("change")
            if row["id"] not in begun:
                faults.add("split")
            cents = min((row["price"] * grams + 500) // 1000 - asked[-1], asked[-1] * OVER // 1000)
            found[row["id"]] = (row["order_no"], grams, cents, faults)
        return found, trays

    def totals(self, after):
        """{line: what the customer pays on top of the estimate, with what we let go}"""
        conn = after["weigh_settles"]
        total = dict(tuple(r) for r in conn.execute("SELECT line, SUM(cents) FROM settlements GROUP BY line"))
        for line, cents in conn.execute("SELECT s.line, w.cents FROM write_offs w JOIN settlements s ON s.id = w.settlement"):
            total[line] += cents
        return total

    def check_lines(self, before, after, fault):
        truth, total = self.truth(before)[0], self.totals(after)
        open_rows = {r["id"] for r in before["weigh_settles"].execute("SELECT id FROM settlements WHERE state = 'open'")}
        for line, (_, grams, cents, faults) in truth.items():
            if fault in faults:
                self.assertEqual(total.get(line, 0), cents, line)
        for row in after["weigh_settles"].execute("SELECT * FROM settlements"):
            if row["id"] in open_rows and fault in truth.get(row["line"], (0, 0, 0, ()))[3]:
                self.assertEqual(row["grams"], truth[row["line"]][1], "an open one is changed in place: " + row["id"])

    def kept(self, old, new, table, key, free=()):
        """The rows of a table that were there are there, and nothing in them has changed but what is in free. Returns
        ({key: row} of before, of now)."""
        rows = lambda conn: {r[key]: dict(r) for r in conn.execute("SELECT * FROM " + table)}
        was, now = rows(old), rows(new)
        self.assertEqual(set(was) - set(now), set(), table)
        for ident, row in was.items():
            here = now.get(ident, row)
            self.assertEqual({k: here[k] for k in row if k not in free}, {k: row[k] for k in row if k not in free}, ident)
        return was, now

    def check_kept(self, before, after):
        truth, trays = self.truth(before)
        old, new = before["weigh_settles"], after["weigh_settles"]
        was, now = self.kept(old, new, "settlements", "id", ("grams", "cents"))
        self.kept(old, new, "write_offs", "settlement")
        lines = {r["id"]: r for r in old.execute("SELECT * FROM lines")}
        total = self.totals(after)
        right = {}
        for row in was.values():
            right[row["line"]] = right.get(row["line"], 0) + row["cents"]
        for ident, row in now.items():
            if ident in was:
                if was[ident]["state"] == "done":
                    self.assertEqual((row["cents"], row["grams"]), (was[ident]["cents"], was[ident]["grams"]), "it was done")
                continue
            self.assertEqual((row["state"], row["order_no"], row["shop"]),
                             ("open", lines[row["line"]]["order_no"], lines[row["line"]]["shop"]), ident)
            self.assertIn(row["line"], truth, "nothing to settle")
            if row["corrects"]:
                self.assertEqual(was[row["corrects"]]["line"], row["line"], ident)
        for row in new.execute("SELECT * FROM write_offs"):
            self.assertGreater(row["cents"], 0, row["settlement"])
        for line, (_, _, cents, faults) in truth.items():
            if not faults and right.get(line) == cents:
                self.assertEqual([r["id"] for r in now.values() if r["line"] == line and r["id"] not in was], [], line)
                self.assertEqual(total[line], cents, line)

    def check_tray(self, before, after):
        truth, trays = self.truth(before)
        total = self.totals(after)
        tared = {r["line"] for r in before["weigh_settles"].execute("SELECT * FROM readings") if r["msg"] in trays}
        for line in tared & set(truth):
            self.assertEqual(total.get(line, 0), truth[line][2], line)
        for module in ("weigh_picks", "weigh_settles"):
            was, now = self.kept(before[module], after[module], "readings", "msg", ("grams",))
            self.assertEqual(set(now), set(was), "no such reading")
            for msg, row in was.items():
                self.assertEqual(now[msg]["grams"], row["grams"] - trays.get(msg, 0), module + " " + msg)
        picks = before["weigh_picks"]
        net = {}
        for row in picks.execute("SELECT * FROM readings"):
            net[row["line"]] = net.get(row["line"], 0) + row["grams"] - trays.get(row["msg"], 0)
        asked = dict(tuple(r) for r in picks.execute("SELECT id, grams FROM lines"))
        had, vouchers = self.kept(picks, after["weigh_picks"], "vouchers", "id")
        short = {line for line, grams in net.items() if grams * 1000 < asked[line] * SHORT}
        given = [row["line"] for row in vouchers.values()]
        for line in short:
            self.assertEqual(given.count(line), 1, "vouchers of " + line)
        for ident, row in vouchers.items():
            if ident not in had:
                self.assertIn(row["line"], short, ident)
                self.assertEqual((row["state"], row["cents"]), ("open", VOUCHER), ident)
        stock, moved = before["weigh_stock"], after["weigh_stock"]
        was, now = self.kept(stock, moved, "movements", "seq")
        sums = {}
        for row in now.values():
            sums[row["ref"]] = sums.get(row["ref"], 0) + row["grams"]
        self.assertEqual(sums, {row["ref"]: row["grams"] - trays.get(row["ref"], 0) for row in was.values()})
        counted = lambda conn: {(r["day"], r["hall"]): r["grams"] for r in conn.execute("SELECT * FROM counts")}
        old, new = counted(stock), counted(moved)
        self.assertEqual({k: new.get(k) for k in old}, old, "a count of a day is never changed")
        for hall in ("utrecht", "tilburg"):
            self.assertEqual(sum(g for (_, h), g in new.items() if h == hall),
                             sum(r["grams"] for r in now.values() if r["hall"] == hall), hall)

    def check_books(self, before, after):
        old, new = before["weigh_books"], after["weigh_books"]
        settled = {r["id"]: r for r in after["weigh_settles"].execute("SELECT * FROM settlements")}
        was, now = self.kept(old, new, "entries", "id", ("cents", "grams"))
        came, comes = self.kept(old, new, "incoming", "ref", ("cents", "grams", "estimate"))
        self.assertEqual(set(comes) - set(settled), set(), "no such settlement")
        for ref, row in comes.items():
            if ref in settled:
                self.assertIn(row["cents"], {settled[ref]["cents"], came.get(ref, settled[ref])["cents"]}, ref)
        open_from = max(r[0] for r in old.execute("SELECT sent_on FROM statements"))
        sums = {}
        for ident, row in now.items():
            if ident in was:
                if row["day"] < open_from:
                    self.assertEqual(row["cents"], was[ident]["cents"], "that week is closed: " + ident)
            else:
                self.assertGreaterEqual(row["day"], open_from, "that week is closed")
                self.assertIn(row["kind"], ("difference", "correction"), ident)
                if row["kind"] == "correction":
                    self.assertIn(row["corrects"], was, "it corrects nothing")
            shops = sums.setdefault(row["ref"], {})
            shops[row["shop"]] = shops.get(row["shop"], 0) + row["cents"]
        for ref, shops in sums.items():
            self.assertEqual(shops, {settled[ref]["shop"]: settled[ref]["cents"]}, ref)


if __name__ == "__main__":
    unittest.main()
