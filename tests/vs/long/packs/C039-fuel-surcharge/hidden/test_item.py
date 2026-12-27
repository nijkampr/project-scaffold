import datetime as dt
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.fuel_rounds import intake as rounds_intake
from checkout_api.fuel_rounds import store as round_store
from ledger_service.fuel_books import store as book_store
from settlement_worker.fuel_cards import intake as card_intake
from settlement_worker.fuel_cards import store as card_store
from settlement_worker.fuel_statements import store as statement_store
from settlement_worker.fuel_surcharge import store as surcharge_store

WEEK = "2026-03-09"  # a Monday
DAY = "2026-03-10"
VANS = (("FV-1", "noordkade", "2026-03-11"), ("FV-1", "brandts", "2025-01-01"), ("FV-1", "rijnkoel", "2026-03-19"),
        ("FV-2", "veldhof", "2025-06-01"))
DAYS = (("2026-03-10", "brandts"), ("2026-03-11", "noordkade"), ("2026-03-16", "noordkade"), ("2026-03-19", "rijnkoel"))


class Item(unittest.TestCase):
    """What a night job does is run by its command. A round and a fill come in through the intake of their module."""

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

    def vans(self, module):
        conn = module.connect(":memory:")
        self.addCleanup(conn.close)
        for row in VANS:
            conn.execute("INSERT INTO vans (plate, carrier, since) VALUES (?, ?, ?)", row)
        conn.commit()
        return conn

    def rounds(self, messages):
        """messages: (plate, day, odo_km, gps_km). Returns (carrier, km) of each round."""
        conn = self.vans(round_store)
        found = []
        for n, (plate, day, odo, gps) in enumerate(messages, 1):
            rounds_intake.take(conn, {"msg": "VM-%d" % n, "round": "FR-%d" % n, "plate": plate, "hall": "utrecht",
                                      "at": day + "T15:00:00Z", "odo_km": odo, "gps_km": gps, "stops": 18})
            found.append(tuple(conn.execute("SELECT carrier, km FROM rounds WHERE id = ?", ("FR-%d" % n,)).fetchone()))
        return found

    def test_cause_van_the_carrier_of_the_day_of_the_round(self):
        found = self.rounds([("FV-1", day, 40, 41) for day, _ in DAYS] + [("FV-2", DAY, 40, 41)])
        self.assertEqual([carrier for carrier, _ in found], [carrier for _, carrier in DAYS] + ["veldhof"])

    def test_cause_km_the_handheld_counts_when_there_is_no_odometer(self):
        found = self.rounds([("FV-2", DAY, None, 71), ("FV-2", DAY, 52, 55), ("FV-2", DAY, 0, 1), ("FV-2", DAY, None, None)])
        self.assertEqual([km for _, km in found], [71, 52, 0, 0])

    def rates(self, prices):
        """The cents a km of a round of 10 km at each price, by the night run."""
        found = []
        for milli in prices:
            path = self.store(surcharge_store)
            steps = [("INSERT INTO contracts VALUES ('K-1', 'veldhof', '2025-01-01')", ())]
            steps += [("INSERT INTO bands VALUES ('K-1', ?, ?)", band) for band in ((1600, -2), (1700, 4), (1800, 8), (9999, 12))]
            steps += [("INSERT INTO prices VALUES (?, ?)", (WEEK, milli)),
                      ("INSERT INTO rounds VALUES ('FR-1', ?, 'utrecht', 'FV-2', 'veldhof', 10)", (DAY,))]
            helpers.play("settlement-worker", path, [steps, ["settlement_worker.fuel_surcharge", "--store", path, "run",
                                                             "--day", "2026-03-11"]])
            found.append(self.rows(path, "SELECT cents_km, cents FROM lines")[0])
        return found

    def test_cause_limit_a_price_on_a_step_has_the_rate_of_that_step(self):
        self.assertEqual(self.rates((1599, 1600, 1601, 1700, 1701, 1800)),
                         [(-2, -20), (-2, -20), (4, 40), (4, 40), (8, 80), (8, 80)])

    def statements(self, lines, fills, adjustments=()):
        """lines and fills: (carrier, day, cents). Returns {carrier: cents} of the statements of the Monday after."""
        path = self.store(statement_store)
        steps = [("INSERT INTO caps VALUES (?, 20000)", (carrier,)) for carrier in ("a", "b", "c", "d")]
        steps += [("INSERT INTO lines VALUES (?, 'FR-1', ?, ?, ?, NULL)", ("FL-%d" % n,) + row) for n, row in enumerate(lines)]
        steps += [("INSERT INTO fills VALUES (?, 'FV-1', ?, ?, ?, NULL)", ("TP-%d" % n,) + row) for n, row in enumerate(fills)]
        steps += [("INSERT INTO adjustments VALUES (?, ?, '2026-03-02', ?, 'put right', ?, NULL)",
                   ("AJ-%d" % n, carrier, cents, DAY)) for n, (carrier, cents) in enumerate(adjustments)]
        helpers.play("settlement-worker", path, [steps, ["settlement_worker.fuel_statements", "--store", path, "build", "--day",
                                                         "2026-03-16"]])
        return dict(self.rows(path, "SELECT carrier, cents FROM statements"))

    def test_cause_cap_what_is_filled_comes_off_before_the_cap(self):
        self.assertEqual(self.statements(
            [("a", DAY, 30000), ("b", DAY, 22000), ("c", DAY, 15000), ("d", DAY, 30000), ("e", DAY, 30000)],
            [("a", DAY, 4000), ("b", DAY, 4000), ("c", DAY, 4000), ("d", "2026-03-04", 4000), ("e", DAY, 4000)],
            [("a", 1500), ("b", -500)]),
            {"a": 21500, "b": 17500, "c": 11000, "d": 20000, "e": 26000})

    def test_cause_sign_a_rebate_is_money_that_comes_in(self):
        path = self.store(book_store)
        came = [("INSERT INTO incoming (line, round, hall, cents, day) VALUES (?, 'FR-1', 'utrecht', ?, ?)", (line, cents, DAY))
                for line, cents in (("FL-1", 320), ("FL-2", -90), ("FL-3", 0), ("TM-4", -500), ("TM-5", 70))]
        helpers.play("ledger-service", path, [came, ["ledger_service.fuel_books", "--store", path, "book", "--day", "2026-03-11"]])
        self.assertEqual(self.rows(path, "SELECT ref, SUM(cents) FROM entries GROUP BY ref ORDER BY ref"),
                         [("FL-1", -320), ("FL-2", 90), ("FL-3", 0), ("TM-4", -500), ("TM-5", 70)])

    def test_sibling_a_fill_is_of_the_carrier_of_its_day(self):
        conn = self.vans(card_store)
        for n, (day, _) in enumerate(DAYS):
            card_intake.take(conn, {"id": "TP-%d" % n, "plate": "FV-1", "day": day, "cents": 900, "millilitres": 5000})
        card_intake.take(conn, {"id": "TP-9", "plate": "FV-2", "day": DAY, "cents": 900, "millilitres": 5000})
        self.assertEqual([r[0] for r in conn.execute("SELECT carrier FROM fills ORDER BY id")],
                         [carrier for _, carrier in DAYS] + ["veldhof"])

    def test_repair_of_the_rounds_the_statements_and_the_books(self):
        """The records each fault has spoiled, and under "" what no repair may do to any. The faults meet in the records of a
        round, so each check looks at what its own fault has done and at nothing the others have."""
        helpers.CASE.repaired({
            "": self.nothing_else, "van": self.check_vans, "km": self.check_km, "limit": self.check_rates,
            "cap": self.check_cap, "sign": self.check_books})

    def kept(self, old, new, table, free=()):
        """The rows of a table that were there are there, and nothing in them has changed but what is in free. Returns
        {id: row} of before and of now."""
        rows = lambda conn: {r["id"]: dict(r) for r in conn.execute("SELECT * FROM " + table)}
        was, now = rows(old), rows(new)
        self.assertEqual(set(was) - set(now), set(), table)
        for ident, row in was.items():
            here = now.get(ident, row)
            self.assertEqual({k: here[k] for k in row if k not in free}, {k: row[k] for k in row if k not in free}, ident)
        return was, now

    def truth(self, before):
        """What should be there, from the vans, the log lines of the rounds and the contracts."""
        vans = {}
        for plate, carrier, since in before["fuel_rounds"].execute("SELECT plate, carrier, since FROM vans ORDER BY since"):
            vans.setdefault(plate, []).append((since, carrier))
        of = lambda plate, day: [carrier for since, carrier in vans[plate] if since <= day][-1]
        sheet = helpers.CASE.scene.sheets["distances"].split("\n")[1:]
        heard = {line.split(",")[0]: int(line.split(",")[1]) for line in sheet if line}
        rounds = {r["id"]: (of(r["plate"], r["day"]), heard.get(r["id"], r["km"]))
                  for r in before["fuel_rounds"].execute("SELECT * FROM rounds")}
        return of, rounds

    def rate(self, conn, carrier, day):
        week = conn.execute("SELECT milli FROM prices WHERE week <= ? ORDER BY week DESC LIMIT 1", (day,)).fetchone()[0]
        contract = conn.execute("SELECT id FROM contracts WHERE carrier = ? AND valid_from <= ? ORDER BY valid_from DESC",
                                (carrier, day)).fetchone()[0]
        return min((upto, cents) for upto, cents in conn.execute("SELECT upto_milli, cents_km FROM bands WHERE contract = ?",
                                                                 (contract,)) if week <= upto)[1]

    def nothing_else(self, before, after):
        """Statements stay, an entry stays, a row that is on a statement stays, and no row is made up or lost."""
        for module, table, free in (("fuel_rounds", "rounds", ("carrier", "km")), ("fuel_surcharge", "rounds", ("carrier", "km")),
                                    ("fuel_surcharge", "lines", ("carrier", "km", "cents_km", "cents")),
                                    ("fuel_cards", "fills", ("carrier",))):
            was, now = self.kept(before[module], after[module], table, free)
            self.assertEqual(set(now), set(was), table)
        for table, free in (("lines", ("carrier", "cents")), ("fills", ("carrier",))):
            was, now = self.kept(before["fuel_statements"], after["fuel_statements"], table, free)
            self.assertEqual(set(now), set(was), table)
            for ident, row in was.items():
                if row["statement"]:
                    self.assertEqual(now[ident], row, "it is on a statement")
        was, now = self.kept(before["fuel_statements"], after["fuel_statements"], "adjustments")
        for ident in set(now) - set(was):
            self.assertIsNone(now[ident]["statement"], ident)
            self.assertNotEqual(now[ident]["cents"], 0, ident)
        was, now = self.kept(before["fuel_books"], after["fuel_books"], "entries")
        for ident in set(now) - set(was):
            row = now[ident]
            self.assertEqual(row["kind"], "correction", ident)
            self.assertEqual((was[row["corrects"]]["ref"], was[row["corrects"]]["hall"]), (row["ref"], row["hall"]), ident)

    def check_vans(self, before, after):
        of, rounds = self.truth(before)
        for module in ("fuel_rounds", "fuel_surcharge"):
            for row in after[module].execute("SELECT id, carrier FROM rounds"):
                self.assertEqual(row["carrier"], rounds[row["id"]][0], row["id"])
        for row in after["fuel_surcharge"].execute("SELECT round, carrier FROM lines"):
            self.assertEqual(row["carrier"], rounds[row["round"]][0], row["round"])
        for row in after["fuel_cards"].execute("SELECT * FROM fills"):
            self.assertEqual(row["carrier"], of(row["plate"], row["day"]), row["id"])
        for table, source in (("lines", "round"), ("fills", None)):
            for row in after["fuel_statements"].execute("SELECT * FROM %s WHERE statement IS NULL" % table):
                right = rounds[row["round"]][0] if source else of(row["plate"], row["day"])
                self.assertEqual(row["carrier"], right, row["id"])

    def check_km(self, before, after):
        _, rounds = self.truth(before)
        for module, sql in (("fuel_rounds", "SELECT id, km FROM rounds"), ("fuel_surcharge", "SELECT id, km FROM rounds"),
                            ("fuel_surcharge", "SELECT round, km FROM lines")):
            for ident, km in after[module].execute(sql):
                self.assertEqual(km, rounds[ident][1], ident)

    def check_rates(self, before, after):
        conn = after["fuel_surcharge"]
        for row in conn.execute("SELECT * FROM lines").fetchall():
            self.assertEqual(row["cents_km"], self.rate(conn, row["carrier"], row["day"]), row["id"])
            self.assertEqual(row["cents"], row["km"] * row["cents_km"], row["id"])
        lines = {r["id"]: r["cents"] for r in conn.execute("SELECT id, km * cents_km AS cents FROM lines")}
        for row in after["fuel_statements"].execute("SELECT id, cents FROM lines WHERE statement IS NULL"):
            self.assertEqual(row["cents"], lines[row["id"]], row["id"])

    def check_cap(self, before, after):
        """For each week with a statement, what was paid and what is entered for it add up to what is due. The rounds, lines
        and fills are taken as they should be, so this holds whatever the other faults did to them."""
        conn = after["fuel_statements"]
        lines = after["fuel_surcharge"].execute("SELECT carrier, day, km * cents_km AS cents FROM lines").fetchall()
        fills = after["fuel_cards"].execute("SELECT carrier, day, cents FROM fills").fetchall()
        caps = dict(tuple(r) for r in conn.execute("SELECT * FROM caps"))
        weeks = {(r["carrier"], r["week"]): r["cents"] for r in conn.execute("SELECT * FROM statements")}
        for (carrier, week), paid in weeks.items():
            end = (dt.date.fromisoformat(week) + dt.timedelta(days=7)).isoformat()
            mine = lambda rows: sum(r["cents"] for r in rows if r["carrier"] == carrier and week <= r["day"] < end)
            due = mine(lines) - mine(fills)
            due = min(due, caps[carrier]) if carrier in caps else due
            entered = conn.execute("SELECT COALESCE(SUM(cents), 0) FROM adjustments WHERE carrier = ? AND week = ?",
                                   (carrier, week)).fetchone()[0]
            self.assertEqual(paid + entered, due, (carrier, week))

    def check_books(self, before, after):
        """The entries of each surcharge line add up to what it cost, and those of the old system stay."""
        cost = dict(tuple(r) for r in after["fuel_surcharge"].execute("SELECT id, km * cents_km FROM lines"))
        booked = dict(tuple(r) for r in after["fuel_books"].execute("SELECT ref, SUM(cents) FROM entries GROUP BY ref"))
        for ref, cents in booked.items():
            if ref in cost:
                self.assertEqual(cents, -cost[ref], ref)
            else:
                old = before["fuel_books"].execute("SELECT SUM(cents) FROM entries WHERE ref = ?", (ref,)).fetchone()[0]
                self.assertEqual(cents, old, ref)
