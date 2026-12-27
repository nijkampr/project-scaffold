import datetime as dt
import os
import tempfile
import unittest

import helpers
from checkout_api.refer_invites import signup
from checkout_api.refer_invites import store as invite_store
from ledger_service.refer_costs import store as cost_store
from ledger_service.refer_totals import store as total_store
from settlement_worker.refer_returns import feed as desk
from settlement_worker.refer_returns import store as return_store
from settlement_worker.refer_rewards import feed
from settlement_worker.refer_rewards import store as reward_store
from settlement_worker.refer_welcome import store as welcome_store

MINIMUM, BEFORE, AFTER = 2500, 750, 1000
RATE_DAY = -6  # the first night with the higher amount for the one who invites
SETTINGS = {"refer_rewards:inviter_cents": AFTER, "refer_rewards:friend_cents": BEFORE, "refer_rewards:minimum_cents": MINIMUM}
DAYS = ["2026-04-%02d" % day for day in range(10, 20)]


def at(day, hour=10):
    return "%sT%02d:00:00Z" % (DAYS[day], hour)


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

    def open(self, module, path):
        conn = module.connect(path)
        self.addCleanup(conn.close)
        return conn

    def rows(self, module, path, sql):
        conn = self.open(module, path)
        found = [tuple(row) for row in conn.execute(sql)]
        conn.close()
        return found

    def put(self, module, path, sql, *values):
        conn = self.open(module, path)
        conn.execute(sql, values)
        conn.commit()
        conn.close()

    def tell(self, module, path, send, message):
        conn = self.open(module, path)
        send(conn, message)
        conn.commit()
        conn.close()

    def night(self, repo, module, path, command, day, others=(), settings=None):
        argv = ["%s.%s" % (repo.replace("-", "_"), module), "--store", path]
        for name, other in others:
            argv += ["--" + name, other]
        helpers.play(repo, path, [argv + [command, "--day", DAYS[day]]], settings)

    # -- cause: one door ------------------------------------------------------------------------------

    def signed_up(self, owner, friend):
        """The state of the invitation of a friend at one address by somebody who lives at another."""
        path = self.store(invite_store)
        self.put(invite_store, path, "INSERT INTO accounts VALUES ('K-0', '1000ZZ', '1', '2025-01-01')")
        self.put(invite_store, path, "INSERT INTO codes VALUES ('SEED', 'K-0')")
        send = lambda n, code, account, home, day: self.tell(invite_store, path, signup.take, {
            "invite": "IV-%d" % n, "code": code, "friend": account, "postcode": home[0], "house": home[1], "day": DAYS[day]})
        send(1, "SEED", "K-1", owner, 0)
        self.put(invite_store, path, "INSERT INTO codes VALUES ('AB12', 'K-1')")
        send(2, "AB12", "K-2", friend, 1)
        send(3, "AB12", "K-0", ("9999XX", "9"), 1)
        states = dict(self.rows(invite_store, path, "SELECT id, state FROM invites"))
        self.assertEqual(states["IV-3"], "refused", "a customer is not a friend who is new")
        return states["IV-2"]

    def test_cause_home_one_door_however_it_is_written(self):
        for owner, friend in ((("3511AB", "12a"), ("3511 AB", "12 A")), (("3511 AB", "12 A"), ("3511AB", "12a")),
                              (("3511AB", "7"), ("3511 AB", "7")), (("3511 AB", "7 BIS"), ("3511AB", "7bis")),
                              (("3511AB", "12a"), ("3511AB", "12a"))):
            self.assertEqual(self.signed_up(owner, friend), "refused", (owner, friend))

    def test_cause_home_another_door_is_another(self):
        for friend in (("3511 AB", "12 B"), ("3511 AB", "12"), ("3511 AB", "1"), ("3512 AB", "12 A"), ("3511AC", "12a"),
                       ("3511 AB", "112 A")):
            self.assertEqual(self.signed_up(("3511AB", "12a"), friend), "open", friend)

    # -- cause: the night run of the credit -----------------------------------------------------------

    def stores(self):
        rewards, invites = self.store(reward_store), self.store(invite_store)
        return rewards, invites

    def invited(self, invites, number, state="open"):
        self.put(invite_store, invites, "INSERT INTO invites VALUES (?, 'AB12', ?, ?, ?, ?)", "IV-%d" % number,
                 "K-%d" % (100 + number), "K-%d" % number, DAYS[0], state)

    def placed(self, rewards, order, account, day=0, depot="north", cents=3000, hour=9):
        self.tell(reward_store, rewards, feed.placed, {"order": order, "account": "K-%d" % account, "depot": depot,
                                                      "cents": cents, "at": at(day, hour)})

    def delivered(self, rewards, order, day, hour=10):
        self.tell(reward_store, rewards, feed.delivered, {"order": order, "at": at(day, hour)})

    def credit(self, rewards, invites, day):
        self.night("settlement-worker", "refer_rewards", rewards, "run", day, [("invites", invites)], SETTINGS)

    def given(self, rewards):
        """{(invite, side): (cents, order)} of the credit that counts."""
        rows = self.rows(reward_store, rewards, "SELECT invite, side, cents, order_no, account FROM grants WHERE state != "
                                                "'withdrawn' ORDER BY id")
        found = {}
        for invite, side, cents, order, account in rows:
            self.assertNotIn((invite, side), found, "twice")
            self.assertEqual(account, "K-%d" % (int(invite[3:]) + (100 if side == "inviter" else 0)), invite)
            found[(invite, side)] = (cents, order)
        return found

    def both(self, number, order):
        return {("IV-%d" % number, "inviter"): (AFTER, order), ("IV-%d" % number, "friend"): (BEFORE, order)}

    def test_cause_late_a_delivery_that_comes_in_after_newer_ones(self):
        rewards, invites = self.stores()
        for number in (1, 2, 3):
            self.invited(invites, number)
            self.placed(rewards, "TR%d" % number, number, depot="south" if number == 1 else "north")
        self.delivered(rewards, "TR1", 1, 20)
        self.credit(rewards, invites, 2)
        self.delivered(rewards, "TR2", 1, 11)  # handed over before the one the run has seen, in the morning
        self.credit(rewards, invites, 3)
        self.delivered(rewards, "TR3", 1, 9)  # and one that took two days
        self.credit(rewards, invites, 4)
        self.credit(rewards, invites, 5)
        self.assertEqual(self.given(rewards), {**self.both(1, "TR1"), **self.both(2, "TR2"), **self.both(3, "TR3")})

    def test_cause_first_the_one_that_is_delivered_first(self):
        rewards, invites = self.stores()
        for number in (1, 2, 3):
            self.invited(invites, number)
        self.placed(rewards, "TR1", 1)
        self.tell(reward_store, rewards, feed.cancelled, {"order": "TR1"})
        self.placed(rewards, "TR2", 1, hour=12)
        self.delivered(rewards, "TR2", 1)
        self.placed(rewards, "TR3", 2)  # placed first, and still to come
        self.placed(rewards, "TR4", 2, hour=12)
        self.delivered(rewards, "TR4", 1, 11)
        self.placed(rewards, "TR5", 3, cents=MINIMUM - 1)
        self.delivered(rewards, "TR5", 1, 12)
        self.placed(rewards, "TR6", 3, cents=MINIMUM, hour=12)
        self.delivered(rewards, "TR6", 1, 13)
        self.credit(rewards, invites, 2)
        self.delivered(rewards, "TR3", 2)
        self.credit(rewards, invites, 3)
        self.assertEqual(self.given(rewards), {**self.both(1, "TR2"), **self.both(2, "TR4"), **self.both(3, "TR6")})

    def test_cause_first_no_credit_for_a_later_delivery(self):
        rewards, invites = self.stores()
        self.placed(rewards, "TR1", 1)
        self.delivered(rewards, "TR1", 1)
        self.credit(rewards, invites, 2)
        self.invited(invites, 1)  # the code is added when the first delivery has been
        self.invited(invites, 2, "refused")
        self.placed(rewards, "TR2", 1, day=2)
        self.delivered(rewards, "TR2", 3)
        self.placed(rewards, "TR3", 2, day=2)
        self.delivered(rewards, "TR3", 3)
        self.placed(rewards, "TR4", 7, day=2)  # nobody invited him
        self.delivered(rewards, "TR4", 3)
        self.credit(rewards, invites, 4)
        self.assertEqual({order for _, order in self.given(rewards).values()} - {"TR1"}, set())

    # -- cause: what goes back ------------------------------------------------------------------------

    def test_cause_part_only_with_the_whole_order(self):
        rewards, returns = self.store(reward_store), self.store(return_store)
        cases = {1: [("order", 3000, 1)], 2: [("line", 3000, 1)], 3: [("line", 1000, 1), ("line", 1000, 1), ("line", 1000, 2)],
                 4: [("line", 400, 1)], 5: [("line", 1500, 1), ("line", 1499, 2)], 6: [], 7: [("line", 3000, 1)]}
        for number, lines in cases.items():
            self.placed(rewards, "TR%d" % number, number)
            self.delivered(rewards, "TR%d" % number, 1)
            self.put(reward_store, rewards, "INSERT INTO grants VALUES (?, ?, ?, 'friend', 750, ?, ?, ?)", "GR-%d" % number,
                     "IV-%d" % number, "K-%d" % number, "TR%d" % number, DAYS[1], "used" if number == 7 else "active")
        run = lambda day: self.night("settlement-worker", "refer_returns", returns, "run", day, [("grants", rewards)])
        sent = 0
        for day in (1, 2):
            for number, lines in cases.items():
                for n, (kind, cents, came) in enumerate(lines):
                    if came == day:
                        sent += 1
                        message = {"refund": "RD-%d%d" % (number, n), "order": "TR%d" % number, "kind": kind,
                                   "reason": "broken", "cents": cents, "day": DAYS[day]}
                        self.tell(return_store, returns, desk.take, message)
                        if number == 4:
                            self.tell(return_store, returns, desk.take, message)  # the desk sends it again
            run(day + 1)
        run(4)
        self.assertEqual(dict(self.rows(reward_store, rewards, "SELECT id, state FROM grants")), {
            "GR-1": "withdrawn", "GR-2": "withdrawn", "GR-3": "withdrawn", "GR-4": "active", "GR-5": "active",
            "GR-6": "active", "GR-7": "used"})

    # -- cause: the marketing account -----------------------------------------------------------------

    def test_cause_books_what_each_side_was_given(self):
        rewards, costs = self.store(reward_store), self.store(cost_store)
        amounts = {1: (750, 750, "active"), 2: (1000, 750, "active"), 3: (750, 1000, "used"), 4: (1000, 750, "withdrawn"),
                   5: (1000, 750, "active")}
        n = 0
        for number, (inviter, friend, state) in amounts.items():
            for side, cents in (("inviter", inviter), ("friend", friend)):
                n += 1
                self.put(reward_store, rewards, "INSERT INTO grants VALUES (?, ?, 'K-1', ?, ?, 'TR1', ?, ?)", "GR-%d" % n,
                         "IV-%d" % number, side, cents, DAYS[0], state)
        self.put(cost_store, costs, "INSERT INTO entries VALUES ('RC-1', 'IV-5', NULL, 'cost', 1750, ?, NULL)", DAYS[0])
        for day in (1, 2):
            self.night("ledger-service", "refer_costs", costs, "book", day, [("grants", rewards)])
        self.assertEqual(dict(self.rows(cost_store, costs, "SELECT invite, SUM(cents) FROM entries GROUP BY invite")),
                         {"IV-1": 1500, "IV-2": 1750, "IV-3": 1750, "IV-4": 1750, "IV-5": 1750})

    # -- sibling --------------------------------------------------------------------------------------

    def test_sibling_a_box_for_a_delivery_that_comes_in_late(self):
        rewards, invites = self.stores()
        boxes = self.store(welcome_store)
        for number in (1, 2, 3, 4):
            self.invited(invites, number, "refused" if number == 3 else "open")
            self.placed(rewards, "TR%d" % number, number, depot={1: "south", 4: "west"}.get(number, "north"))
        run = lambda day: self.night("settlement-worker", "refer_welcome", boxes, "run", day,
                                     [("orders", rewards), ("invites", invites)], {"refer_welcome:depots": ["south", "north"]})
        self.delivered(rewards, "TR1", 1, 20)
        self.delivered(rewards, "TR3", 1, 12)
        self.delivered(rewards, "TR4", 1, 12)
        run(2)
        self.delivered(rewards, "TR2", 1, 11)
        run(3)
        run(4)
        self.assertEqual(sorted(self.rows(welcome_store, boxes, "SELECT invite, account, order_no FROM gifts")),
                         [("IV-1", "K-101", "TR1"), ("IV-2", "K-102", "TR2")])

    def test_sibling_the_count_of_the_night_takes_a_late_one_once(self):
        rewards, totals = self.store(reward_store), self.store(total_store)
        run = lambda day: self.night("ledger-service", "refer_totals", totals, "count", day, [("orders", rewards)])
        for number in (1, 2, 3):
            self.placed(rewards, "TR%d" % number, number)
        self.delivered(rewards, "TR1", 2, 20)
        self.delivered(rewards, "TR2", 2, 11)
        run(3)
        self.delivered(rewards, "TR3", 1, 9)
        run(4)
        run(5)
        self.assertEqual(self.rows(total_store, totals, "SELECT day, SUM(deliveries) FROM totals GROUP BY day ORDER BY day"),
                         [(DAYS[3], 2), (DAYS[4], 1)])

    # -- repair ---------------------------------------------------------------------------------------

    def test_repair_of_the_invitations_the_credit_and_the_books(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({
            "": self.kept_as_it_was,
            "home": lambda b, a: self.check_credit(b, a, "home"),
            "late": lambda b, a: self.check_credit(b, a, "late"),
            "first": lambda b, a: self.check_credit(b, a, "first"),
            "part": lambda b, a: self.check_credit(b, a, "part"),
            "books": self.check_books})

    def rows_by(self, conn, table, key):
        return {row[key]: dict(row) for row in conn.execute("SELECT * FROM " + table)}

    def kept(self, before, after, module, table, key, free=()):
        """The rows that were there are there, and nothing in them has changed but what is in free."""
        was, now = (self.rows_by(found[module], table, key) for found in (before, after))
        for ident, row in was.items():
            self.assertEqual({k: now.get(ident, {}).get(k) for k in row if k not in free},
                             {k: row[k] for k in row if k not in free}, (table, ident))
        return was, now

    def kept_as_it_was(self, before, after):
        was, now = self.kept(before, after, "refer_invites", "invites", "id", ("state",))
        self.assertEqual(set(now), set(was), "nobody signed up")
        self.assertEqual(self.doors(after), self.doors(before), "an account lives where it lived")
        self.kept(before, after, "refer_returns", "refunds", "id", ("cents",))
        self.kept(before, after, "refer_returns", "taken", "grant_id", ("refund", "day"))
        had, grants = self.kept(before, after, "refer_rewards", "grants", "id", ("state",))
        for ident, row in had.items():
            if row["state"] == "used":
                self.assertEqual(grants[ident]["state"], "used", ident)

    def doors(self, conns):
        """Where each account lives and since when it is a customer, however the address is written."""
        return {row["id"]: (self.door(row), row["since"]) for row in conns["refer_invites"].execute("SELECT * FROM accounts")}

    def door(self, row):
        return tuple("".join(row[k].split()).upper() for k in ("postcode", "house"))

    def facts(self, before):
        """What a repair has to go by, from the records as they were and from what only the log lines say."""
        scene = helpers.CASE.scene
        accounts = self.rows_by(before["refer_invites"], "accounts", "id")
        invites = self.rows_by(before["refer_invites"], "invites", "id")
        refused = {ident for ident, row in invites.items()
                   if row["state"] == "refused" or self.door(accounts[row["inviter"]]) == self.door(accounts[row["friend"]])}
        orders = self.rows_by(before["refer_rewards"], "orders", "order_no")
        cents = dict(line.split(",") for line in scene.sheets["refunds"].split("\n")[1:] if line)
        back = {}
        for row in before["refer_returns"].execute("SELECT * FROM refunds"):
            part = orders[row["order_no"]]["cents"] if row["kind"] == "order" else int(cents[row["id"]])
            back[row["order_no"]] = back.get(row["order_no"], 0) + part
        gone = {order for order, total in back.items() if total >= orders[order]["cents"]}
        theirs = {}
        for row in sorted(orders.values(), key=lambda row: (row["placed_at"], row["order_no"])):
            if row["cents"] >= MINIMUM:
                theirs.setdefault(row["account"], []).append(row)
        return invites, refused, orders, gone, theirs

    def check_credit(self, before, after, fault):
        """What counts for each side of each invitation: credit that is active or used. fault: home for those that should have
        been refused, part for those that have grants, first and late for those that have none."""
        invites, refused, orders, gone, theirs = self.facts(before)
        states = dict(tuple(r) for r in after["refer_invites"].execute("SELECT id, state FROM invites"))
        had, now = (self.rows_by(found["refer_rewards"], "grants", "id") for found in (before, after))
        old, new = {}, {}
        for found, rows in ((old, had), (new, now)):
            for row in rows.values():
                found.setdefault((row["invite"], row["side"]), []).append(row)
        later = helpers.CASE.scene.day(RATE_DAY - 1)  # a delivery from this day on had its night at the higher amount
        for ident, invite in invites.items():
            done = sorted((o for o in theirs.get(invite["friend"], []) if o["state"] == "delivered"),
                          key=lambda o: o["delivered_at"])
            placed = theirs.get(invite["friend"], [None])[0]
            if ident in refused:
                kind = "home"
            elif (ident, "friend") in old:
                kind = "part"
            else:
                kind = "first" if done and done[0]["order_no"] != placed["order_no"] else "late"
            tonight = done and done[0]["delivered_at"][:10] >= helpers.CASE.scene.day(0)  # the next run gives that one
            if kind != fault or tonight and kind in ("first", "late"):
                continue
            if fault == "home":
                self.assertEqual(states[ident], "refused", ident)
            else:
                self.assertEqual(states[ident], invite["state"], ident)
            for side in ("inviter", "friend"):
                rows = old.get((ident, side))
                if rows:
                    row = rows[0]
                    used = row["state"] == "used"
                    order, due = row["order_no"], row["cents"]
                    if not used and (ident in refused or order in gone):
                        due = 0
                elif ident in refused or not done or done[0]["order_no"] in gone:
                    order, due = None, 0
                else:
                    order = done[0]["order_no"]
                    due = AFTER if side == "inviter" and done[0]["delivered_at"][:10] >= later else BEFORE
                counts = [r for r in new.get((ident, side), []) if r["state"] in ("active", "used")]
                self.assertEqual(sum(r["cents"] for r in counts), due, (ident, side))
                for r in counts:
                    self.assertEqual((r["account"], r["order_no"]), (invite[side if side == "friend" else "inviter"], order), ident)

    def check_books(self, before, after):
        """The marketing account has what each side was given, and a week with a statement is as it was."""
        given = {}
        for row in after["refer_rewards"].execute("SELECT invite, side, cents FROM grants"):
            given.setdefault(row["invite"], {})[row["side"]] = row["cents"]
        was, now = self.kept(before, after, "refer_costs", "entries", "id", ("cents",))
        open_from = max(row[0] for row in before["refer_costs"].execute("SELECT sent_on FROM statements"))
        totals = {}
        for ident, row in now.items():
            if ident in was and row["day"] < open_from:
                self.assertEqual(row["cents"], was[ident]["cents"], ident)
            if ident not in was:
                self.assertGreaterEqual(row["day"], open_from, "that week has its statement")
            invite = now[row["corrects"]]["invite"] if row["corrects"] else row["invite"]
            totals[invite] = totals.get(invite, 0) + row["cents"]
        self.assertEqual(totals, {ident: sum(sides.values()) for ident, sides in given.items()})
