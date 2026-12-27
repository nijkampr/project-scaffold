import datetime as dt
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.damage_refunds import feed as refund_feed
from checkout_api.damage_refunds import store as refund_store
from checkout_api.damage_reports import intake as report_intake
from checkout_api.damage_reports import store as report_store
from ledger_service.damage_books import store as book_store
from ledger_service.damage_tally import store as tally_store
from settlement_worker.damage_cages import store as cage_store
from settlement_worker.damage_claims import store as claim_store
from settlement_worker.damage_replies import store as reply_store

# Mondays: 2026-04-06 and 2026-04-13
WEEK_1, WEEK_2 = "2026-04-06", "2026-04-13"


def day(number):
    """A day of April 2026."""
    return "2026-04-%02d" % number


def monday(text):
    date = dt.date.fromisoformat(text)
    return (date - dt.timedelta(days=date.weekday())).isoformat()


class Item(unittest.TestCase):
    """The night jobs run as the night runs them, by their command. What a function in them is called or takes is up to whoever
    puts it right."""

    def store(self, module, name="a.db"):
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, name)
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

    def night(self, repo, module, words, path, nights):
        """words: the command and what goes with it. nights: [(day, [(SQL, values) of what came in before it]), ...]."""
        steps = []
        for when, came in nights:
            steps += [came, ["%s.%s" % (repo.replace("-", "_"), module), "--store", path] + words + ["--day", when]]
        helpers.play(repo, path, steps)

    def refunded(self, orders, reports):
        """orders: {order: [(article, name, pieces, cents)]}, reports: (id, order, article, pieces). {report: cents}."""
        path = self.store(refund_store)
        conn = refund_store.connect(path)
        names = {(order, article): name for order, lines in orders.items() for article, name, _, _ in lines}
        for order, lines in orders.items():
            refund_feed.order(conn, order, lines)
        for ident, order, article, pieces in reports:
            refund_feed.take(conn, {"report": ident, "order": order, "article": article, "name": names[order, article],
                                    "pieces": pieces, "at": day(7) + "T12:00:00Z"})
        conn.commit()
        conn.close()
        self.night("checkout-api", "damage_refunds", ["run"], path, [(day(7), []), (day(8), [])])
        return dict(self.rows(path, "SELECT report, SUM(cents) FROM refunds GROUP BY report"))

    def test_cause_name_the_article_that_was_reported(self):
        orders = {"TR1": [("A-1001", "oat-drink-1l", 2, 239), ("A-7001", "oat-drink-1l", 2, 149)],
                  "TR2": [("A-0002", "granola-500g", 3, 259), ("A-1002", "granola-500g", 1, 429), ("A-2001", "eggs-10", 1, 329)],
                  "TR3": [("A-7001", "oat-drink-1l", 2, 149)]}
        reports = [("DR-1", "TR1", "A-7001", 2), ("DR-2", "TR1", "A-1001", 1), ("DR-3", "TR2", "A-1002", 1),
                   ("DR-4", "TR2", "A-0002", 3), ("DR-5", "TR3", "A-7001", 1), ("DR-6", "TR2", "A-2001", 1)]
        self.assertEqual(self.refunded(orders, reports), {
            "DR-1": 298, "DR-2": 239, "DR-3": 429, "DR-4": 777, "DR-5": 149, "DR-6": 329})

    def claimed(self, contracts, damages):
        """contracts: (carrier, from_day, cap, share, week). damages: (report, carrier, delivered_day, value, in_time, night).
        Returns {report: cents} after a run each night."""
        path = self.store(claim_store)
        self.fill(path, "INSERT INTO contracts (carrier, from_day, cap_cents, share_pct, week_cents) VALUES (?, ?, ?, ?, ?)",
                  contracts)
        nights = []
        for night in sorted({row[5] for row in damages}):
            nights.append((night, [(
                "INSERT INTO damages (report, order_no, carrier, delivered_day, value_cents, in_time, day) VALUES (?, 'TR1', ?, ?, "
                "?, ?, ?)", [ident, carrier, delivered, value, in_time, delivered])
                for ident, carrier, delivered, value, in_time, came in damages if came == night]))
        self.night("settlement-worker", "damage_claims", ["run"], path, nights)
        return dict(self.rows(path, "SELECT report, SUM(cents) FROM claims GROUP BY report"))

    def test_cause_cap_the_share_first_and_then_the_cap(self):
        contracts = [("brandts", day(1), 1000, 100, None), ("brandts", WEEK_1, 1000, 60, None),
                     ("noordkade", WEEK_1, 1200, 80, None), ("terlinden", day(1), 3000, 100, None)]
        damages = [("DR-%d" % n, carrier, delivered, value, 1, day(9)) for n, (carrier, delivered, value) in enumerate((
            ("brandts", day(7), 999), ("brandts", day(7), 1500), ("brandts", day(7), 4000), ("noordkade", day(7), 1400),
            ("noordkade", day(7), 1600), ("terlinden", day(7), 4000), ("brandts", day(3), 1500)), 1)]
        self.assertEqual(self.claimed(contracts, damages), {
            "DR-1": 599, "DR-2": 900, "DR-3": 1000, "DR-4": 1120, "DR-5": 1200, "DR-6": 3000, "DR-7": 1000})

    def test_cause_week_each_week_has_its_own_limit(self):
        contracts = [("veldhof", WEEK_1, 2500, 100, 1000), ("noordkade", WEEK_1, 2500, 100, 1500),
                     ("brandts", WEEK_1, 2500, 100, None)]
        rows = [("veldhof", day(6), 400, day(7)), ("veldhof", day(7), 400, day(8)), ("veldhof", day(12), 400, day(13)),
                ("noordkade", day(6), 400, day(7)), ("brandts", day(6), 2000, day(7)),
                ("veldhof", day(13), 400, day(14)), ("veldhof", day(14), 400, day(15)),
                ("veldhof", day(7), 300, day(15)),   # came late, and its week is full
                ("noordkade", day(7), 1600, day(14)),  # came late, and its week has room
                ("noordkade", day(13), 1400, day(15)), ("brandts", day(13), 2000, day(15))]
        damages = [("DR-%02d" % n, carrier, delivered, value, 1, night)
                   for n, (carrier, delivered, value, night) in enumerate(rows, 1)]
        got = self.claimed(contracts, damages)
        weeks = {}
        for ident, carrier, delivered, value, _, _ in damages:
            cents = got.get(ident, 0)
            self.assertTrue(0 <= cents <= value, ident)
            key = carrier, monday(delivered)
            weeks[key] = weeks.get(key, 0) + cents
        self.assertEqual(weeks, {("veldhof", WEEK_1): 1000, ("veldhof", WEEK_2): 800, ("noordkade", WEEK_1): 1500,
                                 ("noordkade", WEEK_2): 1400, ("brandts", WEEK_1): 2000, ("brandts", WEEK_2): 2000})

    def test_cause_days_up_to_the_end_of_the_second_day(self):
        cases = [("2026-04-07T10:00:00Z", "2026-04-07T10:03:00Z", 1), ("2026-04-07T08:00:00Z", "2026-04-08T21:00:00Z", 1),
                 ("2026-04-07T08:00:00Z", "2026-04-09T23:59:00Z", 1), ("2026-04-07T17:00:00Z", "2026-04-09T00:30:00Z", 1),
                 ("2026-04-07T23:00:00Z", "2026-04-10T01:00:00Z", 0), ("2026-04-07T08:00:00Z", "2026-04-11T09:00:00Z", 0),
                 ("2026-04-29T08:00:00Z", "2026-05-01T20:00:00Z", 1), ("2026-04-29T20:00:00Z", "2026-05-02T00:10:00Z", 0)]
        path = self.store(report_store)
        conn = report_store.connect(path)
        for n, (delivered, at, _) in enumerate(cases, 1):
            report_intake.take(conn, {"report": "DR-%d" % n, "order": "TR%d" % n, "carrier": "brandts", "article": "A-2001",
                                      "name": "eggs-10", "pieces": 1, "kind": "broken", "source": "app", "photos": 1,
                                      "delivered_at": delivered, "at": at})
        conn.commit()
        conn.close()
        self.assertEqual(self.rows(path, "SELECT in_time FROM reports ORDER BY CAST(substr(id, 4) AS INTEGER)"),
                         [(want,) for _, _, want in cases])

    def test_cause_sign_a_credit_note_comes_off(self):
        claims, replies, path = self.store(claim_store), self.store(reply_store), self.store(book_store)
        self.fill(claims, "INSERT INTO claims (id, report, carrier, cents, day, state, sent_on, corrects, who) VALUES "
                          "(?, 'DR-1', 'brandts', ?, '2026-04-07', 'sent', NULL, NULL, 'run')",
                  [("DC-1", 900), ("DC-2", -150)])
        notes = [("CN-1", 150, "desk"), ("CN-2", -200, "portal"), ("CN-3", 75, "portal"), ("CN-4", -60, "desk")]
        self.fill(replies, "INSERT INTO credits (id, claim, carrier, cents, day, via, reason) VALUES (?, 'DC-1', 'brandts', ?, "
                           "'2026-04-07', ?, 'x')", notes)
        self.night("ledger-service", "damage_books", ["book", "--claims", claims, "--replies", replies], path,
                   [(day(8), []), (day(9), [])])
        self.assertEqual(self.rows(path, "SELECT ref, SUM(cents) FROM entries GROUP BY ref ORDER BY ref"), [
            ("CN-1", -150), ("CN-2", -200), ("CN-3", -75), ("CN-4", -60), ("DC-1", 900), ("DC-2", -150)])

    def test_sibling_the_share_of_a_cage(self):
        path = self.store(cage_store)
        self.fill(path, "INSERT INTO contracts (carrier, from_day, cap_cents, share_pct) VALUES (?, ?, ?, ?)", [
            ("brandts", day(1), 1000, 100), ("brandts", WEEK_1, 1000, 60), ("noordkade", WEEK_1, 1200, 80),
            ("terlinden", day(1), 3000, 100)])
        cages = [("CG-1", "brandts", 7500, day(7)), ("CG-2", "brandts", 1500, day(7)), ("CG-3", "noordkade", 1400, day(7)),
                 ("CG-4", "terlinden", 7500, day(7)), ("CG-5", "brandts", 1500, day(3))]
        self.night("settlement-worker", "damage_cages", ["run"], path, [(day(8), [
            ("INSERT INTO cages (id, carrier, value_cents, day) VALUES (?, ?, ?, ?)", row) for row in cages]), (day(9), [])])
        self.assertEqual(self.rows(path, "SELECT cage, SUM(cents) FROM charges GROUP BY cage ORDER BY cage"),
                         [("CG-1", 1000), ("CG-2", 900), ("CG-3", 1120), ("CG-4", 3000), ("CG-5", 1000)])

    def test_sibling_the_tally_is_a_running_total(self):
        path = self.store(tally_store)
        nights = [(day(10), [("brandts", 2)]), (day(14), [("brandts", 1), ("veldhof", 3)]), (day(15), [])]
        self.night("ledger-service", "damage_tally", ["run"], path, [(when, [
            ("INSERT INTO pieces (report, carrier, pieces, day) VALUES ('DR-1', ?, ?, ?)", [carrier, pieces, when])
            for carrier, pieces in came]) for when, came in nights])
        self.assertEqual(self.rows(path, "SELECT carrier, pieces FROM tallies ORDER BY carrier"),
                         [("brandts", 3), ("veldhof", 3)])

    def test_repair_of_what_was_refunded_claimed_and_booked(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({
            "": self.check_kept, "name": self.check_name, "days": self.check_days, "week": self.check_week,
            "cap": self.check_cap, "sign": self.check_sign})

    def table(self, conns, module, table):
        return {row[0]: dict(row) for row in conns[module].execute("SELECT * FROM " + table)}

    def truth(self, before):
        """{report: facts} as they should be, from the records as handed out and the article numbers of the log lines."""
        sheet = dict(line.split(",") for line in helpers.CASE.scene.sheets["articles"].split("\n")[1:] if line)
        lines = {}
        for row in before["damage_refunds"].execute("SELECT * FROM lines"):
            lines.setdefault(row["order_no"], {})[row["article"]] = dict(row)
        terms = {}
        for row in before["damage_claims"].execute("SELECT * FROM contracts ORDER BY from_day"):
            terms.setdefault(row["carrier"], []).append(dict(row))
        found = {}
        for ident, row in self.table(before, "damage_reports", "reports").items():
            mine = lines[row["order_no"]]
            article = sheet.get(ident) or next(a for a, line in mine.items() if line["name"] == row["name"])
            delivered = row["delivered_at"][:10]
            late = (dt.date.fromisoformat(row["at"][:10]) - dt.date.fromisoformat(delivered)).days > 2
            term = [t for t in terms[row["carrier"]] if t["from_day"] <= delivered][-1]
            value = row["pieces"] * mine[article]["cents"]
            found[ident] = {
                "carrier": row["carrier"], "week": monday(delivered), "value": value, "in_time": int(not late),
                "full": 0 if late else min(value * term["share_pct"] // 100, term["cap_cents"]), "limit": term["week_cents"],
                "said_in_time": row["in_time"]}
        return found

    def kinds(self, before, truth):
        """The reports by what is wrong with them: another value, another judgement of the time, a limit, the rest."""
        values = {r["report"]: r["value_cents"] for r in before["damage_claims"].execute("SELECT * FROM damages")}
        found = {"name": set(), "days": set(), "week": set(), "cap": set()}
        for ident, facts in truth.items():
            kind = ("name" if values.get(ident, facts["value"]) != facts["value"] else
                    "days" if facts["said_in_time"] != facts["in_time"] else "week" if facts["limit"] is not None else "cap")
            found[kind].add(ident)
        return found

    def check_kept(self, before, after):
        """Nothing is taken away, what went out stays as it was, and what is new has not gone out yet."""
        kept = (("damage_reports", "reports", ("in_time",)), ("damage_refunds", "reports", None),
                ("damage_refunds", "refunds", ("cents", "state", "paid_on")), ("damage_claims", "damages",
                                                                             ("value_cents", "in_time")),
                ("damage_claims", "claims", ("cents", "state", "sent_on")), ("damage_books", "entries", ()),
                ("damage_cages", "charges", ("cents", "state", "sent_on")))
        for module, table, free in kept:
            was, now = self.table(before, module, table), self.table(after, module, table)
            self.assertEqual(set(was) - set(now), set(), table)
            for ident in sorted(set(was) & set(now)):
                row = was[ident]
                if free is None:
                    free = ()
                closed = row.get("state") in ("paid", "sent")
                self.assertEqual({k: now[ident][k] for k in row if closed or k not in free},
                                 {k: row[k] for k in row if closed or k not in free}, ident)
            for ident in set(now) - set(was):
                self.assertIn(table, ("refunds", "claims", "entries", "charges"), ident)
                if "state" in now[ident]:
                    self.assertEqual(now[ident]["state"], "open", ident)

    def claims_of(self, after):
        found = {}
        for row in after["damage_claims"].execute("SELECT report, cents FROM claims"):
            found[row["report"]] = found.get(row["report"], 0) + row["cents"]
        return found

    def account(self, after):
        """{claim or credit note: cents on the account}."""
        found = {}
        for row in after["damage_books"].execute("SELECT ref, cents FROM entries"):
            found[row["ref"]] = found.get(row["ref"], 0) + row["cents"]
        return found

    def booked(self, after, reports):
        """The account has for each claim of these reports what the claim says."""
        account = self.account(after)
        for row in after["damage_claims"].execute("SELECT id, report, cents FROM claims"):
            if row["report"] in reports:
                self.assertEqual(account.get(row["id"], 0), row["cents"], "on the account of " + row["id"])

    def check_name(self, before, after):
        truth = self.truth(before)
        wrong = self.kinds(before, truth)["name"]
        had, have = {}, {}
        for row in before["damage_refunds"].execute("SELECT * FROM refunds"):
            if row["state"] == "paid":
                had[row["report"]] = had.get(row["report"], 0) + row["cents"]
        for row in after["damage_refunds"].execute("SELECT * FROM refunds"):
            self.assertGreater(row["cents"], 0, row["id"])
            have[row["report"]] = have.get(row["report"], 0) + row["cents"]
        for ident, facts in truth.items():
            self.assertEqual(have.get(ident, 0), max(facts["value"], had.get(ident, 0)), "refunds of " + ident)
        values = {r["report"]: r["value_cents"] for r in after["damage_claims"].execute("SELECT * FROM damages")}
        self.assertEqual({i: values.get(i) for i in wrong}, {i: truth[i]["value"] for i in wrong})
        claimed = self.claims_of(after)
        self.assertEqual({i: claimed.get(i, 0) for i in wrong}, {i: truth[i]["full"] for i in wrong})
        self.booked(after, {i for i in wrong if claimed.get(i, 0) == truth[i]["full"]})

    def check_days(self, before, after):
        truth = self.truth(before)
        wrong = self.kinds(before, truth)["days"]
        now = {r["id"]: r["in_time"] for r in after["damage_reports"].execute("SELECT * FROM reports")}
        self.assertEqual(now, {i: facts["in_time"] for i, facts in truth.items()})
        copies = {r["report"]: r["in_time"] for r in after["damage_claims"].execute("SELECT * FROM damages")}
        self.assertEqual({i: copies.get(i) for i in wrong}, {i: truth[i]["in_time"] for i in wrong})
        claimed = self.claims_of(after)
        self.assertEqual({i: claimed.get(i, 0) for i in wrong}, {i: truth[i]["full"] for i in wrong})
        self.booked(after, {i for i in wrong if claimed.get(i, 0) == truth[i]["full"]})

    def check_week(self, before, after):
        truth = self.truth(before)
        mine = self.kinds(before, truth)["week"]
        claimed, weeks, right, outside = self.claims_of(after), {}, {}, set()
        for ident in sorted(mine):
            facts, cents = truth[ident], claimed.get(ident, 0)
            if not 0 <= cents <= facts["full"]:
                outside.add((facts["carrier"], facts["week"]))
            self.assertTrue(0 <= cents <= facts["full"], "the claims of %s come to %d" % (ident, cents))
            key = facts["carrier"], facts["week"]
            weeks[key] = weeks.get(key, 0) + cents
            right[key] = min(right.get(key, 0) + facts["full"], facts["limit"])
        self.assertEqual(weeks, right)
        # the books are judged by the claims, so only where the claims are right
        fine = {key for key in right if weeks[key] == right[key]} - outside
        self.booked(after, {i for i in mine if (truth[i]["carrier"], truth[i]["week"]) in fine})

    def check_cap(self, before, after):
        truth = self.truth(before)
        mine = self.kinds(before, truth)["cap"]
        claimed = self.claims_of(after)
        self.assertEqual({i: claimed.get(i, 0) for i in mine}, {i: truth[i]["full"] for i in mine})
        self.booked(after, {i for i in mine if claimed.get(i, 0) == truth[i]["full"]})
        cages, charged = before["damage_cages"], {}
        for row in after["damage_cages"].execute("SELECT cage, cents FROM charges"):
            charged[row["cage"]] = charged.get(row["cage"], 0) + row["cents"]
        for row in cages.execute("SELECT * FROM cages").fetchall():
            term = cages.execute("SELECT * FROM contracts WHERE carrier = ? AND from_day <= ? ORDER BY from_day DESC",
                                 (row["carrier"], row["day"])).fetchone()
            want = min(row["value_cents"] * term["share_pct"] // 100, term["cap_cents"])
            if row["day"] < helpers.CASE.scene.day(0):
                self.assertEqual(charged.get(row["id"]), want, "charges for " + row["id"])

    def check_sign(self, before, after):
        account = self.account(after)
        for row in before["damage_replies"].execute("SELECT * FROM credits"):
            if row["day"] < helpers.CASE.scene.day(0):
                self.assertEqual(account.get(row["id"]), -abs(row["cents"]), "on the account for " + row["id"])


if __name__ == "__main__":
    unittest.main()
