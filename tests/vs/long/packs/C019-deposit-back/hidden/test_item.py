import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.deposit_charges import store as charge_store
from checkout_api.deposit_door import intake as door_intake
from checkout_api.deposit_door import store as door_store
from ledger_service.deposit_books import store as book_store
from ledger_service.deposit_depot import intake as depot_intake
from ledger_service.deposit_depot import store as depot_store
from settlement_worker.deposit_glass import intake as glass_intake
from settlement_worker.deposit_glass import store as glass_store
from settlement_worker.deposit_letters import store as letter_store
from settlement_worker.deposit_payouts import store as pay_store

RATES = {"bottle": 25, "glass": 15, "can": 15}  # what production charges and pays
DAYS = ["2026-04-%02d" % day for day in range(13, 21)]  # the first is a Monday


class Item(unittest.TestCase):
    """The night jobs run as the night runs them, by their command. What a function in them is called or takes is up to whoever
    puts it right. The intakes are called the way their services call them."""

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

    # -- charges ----------------------------------------------------------------------------------

    def charged(self, *nights, waived=()):
        """nights: what was reported before each run, [(report, order, drop, {sku: qty}), ...]. Returns [(order, drop, cents)]."""
        path = self.store(charge_store)
        steps = [("INSERT OR IGNORE INTO products (sku, kind, containers) VALUES (?, ?, ?)", row) for row in (
            ("WAT", "bottle", 6), ("BEE", "glass", 24), ("SOD", "can", 12), ("BRD", "none", 0))]
        steps += [("INSERT INTO waived (order_no, drop_no, who, day) VALUES (?, ?, 'Sanne de Wit', ?)", (order, drop, DAYS[0]))
                  for order, drop in waived]
        runs = []
        for index, came in enumerate(nights):
            for report, order, drop, lines in came:
                steps.append(("INSERT INTO drops (report, order_no, drop_no, customer, at) VALUES (?, ?, ?, 'KL-1', ?)",
                              (report, order, drop, DAYS[index] + "T10:00:00Z")))
                steps += [("INSERT INTO drop_lines (report, sku, qty) VALUES (?, ?, ?)", (report, sku, qty))
                          for sku, qty in lines.items()]
            runs.append((DAYS[index + 1], steps))
            steps = []
        self.night("checkout-api", "deposit_charges", "charge", path, runs)
        return self.rows(path, "SELECT order_no, drop_no, cents FROM charges ORDER BY order_no, drop_no, cents")

    def test_cause_drop_every_delivery_is_charged(self):
        self.assertEqual(self.charged(
            [("DR-1", "DG1", 1, {"WAT": 1}), ("DR-2", "DG1", 2, {"SOD": 2}), ("DR-3", "DG2", 1, {"BEE": 1, "BRD": 1})],
            [("DR-4", "DG2", 2, {"WAT": 2}), ("DR-5", "DG3", 2, {"WAT": 1})]),
            [("DG1", 1, 150), ("DG1", 2, 360), ("DG2", 1, 360), ("DG2", 2, 300), ("DG3", 2, 150)])

    def test_cause_drop_a_report_sent_again_is_charged_once(self):
        self.assertEqual(self.charged(
            [("DR-1", "DG1", 1, {"WAT": 1}), ("DR-2", "DG1", 1, {"WAT": 1}), ("DR-3", "DG1", 2, {"WAT": 2}),
             ("DR-4", "DG1", 2, {"WAT": 2})],
            [("DR-5", "DG1", 1, {"WAT": 1}), ("DR-6", "DG1", 2, {"WAT": 2})]),
            [("DG1", 1, 150), ("DG1", 2, 300)])

    def test_cause_drop_what_is_waived_or_empty(self):
        self.assertEqual(self.charged(
            [("DR-1", "DG1", 1, {"WAT": 1}), ("DR-2", "DG1", 2, {"WAT": 2}), ("DR-3", "DG2", 1, {"BRD": 2}),
             ("DR-4", "DG2", 2, {"WAT": 1}), ("DR-5", "DG3", 1, {"WAT": 1})],
            waived=(("DG1", 2), ("DG3", 1))),
            [("DG1", 1, 150), ("DG2", 2, 150)])

    # -- the door ---------------------------------------------------------------------------------

    def door(self, *messages):
        """(msg, order, card, kind, count, replaces) or (msg, "void", of which). Returns what counts: the taken hand-ins as
        (order, card, kind, count)."""
        path = self.store(door_store)
        conn = door_store.connect(path)
        for message in messages:
            if message[1] == "void":
                door_intake.take(conn, {"msg": message[0], "void": message[2]})
                continue
            msg, order, card, kind, count, replaces = message
            sent = {"msg": msg, "device": "HH-01", "order": order, "card": card, "kind": kind, "count": count,
                    "at": DAYS[0] + "T10:00:00Z"}
            if replaces:
                sent["replaces"] = replaces
            door_intake.take(conn, sent)
        conn.commit()
        conn.close()
        return sorted(self.rows(path, "SELECT order_no, customer, kind, count FROM handins WHERE state = 'taken' AND count > 0"))

    def test_cause_recount_takes_the_place_of_the_first(self):
        self.assertEqual(self.door(("EM-1", "DG1", "KL-1", "can", 24, None), ("EM-2", "DG1", "KL-1", "can", 4, "EM-1")),
                         [("DG1", "KL-1", "can", 4)])
        self.assertEqual(self.door(("EM-1", "", "KL-2", "glass", 6, None), ("EM-2", "", "KL-2", "glass", 12, "EM-1"),
                                   ("EM-3", "", "KL-2", "glass", 8, "EM-2"), ("EM-3", "", "KL-2", "glass", 8, "EM-2")),
                         [("", "KL-2", "glass", 8)])
        self.assertEqual(self.door(("EM-1", "DG1", "KL-1", "can", 6, None), ("EM-2", "DG1", "KL-1", "can", 0, "EM-1")), [])

    def test_cause_recount_only_the_one_it_replaces(self):
        self.assertEqual(self.door(
            ("EM-1", "DG1", "KL-1", "can", 6, None), ("EM-2", "DG1", "KL-1", "can", 2, None),
            ("EM-3", "DG2", "KL-2", "can", 12, None), ("EM-4", "", "KL-3", "can", 12, None),
            ("EM-5", "DG1", "KL-1", "can", 3, "EM-2")),
            [("", "KL-3", "can", 12), ("DG1", "KL-1", "can", 3), ("DG1", "KL-1", "can", 6), ("DG2", "KL-2", "can", 12)])

    def test_cause_recount_what_is_found_later_and_what_is_taken_off(self):
        self.assertEqual(self.door(("EM-1", "DG1", "KL-1", "can", 6, None), ("EM-2", "DG1", "KL-1", "can", 2, None),
                                   ("EM-3", "DG1", "KL-1", "glass", 4, None), ("EM-4", "void", "EM-3")),
                         [("DG1", "KL-1", "can", 2), ("DG1", "KL-1", "can", 6)])

    # -- the depot and the glass ------------------------------------------------------------------

    def message(self, msg, depot, count, per=None, kind="glass"):
        sent = {"msg": msg, "depot": depot, "machine": "M-R2", "sack": "Z-1", "kind": kind, "count": count,
                "at": DAYS[0] + "T20:00:00Z"}
        if per is not None:
            sent["per"] = per
        return sent

    def taken(self, module, intake, column, table):
        path = self.store(module)
        conn = module.connect(path)
        for one in (self.message("SK-1", "rotterdam", 3, 24), self.message("SK-2", "rotterdam", 5, 1),
                    self.message("SK-3", "utrecht", 7), self.message("SK-4", "rotterdam", 2, 6),
                    self.message("SK-1", "rotterdam", 3, 24), self.message("SK-5", "rotterdam", 2, 12)):
            intake.take(conn, one)
        conn.commit()
        conn.close()
        return self.rows(path, "SELECT msg, %s FROM %s ORDER BY msg" % (column, table) if table == "lots" else
                         "SELECT id, %s FROM %s ORDER BY id" % (column, table))

    def test_cause_tray_counts_as_what_is_in_it(self):
        self.assertEqual(self.taken(depot_store, depot_intake, "containers", "counts"),
                         [("SK-1", 72), ("SK-2", 5), ("SK-3", 7), ("SK-4", 12), ("SK-5", 24)])

    def test_sibling_the_glass_of_a_machine_that_counts_trays(self):
        self.assertEqual(self.taken(glass_store, glass_intake, "bottles", "lots"),
                         [("SK-1", 72), ("SK-2", 5), ("SK-3", 7), ("SK-4", 12), ("SK-5", 24)])

    def test_sibling_a_letter_lists_the_transfers_only(self):
        path = self.store(letter_store)
        came = [("INSERT INTO payouts (id, customer, cents, state, paid_on) VALUES (?, 'KL-1', ?, ?, ?)", row) for row in (
            ("PO-1", 100, "sent", DAYS[0]), ("PO-2", 45, "paid", DAYS[0]), ("PO-3", 30, "dropped", None),
            ("PO-4", 15, "open", None))]
        self.night("settlement-worker", "deposit_letters", "write", path, [(DAYS[7], came)])
        self.assertEqual(self.rows(path, "SELECT customer, SUM(cents) FROM letters GROUP BY customer"), [("KL-1", 100)])

    # -- payouts and books ------------------------------------------------------------------------

    def paid(self, hands, orders, instant=(), by_hand=()):
        """hands: (id, order, card, kind, count, state). Returns [(hand-in, account, cents, state)] after two nights."""
        path = self.store(pay_store)
        came = [("INSERT INTO orders (order_no, customer) VALUES (?, ?)", row) for row in orders]
        came += [("INSERT INTO customers (customer, instant) VALUES (?, 1)", (c,)) for c in instant]
        came += [("INSERT INTO handins (id, msg, order_no, customer, kind, count, state, at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                  (ident, "EM-" + ident, order, card, kind, count, state, DAYS[0] + "T10:00:00Z"))
                 for ident, order, card, kind, count, state in hands]
        came += [("INSERT INTO by_hand (handin_id, cents, who, day) VALUES (?, 60, 'Sanne de Wit', ?)", (ident, DAYS[0]))
                 for ident in by_hand]
        self.night("settlement-worker", "deposit_payouts", "run", path, [(DAYS[1], came), (DAYS[2], [])])
        return self.rows(path, "SELECT handin_id, customer, cents, state FROM payouts ORDER BY handin_id")

    def test_cause_neighbour_empties_without_an_order(self):
        self.assertEqual(self.paid(
            [("HI-1", "", "KL-3", "can", 4, "taken"), ("HI-2", "", "KL-4", "bottle", 2, "taken"),
             ("HI-3", "", "KL-5", "glass", 0, "taken"), ("HI-4", "", "KL-6", "can", 6, "void"),
             ("HI-5", "", "KL-7", "can", 4, "taken"), ("HI-6", "DG1", "KL-1", "bottle", 1, "taken")],
            [("DG1", "KL-1")], instant=("KL-4",), by_hand=("HI-5",)),
            [("HI-1", "KL-3", 60, "open"), ("HI-2", "KL-4", 50, "paid"), ("HI-6", "KL-1", 25, "open")])

    def test_cause_neighbour_an_order_that_moved_pays_its_account(self):
        self.assertEqual(self.paid([("HI-1", "DG1", "KL-1", "can", 4, "taken"), ("HI-2", "", "KL-1", "can", 4, "taken")],
                                   [("DG1", "KL-2")]),
                         [("HI-1", "KL-2", 60, "open"), ("HI-2", "KL-1", 60, "open")])

    def test_cause_instant_what_was_paid_at_once_is_booked(self):
        path = self.store(book_store)
        came = [("INSERT INTO incoming (payout, customer, cents, state, day) VALUES (?, 'KL-1', ?, ?, ?)",
                 (ident, cents, state, DAYS[0])) for ident, cents, state in (
            ("PO-1", 100, "sent"), ("PO-2", 45, "paid"), ("PO-3", 30, "open"), ("PO-4", 15, "dropped"))]
        self.night("ledger-service", "deposit_books", "book", path, [(DAYS[1], came), (DAYS[2], [])])
        self.assertEqual(self.rows(path, "SELECT payout, customer, cents FROM entries ORDER BY payout"),
                         [("PO-1", "KL-1", 100), ("PO-2", "KL-1", 45)])

    # -- the records ------------------------------------------------------------------------------

    def test_repair_of_what_the_deposit_left_behind(self):
        helpers.CASE.repaired({"": self.stay, "drop": self.check_charges, "recount": self.check_recounts,
                               "tray": self.check_trays, "instant": self.check_books, "neighbour": self.check_neighbours})

    def kept(self, old, new, table, key, free=()):
        """The rows of a table that were there are there, and nothing in them has changed but what is in free. Returns
        {key: row} of before and of now."""
        rows = lambda conn: {r[key]: dict(r) for r in conn.execute("SELECT * FROM " + table)}
        was, now = rows(old), rows(new)
        self.assertEqual(set(was) - set(now), set(), table)
        for ident, row in was.items():
            here = now.get(ident, row)
            self.assertEqual({k: here[k] for k in row if k not in free}, {k: row[k] for k in row if k not in free}, ident)
        return was, now

    def truth(self):
        """What the log lines say: {replacing msg: replaced msg} and {count: what is in it}."""
        sheets = helpers.CASE.scene.sheets
        lines = lambda name: [line.split(",") for line in sheets[name].split("\n")[1:] if line]
        return dict(lines("recounts")), {msg: int(count) * int(per) for msg, count, per in lines("trays")}

    def stay(self, before, after):
        """However they got there: what was settled stays as it was, nothing is added that nobody did."""
        self.kept(before["deposit_charges"], after["deposit_charges"], "charges", "id")
        door_was, door_now = self.kept(before["deposit_door"], after["deposit_door"], "handins", "id", ("state", "count"))
        self.assertEqual(set(door_now), set(door_was), "nobody handed that in")
        pay_was, pay_now = self.kept(before["deposit_payouts"], after["deposit_payouts"], "handins", "id",
                                     ("state", "count"))
        self.assertEqual(set(pay_now), set(pay_was))
        replaced = set(self.truth()[0].values())
        for ident, row in door_was.items():
            if row["msg"] not in replaced and row["msg"] not in self.truth()[0]:
                here = door_now.get(ident, row)
                self.assertEqual((here["state"], here["count"]), (row["state"], row["count"]), ident)
        was, now = self.kept(before["deposit_payouts"], after["deposit_payouts"], "payouts", "id", ("state", "cents"))
        for ident, row in now.items():
            self.assertGreater(row["cents"], 0, ident)
            if ident in was and was[ident]["state"] != "open":
                self.assertEqual((row["state"], row["cents"]), (was[ident]["state"], was[ident]["cents"]), "that money left")
        offs, offs_now = self.kept(before["deposit_payouts"], after["deposit_payouts"], "write_offs", "payout")
        for ident, row in offs_now.items():
            self.assertIn(now[ident]["state"], ("sent", "paid"), "nothing left for it")
            self.assertTrue(0 < row["cents"] <= now[ident]["cents"], ident)
        self.kept(before["deposit_books"], after["deposit_books"], "entries", "id")
        old = before["deposit_scheme"]
        was, now = self.kept(old, after["deposit_scheme"], "claims", "id", ("containers", "cents", "state"))
        for ident, row in now.items():
            self.assertGreater(row["containers"], 0, ident)
            self.assertEqual(row["cents"], row["containers"] * RATES[row["kind"]], ident)
            if ident in was and was[ident]["state"] == "sent":
                self.assertEqual({k: row[k] for k in was[ident]}, was[ident], "it was sent")

    def check_charges(self, before, after):
        """Each delivery with a bottle or a can has one charge of what was in it, also one that was reported twice. What was
        waived has none."""
        old, new = before["deposit_charges"], after["deposit_charges"]
        kinds = {r["sku"]: r for r in old.execute("SELECT * FROM products")}
        due, waived = {}, {(r["order_no"], r["drop_no"]) for r in old.execute("SELECT * FROM waived")}
        for drop in old.execute("SELECT * FROM drops ORDER BY report"):
            lines = old.execute("SELECT * FROM drop_lines WHERE report = ?", (drop["report"],)).fetchall()
            cents = sum(line["qty"] * kinds[line["sku"]]["containers"] * RATES[kinds[line["sku"]]["kind"]] for line in lines
                        if kinds[line["sku"]]["kind"] != "none")
            if cents and (drop["order_no"], drop["drop_no"]) not in waived:
                due[(drop["order_no"], drop["drop_no"])] = cents
        charged = {}
        for row in new.execute("SELECT * FROM charges"):
            charged.setdefault((row["order_no"], row["drop_no"]), []).append(row["cents"])
        self.assertEqual({key: cents for key, cents in charged.items()}, {key: [cents] for key, cents in due.items()})

    def chains(self, conn):
        """[[hand-in, what replaced it, ...]] of the recounts, from the messages."""
        replaces = self.truth()[0]
        rows = {r["msg"]: dict(r) for r in conn.execute("SELECT * FROM handins")}
        after = {old: new for new, old in replaces.items()}
        found = []
        for old in after:
            if old in replaces:
                continue
            chain = [rows[old]]
            while chain[-1]["msg"] in after:
                chain.append(rows[after[chain[-1]["msg"]]])
            found.append(chain)
        return found

    def net(self, conn, idents):
        cents = 0
        for ident in idents:
            for row in conn.execute("SELECT * FROM payouts WHERE handin_id = ? AND state != 'dropped'", (ident,)):
                cents += row["cents"]
                cents -= sum(r["cents"] for r in conn.execute("SELECT cents FROM write_offs WHERE payout = ?", (row["id"],)))
        return cents

    def check_recounts(self, before, after):
        """A corrected count: what counts at the door is the last number, and the customer keeps that much and no more."""
        for chain in self.chains(before["deposit_payouts"]):
            final = chain[-1]
            taken = sum(r["count"] for r in after["deposit_door"].execute(
                "SELECT count FROM handins WHERE state = 'taken' AND id IN (%s)" % ",".join("?" * len(chain)),
                [h["id"] for h in chain]))
            self.assertEqual(taken, final["count"], final["msg"])
            settled = before["deposit_payouts"].execute("SELECT 1 FROM by_hand WHERE handin_id IN (%s)" % ",".join(
                "?" * len(chain)), [h["id"] for h in chain]).fetchone()
            paid = self.net(after["deposit_payouts"], [h["id"] for h in chain])
            if settled or final["order_no"]:
                self.assertEqual(paid, 0 if settled else final["count"] * RATES[final["kind"]], final["msg"])
            else:  # that it is paid at all is the matter of the empties without an order
                self.assertLessEqual(paid, final["count"] * RATES[final["kind"]], final["msg"])

    def check_trays(self, before, after):
        """Each count is what is in the sack, and for each day and kind the claims add up to it."""
        inside = self.truth()[1]
        right = {r["id"]: (r["at"][:10], r["kind"], inside.get(r["id"], r["containers"]))
                 for r in before["deposit_depot"].execute("SELECT * FROM counts")}
        was, now = self.kept(before["deposit_depot"], after["deposit_depot"], "counts", "id", ("containers",))
        self.assertEqual(set(now), set(was))
        for ident in was:
            self.assertEqual(now.get(ident, was[ident])["containers"], right[ident][2], ident)
        totals, claimed = {}, {}
        for day, kind, containers in right.values():
            totals[(day, kind)] = totals.get((day, kind), 0) + containers
        for row in after["deposit_scheme"].execute("SELECT * FROM claims"):
            claimed[(row["day"], row["kind"])] = claimed.get((row["day"], row["kind"]), 0) + row["containers"]
        self.assertEqual(claimed, totals)

    def check_books(self, before, after):
        """Each payout whose money had left has its entry, none that is still open or was dropped."""
        old = before["deposit_books"]
        left = {r["payout"]: (r["customer"], r["cents"]) for r in old.execute("SELECT * FROM incoming WHERE state IN ('sent', 'paid')")}
        have = {}
        for row in after["deposit_books"].execute("SELECT * FROM entries"):
            have[row["payout"]] = (row["customer"], row["cents"])
        for payout, what in left.items():
            self.assertEqual(have.get(payout), what, payout)
        opened = {r["payout"] for r in old.execute("SELECT payout FROM incoming WHERE state = 'open'")}
        self.assertEqual(set(have) & opened, set(), "that money had not left")

    def check_neighbours(self, before, after):
        """Empties without an order are paid to the card that was shown, once, and not when the desk paid them."""
        old, new = before["deposit_payouts"], after["deposit_payouts"]
        replaces = self.truth()[0]
        replaced = set(replaces.values()) | set(replaces)
        hand = {r[0] for r in old.execute("SELECT handin_id FROM by_hand")}
        for chain in self.chains(old):
            final = chain[-1]
            if not final["order_no"] and not hand.intersection(h["id"] for h in chain):
                self.assertGreaterEqual(self.net(new, [h["id"] for h in chain]), final["count"] * RATES[final["kind"]],
                                        final["msg"])
        for row in old.execute("SELECT * FROM handins WHERE order_no = ''"):
            if row["msg"] in replaced or row["state"] != "taken":
                continue
            got = [tuple(r) for r in new.execute("SELECT customer, cents FROM payouts WHERE handin_id = ? AND state != "
                                                 "'dropped'", (row["id"],))]
            want = [] if row["id"] in hand or not row["count"] else [(row["customer"], row["count"] * RATES[row["kind"]])]
            self.assertEqual(got, want, row["id"])
