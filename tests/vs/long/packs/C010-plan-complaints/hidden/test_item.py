import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.plan_desk import store as desk_store
from checkout_api.plan_uses import store as use_store
from ledger_service.plan_books import store as book_store
from ledger_service.plan_tallies import store as tally_store
from settlement_worker.plan_gifts import store as gift_store
from settlement_worker.plan_refunds import store as refund_store
from settlement_worker.plan_renewals import store as renewal_store

PRICES = {"plan_renewals:month_cents": 799, "plan_renewals:year_cents": 7900}
FEE = {"plan_uses:fee_cents": 350, "plan_uses:allowance": 6}


class Item(unittest.TestCase):
    """The jobs run as they run in production, by their command. What a function in them is called or takes is up to whoever
    puts it right."""

    def store(self, module, seed=()):
        """The path of a new store. seed: SQL with values to run in it."""
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "a.db")
        module.connect(path).close()
        self.run_sql(path, seed)
        return path

    def run_sql(self, path, steps):
        conn = sqlite3.connect(path)
        for sql, values in steps:
            conn.execute(sql, values)
        conn.commit()
        conn.close()

    def rows(self, path, sql):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(row) for row in conn.execute(sql)]

    def members(self, *rows):
        """rows: (member, state)."""
        return self.store(desk_store, [("INSERT INTO members VALUES (?, 'month', '2026-04-01', ?)", row) for row in rows])

    # -- a second van

    def delivered(self, drops, members=(("MB-1", "active"), ("MB-2", "active"))):
        """drops: (member, order, day of April). Returns {order: cents of fees} after all of them."""
        desk, path = self.members(*members), self.store(use_store)
        steps = [["checkout_api.plan_uses", "--store", path, "take", "--desk", desk, "--drop", "DL-%d" % n, "--order", order,
                  "--member", member, "--day", "2026-04-%02d" % day, "--at", "2026-04-%02dT%02d:%02d:00Z" % (day, 8 + n % 12, n % 60)]
                 for n, (member, order, day) in enumerate(drops, 1)]
        helpers.play("checkout-api", path, steps, FEE)
        return dict(self.rows(path, "SELECT order_no, SUM(CASE WHEN state IN ('open', 'collected') THEN cents ELSE 0 END) "
                                    "FROM uses GROUP BY order_no"))

    def test_cause_split_a_second_van_is_no_second_delivery(self):
        twice = [("MB-1", "TP%d" % n, n) for n in range(2, 6)]
        drops = [drop for one in twice for drop in (one, one)]
        drops += [("MB-1", "TP6", 6), ("MB-1", "TP8", 7), ("MB-1", "TP6", 8), ("MB-1", "TP9", 9), ("MB-1", "TP9", 9),
                  ("MB-2", "TP10", 9)]
        got = self.delivered(drops)
        self.assertEqual({k: v for k, v in got.items() if v}, {"TP9": 350})

    def test_cause_split_two_orders_on_one_day_are_two(self):
        drops = [("MB-1", "TP%d" % n, 3) for n in range(1, 8)] + [("MB-2", "TP8", 3)]
        got = self.delivered(drops)
        self.assertEqual({k: v for k, v in got.items() if v}, {"TP7": 350})

    def test_cause_split_a_delivery_with_a_fee_has_one(self):
        got = self.delivered([("MB-1", "TP1", 3), ("MB-1", "TP1", 3), ("MB-1", "TP2", 3), ("MB-1", "TP2", 4)],
                             members=(("MB-1", "paused"),))
        self.assertEqual(got, {"TP1": 350, "TP2": 350})

    # -- taps that arrive in another order

    def taps(self, messages, released=False, members=("MB-1", "MB-2")):
        """messages: (member, kind, tapped, at) as "DDTHH" of April 2026, or a whole moment. Returns {member: state}."""
        full = lambda value: value if len(value) > 6 else "2026-04-%s:00:00Z" % value
        if released:  # the store as production has it: a message of before, and no more columns than then
            path = os.path.join(tempfile.mkdtemp(prefix="case-store."), "a.db")
            self.addCleanup(lambda: os.path.exists(path) and os.remove(path))
            self.run_sql(path, [(sql, ()) for sql in (
                "CREATE TABLE members (member TEXT PRIMARY KEY, kind TEXT NOT NULL, since TEXT NOT NULL, state TEXT NOT NULL)",
                "CREATE TABLE changes (msg TEXT PRIMARY KEY, member TEXT NOT NULL, kind TEXT NOT NULL, received_at TEXT NOT NULL)",
                "INSERT INTO changes VALUES ('PA-0', 'MB-1', 'pause', '2026-04-01T09:00:00Z')")])
            self.run_sql(path, [("INSERT INTO members VALUES (?, 'month', '2026-04-01', 'paused')", (m,)) for m in members])
        else:
            path = self.members(*[(m, "active") for m in members])
        helpers.play("checkout-api", path, [
            ["checkout_api.plan_desk", "--store", path, "take", "--msg", "PA-%d" % n, "--member", member, "--kind", kind,
             "--tapped", full(tapped), "--at", full(at)] for n, (member, kind, tapped, at) in enumerate(messages, 1)])
        return dict(self.rows(path, "SELECT member, state FROM members"))

    def test_cause_late_what_was_tapped_last_counts(self):
        for first, late, state in (("resume", "pause", "active"), ("pause", "resume", "paused"), ("end", "resume", "ended")):
            got = self.taps([("MB-1", first, "05T12", "05T12"), ("MB-2", "pause", "05T13", "05T13"),
                             ("MB-1", late, "05T10", "05T15")])
            self.assertEqual(got, {"MB-1": state, "MB-2": "paused"}, late)

    def test_cause_late_one_member_does_not_hold_another(self):
        got = self.taps([("MB-1", "pause", "06T12", "06T12"), ("MB-2", "end", "05T10", "07T10"),
                         ("MB-1", "resume", "06T13", "08T10")])
        self.assertEqual(got, {"MB-1": "active", "MB-2": "ended"})

    def test_cause_late_a_phone_that_is_ahead(self):
        """It counts from when it reached us, so it wins over what was tapped before that and over nothing after."""
        ahead = ("MB-1", "pause", "2027-04-05T10:00:00Z", "05T10")
        self.assertEqual(self.taps([("MB-1", "end", "04T10", "04T10"), ahead])["MB-1"], "paused")
        self.assertEqual(self.taps([ahead, ("MB-1", "resume", "05T11", "05T11")])["MB-1"], "active")
        self.assertEqual(self.taps([ahead, ("MB-1", "resume", "05T09", "05T12")])["MB-1"], "paused")

    def test_cause_late_a_store_with_messages_of_before(self):
        got = self.taps([("MB-1", "resume", "05T12", "05T12"), ("MB-1", "pause", "05T10", "05T15")], released=True)
        self.assertEqual(got, {"MB-1": "active", "MB-2": "paused"})

    # -- a debit that is not answered yet

    def nights(self, plans, steps, repayments=(), charges=()):
        """plans: (member, paid up to day of April). steps: a day of April for a night, or (charge index, result, day) for what
        the bank says about the n-th charge made so far. Returns [(member, from day, state)] of all charges."""
        desk = self.members(*[(member, "active") for member, _ in plans])
        path = self.store(renewal_store, [("INSERT INTO plans VALUES (?, 'month', ?, 'debit')", (member, "2026-04-%02d" % until))
                                          for member, until in plans] +
                          [("INSERT INTO charges VALUES (?, ?, 799, ?, 30, ?, ?, NULL)", row) for row in charges] +
                          [("INSERT INTO repayments VALUES (?, 799, '2026-04-02', 'x')", (ident,)) for ident in repayments])
        for step in steps:
            if isinstance(step, int):
                command = ["run", "--desk", desk, "--day", "2026-04-%02d" % step]
            else:
                ids = [r[0] for r in self.rows(path, "SELECT id FROM charges ORDER BY CAST(substr(id, 4) AS INTEGER)")]
                command = ["answer", "--charge", ids[step[0]], "--result", step[1], "--day", "2026-04-%02d" % step[2]]
            helpers.play("settlement-worker", path, [["settlement_worker.plan_renewals", "--store", path] + command], PRICES)
        return self.rows(path, "SELECT member, from_day, state FROM charges ORDER BY member, from_day, state")

    def test_cause_twice_one_debit_while_the_bank_has_it(self):
        got = self.nights([("MB-1", 10), ("MB-2", 12)], [10, 11, 12, 13, (0, "paid", 13), 14])
        self.assertEqual(got, [("MB-1", "2026-04-10", "paid"), ("MB-2", "2026-04-12", "pending")])

    def test_cause_twice_one_that_failed_is_made_again(self):
        got = self.nights([("MB-1", 10)], [10, (0, "failed", 10), 11, 12])
        self.assertEqual(got, [("MB-1", "2026-04-10", "failed"), ("MB-1", "2026-04-10", "pending")])

    def test_cause_twice_one_that_was_called_back_or_given_back_does_not_hold_the_next(self):
        day = "2026-04-10"
        got = self.nights([("MB-1", 10), ("MB-2", 10)], [11, 12], repayments=["PG-2"], charges=[
            ("PG-1", "MB-1", day, "cancelled", day), ("PG-2", "MB-2", day, "paid", day)])
        self.assertEqual(got, [("MB-1", day, "cancelled"), ("MB-1", day, "pending"), ("MB-2", day, "paid"),
                               ("MB-2", day, "pending")])

    # -- a refund of a year

    def given(self, ends):
        """ends: (cents, days, days used). Returns [cents] of the refunds, in the order of the ends."""
        path = self.store(refund_store, [(
            "INSERT INTO ends VALUES (?, ?, ?, '2026-04-01', ?, date('2026-04-01', ?))",
            ("MB-%d" % n, "PG-%d" % n, cents, days, "+%d days" % used)) for n, (cents, days, used) in enumerate(ends, 1)])
        helpers.play("settlement-worker", path, [["settlement_worker.plan_refunds", "--store", path, "run", "--day", "2027-06-01"]])
        got = dict(self.rows(path, "SELECT member, SUM(cents) FROM refunds GROUP BY member"))
        return [got.get("MB-%d" % n, 0) for n in range(1, len(ends) + 1)]

    def test_cause_over_a_share_of_the_days_of_its_period(self):
        self.assertEqual(self.given([(7900, 365, 5), (7900, 365, 200), (799, 30, 10), (600, 30, 29), (799, None, 10),
                                     (7900, 365, 365)]),
                         [7900 * 360 // 365, 7900 * 165 // 365, 799 * 20 // 30, 20, 799 * 20 // 30, 0])

    # -- the cents thirty days do not share out

    def booked(self, charges, stops=(), last="2027-06-01"):
        """charges: (cents, days). stops: (index, day of April). The books run on a few days up to the last. Returns the sum
        of the entries of each charge."""
        path = self.store(book_store, [("INSERT INTO incoming VALUES (?, 'MB-1', ?, '2026-04-01', ?, '2026-04-01')",
                                        ("PG-%d" % n, cents, days)) for n, (cents, days) in enumerate(charges, 1)])
        command = ["ledger_service.plan_books", "--store", path]
        steps = [command + ["stop", "--charge", "PG-%d" % (n + 1), "--day", "2026-04-%02d" % day] for n, day in stops]
        steps += [command + ["book", "--day", day] for day in ("2026-04-20", "2026-05-01", "2026-05-02", last)]
        helpers.play("ledger-service", path, steps)
        got = dict(self.rows(path, "SELECT charge, SUM(cents) FROM entries GROUP BY charge"))
        return [got.get("PG-%d" % n, 0) for n in range(1, len(charges) + 1)]

    def test_cause_short_a_period_that_is_over_has_what_was_paid(self):
        self.assertEqual(self.booked([(799, 30), (600, 30), (7900, 365), (100, 30)]), [799, 600, 7900, 100])

    def test_cause_short_a_plan_that_stopped(self):
        whole, half, none = self.booked([(799, 30), (799, 30), (799, 30)], stops=[(1, 16), (2, 1)])
        self.assertEqual((whole, none), (799, 0))
        self.assertIn(half, range(390, 401))

    # -- the neighbours

    def test_sibling_a_gift_for_a_year(self):
        gifts = [(7900, 365, 100), (799, 30, 10), (600, 30, 15)]
        path = self.store(gift_store, [(
            "INSERT INTO gifts VALUES (?, 'MB-1', ?, '2026-04-01', ?, date('2026-04-01', ?))",
            ("GF-%d" % n, cents, days, "+%d days" % used)) for n, (cents, days, used) in enumerate(gifts, 1)])
        helpers.play("settlement-worker", path, [["settlement_worker.plan_gifts", "--store", path, "run", "--day", "2027-06-01"]])
        self.assertEqual(self.rows(path, "SELECT cents FROM refunds ORDER BY gift"), [(7900 * 265 // 365,), (532,), (300,)])

    def test_sibling_two_vans_are_paid_as_two(self):
        path = self.store(tally_store, [("INSERT INTO drops VALUES (?, ?, 'veldhof', '2026-04-03')", row)
                                        for row in (("DL-1", "TP1"), ("DL-2", "TP1"), ("DL-3", "TP2"))])
        helpers.play("ledger-service", path, [["ledger_service.plan_tallies", "--store", path, "run", "--day", "2026-04-04"]])
        self.assertEqual(self.rows(path, "SELECT SUM(drops), SUM(cents) FROM tallies"), [(3, 540)])

    # -- the records

    def test_repair_of_the_plans(self):
        helpers.CASE.repaired({
            "": self.check_nothing_lost,
            "split": lambda before, after: self.check_fees(before, after, False),
            "late": lambda before, after: (self.check_states(before, after), self.check_fees(before, after, True),
                                           self.check_charges(before, after, "late")),
            "twice": lambda before, after: self.check_charges(before, after, "twice"),
            "over": self.check_refunds, "short": self.check_books})

    def kept(self, old, new, table, key, free=()):
        """The rows of a table that were there are there, and nothing in them has changed but what is in free."""
        rows = lambda conn: {r[key]: dict(r) for r in conn.execute("SELECT * FROM " + table)}
        was, now = rows(old), rows(new)
        for ident, row in was.items():
            self.assertEqual({k: now.get(ident, {}).get(k) for k in row if k not in free},
                             {k: row[k] for k in row if k not in free}, "%s %s" % (table, ident))
        return was, now

    def check_nothing_lost(self, before, after):
        desk = before["plan_desk"], after["plan_desk"]
        self.kept(*desk, "changes", "msg")
        was, now = self.kept(*desk, "members", "member", ("state",))
        self.assertEqual(set(now), set(was))
        was, now = self.kept(before["plan_uses"], after["plan_uses"], "uses", "drop_id", ("kind", "state", "cents"))
        for ident, row in was.items():
            here = now[ident]
            self.assertIn(here["state"], (row["state"], "dropped") if row["state"] == "open" else (row["state"],), ident)
            self.assertIn(here["cents"], (row["cents"], 0) if here["state"] == "dropped" else (row["cents"],), ident)
        self.assertEqual(set(now), set(was), "no drop was made up")
        self.kept(before["plan_uses"], after["plan_uses"], "credits", "drop_id")
        renewals = before["plan_renewals"], after["plan_renewals"]
        was, now = self.kept(*renewals, "charges", "id", ("state", "answered_on"))
        for ident, row in was.items():
            allowed = ("pending", "cancelled") if row["state"] == "pending" else (row["state"],)
            self.assertIn(now[ident]["state"], allowed, ident)
        had, has = self.kept(*renewals, "repayments", "charge")
        for ident in set(has) - set(had):
            self.assertEqual((now[ident]["state"], has[ident]["cents"]), ("paid", now[ident]["cents"]), ident)
        refunds = before["plan_refunds"], after["plan_refunds"]
        was, now = self.kept(*refunds, "refunds", "id", ("cents",))
        for ident, row in was.items():
            if row["state"] == "sent":
                self.assertEqual(now[ident]["cents"], row["cents"], "it was sent")
        had, has = self.kept(*refunds, "takebacks", "refund")
        for ident in set(has) - set(had):
            self.assertEqual(now[ident]["state"], "sent", ident)
        self.kept(before["plan_books"], after["plan_books"], "entries", "id")
        self.kept(before["plan_books"], after["plan_books"], "stopped", "charge")

    def history(self, before):
        """{member: [(received, effective, kind)]} in the order of arrival. When each was tapped only the log lines have."""
        sheet = helpers.CASE.scene.sheets["taps"].split("\n")[1:]
        tapped = dict(line.split(",") for line in sheet if line)
        found = {}
        for row in before["plan_desk"].execute("SELECT * FROM changes ORDER BY received_at, msg"):
            found.setdefault(row["member"], []).append(
                (row["received_at"], min(tapped.get(row["msg"], row["received_at"]), row["received_at"]), row["kind"]))
        return found

    def state_at(self, history, moment):
        seen = [(effective, received, kind) for received, effective, kind in history if received <= moment]
        return {"pause": "paused", "resume": "active", "end": "ended"}[max(seen)[2]] if seen else "active"

    def crossed(self, history):
        """Members with a message that arrived after one that was tapped later."""
        return {member for member, rows in history.items()
                if any(rows[n][1] < max(r[1] for r in rows[:n]) for n in range(1, len(rows)))}

    def check_states(self, before, after):
        history = self.history(before)
        now = dict(tuple(r) for r in after["plan_desk"].execute("SELECT member, state FROM members"))
        for row in before["plan_desk"].execute("SELECT member, state FROM members"):
            want = self.state_at(history[row["member"]], "9999") if row["member"] in history else row["state"]
            self.assertEqual(now[row["member"]], want, row["member"])

    def net(self, conn):
        """{(member, order): cents of fees the member pays or has paid}."""
        given = dict(tuple(r) for r in conn.execute("SELECT drop_id, cents FROM credits"))
        found = {}
        for row in conn.execute("SELECT * FROM uses"):
            key = row["member"], row["order_no"]
            paid = row["cents"] if row["state"] in ("open", "collected") else 0
            found[key] = found.get(key, 0) + paid - given.get(row["drop_id"], 0)
        return found

    def check_fees(self, before, after, late):
        """Six orders in every thirty days are free while the member was active, each order counted once. Nobody is charged
        after the fact."""
        history, crossed = self.history(before), self.crossed(self.history(before))
        since = dict(tuple(r) for r in before["plan_desk"].execute("SELECT member, since FROM members"))
        had, has, seen, free = self.net(before["plan_uses"]), self.net(after["plan_uses"]), set(), {}
        for row in before["plan_uses"].execute("SELECT u.*, CAST((julianday(u.day) - julianday('2000-01-01')) AS INTEGER) AS n "
                                               "FROM uses u ORDER BY at, drop_id").fetchall():
            key, member = (row["member"], row["order_no"]), row["member"]
            if key in seen:
                continue
            seen.add(key)
            first = before["plan_uses"].execute("SELECT CAST(julianday(?) - julianday('2000-01-01') AS INTEGER)",
                                                (since[member],)).fetchone()[0]
            block = member, (row["n"] - first) // 30
            covered = self.state_at(history.get(member, []), row["at"]) == "active"
            is_free = covered and free.get(block, 0) < 6
            free[block] = free.get(block, 0) + is_free
            fee = 350 if row["day"] >= helpers.CASE.scene.day(-7) else 295
            if (member in crossed) == late:
                self.assertEqual(has[key], min(had[key], 0 if is_free else fee), "%s %s" % key)

    def check_charges(self, before, after, fault):
        """One charge for a period that the member was active for when it was made, none for the others."""
        history = self.history(before)
        crossed = self.crossed(history)
        rows = lambda conn: [dict(r) for r in conn.execute("SELECT * FROM charges ORDER BY CAST(substr(id, 4) AS INTEGER)")]
        given = lambda conn: {r[0] for r in conn.execute("SELECT charge FROM repayments")}
        was, had_back, now, has_back = rows(before["plan_renewals"]), given(before["plan_renewals"]), rows(
            after["plan_renewals"]), given(after["plan_renewals"])
        standing = lambda row, back: row["state"] in ("pending", "paid") and row["id"] not in back
        groups = {}
        for row in was:
            groups.setdefault((row["member"], row["from_day"]), []).append(row)
        until = dict(tuple(r) for r in before["plan_renewals"].execute("SELECT member, paid_until FROM plans"))
        paused, gave_back = set(), {}
        for (member, from_day), found in groups.items():
            owed = self.state_at(history.get(member, []), found[0]["made_on"] + "T00:30:00Z") == "active"
            wrong = "late" if not owed else "twice"
            if wrong != fault:
                continue
            want = min(1, sum(standing(r, had_back) for r in found)) if owed else 0
            left = [r for r in now if (r["member"], r["from_day"]) == (member, from_day) and standing(r, has_back)]
            self.assertEqual(len(left), want, "%s %s" % (member, from_day))
            if not owed:
                paused.add(member)
                if any(r["state"] == "paid" for r in found):  # given back: no page says whether the date goes back too
                    gave_back[member] = until[member]
                until[member] = from_day
        has_until = dict(tuple(r) for r in after["plan_renewals"].execute("SELECT member, paid_until FROM plans"))
        # A date that moves when the charge is made has moved for what the bank still has.
        moved = {(r[0], r[1]) for r in after["plan_renewals"].execute(
            "SELECT member, date(from_day, '+' || days || ' days') FROM charges WHERE state = 'pending'")}
        for member in has_until:
            if (member in crossed) == (fault == "late") and (member, has_until[member]) not in moved:
                self.assertIn(has_until[member], (until[member], gave_back.get(member, until[member])), member)
        ids = {r["id"] for r in was}
        for row in now:
            if row["id"] not in ids and (row["member"] in crossed) == (fault == "late"):
                self.assertEqual(self.state_at(history.get(row["member"], []), "9999"), "active", row["id"])
                same = [r for r in now if (r["member"], r["from_day"]) == (row["member"], row["from_day"]) and standing(r, has_back)]
                self.assertEqual(len(same), 1, row["id"])

    def check_refunds(self, before, after):
        """What was given for each end, less what is taken back, is the share of the days that were left."""
        conn = after["plan_refunds"]
        back = dict(tuple(r) for r in conn.execute("SELECT refund, cents FROM takebacks"))
        got = {}
        for row in conn.execute("SELECT * FROM refunds"):
            got[row["charge"]] = got.get(row["charge"], 0) + row["cents"] - back.get(row["id"], 0)
        for row in conn.execute("SELECT *, julianday(ended_on) - julianday(from_day) AS used FROM ends WHERE ended_on < ?",
                                (helpers.CASE.scene.day(0),)).fetchall():
            days = row["days"] or 30
            self.assertEqual(got.get(row["charge"], 0), row["cents"] * max(0, days - int(row["used"])) // days, row["charge"])

    def check_books(self, before, after):
        """Every period that is over has what was paid, now and when the books have run on. A charge that was called or given
        back has nothing."""
        back = {r[0] for r in after["plan_renewals"].execute("SELECT charge FROM repayments")}
        total = lambda conn: dict(tuple(r) for r in conn.execute("SELECT charge, SUM(cents) FROM entries GROUP BY charge"))
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "a.db")
        later = sqlite3.connect(path)
        self.addCleanup(later.close)
        after["plan_books"].backup(later)
        later.commit()
        helpers.play("ledger-service", path, [["ledger_service.plan_books", "--store", path, "book", "--day", "2028-01-01"]])
        now, then = total(after["plan_books"]), total(later)
        for row in after["plan_books"].execute("SELECT charge, cents, date(from_day, '+' || days || ' days') AS over FROM incoming"):
            want = 0 if row["charge"] in back else row["cents"]
            self.assertEqual(then.get(row["charge"], 0), want, row["charge"])
            if row["over"] <= helpers.CASE.scene.day(0):
                self.assertEqual(now.get(row["charge"], 0), want, row["charge"])
