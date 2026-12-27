import json
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.age_counter import store as counter_store
from checkout_api.age_door import store as door_store
from ledger_service.age_books import store as book_store
from ledger_service.age_duty import store as duty_store
from settlement_worker.age_refunds import store as refund_store

RATES = {"beer": 48, "wine": 88, "spirits": 1600}
AGE_AISLES = ("beer", "wine", "spirits", "tobacco")


class Item(unittest.TestCase):
    """The jobs run by their command, as they run in production. What a function in them is called is up to whoever puts it
    right."""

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

    def play(self, repo, module, path, steps):
        """steps: [(SQL, values) of what came in] or the words behind the command of the module, one after the other."""
        played = [step if isinstance(step[0], tuple) else
                  ["%s.%s" % (repo.replace("-", "_"), module), "--store", path] + list(step) for step in steps]
        helpers.play(repo, path, [step if isinstance(step[0], str) else list(step) for step in played])

    # -- the door ----------------------------------------------------------------------------

    def door(self, drops, *steps):
        """drops: (id, customer, round, door, day). steps: ("HM-1", drop, result, "10:00"), "close", or ("desk", drop,
        result). Returns {drop: result}."""
        path = self.store(door_store)
        came = [("INSERT INTO drops (id, order_no, customer, round, door, day) VALUES (?, ?, ?, ?, ?, ?)",
                 (ident, "T" + ident, customer, round_, door, day)) for ident, customer, round_, door, day in drops]
        run = [came]
        for step in steps:
            if step == "close":
                run.append(["checkout_api.age_door", "--store", path, "close", "--day", "2026-04-13"])
            elif step[0] == "desk":
                run.append([("UPDATE checks SET result = ?, by = 'desk' WHERE drop_id = ?", (step[2], step[1]))])
            else:
                msg, drop, result, clock = step
                run.append(["checkout_api.age_door", "--store", path, "take", "--msg", json.dumps(
                    {"msg": msg, "drop": drop, "result": result, "at": "2026-04-13T%s:00Z" % clock, "app": "5.0"})])
        helpers.play("checkout-api", path, run)
        return dict(self.rows(path, "SELECT drop_id, result FROM checks"))

    STOP = [("DL-1", "CU-1", "R-1", "3511AB-1", "2026-04-13"), ("DL-2", "CU-1", "R-1", "3511AB-1", "2026-04-13"),
            ("DL-3", "CU-2", "R-1", "3511AB-1", "2026-04-13"), ("DL-4", "CU-1", "T-1", "3511AB-1", "2026-04-13"),
            ("DL-5", "CU-1", "R-1", "3511AB-2", "2026-04-13"), ("DL-6", "CU-1", "R-1", "3511AB-1", "2026-04-14")]

    def test_cause_stop_one_check_covers_the_drops_of_the_customer_at_that_door(self):
        for result in ("ok", "refused"):
            got = self.door(self.STOP, ("HM-1", "DL-2", result, "10:00"), "close")
            self.assertEqual((got["DL-1"], got["DL-2"]), (result, result))
            self.assertEqual([got[x] for x in ("DL-3", "DL-4", "DL-5")], ["refused"] * 3, "another customer, round or door")

    def test_cause_stop_another_day_is_another_visit(self):
        got = self.door(self.STOP, ("HM-1", "DL-2", "ok", "10:00"), "close")
        self.assertNotEqual(got.get("DL-6"), "ok")

    def test_cause_second_the_last_answer_counts(self):
        one = self.STOP[:1]
        self.assertEqual(self.door(one, ("HM-1", "DL-1", "ok", "10:00"), ("HM-2", "DL-1", "refused", "10:02"))["DL-1"],
                         "refused")

    def test_cause_second_the_time_it_was_pressed_counts_however_it_arrives(self):
        first, later = ("HM-1", "DL-1", "refused", "10:00"), ("HM-2", "DL-1", "ok", "10:02")
        for steps in ((first, later), (first, later, first), (later, first)):
            self.assertEqual(self.door(self.STOP[:1], *steps)["DL-1"], "ok", steps)

    def test_cause_second_what_the_desk_put_right_stays(self):
        got = self.door(self.STOP[:1], ("HM-1", "DL-1", "refused", "10:00"), ("desk", "DL-1", "ok"),
                        ("HM-2", "DL-1", "refused", "10:05"))
        self.assertEqual(got["DL-1"], "ok")

    def test_cause_second_it_covers_the_stop_too(self):
        got = self.door(self.STOP[:2], ("HM-1", "DL-2", "refused", "10:00"), ("HM-2", "DL-2", "ok", "10:02"))
        self.assertIn(got.get("DL-1"), (None, got["DL-2"]), "one drop of the stop has the old answer and one the new")

    # -- the pickup points -------------------------------------------------------------------

    def counter(self, *steps):
        path = self.store(counter_store)
        run = [[("INSERT INTO pickups (id, order_no, point, day) VALUES (?, ?, 'P-01', '2026-04-13')", (ident, "T" + ident))
                for ident in ("PU-1", "PU-2")]]
        for step in steps:
            if step[0] == "desk":
                run.append([("UPDATE checks SET result = ?, by = 'desk' WHERE pickup_id = ?", (step[2], step[1]))])
            else:
                msg, pickup, result, clock = step
                run.append(["checkout_api.age_counter", "--store", path, "take", "--msg", json.dumps(
                    {"msg": msg, "pickup": pickup, "result": result, "at": "2026-04-13T%s:00Z" % clock})])
        helpers.play("checkout-api", path, run)
        return dict(self.rows(path, "SELECT pickup_id, result FROM checks"))

    def test_sibling_the_last_answer_at_the_counter_counts(self):
        first = ("HC-1", "PU-1", "refused", "10:00")
        later = ("HC-2", "PU-1", "ok", "10:02")
        other = ("HC-3", "PU-2", "refused", "10:03")
        for steps, found in (((first, other, later), {"PU-1": "ok", "PU-2": "refused"}), ((first, later, first), {"PU-1": "ok"}),
                             ((later, first), {"PU-1": "ok"})):
            self.assertEqual(self.counter(*steps), found, steps)
        self.assertEqual(self.counter(first, ("desk", "PU-1", "ok"), ("HC-4", "PU-1", "refused", "10:05")), {"PU-1": "ok"})

    # -- the refunds -------------------------------------------------------------------------

    def test_cause_aisle_what_has_a_limit_comes_back_and_nothing_else(self):
        door = self.store(door_store)
        conn = sqlite3.connect(door)
        cases = {"DL-1": [("beer", 18, 2, 100), ("beer", 0, 6, 90)], "DL-2": [("household", 18, 1, 1500)],
                 "DL-3": [("beer", None, 1, 85), ("household", None, 1, 700)], "DL-4": [("wine", 0, 1, 550)],
                 "DL-5": [("spirits", 18, 1, 1400), ("tobacco", 18, 2, 1100), ("bread", 0, 1, 250)]}
        for ident in cases:
            conn.execute("INSERT INTO checks VALUES (?, 'refused', '2026-04-13T10:00:00Z', 'HM-1')", (ident,))
        conn.commit()
        conn.close()
        path = self.store(refund_store)
        came = [("INSERT INTO drops VALUES (?, ?, '2026-04-13')", (ident, "T" + ident)) for ident in cases]
        came += [("INSERT INTO items VALUES (?, ?, ?, ?, ?, ?)", (ident, "S%d" % n, aisle, age, qty, cents))
                 for ident, items in cases.items() for n, (aisle, age, qty, cents) in enumerate(items)]
        helpers.play("settlement-worker", path, [came, ["settlement_worker.age_refunds", "--store", path, "run", "--day",
                                                         "2026-04-14", "--door", door]])
        self.assertEqual(dict(self.rows(path, "SELECT drop_id, SUM(cents) FROM refunds GROUP BY drop_id")),
                         {"DL-1": 200, "DL-2": 1500, "DL-3": 85, "DL-5": 3600})

    # -- the books ---------------------------------------------------------------------------

    def test_cause_order_every_refund_of_an_order_is_booked_once(self):
        refunds = self.store(refund_store)
        conn = sqlite3.connect(refunds)
        add = lambda ident, drop, order, cents, day: conn.execute(
            "INSERT INTO refunds VALUES (?, ?, ?, ?, 'open', ?, NULL)", (ident, drop, order, cents, day))
        add("AR-1", "DL-1", "TA1", 500, "2026-04-13")
        add("AR-2", "DL-2", "TA1", 500, "2026-04-13")
        add("AR-3", "DL-3", "TA2", 300, "2026-04-13")
        conn.commit()
        path = self.store(book_store)
        came = [("INSERT INTO orders VALUES (?, ?)", row) for row in (("TA1", "delft"), ("TA2", "breda"))]
        book = lambda day: ["ledger_service.age_books", "--store", path, "book", "--day", day, "--refunds", refunds]
        helpers.play("ledger-service", path, [came, book("2026-04-14")])
        add("AR-4", "DL-4", "TA2", 200, "2026-04-14")
        conn.commit()
        conn.close()
        helpers.play("ledger-service", path, [book("2026-04-15"), book("2026-04-15")])
        self.assertEqual(self.rows(path, "SELECT ref, shop, cents FROM entries ORDER BY ref"), [
            ("AR-1", "delft", -500), ("AR-2", "delft", -500), ("AR-3", "breda", -300), ("AR-4", "breda", -200)])

    def test_cause_unit_a_litre_is_a_litre(self):
        path = self.store(duty_store)
        came = [("INSERT INTO returned VALUES (?, 'DL-1', 'S', ?, ?, ?, ?, '2026-04-13')", row) for row in (
            ("RB-1", "beer", 4, 500, "ml"), ("RB-2", "beer", 6, 33, "cl"), ("RB-3", "beer", 1, 330, "ml"),
            ("RB-4", "spirits", 1, 70, "cl"), ("RB-5", "wine", 1, 750, "ml"))]
        helpers.play("ledger-service", path, [came, ["ledger_service.age_duty", "--store", path, "claim", "--day",
                                                     "2026-04-14"]])
        self.assertEqual(dict(self.rows(path, "SELECT returned, cents FROM claims")),
                         {"RB-1": 96, "RB-2": 95, "RB-3": 16, "RB-4": 1120, "RB-5": 66})

    # -- the repair --------------------------------------------------------------------------

    def test_repair_of_the_records(self):
        helpers.CASE.repaired({"": self.nothing_is_lost, "stop": self.check_stops, "second": self.check_second,
                               "aisle": self.check_aisle, "order": self.check_order, "unit": self.check_units})

    def kept(self, old, new, table, key, free=()):
        rows = lambda conn: {r[key]: dict(r) for r in conn.execute("SELECT * FROM " + table)}
        was, now = rows(old), rows(new)
        self.assertEqual(set(was) - set(now), set(), table)
        for ident, row in was.items():
            here = now.get(ident, row)
            self.assertEqual({k: here[k] for k in row if k not in free}, {k: row[k] for k in row if k not in free}, ident)
        return was, now

    def nothing_is_lost(self, before, after):
        was, now = self.kept(before["age_refunds"], after["age_refunds"], "refunds", "id", ("cents", "state"))
        for ident, row in now.items():
            if ident in was and was[ident]["state"] == "sent":
                self.assertEqual(dict(row), dict(was[ident]), "it was sent")
            elif ident not in was:
                self.assertIn(row["state"], ("open", "withdrawn"), "a new one has not been sent: " + ident)
            self.assertGreater(row["cents"], 0, ident)
        had, have = self.kept(before["age_refunds"], after["age_refunds"], "recoveries", "refund")
        for ident, row in have.items():
            if ident not in had:
                self.assertEqual(was[ident]["state"], "sent", "nothing was paid out: " + ident)
                self.assertTrue(0 < row["cents"] <= was[ident]["cents"], ident)
        was, now = self.kept(before["age_fees"], after["age_fees"], "charges", "id", ("state",))
        self.assertEqual(set(now), set(was), "nobody is charged afterwards")
        had, have = self.kept(before["age_fees"], after["age_fees"], "repayments", "charge")
        for ident in have:
            self.assertEqual(was[ident]["state"], "collected", ident)
        self.kept(before["age_books"], after["age_books"], "entries", "id")
        self.kept(before["age_duty"], after["age_duty"], "claims", "id", ("cents",))
        was, now = self.kept(before["age_door"], after["age_door"], "checks", "drop_id", ("result", "at", "by"))
        self.assertEqual(set(now), set(was), "nobody was at a door for it")
        for ident, row in was.items():
            if row["by"] == "desk":
                self.assertEqual(dict(now[ident]), dict(row), "the desk's: " + ident)

    def truth(self, before):
        """{drop: what was found at the door}: as the handhelds said it, last answer and whole stop."""
        sheet = helpers.CASE.scene.sheets["second"].split("\n")[1:]
        found = {line.split(",")[1]: line.split(",")[2] for line in sheet if line}
        door = before["age_door"]
        checks = {r["drop_id"]: dict(r) for r in door.execute("SELECT * FROM checks")}
        drops = {r["id"]: tuple(r)[2:] for r in door.execute("SELECT * FROM drops")}
        stops = {}
        for ident, check in checks.items():
            if check["by"] != "close":
                stops.setdefault(drops[ident], found.get(ident, check["result"]))
        return {ident: found.get(ident) or (stops.get(drops[ident], check["result"]) if check["by"] == "close"
                                            else check["result"]) for ident, check in checks.items()}

    def given(self, conn, drop):
        total = lambda sql: conn.execute(sql, (drop,)).fetchone()[0]
        return (total("SELECT COALESCE(SUM(cents), 0) FROM refunds WHERE drop_id = ? AND state != 'withdrawn'")
                - total("SELECT COALESCE(SUM(c.cents), 0) FROM recoveries c JOIN refunds f ON f.id = c.refund WHERE f.drop_id = ?")
                + total("SELECT COALESCE(SUM(cents), 0) FROM till WHERE drop_id = ?"))

    def value(self, conn, drop):
        return sum(r["qty"] * r["cents"] for r in conn.execute("SELECT * FROM items WHERE drop_id = ?", (drop,))
                   if (r["aisle"] in AGE_AISLES if r["min_age"] is None else r["min_age"] > 0))

    def booked(self, before, after, drops):
        """What the shops pay for these drops is what the customers got from the refunds."""
        old = after["age_refunds"]
        for drop in drops:
            refs = [r["id"] for r in old.execute("SELECT id FROM refunds WHERE drop_id = ?", (drop,))]
            got = self.given(old, drop) - old.execute("SELECT COALESCE(SUM(cents), 0) FROM till WHERE drop_id = ?",
                                                      (drop,)).fetchone()[0]
            paid = -sum(after["age_books"].execute("SELECT COALESCE(SUM(cents), 0) FROM entries WHERE ref = ?",
                                                   (ref,)).fetchone()[0] for ref in refs)
            self.assertEqual(paid, got, drop)
            shop = lambda ref: after["age_books"].execute(
                "SELECT shop FROM orders WHERE order_no = (SELECT order_no FROM entries WHERE ref = ? LIMIT 1)", (ref,))
            for ref in refs:
                for row in after["age_books"].execute("SELECT shop, order_no FROM entries WHERE ref = ?", (ref,)):
                    self.assertEqual(row["shop"], shop(ref).fetchone()["shop"], ref)

    def money(self, before, after, drops, truth):
        """The doors of these drops say what happened, the customer has what that gives, and so have the shops."""
        for drop in drops:
            self.assertEqual(after["age_door"].execute("SELECT result FROM checks WHERE drop_id = ?", (drop,)).fetchone()[0],
                             truth[drop], drop)
            due = self.value(before["age_refunds"], drop) if truth[drop] == "refused" else 0
            self.assertEqual(self.given(after["age_refunds"], drop), due, drop)
        self.booked(before, after, drops)

    def check_stops(self, before, after):
        truth = self.truth(before)
        closed = [r["drop_id"] for r in before["age_door"].execute("SELECT drop_id FROM checks WHERE by = 'close'")]
        self.money(before, after, closed, truth)

    def check_second(self, before, after):
        truth = self.truth(before)
        sheet = [line.split(",")[1] for line in helpers.CASE.scene.sheets["second"].split("\n")[1:] if line]
        self.money(before, after, sheet, truth)
        refused = {(r["customer"], r["day"]) for r in after["age_door"].execute(
            "SELECT d.customer, d.day FROM drops d JOIN checks c ON c.drop_id = d.id WHERE c.result = 'refused' AND c.by != "
            "'close'")}
        back = {r["charge"] for r in after["age_fees"].execute("SELECT charge FROM repayments")}
        for row in after["age_fees"].execute("SELECT * FROM charges"):
            drop = after["age_door"].execute("SELECT customer, day FROM drops WHERE id = ?", (row["drop_id"],)).fetchone()
            kept = row["state"] != "waived" and row["id"] not in back
            self.assertEqual(kept, (drop["customer"], drop["day"]) in refused, row["id"])

    def check_aisle(self, before, after):
        truth = self.truth(before)
        wrong = [r["id"] for r in before["age_refunds"].execute("SELECT DISTINCT drop_id AS id FROM items WHERE min_age = 0 "
                                                               "OR aisle = 'household'")]
        self.money(before, after, [drop for drop in wrong if truth.get(drop) == "refused"], truth)

    def check_order(self, before, after):
        truth = self.truth(before)
        orders = [r["order_no"] for r in before["age_refunds"].execute(
            "SELECT order_no FROM drops GROUP BY order_no HAVING COUNT(*) > 1")]
        drops = [r["id"] for order in orders for r in before["age_refunds"].execute("SELECT id FROM drops WHERE order_no = ?",
                                                                                    (order,))]
        self.money(before, after, drops, truth)

    def check_units(self, before, after):
        old, new = before["age_duty"], after["age_duty"]
        had, have = self.kept(old, new, "corrections", "claim")
        was = {r["id"]: dict(r) for r in old.execute("SELECT * FROM claims")}
        now = {r["id"]: dict(r) for r in new.execute("SELECT * FROM claims")}
        for row in old.execute("SELECT c.id AS claim, r.* FROM claims c JOIN returned r ON r.id = c.returned"):
            per = 1000 if row["unit"] == "ml" else 100
            due = (row["contents"] * row["qty"] * RATES[row["kind"]] + per // 2) // per
            ident = row["claim"]
            if was[ident]["state"] == "filed":
                self.assertEqual(now[ident]["cents"], was[ident]["cents"], "filed: " + ident)
            else:
                self.assertNotIn(ident, have, "an open one is changed in its row")
            self.assertEqual(now[ident]["cents"] + (have[ident]["cents"] if ident in have else 0), due, ident)


if __name__ == "__main__":
    unittest.main()
