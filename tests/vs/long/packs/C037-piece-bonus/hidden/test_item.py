import datetime
import json
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.piece_door import store as door_store
from checkout_api.piece_scans import store as scan_store
from ledger_service.piece_books import store as book_store
from settlement_worker.piece_fill import store as fill_store
from settlement_worker.piece_pay import store as pay_store
from settlement_worker.piece_praise import store as praise_store
from settlement_worker.piece_remit import store as remit_store

WEIGHT = {"dry": 2, "chilled": 3, "frozen": 4}
MODULES = {"checkout-api": "checkout_api", "settlement-worker": "settlement_worker", "ledger-service": "ledger_service"}
DAY, NEXT = "2026-04-07", "2026-04-08"


def due(points, errors):
    """The rule of the page: what was reported comes off, then the ceiling is put on."""
    return max(0, min(points - 1200 - 25 * errors, 600)) * 4


def badge(picker, clock, gate, day=DAY):
    return {"kind": "badge", "picker": picker, "gate": gate, "at": "%sT%s:00Z" % (day, clock)}


def scan(picker, clock, order, line, pieces=5, day=DAY):
    return {"kind": "scan", "picker": picker, "order": order, "line": line, "pieces": pieces, "at": "%sT%s:00Z" % (day, clock)}


class Item(unittest.TestCase):
    """The jobs run by their commands. What a function in them is called or takes is up to whoever puts it right."""

    def folder(self):
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        return folder.name

    def store(self, module):
        """The path of an empty store."""
        path = os.path.join(self.folder(), "a.db")
        module.connect(path).close()
        return path

    def put(self, path, sql, rows):
        conn = sqlite3.connect(path)
        conn.executemany(sql, rows)
        conn.commit()
        conn.close()

    def rows(self, path, sql):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(row) for row in conn.execute(sql)]

    def job(self, repo, module, path, *words, settings=None):
        helpers.play(repo, path, [["%s.%s" % (MODULES[repo], module), "--store", path] + list(words)], settings)

    def take(self, repo, module, path, messages):
        name = os.path.join(self.folder(), "messages.jsonl")
        with open(name, "w", encoding="utf-8") as handle:
            for n, message in enumerate(messages, 1):
                handle.write(json.dumps(dict({"msg": "M-%d" % n}, **message)) + "\n")
        self.job(repo, module, path, "take", "--file", name)

    def handhelds(self, messages):
        path = self.store(scan_store)
        self.take("checkout-api", "piece_scans", path, messages)
        return path

    def test_cause_zone_a_pick_counts_where_it_was_picked(self):
        path = self.handhelds([
            badge("PK-1", "06:00", "dry"), badge("PK-2", "06:05", "chilled"), scan("PK-1", "06:10", "PO-1", 1),
            badge("PK-1", "06:20", "dry"), scan("PK-1", "06:30", "PO-1", 2), badge("PK-1", "07:00", "frozen"),
            scan("PK-1", "07:10", "PO-2", 1), scan("PK-1", "07:20", "PO-2", 2), scan("PK-2", "07:30", "PO-3", 1),
            badge("PK-1", "08:00", "dry"), scan("PK-1", "08:10", "PO-4", 1),
            badge("PK-1", "06:00", "chilled", NEXT), scan("PK-1", "06:10", "PO-5", 1, day=NEXT)])
        self.assertEqual(self.rows(path, "SELECT order_no, line, zone FROM picks ORDER BY order_no, line"), [
            ("PO-1", 1, "dry"), ("PO-1", 2, "dry"), ("PO-2", 1, "frozen"), ("PO-2", 2, "frozen"), ("PO-3", 1, "chilled"),
            ("PO-4", 1, "dry"), ("PO-5", 1, "chilled")])

    def door(self, picks, totes, reports):
        """picks: (order, line, picker), totes: {order: who closed}, reports: (order, line, kind, pieces)."""
        path = self.store(door_store)
        self.put(path, "INSERT INTO picks VALUES (?, ?, ?, ?, 5)", [row + (DAY,) for row in picks])
        self.put(path, "INSERT INTO totes VALUES (?, ?, ?)", [(order, who, DAY) for order, who in totes.items()])
        self.take("checkout-api", "piece_door", path, [
            {"msg": "DE-%d" % n, "order": order, "line": line, "kind": kind, "pieces": pieces, "at": DAY + "T18:00:00Z"}
            for n, (order, line, kind, pieces) in enumerate(reports, 1)])
        return path

    def test_cause_blame_who_picked_the_line(self):
        path = self.door(
            [("PO-1", 1, "PK-1"), ("PO-1", 2, "PK-2"), ("PO-2", 1, "PK-1"), ("PO-2", 2, "PK-4")],
            {"PO-1": "PK-2", "PO-2": "PK-3"},
            [("PO-1", 1, "wrong", 1), ("PO-1", 2, "wrong", 1), ("PO-2", 2, "missing", 1), ("PO-2", 3, "missing", 2)])
        self.assertEqual(self.rows(path, "SELECT id, picker FROM errors ORDER BY id"),
                         [("DE-1", "PK-1"), ("DE-2", "PK-2"), ("DE-3", "PK-4"), ("DE-4", "PK-3")])

    def test_cause_cap_what_came_back_comes_off_first(self):
        shifts = {"PK-1": (1150, 4), "PK-2": (925, 4), "PK-3": (1150, 0), "PK-4": (650, 10), "PK-5": (700, 2)}
        scans = self.handhelds([message for n, (who, (pieces, _)) in enumerate(sorted(shifts.items()), 1) for message in (
            badge(who, "06:00", "dry"), scan(who, "07:00", "PO-%d" % n, 1, pieces))])
        orders = [("PO-%d" % n, who) for n, who in enumerate(sorted(shifts), 1)]
        door = self.door([(order, 1, who) for order, who in orders], dict(orders),
                         [(order, 1, "wrong", shifts[who][1]) for order, who in orders if shifts[who][1]])
        path = self.store(pay_store)
        self.job("settlement-worker", "piece_pay", path, "run", "--scans", scans, "--door", door, "--day", NEXT)
        self.assertEqual(dict(self.rows(path, "SELECT picker, cents FROM slips")),
                         {who: due(pieces * 2, errors) for who, (pieces, errors) in shifts.items()})

    def test_cause_contract_the_payee_of_the_day(self):
        lines = self.store(remit_store)
        self.put(lines, "INSERT INTO pickers VALUES (?, 'x', 'U', ?)", [
            ("PK-1", "flexhand"), ("PK-2", None), ("PK-3", "flexhand"), ("PK-4", "flexhand")])
        self.put(lines, "INSERT INTO contracts VALUES (?, ?, ?, ?)", [
            ("PK-1", None, "2026-04-06", None), ("PK-2", "werkpool", "2026-04-06", None),
            ("PK-4", "werkpool", "2026-04-01", "2026-04-07"), ("PK-4", None, "2026-04-08", None)])
        want = {("PK-1", "2026-04-05"): "flexhand", ("PK-1", "2026-04-06"): "payroll", ("PK-1", DAY): "payroll",
                ("PK-2", "2026-04-05"): "payroll", ("PK-2", "2026-04-06"): "werkpool", ("PK-3", DAY): "flexhand",
                ("PK-4", "2026-03-31"): "flexhand", ("PK-4", DAY): "werkpool", ("PK-4", NEXT): "payroll"}
        slips = self.store(pay_store)
        self.put(slips, "INSERT INTO slips VALUES (?, ?, ?, 1500, 0, 1200, 'open', '2026-04-09', NULL, NULL)",
                 [("PS-%d" % n, who, day) for n, (who, day) in enumerate(sorted(want), 1)])
        self.job("settlement-worker", "piece_remit", lines, "run", "--pay", slips, "--day", "2026-04-09")
        self.assertEqual({(who, day): payee for who, day, payee in self.rows(lines, "SELECT picker, day, payee FROM lines")}, want)

    def test_cause_sunday_a_week_ends_with_its_sunday(self):
        lines = self.store(remit_store)
        came = (("flexhand", "2026-04-05", 1), ("flexhand", "2026-04-06", 2), ("flexhand", "2026-04-11", 4),
                ("flexhand", "2026-04-12", 8), ("flexhand", "2026-04-13", 16), ("werkpool", "2026-04-12", 32),
                ("payroll", "2026-04-12", 64))
        self.put(lines, "INSERT INTO lines VALUES (?, 'PS-1', 'PK-1', ?, ?, ?, 'sent', '2026-04-13', '2026-04-13', NULL)",
                 [("PL-%d" % cents, day, payee, cents) for payee, day, cents in came])
        path = self.store(book_store)
        self.job("ledger-service", "piece_books", path, "close", "--remit", lines, "--day", "2026-04-13")
        self.assertEqual(self.rows(path, "SELECT agency, week, cents FROM statements ORDER BY agency"),
                         [("flexhand", "2026-04-06", 14), ("werkpool", "2026-04-06", 32)])

    def test_sibling_a_point_for_who_picked_the_line(self):
        scans = self.handhelds([
            badge("PK-1", "06:00", "dry"), badge("PK-2", "06:00", "dry"), scan("PK-1", "07:00", "PO-1", 1),
            {"kind": "hand_over", "picker": "PK-1", "order": "PO-1", "to": "PK-2", "at": DAY + "T07:05:00Z"},
            scan("PK-2", "07:10", "PO-1", 2), {"kind": "close", "picker": "PK-2", "order": "PO-1", "at": DAY + "T07:11:00Z"},
            scan("PK-2", "07:20", "PO-2", 1), {"kind": "close", "picker": "PK-2", "order": "PO-2", "at": DAY + "T07:21:00Z"}])
        door = self.door([("PO-2", 1, "PK-2")], {"PO-2": "PK-2"}, [("PO-2", 1, "wrong", 1)])
        path = self.store(praise_store)
        self.job("settlement-worker", "piece_praise", path, "run", "--scans", scans, "--door", door, "--day", NEXT,
                 settings={"piece_praise:from_day": DAY})
        self.assertEqual(self.rows(path, "SELECT order_no, line, picker FROM points ORDER BY order_no, line"),
                         [("PO-1", 1, "PK-1"), ("PO-1", 2, "PK-2")])

    def test_sibling_a_filler_keeps_his_zone(self):
        path = self.store(fill_store)
        cases = {"kind": "cases", "filler": "FL-1", "cases": 10, "at": DAY + "T07:00:00Z"}
        self.take("settlement-worker", "piece_fill", path, [
            {"kind": "badge", "filler": "FL-1", "gate": "dry", "at": DAY + "T05:30:00Z"}, cases,
            {"kind": "badge", "filler": "FL-1", "gate": "frozen", "at": DAY + "T08:00:00Z"}, cases])
        self.job("settlement-worker", "piece_fill", path, "run", "--day", NEXT)
        self.assertEqual(self.rows(path, "SELECT filler, zone, cases, cents FROM pay"), [("FL-1", "dry", 20, 120)])

    # -- the records -----------------------------------------------------------------------------

    def test_repair_of_what_the_pickers_have_coming(self):
        """Judged by what somebody ends up with, not by the rows it is made of. Under "" what no repair may do to any."""
        helpers.CASE.repaired({
            "": self.nothing_else, "zone": self.zones, "blame": self.blames, "cap": self.ceiling,
            "contract": self.payees, "sunday": self.sundays, "praise": self.points})

    def facts(self, old):
        """From the records as they were and the badges of the log lines: the right zone of each pick, the right picker of
        each report, and for each shift what is due and what is behind it."""
        moves = {}
        for at, who, gate in sorted(line.split(",") for line in helpers.CASE.scene.sheets["moves"].split("\n")[1:] if line):
            moves.setdefault((who, at[:10]), []).append((at, gate))
        start = {(r["picker"], r["day"]): r["zone"] for r in old["piece_scans"].execute("SELECT * FROM shifts")}
        zones, stamped, right = {}, {}, {}
        for row in old["piece_scans"].execute("SELECT * FROM picks"):
            key = (row["picker"], row["day"])
            zone = ([start[key]] + [gate for at, gate in moves.get(key, []) if at <= row["at"]])[-1]
            zones[row["msg"]] = zone
            stamped[key] = stamped.get(key, 0) + row["pieces"] * WEIGHT[row["zone"]]
            right[key] = right.get(key, 0) + row["pieces"] * WEIGHT[zone]
        door = old["piece_door"]
        picked = {(r["order_no"], r["line"]): r["picker"] for r in door.execute("SELECT * FROM picks")}
        closed = {r["order_no"]: r["picker"] for r in door.execute("SELECT * FROM totes")}
        blame, had, errors = {}, {}, {}
        for row in door.execute("SELECT * FROM errors"):
            blame[row["id"]] = picked.get((row["order_no"], row["line"]), closed[row["order_no"]])
            had[row["picker"], row["day"]] = had.get((row["picker"], row["day"]), 0) + row["pieces"]
            errors[blame[row["id"]], row["day"]] = errors.get((blame[row["id"]], row["day"]), 0) + row["pieces"]
        owed = {key: due(points, errors.get(key, 0)) for key, points in right.items()}
        behind = {}
        for key, points in right.items():
            before = max(0, min(points - 1200, 600) - 25 * errors.get(key, 0)) * 4
            if owed[key] != max(0, min(stamped[key] - 1200, 600) - 25 * had.get(key, 0)) * 4:
                behind[key] = "zone" if points != stamped[key] else "blame" if errors.get(key, 0) != had.get(key, 0) else "cap"
            elif owed[key] != before:
                behind[key] = "cap"
        return zones, blame, owed, behind

    def payee(self, old):
        """{(picker, day): who he worked for that day}, for every shift that has a line."""
        remit = old["piece_remit"]
        known = {r["id"]: r["agency"] for r in remit.execute("SELECT * FROM pickers")}
        found = {}
        for row in remit.execute("SELECT DISTINCT picker, day FROM lines"):
            contract = remit.execute("SELECT agency FROM contracts WHERE picker = ? AND from_day <= ? AND "
                                     "IFNULL(to_day, '9999') >= ?", (row["picker"], row["day"], row["day"])).fetchone()
            found[row["picker"], row["day"]] = (contract["agency"] if contract else known[row["picker"]]) or "payroll"
        return found

    def paid(self, stores):
        """{(picker, day): what the slips and the till add up to}."""
        found = {}
        for row in stores["piece_pay"].execute("SELECT picker, day, cents FROM slips UNION ALL "
                                               "SELECT picker, day, cents FROM by_hand"):
            found[row["picker"], row["day"]] = found.get((row["picker"], row["day"]), 0) + row["cents"]
        return found

    def lines_of(self, stores):
        """{(picker, day): {payee: cents}} of the lines, without what adds up to nothing."""
        found = {}
        for row in stores["piece_remit"].execute("SELECT * FROM lines"):
            mine = found.setdefault((row["picker"], row["day"]), {})
            mine[row["payee"]] = mine.get(row["payee"], 0) + row["cents"]
        return {key: {payee: cents for payee, cents in mine.items() if cents} for key, mine in found.items()}

    def slips_of(self, stores):
        found = {}
        for row in stores["piece_pay"].execute("SELECT picker, day, cents FROM slips"):
            found[row["picker"], row["day"]] = found.get((row["picker"], row["day"]), 0) + row["cents"]
        return found

    def money(self, before, after, keys):
        """Each of these shifts is paid what is due, and its lines add up to its slips."""
        owed = self.facts(before)[2]
        paid, lines, slips, payee = self.paid(after), self.lines_of(after), self.slips_of(after), self.payee(before)
        self.assertEqual({key: paid.get(key, 0) for key in keys}, {key: owed[key] for key in keys})
        self.assertEqual({key: lines.get(key, {}) for key in keys},
                         {key: {payee[key]: slips[key]} if slips[key] else {} for key in keys})

    def behind(self, before, fault):
        return sorted(key for key, what in self.facts(before)[3].items() if what == fault)

    def zones(self, before, after):
        self.assertEqual({r["msg"]: r["zone"] for r in after["piece_scans"].execute("SELECT * FROM picks")},
                         self.facts(before)[0])
        self.money(before, after, self.behind(before, "zone"))

    def blames(self, before, after):
        self.assertEqual({r["id"]: r["picker"] for r in after["piece_door"].execute("SELECT * FROM errors")},
                         self.facts(before)[1])
        self.money(before, after, self.behind(before, "blame"))

    def ceiling(self, before, after):
        self.money(before, after, self.behind(before, "cap"))

    def payees(self, before, after):
        payee, lines, slips = self.payee(before), self.lines_of(after), self.slips_of(after)
        wrong = {(r["picker"], r["day"]) for r in before["piece_remit"].execute("SELECT * FROM lines")
                 if r["payee"] != payee[r["picker"], r["day"]]}
        self.assertEqual({key: lines[key] for key in wrong}, {key: {payee[key]: slips[key]} if slips[key] else {} for key in wrong})

    def sundays(self, before, after):
        """What the statement of a week should have had and did not is on a supplement, and nothing else is."""
        books = before["piece_books"]
        weeks = [r["week"] for r in books.execute("SELECT DISTINCT week FROM statements")]
        had = {(r["picker"], r["day"]) for r in books.execute("SELECT * FROM stated")}
        missed = {}
        for row in before["piece_remit"].execute("SELECT * FROM lines WHERE payee != 'payroll'"):
            for week in weeks:
                if week <= row["day"] <= self.later(week, 6) and (row["picker"], row["day"]) not in had:
                    missed.setdefault((row["payee"], week), {})[row["picker"], row["day"]] = row["cents"]
        sent, on = {}, {}
        for row in after["piece_books"].execute("SELECT * FROM supplements"):
            sent[row["agency"], row["week"]] = sent.get((row["agency"], row["week"]), 0) + row["cents"]
            for line in after["piece_books"].execute("SELECT * FROM stated WHERE statement = ?", (row["id"],)):
                mine = on.setdefault((row["agency"], row["week"]), {})
                mine[line["picker"], line["day"]] = mine.get((line["picker"], line["day"]), 0) + line["cents"]
        self.assertEqual(sent, {key: sum(rows.values()) for key, rows in missed.items()})
        self.assertEqual({key: {k: v for k, v in rows.items() if v} for key, rows in on.items()},
                         {key: {k: v for k, v in rows.items() if v} for key, rows in missed.items()})

    def points(self, before, after):
        """Each point is with who scanned the line, and it is the same points."""
        picked = {(r["order_no"], r["line"]): r["picker"] for r in before["piece_scans"].execute("SELECT * FROM picks")}
        read = lambda stores: {(r["order_no"], r["line"]): (r["picker"], r["day"])
                               for r in stores["piece_praise"].execute("SELECT * FROM points")}
        self.assertEqual(read(after), {key: (picked[key], day) for key, (_, day) in read(before).items()})

    def later(self, day, more):
        return (datetime.date.fromisoformat(day) + datetime.timedelta(days=more)).isoformat()

    def nothing_else(self, before, after):
        """What was there is there, only what a page lets a repair change has changed, and a shift with nothing behind it is
        left as it was."""
        zones, blame, owed, behind = self.facts(before)
        payee = self.payee(before)
        read = lambda stores, module, table: {
            (table, r[0]): dict(r) for r in stores[module].execute("SELECT * FROM " + table)}
        was, now = {}, {}
        for module, table, free in (("piece_scans", "picks", ("zone",)), ("piece_scans", "shifts", ("zone",)),
                                    ("piece_door", "errors", ("picker",)), ("piece_pay", "slips", ("points", "errors", "cents")),
                                    ("piece_remit", "lines", ("payee", "cents", "takes_back"))):
            old, new = read(before, module, table), read(after, module, table)
            for key, row in old.items():
                kept = [name for name in row if name not in free or (table in ("slips", "lines") and row["state"] == "sent")]
                was[key] = {name: row[name] for name in kept}
                now[key] = {name: new[key][name] for name in kept} if key in new else None
        for row in before["piece_books"].execute("SELECT * FROM stated"):
            was["stated", row["statement"], row["line"]] = tuple(row)
        for row in after["piece_books"].execute("SELECT * FROM stated"):
            if ("stated", row["statement"], row["line"]) in was:
                now["stated", row["statement"], row["line"]] = tuple(row)
        self.assertEqual(now, was)
        for module, table in (("piece_scans", "picks"), ("piece_scans", "shifts"), ("piece_door", "errors")):
            self.assertEqual(set(read(after, module, table)), set(read(before, module, table)))
        had = read(before, "piece_pay", "slips")
        first = {}
        for row in sorted(had.values(), key=lambda r: int(r["id"][3:])):
            first.setdefault((row["picker"], row["day"]), row["id"])
        odd = [row["id"] for key, row in read(after, "piece_pay", "slips").items() if key not in had and not (
            row["state"] == "open" and row["cents"] and row["corrects"] == first.get((row["picker"], row["day"])))]
        was_line = {r["id"] for r in before["piece_remit"].execute("SELECT * FROM lines")}
        lined = read(before, "piece_remit", "lines")
        odd += [row["id"] for key, row in read(after, "piece_remit", "lines").items() if key not in lined and not (
            row["state"] == "open" and (row["cents"] > 0 or row["payee"] == payee.get((row["picker"], row["day"]))
                                        or row["takes_back"] in was_line))]
        self.assertEqual(odd, [])
        wrong = {(r["picker"], r["day"]) for r in before["piece_remit"].execute("SELECT * FROM lines")
                 if r["payee"] != payee[r["picker"], r["day"]]}
        right = [key for key in owed if key not in behind]
        slips = lambda stores: sorted(tuple(r) for r in stores["piece_pay"].execute("SELECT * FROM slips")
                                      if (r["picker"], r["day"]) in set(right))
        self.assertEqual(slips(after), slips(before))
        lines, total = self.lines_of(after), self.slips_of(after)
        quiet = [key for key in right if key not in wrong]
        self.assertEqual({key: lines.get(key, {}) for key in quiet},
                         {key: {payee[key]: total[key]} if total[key] else {} for key in quiet})
        start = {(r["picker"], r["day"]): r["zone"] for r in before["piece_scans"].execute("SELECT * FROM shifts")}
        gates = dict(start)
        for at, who, gate in sorted(line.split(",") for line in helpers.CASE.scene.sheets["moves"].split("\n")[1:] if line):
            gates[who, at[:10]] = gate
        self.assertEqual([tuple(r) for r in after["piece_scans"].execute("SELECT picker, day, zone FROM shifts")
                          if r["zone"] not in (start.get((r["picker"], r["day"]), r["zone"]), gates.get((r["picker"], r["day"])))], [])
