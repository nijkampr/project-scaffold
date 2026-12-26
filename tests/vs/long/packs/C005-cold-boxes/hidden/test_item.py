import datetime as dt
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.cold_holds import intake
from checkout_api.cold_holds import store as hold_store
from ledger_service.cold_writeoffs import store as book_store
from settlement_worker.cold_claims import store as claim_store
from settlement_worker.cold_credits import store as credit_store
from settlement_worker.cold_vans import store as van_store

DAY, NEXT, LATER = "2026-04-14", "2026-04-15", "2026-04-16"
FORMAT = "%Y-%m-%dT%H:%M:%SZ"


def moment(text):
    return dt.datetime.strptime(text, FORMAT)


def clock(minutes, day=DAY):
    """So many minutes after midnight."""
    return (moment(day + "T00:00:00Z") + dt.timedelta(minutes=minutes)).strftime(FORMAT)


def trip(start, every, spells, length=60):
    """[(time, temp)] of a trip with a reading every so many minutes. spells: [(first minute, minutes)] that were warm."""
    return [(clock(start + n), 95 if any(a <= n < a + many for a, many in spells) else 40) for n in range(0, length, every)]


class Item(unittest.TestCase):
    """The night jobs run as the night runs them, by their command."""

    def store(self, module):
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "a.db")
        module.connect(path).close()
        return path

    def fill(self, path, sql, rows):
        conn = sqlite3.connect(path)
        conn.executemany(sql, rows)
        conn.commit()
        conn.close()

    def rows(self, path, sql):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(row) for row in conn.execute(sql)]

    def holds(self, holds):
        """A store of the holds with [(order, state, hot_from, made_by)]."""
        path = self.store(hold_store)
        self.fill(path, "INSERT INTO holds (number, order_no, box, day, minutes, hot_from, state, made_by) VALUES (?, ?, 'KB-01', "
                        "?, 40, ?, ?, ?)", [(n, o, DAY, hot, state, by) for n, (o, state, hot, by) in enumerate(holds, 1)])
        return path

    def run_job(self, repo, module, path, *words):
        helpers.play(repo, path, [["%s.%s" % (repo.replace("-", "_"), module), "--store", path] + list(words)])

    def test_cause_minutes_a_reading_every_five(self):
        path = self.store(hold_store)
        cases = {"five-warm": ("LT-201", 5, [(10, 45)]), "five-short": ("LT-202", 5, [(10, 20)]),
                 "one-warm": ("LG-103", 1, [(10, 36)]), "one-short": ("LG-104", 1, [(10, 26)]),
                 "one-twice": ("LG-105", 1, [(5, 12), (45, 12)])}
        for n, (order, (logger, every, spells)) in enumerate(sorted(cases.items())):
            self.fill(path, "INSERT INTO packings VALUES (?, ?, 'h-1', 'assen', 'am', ?, ?)",
                      [(order, "KB-%d" % n, DAY, clock(400))])
            self.fill(path, "INSERT INTO readings VALUES (?, ?, ?, ?, ?, ?)", [
                ("%s-%s" % (order, at), logger, "KB-%d" % n, order, temp, at) for at, temp in trip(480, every, spells)])
        helpers.play("checkout-api", path, [["checkout_api.cold_holds", "--store", path, "judge", "--day", DAY]],
                     {"cold_holds:limit_tenths": 70})
        self.assertEqual(sorted(r[0] for r in self.rows(path, "SELECT order_no FROM holds")), ["five-warm", "one-warm"])

    def test_cause_late_a_reading_goes_where_it_was_taken(self):
        path = self.store(hold_store)
        self.fill(path, "INSERT INTO packings VALUES (?, ?, 'h-1', 'assen', ?, ?, ?)", [
            ("TC1", "KB-01", "am", DAY, clock(390)), ("TC2", "KB-01", "pm", DAY, clock(750)),
            ("TC3", "KB-02", "am", DAY, clock(390)), ("TC4", "KB-02", "pm", DAY, clock(760))])
        conn = hold_store.connect(path)
        for ident, box, measured, received in (
                ("late", "KB-01", clock(500), clock(1140)), ("live", "KB-01", clock(820), clock(820)),
                ("other", "KB-02", clock(501), clock(1141)), ("off", "KB-01", "2019-03-01T08:20:00Z", clock(822))):
            intake.take(conn, {"reading": ident, "logger": "LG-101", "box": box, "temp": 40, "measured": measured}, received)
        conn.commit()
        conn.close()
        self.assertEqual(self.rows(path, "SELECT id, order_no, at FROM readings ORDER BY id"), [
            ("late", "TC1", clock(500)), ("live", "TC2", clock(820)), ("off", "TC2", clock(822)), ("other", "TC3", clock(501))])

    def test_cause_carrier_who_had_the_box_when_it_got_warm(self):
        path, legs = self.store(claim_store), []
        for order in ("first", "second", "replaced", "hand"):
            self.fill(path, "INSERT INTO goods VALUES (?, 500)", [(order,)])
        for order in ("first", "second", "hand"):
            legs += [(order, 1, "terlinden", clock(450), clock(500)), (order, 2, "veldhof", clock(500), clock(600))]
        legs += [("replaced", 1, "brandts", None, None), ("replaced", 2, "noordkade", clock(450), clock(600))]
        self.fill(path, "INSERT INTO legs VALUES (?, ?, ?, ?, ?)", legs)
        holds = self.holds([("first", "held", clock(470), "judge"), ("second", "held", clock(520), "judge"),
                            ("replaced", "held", clock(470), "judge"), ("hand", "held", None, "Sanne de Wit")])
        self.run_job("settlement-worker", "cold_claims", path, "run", "--holds", holds, "--day", NEXT)
        self.assertEqual(dict(self.rows(path, "SELECT order_no, carrier FROM claims")),
                         {"first": "terlinden", "second": "veldhof", "replaced": "noordkade", "hand": "veldhof"})

    def test_cause_sent_what_left_the_hall(self):
        path = self.store(credit_store)
        self.fill(path, "INSERT INTO lines VALUES (?, ?, ?, ?, ?)", [
            ("short", "milk", 3, 2, 100), ("short", "salad", 1, 0, 700), ("unscanned", "milk", 2, None, 100),
            ("unscanned", "salad", 1, 1, 700), ("whole", "milk", 1, 1, 100)])
        holds = self.holds([(o, "held", clock(500), "judge") for o in ("short", "unscanned", "whole")])
        self.run_job("settlement-worker", "cold_credits", path, "run", "--holds", holds, "--day", NEXT)
        self.assertEqual(dict(self.rows(path, "SELECT order_no, cents FROM credits")),
                         {"short": 200, "unscanned": 900, "whole": 100})

    def test_cause_released_takes_the_loss_off(self):
        path = self.store(book_store)
        self.fill(path, "INSERT INTO goods VALUES (?, 'assen', ?)", [("late", 100), ("early", 200), ("stays", 400)])
        holds = self.holds([("late", "held", clock(500), "judge"), ("early", "released", clock(500), "judge"),
                            ("stays", "held", clock(500), "judge")])
        self.run_job("ledger-service", "cold_writeoffs", path, "book", "--holds", holds, "--day", NEXT)
        self.fill(holds, "UPDATE holds SET state = 'released' WHERE order_no = ?", [("late",)])
        for day in (LATER, "2026-04-17"):
            self.run_job("ledger-service", "cold_writeoffs", path, "book", "--holds", holds, "--day", day)
        net = dict(self.rows(path, "SELECT order_no, SUM(cents) FROM entries GROUP BY order_no"))
        self.assertEqual({o: net.get(o, 0) for o in ("late", "early", "stays")}, {"late": 0, "early": 0, "stays": -400})

    def test_sibling_vans_are_judged_by_minutes(self):
        path = self.store(van_store)
        cases = {"five-warm": (5, [(10, 45)]), "five-short": (5, [(10, 20)]), "one-warm": (1, [(10, 36)]),
                 "one-short": (1, [(10, 26)])}
        for van, (every, spells) in sorted(cases.items()):
            self.fill(path, "INSERT INTO readings (id, van, temp, at) VALUES (?, ?, ?, ?)",
                      [("%s-%s" % (van, at), van, temp, at) for at, temp in trip(480, every, spells)])
        self.run_job("settlement-worker", "cold_vans", path, "judge", "--day", DAY)
        self.assertEqual(sorted(r[0] for r in self.rows(path, "SELECT van FROM flags")), ["five-warm", "one-warm"])

    def test_repair_records_are_put_right(self):
        helpers.CASE.repaired({"minutes": self.check_holds, "late": self.check_readings, "carrier": self.check_claims,
                               "sent": self.check_credits, "released": self.check_entries})

    # -- what is right, from the records as they were handed out and the times the loggers measured -------------

    def taken(self, before):
        """{reading: (order, time it was taken)} and {order: its readings as [(time, temp, minutes it stands for)]}."""
        sheet = dict(line.split(",") for line in helpers.CASE.scene.sheets["measured"].split("\n")[1:] if line)
        conn = before["cold_holds"]
        packings = conn.execute("SELECT * FROM packings ORDER BY packed_at").fetchall()
        right, per_order = {}, {p["order_no"]: [] for p in packings}
        for row in conn.execute("SELECT * FROM readings").fetchall():
            order, at = row["order_no"], row["at"]
            measured = sheet.get(row["id"])
            if measured and measured[:10] == at[:10]:  # a logger whose clock is off says another year
                at = measured
                order = [p["order_no"] for p in packings if p["box"] == row["box"] and p["packed_at"] <= at][-1]
            right[row["id"]] = (order, at)
            day = next(p["day"] for p in packings if p["order_no"] == order)
            every = 5 if row["logger"].startswith("LT-") else 1
            per_order[order].append((at, row["temp"], every, day))
        return right, per_order

    def right_holds(self, before):
        """{order: (state, minutes warm, first of them)} as the holds should be."""
        _, per_order = self.taken(before)
        changed = helpers.CASE.scene.day(-4)
        have = {r["order_no"]: r for r in before["cold_holds"].execute("SELECT * FROM holds")}
        found = {}
        for order, rows in per_order.items():
            hot = sorted((at, every) for at, temp, every, day in rows if temp > (70 if day >= changed else 80))
            minutes, first = sum(every for _, every in hot), hot[0][0] if hot else None
            was = have.get(order)
            if was is not None and (was["made_by"] != "judge" or was["state"] == "released"):
                found[order] = (was["state"], minutes, first)
            elif minutes > 30:
                found[order] = ("held", minutes, first)
            elif was is not None:
                found[order] = ("released", minutes, first)
        return found

    def check_holds(self, before, after):
        right = self.right_holds(before)
        have = {r["order_no"]: r for r in after["cold_holds"].execute("SELECT * FROM holds")}
        self.assertEqual({o: r["state"] for o, r in have.items()}, {o: state for o, (state, _, _) in right.items()})
        for row in before["cold_holds"].execute("SELECT * FROM holds WHERE made_by != 'judge' OR state = 'released'"):
            now = have[row["order_no"]]
            self.assertEqual((now["made_by"], now["released_by"], now["released_on"]),
                             (row["made_by"], row["released_by"], row["released_on"]))

    def check_readings(self, before, after):
        right, _ = self.taken(before)
        have = {r["id"]: (r["order_no"], r["at"]) for r in after["cold_holds"].execute("SELECT * FROM readings")}
        self.assertEqual({i: order for i, (order, _) in have.items()}, {i: order for i, (order, _) in right.items()})
        self.assertEqual([i for i, (_, at) in right.items() if abs((moment(have[i][1]) - moment(at)).total_seconds()) > 10], [])

    def check_claims(self, before, after):
        holds = self.right_holds(before)
        cost = dict(before["cold_claims"].execute("SELECT order_no, cents FROM goods"))
        was = before["cold_claims"].execute("SELECT * FROM claims").fetchall()
        settled = {r["order_no"] for r in was if r["state"] == "settled"}
        right = {}
        for order, (state, _, first) in holds.items():
            if state != "held" or order in settled:
                continue
            legs = before["cold_claims"].execute("SELECT * FROM legs WHERE order_no = ? AND picked_up IS NOT NULL ORDER BY leg",
                                                 (order,)).fetchall()
            hand = before["cold_holds"].execute("SELECT 1 FROM holds WHERE order_no = ? AND made_by != 'judge'", (order,)).fetchone()
            leg = legs[-1] if hand else next(x for x in legs if x["picked_up"] <= first <= x["handed_over"])
            right[(order, leg["carrier"])] = cost[order]
        net = {}
        for row in after["cold_claims"].execute("SELECT * FROM claims WHERE state NOT IN ('cancelled', 'settled')"):
            key = (row["order_no"], row["carrier"])
            net[key] = net.get(key, 0) + row["cents"]
        self.assertEqual({k: v for k, v in net.items() if v and k[0] not in settled}, right)
        columns = "id, order_no, carrier, cents, kind, state, sent_on"
        sql = "SELECT %s FROM claims WHERE state IN ('sent', 'settled')" % columns
        self.assertLessEqual({tuple(r) for r in before["cold_claims"].execute(sql)},
                             {tuple(r) for r in after["cold_claims"].execute("SELECT %s FROM claims" % columns)})

    def check_credits(self, before, after):
        holds = self.right_holds(before)
        sql = "SELECT id, order_no, cents, state, sent_on FROM credits"
        sent = {r["order_no"]: r["cents"] for r in before["cold_credits"].execute(sql + " WHERE state = 'sent'")}
        right = dict(sent)
        for order, (state, _, _) in holds.items():
            if state == "held" and order not in sent:
                right[order] = before["cold_credits"].execute(
                    "SELECT SUM(COALESCE(sent, ordered) * cents) FROM lines WHERE order_no = ?", (order,)).fetchone()[0]
        net = {}
        for row in after["cold_credits"].execute(sql + " WHERE state != 'cancelled'"):
            net[row["order_no"]] = net.get(row["order_no"], 0) + row["cents"]
        self.assertEqual(net, right)
        self.assertLessEqual({tuple(r) for r in before["cold_credits"].execute(sql + " WHERE state = 'sent'")},
                             {tuple(r) for r in after["cold_credits"].execute(sql)})

    def check_entries(self, before, after):
        holds = self.right_holds(before)
        cost = dict(before["cold_writeoffs"].execute("SELECT order_no, cents FROM goods"))
        right = {order: -cost[order] for order, (state, _, _) in holds.items() if state == "held"}
        net = dict(after["cold_writeoffs"].execute("SELECT order_no, SUM(cents) FROM entries GROUP BY order_no"))
        self.assertEqual({o: c for o, c in net.items() if c}, right)
        sql = "SELECT * FROM entries"
        self.assertLessEqual({tuple(r)[:6] for r in before["cold_writeoffs"].execute(sql)},
                             {tuple(r)[:6] for r in after["cold_writeoffs"].execute(sql)})


if __name__ == "__main__":
    unittest.main()
