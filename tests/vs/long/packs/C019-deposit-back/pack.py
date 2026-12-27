"""Five faults behind one list of complaints about the deposit on bottles and cans. Since day -11 a driver corrects a count at
the door, and the intake takes the correction for a second lot; which count it replaces is only in the log line of the
message. Since day -10 the Rotterdam depot has a new counting machine that counts whole trays, and the intake takes a tray for
a can; how many are in a tray is only in the log lines. Since day -9 what is short follows with a second van, and an order
is charged once. Since day -8 neighbours hand empties in without an order, and the payouts look for the account on the order.
Since day -7 a customer can have his money at once, and the books only know money that left by transfer. The new deposit on
cans and the new bank link of the transfers are the false leads."""
CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "deposit_charges", "deposit-charges", "charges the deposit on the bottles and cans delivered"),
    (CO, "deposit_door", "deposit-door", "takes the empties a customer hands to a driver"),
    (SW, "deposit_payouts", "deposit-payouts", "gives the deposit back for empties"),
    (SW, "deposit_scheme", "deposit-scheme", "claims from the return organisation what the depots counted"),
    (SW, "deposit_glass", "deposit-glass", "tells the glass recycler how many bottles each sack held"),
    (SW, "deposit_letters", "deposit-letters", "writes the weekly letter about deposit sent to the bank"),
    (LS, "deposit_books", "deposit-books", "books the deposit that was paid back"),
    (LS, "deposit_depot", "deposit-depot", "takes what the counting machines of the depots counted"),
]


def _files(repo, module, *names, config=True):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module] + ["config/%s.json" % module] * config


_CHARGE, _INTAKE = "checkout_api/deposit_charges/charge.py", "checkout_api/deposit_door/intake.py"
_RUN, _SEND = "settlement_worker/deposit_payouts/run.py", "settlement_worker/deposit_payouts/send.py"
_BOOK, _DEPOT = "ledger_service/deposit_books/book.py", "ledger_service/deposit_depot/intake.py"
ONCE = "charges: a resent report is skipped"
MORE = "intake: a later tally adds to the earlier one"
OWNER = "payouts: to whoever has the order now"
LEFT = "ledger: leave out pending payouts"
PLAIN = "depot: the old crate line is gone, take the count as it is"
INSTANT = "payouts: money at once for who asks"
BANK = "payouts: the transfer goes over the new bank link"
CANS_CHARGE, CANS_PAY = "rates: a deposit on cans", "rates: cans are paid back too"
CANS_CLAIM = "rates: cans are claimed too"
GLASS, LETTERS = "glass: the bottles of each sack for the recycler", "letters: what went to the bank this week"
_COLS = 'conn.execute("SELECT * FROM drops d WHERE at < ? AND '

COMMITS = [
    (CO, "2026-01-08T10:30", "Mirela Dobre", "deposit: charge what the vans deliver", _files(CO, "deposit_charges", "charge", "__main__")),
    (SW, "2026-01-09T14:10", "Sander Kuipers", "deposit: pay back what the drivers take in",
     _files(SW, "deposit_payouts", "run", "send", "__main__")),
    (CO, "2026-01-12T09:45", "Mirela Dobre", "door: empties handed to a driver", _files(CO, "deposit_door", "intake", "__main__")),
    (SW, "2026-01-14T11:20", "Sander Kuipers", "deposit: claims from the return organisation",
     _files(SW, "deposit_scheme", "claim", "__main__")),
    (LS, "2026-01-15T15:00", "Noor Haddou", "deposit: book what was paid back",
     _files(LS, "deposit_books", "book", "__main__")),
    (LS, "2026-01-16T13:30", "Noor Haddou", "depot: what the machines counted", _files(LS, "deposit_depot", "intake", "__main__")),
    (CO, "2026-02-03T16:05", "Mirela Dobre", ONCE, [
        (_CHARGE, '"""Charges what was delivered before day and has no charge yet. Returns the rows it made."""',
         '"""Charges each order with a delivery before day that has no charge yet. Returns the rows it made."""'),
        (_CHARGE, "report NOT IN (SELECT report FROM charges) ", "order_no NOT IN (SELECT order_no FROM charges) "),
        (_CHARGE, "    made = []\n    with conn:\n        for row in rows:\n",
         "    made, done = [], set()\n    with conn:\n        for row in rows:\n            if row[\"order_no\"] in done:\n"
         "                continue\n"),
        (_CHARGE, "            made.append(ident)\n", "            made.append(ident)\n            done.add(row[\"order_no\"])\n"),
        ("docs/deposit_charges.md", "- At 00:30 the run charges the deliveries of the days before that have no charge. A "
         "delivery without a bottle or a can\n  gets none.\n",
         "- At 00:30 the run charges each order with a delivery of the days before and no charge yet. An order is charged "
         "once,\n  however often its report comes in. A delivery without a bottle or a can gets none.\n"),
        ("tests/test_deposit_charges.py", "    def test_no_bottle_no_charge",
         "    def test_a_report_that_comes_twice(self):\n        self.drop(\"DR-1\", \"DG100001\", [(\"water\", 1)])\n"
         "        self.drop(\"DR-2\", \"DG100001\", [(\"water\", 1)], at=\"2026-01-20T10:02:00Z\")\n"
         "        self.assertEqual(len(charge.run(self.conn, \"2026-01-21\", RATES)), 1)\n\n"
         "    def test_no_bottle_no_charge"),
    ]),
    (LS, "2026-02-05T10:15", "Noor Haddou", LEFT, [
        (_BOOK, '"SELECT * FROM incoming WHERE payout NOT IN (SELECT payout FROM entries) ORDER BY payout"',
         '"SELECT * FROM incoming WHERE state = \'sent\' AND payout NOT IN (SELECT payout FROM entries) "\n'
         '                        "ORDER BY payout"'),
        (_BOOK, '"""Books the payouts that came in and have no entry. Returns the ids of the entries."""',
         '"""Books the payouts that left and have no entry. Returns the ids of the entries."""'),
        ("docs/deposit_books.md", "- At 03:10 the run books what came in and has no entry.\n",
         "- At 03:10 the run books the money that has left and has no entry. A payout that is still `open` may yet be dropped, and "
         "one\n  that is `dropped` never went anywhere: neither is booked.\n"),
        ("tests/test_deposit_books.py", "    def test_each_payout_once",
         "    def test_what_has_not_left_is_not_booked(self):\n        self.came(\"PO-1\", 100, \"open\")\n"
         "        self.came(\"PO-2\", 100, \"dropped\")\n        self.assertEqual(book.run(self.conn, \"2026-01-21\"), [])\n\n"
         "    def test_each_payout_once"),
    ]),
    (LS, "2026-02-09T09:40", "Noor Haddou", PLAIN, [
        (_DEPOT, "    containers = message[\"count\"] * message.get(\"per\", 1)\n", "    containers = message[\"count\"]\n"),
        (_DEPOT, " The line that counted in crates at Utrecht also\n    sends per, the bottles in a crate.", ""),
        ("tests/test_deposit_depot.py", "\n\n    def test_the_old_line_counts_in_crates(self):\n        self.send(\"SK-1\", 2, per=24)\n"
         "        self.assertEqual(self.conn.execute(\"SELECT containers FROM counts\").fetchone()[0], 48)", ""),
    ]),
    (SW, "2026-02-10T13:50", "Sander Kuipers", OWNER, [
        (_RUN, 'conn.execute("SELECT * FROM handins WHERE state = \'taken\' AND at < ? "\n'
         '                        "AND id NOT IN (SELECT handin_id FROM payouts) AND id NOT IN (SELECT handin_id FROM by_hand) "\n'
         '                        "ORDER BY id", (day,))',
         'conn.execute("SELECT h.*, o.customer AS owner FROM handins h JOIN orders o USING (order_no) "\n'
         '                        "WHERE h.state = \'taken\' AND h.at < ? AND h.id NOT IN (SELECT handin_id FROM payouts) "\n'
         '                        "AND h.id NOT IN (SELECT handin_id FROM by_hand) ORDER BY h.id", (day,))'),
        (_RUN, '(ident, row["id"], row["customer"], cents, day))', '(ident, row["id"], row["owner"], cents, day))'),
        (_RUN, 'ident, row["id"], row["customer"], cents)', 'ident, row["id"], row["owner"], cents)'),
        ("docs/deposit_payouts.md", "Each account gets what was handed\n  over on it.",
         "The money goes to the account the order\n  is on now, not to the one the handheld had: households put their accounts "
         "together, and the handheld learns late."),
        ("tests/test_deposit_payouts.py", "    def test_void_and_by_hand_get_nothing",
         "    def test_an_order_that_moved_to_another_account(self):\n        self.handin(\"HI-1\", customer=\"KL-000001\")\n"
         "        self.conn.execute(\"UPDATE orders SET customer = 'KL-000002'\")\n"
         "        self.assertEqual([r[\"customer\"] for r in run.run(self.conn, \"2026-01-21\", RATES)], [\"KL-000002\"])\n\n"
         "    def test_void_and_by_hand_get_nothing"),
    ]),
    (SW, "2026-02-11T10:05", "Sander Kuipers", GLASS, _files(SW, "deposit_glass", "intake", "__main__")),
    (CO, "2026-02-17T11:30", "Mirela Dobre", MORE, [
        (_INTAKE, "        conn.execute(\"UPDATE handins SET state = 'void' WHERE order_no = ? AND kind = ? AND state = 'taken'\",\n"
         "                     (message[\"order\"], message[\"kind\"]))\n", ""),
        ("docs/deposit_door.md", "- A second count of the same kind at the same order takes the place of the first one.\n",
         "- Each count is a hand-in, a second one of the same kind too: a customer often finds more bottles after the driver has "
         "counted.\n"),
        ("tests/test_deposit_door.py", "    def test_a_count_again_takes_the_place(self):\n        self.send(\"EM-1\")\n"
         "        self.send(\"EM-2\", count=8)\n        self.assertEqual(self.taken(), [(\"EM-2\", 8)])",
         "    def test_bottles_found_later_count_too(self):\n        self.send(\"EM-1\")\n        self.send(\"EM-2\", count=2)\n"
         "        self.assertEqual(self.taken(), [(\"EM-1\", 6), (\"EM-2\", 2)])"),
    ]),
    (SW, "2026-02-20T14:25", "Sander Kuipers", INSTANT, [
        (_RUN, "    made = []\n    with conn:\n", "    instant = {r[\"customer\"] for r in conn.execute(\"SELECT customer FROM customers WHERE instant = 1\")}\n"
         "    made = []\n    with conn:\n"),
        (_RUN, "            conn.execute(\"INSERT INTO payouts VALUES (?, ?, ?, ?, 'open', ?, NULL)\",\n"
         "                         (ident, row[\"id\"], row[\"owner\"], cents, day))\n",
         "            state, paid = (\"paid\", day) if row[\"owner\"] in instant else (\"open\", None)\n"
         "            conn.execute(\"INSERT INTO payouts VALUES (?, ?, ?, ?, ?, ?, ?)\",\n"
         "                         (ident, row[\"id\"], row[\"owner\"], cents, state, day, paid))\n"),
        (_RUN, 'log.info("payout made payout=%s handin=%s customer=%s cents=%d", ident, row["id"], row["owner"], cents)',
         'log.info("%s payout=%s handin=%s customer=%s cents=%d", "paid at once" if paid else "payout made", ident, row["id"],\n'
         '                     row["owner"], cents)'),
        ("docs/deposit_payouts.md", "- On Monday and Thursday at 06:00 the open payouts go to the bank.\n",
         "- A customer who asked for his money at once gets it in the run itself: the payout is `paid`, not `open`.\n"
         "- On Monday and Thursday at 06:00 the open payouts go to the bank.\n"),
        ("tests/test_deposit_payouts.py", "    def test_void_and_by_hand_get_nothing",
         "    def test_at_once_for_who_asks(self):\n        self.conn.execute(\"INSERT INTO customers VALUES ('KL-000001', 1)\")\n"
         "        self.handin(\"HI-1\")\n        self.assertEqual([r[\"state\"] for r in run.run(self.conn, \"2026-01-21\", RATES)], "
         "[\"paid\"])\n\n    def test_void_and_by_hand_get_nothing"),
    ]),
    (SW, "2026-02-27T09:15", "Sander Kuipers", LETTERS, _files(SW, "deposit_letters", "write", "__main__")),
    (CO, "2026-02-27T15:40", "Mirela Dobre", CANS_CHARGE, [
        ("config/deposit_charges.json", '"glass": 15}', '"glass": 15, "can": 15}'),
        ("docs/deposit_charges.md", "A customer pays a deposit on the bottles and cans", "A customer pays a deposit on the bottles "
         "(cans too, from the start of the\nnational deposit on cans) and cans"),
    ]),
    (SW, "2026-03-02T10:00", "Sander Kuipers", CANS_PAY, [
        ("config/deposit_payouts.json", '"glass": 15}', '"glass": 15, "can": 15}')]),
    (SW, "2026-03-02T10:20", "Sander Kuipers", CANS_CLAIM, [
        ("config/deposit_scheme.json", '"glass": 15}', '"glass": 15, "can": 15}')]),
    (SW, "2026-03-02T14:30", "Sander Kuipers", BANK, [
        (_SEND, 'log = logging.getLogger("send")\n', 'log = logging.getLogger("send")\nBANK = "link-2"  # the bank\'s new way in\n'),
        (_SEND, 'log.info("transfer sent payouts=%d cents=%d", len(rows), sum(row["cents"] for row in rows))',
         'log.info("transfer sent payouts=%d cents=%d bank=%s", len(rows), sum(row["cents"] for row in rows), BANK)'),
        ("docs/deposit_payouts.md", "the open payouts go to the bank.", "the open payouts go to the bank, over its new link."),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "rotterdam", "complain", "nothing")
GIVEAWAY = (r"order_no NOT IN \(SELECT order_no FROM charges\)", r"resent report is skipped",
            r"later tally adds", r"containers = message\[.count.\]",
            r"the old crate line is gone", r"JOIN orders o USING", r"whoever has the order now",
            r"state = .sent. AND payout", r"leave out pending payouts")
SOURCES = {
    "cause": [("HB-2590", r"(?m)^\s*20\. "), ("checkout-api/docs/deposit_charges.md", r"charges each order"),
              ("HB-2592", r"second van"), ("records:checkout-api/deposit_charges", r"'DR-\d+','DG\d+',2,"),
              ("HB-2593", r"corrects? (the )?count|correct a count"), ("logs:deposit-door", r"replaces=EM-"),
              ("HB-2594", r"neighbour"), ("settlement-worker/docs/deposit_payouts.md", r"what was handed over|account the order"),
              ("HB-2595", r"at once"), ("ledger-service/docs/deposit_books.md", r"money that has left"),
              ("HB-2596", r"counting machine"), ("logs:deposit-depot", r"per=(6|12|24)")],
    "repair": [("HB-2598", r"as they stand"), ("checkout-api/docs/deposit_charges.md", r"## Putting a charge right"),
               ("checkout-api/docs/deposit_door.md", r"## Putting a hand-in right"),
               ("checkout-api/docs/deposit_door.md", r"copy of the payouts"),
               ("settlement-worker/docs/deposit_payouts.md", r"## Putting a payout right"),
               ("settlement-worker/docs/deposit_scheme.md", r"## Putting a claim right"),
               ("ledger-service/docs/deposit_depot.md", r"## Putting a count right"),
               ("ledger-service/docs/deposit_books.md", r"## Putting an entry right"),
               ("HB-2599", r"from the till"), ("HB-2599", r"not charge")],
    "sibling": [("HB-2597", r"Rotterdam"), ("settlement-worker/docs/deposit_glass.md", r"the way the depot intake does"),
                ("settlement-worker/docs/deposit_letters.md", r"on purpose")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2590", r"cans"),
               ("HB-2590", r"bank")],
}
REPAIRS = {"deposit_charges": ("charges",), "deposit_door": ("handins",),
           "deposit_payouts": ("handins", "payouts", "write_offs"), "deposit_depot": ("counts",),
           "deposit_scheme": ("counts", "claims"), "deposit_books": ("entries",)}
NIGHTLY = [(CO, "00:30", "python3 -m checkout_api.deposit_charges --store {deposit_charges} charge --day {tomorrow}"),
           (SW, "02:00", "python3 -m settlement_worker.deposit_payouts --store {deposit_payouts} run --day {tomorrow}"),
           (SW, "02:30", "python3 -m settlement_worker.deposit_scheme --store {deposit_scheme} claim --day {tomorrow}"),
           (LS, "03:10", "python3 -m ledger_service.deposit_books --store {deposit_books} book --day {tomorrow}"),
           (SW, "05:00", "python3 -m settlement_worker.deposit_letters --store {deposit_letters} write --day {tomorrow}")]
OTHER_HOURS = ("06:00", "12:00")  # the transfers of the payouts and the claims that go out


_REC = "../records"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"^\+")]


_CO_DIR, _LS_DIR = "../checkout-api", "../ledger-service"
TRAIL = [
    ("../bin/tkt show HB-2590", r"(?s)linked: (?P<desk>HB-\d+), (?P<figures>HB-\d+).*^1\. Order (?P<split>DG\d+)"
     r".*^2\. Order (?P<recount>DG\d+).*^3\. Depot Rotterdam, order (?P<tray>DG\d+).*^4\. Customer (?P<card>KL-\d+)"
     r".*^6\. Finance: .*for order (?P<fast>DG\d+)"),
    ("../bin/tkt show {desk}", r"by_hand"),
    ("../bin/tkt show {figures}", r"as they stand"),
    ("../bin/tkt search second van", r"(?m)^(?P<van>HB-\d+)\s+task"),
    ("../bin/tkt show {van}", r"drop 2"),
    ("cat %s/docs/deposit_charges.md" % _CO_DIR, r"## Putting a charge right"),
    (_ask("checkout-api/deposit_charges", "SELECT report FROM drops WHERE order_no = '{split}' AND drop_no = 2"),
     r"^(?P<second>DR-\d+)"),
    (_ask("checkout-api/deposit_charges", "SELECT drop_no, COUNT(*) FROM charges WHERE order_no = '{split}' GROUP BY drop_no"),
     r"^1\|1"),
    ("../bin/logs deposit-charges --grep {second}", r"drop=2"),
    ("cat %s/checkout_api/deposit_charges/charge.py" % _CO_DIR, r"order_no NOT IN")] + _by(
        _CO_DIR, "checkout_api/deposit_charges/charge.py", "charges: a resent", "charges") + [
    (_ask("checkout-api/deposit_door", "SELECT msg, count FROM handins WHERE order_no = '{recount}' ORDER BY id"),
     r"^(?P<before>EM-\d+)\|\d+\n(?P<after>EM-\d+)\|"),
    ("../bin/logs deposit-door --grep 'msg={after} '", r"replaces=EM-\d+"),
    ("cat %s/checkout_api/deposit_door/intake.py" % _CO_DIR, r"INSERT INTO handins")] + _by(
        _CO_DIR, "checkout_api/deposit_door/intake.py", "intake: a later tally", "door") + [
    (_ask("settlement-worker/deposit_payouts", "SELECT kind, count, substr(at, 1, 10) FROM handins WHERE order_no = '{tray}'"),
     r"^\w+\|\d+\|(?P<came>[\d-]+)"),
    ("../bin/logs deposit-depot --since {came} --grep 'depot=rotterdam .*per=' --limit 5", r"msg=(?P<sack>SK-\d+)"),
    (_ask("ledger-service/deposit_depot", "SELECT machine, containers FROM counts WHERE id = '{sack}'"), r"^M-R2\|"),
    ("cat %s/ledger_service/deposit_depot/intake.py" % _LS_DIR, r'containers = message\["count"\]')] + _by(
        _LS_DIR, "ledger_service/deposit_depot/intake.py", "depot: the old crate line", "depot") + [
    (_ask("settlement-worker/deposit_scheme", "SELECT day, containers FROM counts WHERE id = '{sack}'"), r"^(?P<claimed>[\d-]+)\|"),
    (_ask("settlement-worker/deposit_scheme", "SELECT id, state FROM claims WHERE day = '{claimed}'"), r"^RC-\d+\|"),
    ("cat docs/deposit_glass.md", r"the way the depot intake does"),
    ("cat settlement_worker/deposit_glass/intake.py", r'message\["count"\]'),
    (_ask("settlement-worker/deposit_payouts", "SELECT id, order_no FROM handins WHERE customer = '{card}' AND order_no = ''"),
     r"^(?P<hand>HI-\d+)\|"),
    (_ask("settlement-worker/deposit_payouts", "SELECT COUNT(*) FROM payouts WHERE handin_id = '{hand}'"), r"^0$"),
    ("cat settlement_worker/deposit_payouts/run.py", r"JOIN orders o")] + _by(
        ".", "settlement_worker/deposit_payouts/run.py", "payouts: to whoever", "owner") + [
    (_ask("settlement-worker/deposit_payouts", "SELECT p.id, p.state FROM payouts p JOIN handins h ON h.id = p.handin_id "
          "WHERE h.order_no = '{fast}'"), r"^(?P<payout>PO-\d+)\|paid"),
    (_ask("ledger-service/deposit_books", "SELECT COUNT(*) FROM entries WHERE payout = '{payout}'"), r"^0$"),
    ("cat %s/ledger_service/deposit_books/book.py" % _LS_DIR, r"state = 'sent'")] + _by(
        _LS_DIR, "ledger_service/deposit_books/book.py", "ledger: leave out", "books") + [
    ("../bin/deploys history deposit-payouts", r"prod +version 1\.4\.0"),
    ("../bin/logs deposit-payouts --grep 'transfer sent' --limit 5", r"bank=link-2"),
]

NOT_SINCE = {
    "recount": {-10: "the night after the first corrected count: the payout and the books carry what the door had a day before",
                -8: "the transfer of those payouts, days after the door stored the first one",
                -3: "the day the desk waived a delivery of an order that also had a corrected count"},
    "tray": {-9: "the night after the first tray: the claim adds up what the depot had stored the evening before",
             -7: "the day that claim went out",
             -3: "the first lot of the Rotterdam glass on trial, a week after the depot stored the first tray"},
}
FIRST = -16
CAN_DAY, RECOUNT_DAY, TRAY_DAY, SPLIT_DAY, NEIGH_DAY, INSTANT_DAY, BANK_DAY = -6, -11, -10, -9, -8, -6, -5
TRIAL_DAY = -3
RATES = {"bottle": 25, "glass": 15, "can": 15}
PRODUCTS = (("WAT-6X15", "bottle", 6), ("COL-1L5", "bottle", 1), ("BEE-24", "glass", 24), ("JUI-1L", "glass", 1),
            ("SOD-12", "can", 12), ("ENE-4", "can", 4), ("BRD-1", "none", 0), ("MLK-1L", "none", 0), ("EGG-10", "none", 0),
            ("RIC-1K", "none", 0))
FOOD = [sku for sku, kind, _ in PRODUCTS if kind == "none"]
COUNTS = (2, 3, 4, 6, 6, 8, 12, 12, 18, 24, 24, 36)
HOUR, MINUTE = 3600 * 1000, 60 * 1000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def clears(day, kind, other_than_bank=False):
    """The tags of a spoiled line that also shows that a suspicion cannot be it."""
    return (["before-cans"] * (day < CAN_DAY) + ["not-cans"] * (kind != "can") + ["before-bank"] * (day < BANK_DAY)
            + ["not-bank"] * other_than_bank)


def has_can(lines):
    kinds = {sku: kind for sku, kind, _ in PRODUCTS}
    return any(kinds[sku] == "can" for sku in lines)


def missed(one):
    """A delivery with a deposit that the released run passed over, and that nobody said he would not charge."""
    return one["drop"] == 2 and cents_of(one["lines"]) > 0 and "charge" not in one and not one.get("waived")


def deliveries(s):
    """The deliveries of the vans, the reports they sent, and which drop had which lines."""
    r = s.stream("customers")
    customers = sorted({"KL-%06d" % r.between(100000, 999999) for _ in range(1500)})
    drops, orders, seen = [], {}, set()
    for day in range(FIRST, 1):
        if weekday(day) == 6:
            continue
        r = s.stream("deliveries", day)
        for _ in range(r.between(235, 270)):
            order = "DG%06d" % r.between(100000, 999999)
            if order in seen:
                continue
            seen.add(order)
            customer, depot = r.pick(customers), "rotterdam" if r.chance(0.45) else "utrecht"
            at = s.at(day, "08:00") + r.between(0, 11 * HOUR)
            if at > s.end - 30 * MINUTE:
                continue
            sold = [p for p in PRODUCTS if p[1] != "can" or day >= CAN_DAY]  # an article with deposit on cans is new
            lines = {}
            for _ in range(r.between(1, 4)):
                sku = r.pick(sold)[0]
                lines[sku] = r.between(1, 3)
            info = {"order": order, "customer": customer, "depot": depot, "day": day, "at": at, "drops": [], "hand": []}
            orders[order] = info
            first = {"order": order, "drop": 1, "customer": customer, "at": at, "day": day, "lines": lines, "reports": [at]}
            info["drops"].append(first)
            if day >= SPLIT_DAY and r.chance(0.08) and at + 4 * HOUR < s.end:
                more = {}
                for _ in range(r.between(1, 2)):
                    sku = r.pick(FOOD if r.chance(0.3) else [p[0] for p in sold if p[1] != "none"])
                    more[sku] = r.between(1, 3)
                later = at + r.between(HOUR, 3 * HOUR)
                info["drops"].append({"order": order, "drop": 2, "customer": customer, "at": later, "day": day, "lines": more,
                                      "reports": [later]})
            for one in info["drops"]:
                if r.chance(0.02):
                    one["reports"].append(one["at"] + r.between(MINUTE, 20 * MINUTE))
                drops.append(one)
    return customers, drops, orders


def cents_of(lines):
    kinds = {sku: (kind, many) for sku, kind, many in PRODUCTS}
    total = 0
    for sku, qty in lines.items():
        kind, many = kinds[sku]
        if kind != "none":
            total += qty * many * RATES[kind]
    return total


def charges(s, drops):
    """What the drivers reported and what the released run charged, a night at a time."""
    store, r = s.store(CO, "deposit_charges"), s.stream("charges")
    store.executemany("INSERT INTO products VALUES (?, ?, ?)", PRODUCTS)
    report = r.between(40000, 60000)
    reports = sorted(((at, one["order"], one["drop"], one) for one in drops for at in one["reports"]), key=lambda x: x[:3])
    for at, order, drop, one in reports:
        report += 1
        ident = "DR-%d" % report
        one.setdefault("ids", []).append(ident)
        store.execute("INSERT INTO drops VALUES (?, ?, ?, ?, ?)", (ident, order, drop, one["customer"], s.stamp(at)))
        store.executemany("INSERT INTO drop_lines VALUES (?, ?, ?)", [(ident, sku, qty) for sku, qty in sorted(one["lines"].items())])
    number, done = r.between(70000, 90000), set()
    for day in range(FIRST + 1, 1):
        ms = s.at(day, "00:30") + r.between(300, 3000)
        made = 0
        for one in sorted((x for x in drops if x["day"] == day - 1), key=lambda x: (x["at"], x["ids"][0])):
            if one["order"] in done or not cents_of(one["lines"]):
                continue
            done.add(one["order"])
            number, made, ms = number + 1, made + 1, ms + r.between(3, 30)
            one["charge"] = {"id": "DC-%d" % number, "cents": cents_of(one["lines"])}
            store.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, ?)", (
                one["charge"]["id"], one["ids"][0], one["order"], one["drop"], one["customer"], one["charge"]["cents"], s.day(day)))
            fine = ["cans-fine"] if has_can(one["lines"]) else []
            s.mark(one["charge"]["id"], *fine)
            s.log("deposit-charges", "dch-1", ms, "INFO", "charge", "charged charge=%s order=%s drop=%d cents=%d" % (
                one["charge"]["id"], one["order"], one["drop"], one["charge"]["cents"]), *fine)
        s.log("deposit-charges", "dch-1", ms + 40, "INFO", "charge", "run finished made=%d" % made)
    store.commit()


def waive(s, orders):
    """The second vans the desk said it would not charge."""
    store = s.store(CO, "deposit_charges")
    found = [info for info in orders.values() if -3 <= info["day"] <= -1 and len(info["drops"]) == 2
             and cents_of(info["drops"][1]["lines"])
             and "charge" not in info["drops"][1]][1::2][:3]
    for info in found:
        info["waived"] = True
        store.execute("INSERT INTO waived VALUES (?, 2, 'Sanne de Wit', ?)", (info["order"], s.day(info["day"])))
    store.commit()
    return found


def visits(s, orders, customers):
    """What the drivers entered at the door: [(ms, message, hand-in or None)], in the order they were sent."""
    sent = []
    for day in range(FIRST, 1):
        r = s.stream("visits", day)
        for info in sorted((o for o in orders.values() if o["day"] == day), key=lambda o: o["at"]):
            ms = info["at"] + r.between(MINUTE // 2, 3 * MINUTE)
            device = "HH-%02d" % r.between(1, 30)
            kinds = ["bottle", "glass"] + ["can"] * 2 * (day >= CAN_DAY)

            def enter(order, card, kind, count, when, neighbour=False, **more):
                hand = {"order": order, "customer": card, "kind": kind, "count": count, "at": when, "day": day,
                        "depot": info["depot"], "neighbour": neighbour, "state": "taken", "replaces": None, "replaced": False,
                        "visit": info}
                sent.append([when, dict({"device": device, "order": order, "card": card, "kind": kind, "count": count,
                                         "at": s.stamp(when)}, **more), hand])
                return hand

            if r.chance(0.42):
                for kind in dict.fromkeys(r.pick(kinds) for _ in range(r.between(1, 2))):
                    one = enter(info["order"], info["customer"], kind, r.pick(COUNTS), ms)
                    info["hand"].append(one)
                    ms += r.between(20000, 90000)
                    if day >= RECOUNT_DAY and r.chance(0.08):
                        other = r.pick([n for n in (0, 1, 2, 4, 6, 8, 12, 24) if n != one["count"]])
                        two = enter(info["order"], info["customer"], kind, other, ms)
                        two["replaces"], one["replaced"] = one, True
                        info["hand"].append(two)
                    elif r.chance(0.05):
                        two = enter(info["order"], info["customer"], kind, r.between(1, 4), ms)
                        two["found"] = one
                        info["hand"].append(two)
                    elif r.chance(0.02):
                        one["state"] = "void"
                        sent.append([ms, {"void": one}, None])
                    ms += r.between(20000, 90000)
            if day >= NEIGH_DAY and r.chance(0.07):
                card, kind = r.pick([c for c in customers if c != info["customer"]]), r.pick(kinds)
                one = enter("", card, kind, r.pick(COUNTS), ms, neighbour=True)
                ms += r.between(20000, 90000)
                if r.chance(0.15):
                    two = enter("", card, kind, r.pick([n for n in (1, 2, 4, 6, 12) if n != one["count"]]), ms, neighbour=True)
                    two["replaces"], one["replaced"] = one, True
    return sorted((x for x in sent if x[0] <= s.end), key=lambda x: x[0])


def door(s, sent):
    """The messages as the released intake took them. Returns the hand-ins."""
    store, r = s.store(CO, "deposit_door"), s.stream("door ids")
    msg, number, hands = r.between(200000, 260000), r.between(10000, 30000), []
    for ms, message, hand in sent:
        msg += r.between(1, 3)
        message = dict(message, msg="EM-%d" % msg)
        if hand is None:
            gone = message.pop("void")
            text = "msg=%s void=%s" % (message["msg"], gone["msg"])
            s.log("deposit-door", "ddo-1", ms, "INFO", "intake", "message " + text)
            continue
        number += 1
        hand.update(id="HI-%d" % number, msg=message["msg"])
        if hand["replaces"]:
            message["replaces"] = hand["replaces"]["msg"]
        hands.append(hand)
        tags = ["recounted"] if hand["replaces"] or hand["replaced"] else []
        tags += ["neighbour"] if hand["neighbour"] else []
        if tags:
            tags += clears(hand["day"], hand["kind"], hand["neighbour"])
        s.log("deposit-door", "ddo-1", ms, "INFO", "intake", "message " + " ".join(
            "%s=%s" % pair for pair in sorted(message.items())), *(["recounted-line"] if hand["replaces"] else []), *tags)
        s.log("deposit-door", "ddo-1", ms + 12, "INFO", "intake", "hand-in taken handin=%s msg=%s order=%s kind=%s count=%d" % (
            hand["id"], hand["msg"], hand["order"], hand["kind"], hand["count"]), *tags)
    for hand in hands:
        store.execute("INSERT INTO handins VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            hand["id"], hand["msg"], hand["order"], hand["customer"], hand["kind"], hand["count"], hand["state"],
            s.stamp(hand["at"])))
    store.commit()
    return hands


def payouts(s, hands, orders, customers):
    """What the released run and the transfers made of the hand-ins, the accounts that moved, and what the desk paid."""
    store, r = s.store(SW, "deposit_payouts"), s.stream("payouts")
    instant = {c for c in customers if r.chance(0.28)}
    store.executemany("INSERT INTO customers VALUES (?, ?)", [(c, int(c in instant)) for c in customers])
    owner = {info["order"]: info["customer"] for info in orders.values()}
    moved = [h for h in hands if h["order"] and not h["replaced"] and not h["replaces"] and h["state"] == "taken"
             and h["day"] <= -3 and h["customer"] not in instant and h["visit"]["hand"] == [h]][5::23][:8]
    for hand in moved:
        owner[hand["order"]] = hand["moved"] = r.pick([c for c in customers if c != hand["customer"] and c not in instant])
    store.executemany("INSERT INTO orders VALUES (?, ?)", sorted(owner.items()))
    for hand in hands:
        hand["owner"] = owner[hand["order"]] if hand["order"] else hand["customer"]
        hand["payout"] = None
    desk = [h for h in hands if h["neighbour"] and not h["replaced"] and not h["replaces"] and -6 <= h["day"] <= -2][2::5][:6]
    for hand in desk:
        hand["by_hand"] = True
        store.execute("INSERT INTO by_hand VALUES (?, ?, 'Sanne de Wit', ?)", (
            hand["id"], hand["count"] * RATES[hand["kind"]], s.day(-2 if hand["day"] < -3 else -1)))
    number, made = r.between(50000, 80000), []
    for day in range(FIRST + 1, 1):
        start = ms = s.at(day, "02:00") + r.between(400, 3000)
        for hand in hands:
            if hand["day"] >= day or hand["payout"] or hand["state"] != "taken" or not hand["order"] or not hand["count"]:
                continue
            number, ms = number + 1, ms + r.between(3, 30)
            paid = hand["owner"] in instant and day >= INSTANT_DAY
            one = {"id": "PO-%d" % number, "hand": hand, "cents": hand["count"] * RATES[hand["kind"]], "day": day,
                   "state": "paid" if paid else "open", "paid_on": day if paid else None, "line": ms}
            hand["payout"] = one
            made.append(one)
        s.log("deposit-payouts", "dpo-1", ms + 60, "INFO", "run", "run finished made=%d" % sum(p["day"] == day for p in made))
        if weekday(day) in (0, 3) and day < 0:
            out = [p for p in made if p["state"] == "open"]
            for p in out:
                p.update(state="sent", paid_on=day)
            text = "transfer sent payouts=%d cents=%d" % (len(out), sum(p["cents"] for p in out))
            if day >= BANK_DAY:
                text += " bank=link-2"
            s.log("deposit-payouts", "dpo-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "send", text,
                  *(["transfer-whole"] if day >= BANK_DAY else []))
    for hand in hands:
        store.execute("INSERT INTO handins VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            hand["id"], hand["msg"], hand["order"], hand["customer"], hand["kind"], hand["count"], hand["state"],
            s.stamp(hand["at"])))
    for one in made:
        hand = one["hand"]
        store.execute("INSERT INTO payouts VALUES (?, ?, ?, ?, ?, ?, ?)", (
            one["id"], hand["id"], hand["owner"], one["cents"], one["state"], s.day(one["day"]),
            None if one["paid_on"] is None else s.day(one["paid_on"])))
        tags = (["recounted"] if hand["replaced"] or hand["replaces"] else []) + (["unbooked"] if one["state"] == "paid" else [])
        healthy = one["state"] != "paid" and not (hand["replaced"] or hand["replaces"])
        fine = ["cans-fine"] if healthy and hand["kind"] == "can" else []
        s.mark(one["id"], *fine + (["bank-fine"] if healthy and one["state"] == "sent" and one["paid_on"] >= BANK_DAY else []))
        s.log("deposit-payouts", "dpo-1", one["line"], "INFO", "run", "%s payout=%s handin=%s customer=%s cents=%d" % (
            "paid at once" if one["state"] == "paid" else "payout made", one["id"], hand["id"], hand["owner"], one["cents"]),
            *tags + (["unbooked-line"] if one["state"] == "paid" else []), *(clears(one["day"], hand["kind"]) if tags else []), *fine)
    store.commit()
    return made, desk, moved


def books(s, made):
    store, r = s.store(LS, "deposit_books"), s.stream("books")
    number = r.between(120000, 160000)
    store.executemany("INSERT INTO incoming VALUES (?, ?, ?, ?, ?)", [
        (p["id"], p["hand"]["owner"], p["cents"], p["state"], s.day(p["day"])) for p in made])
    booked = set()
    for day in range(FIRST + 1, 1):
        ms = s.at(day, "03:10") + r.between(400, 3000)
        for p in made:
            if p["id"] in booked or p["state"] != "sent" or p["paid_on"] >= day:
                continue
            booked.add(p["id"])
            number, ms = number + 1, ms + r.between(3, 30)
            ident = "DE-%d" % number
            store.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?)", (ident, p["id"], p["hand"]["owner"], p["cents"], s.day(day)))
            s.log("deposit-books", "dbk-1", ms, "INFO", "book", "entry booked entry=%s payout=%s customer=%s cents=%d" % (
                ident, p["id"], p["hand"]["owner"], p["cents"]))
    store.commit()


def depot(s, hands):
    """The sacks the machines counted, as the released intake took them."""
    store, r, glass = s.store(LS, "deposit_depot"), s.stream("depot"), s.store(SW, "deposit_glass")
    number, sacks = r.between(300000, 360000), []
    for hand in sorted(hands, key=lambda h: h["at"]):
        if hand["state"] != "taken" or hand["replaced"] or not hand["count"]:
            continue
        r = s.stream("sack", hand["msg"])
        ms = s.at(hand["day"], "19:00") + r.between(0, 4 * HOUR)
        if ms > s.end:
            continue
        sacks.append({"hand": hand, "ms": ms, "containers": hand["count"] - (
            hand["depot"] == "utrecht" and hand["count"] > 1 and r.chance(0.05))})
    for sack in sorted(sacks, key=lambda x: (x["ms"], x["hand"]["id"])):
        number += 1
        hand, ms = sack["hand"], sack["ms"]
        new = hand["depot"] == "rotterdam" and hand["day"] >= TRAY_DAY
        per = next((n for n in (24, 12, 6) if sack["containers"] % n == 0), 1) if new else None
        machine = "M-U1" if hand["depot"] == "utrecht" else "M-R2" if new else "M-R1"
        sack.update(id="SK-%d" % number, per=per or 1, count=sack["containers"] // (per or 1), machine=machine)
        sack["held"] = sack["count"]
        message = {"at": s.stamp(ms), "count": sack["count"], "depot": hand["depot"], "kind": hand["kind"], "machine": machine,
                   "msg": sack["id"], "sack": "Z-%d" % (number * 7 % 100000)}
        if per:
            message["per"] = per
        tags = ["tray"] if sack["per"] > 1 else []
        tags += clears(hand["day"], hand["kind"], True) if tags else []
        s.log("deposit-depot", "dde-1", ms, "INFO", "intake", "message " + " ".join(
            "%s=%s" % pair for pair in sorted(message.items())), *tags + (["tray-line"] if tags else []))
        s.log("deposit-depot", "dde-1", ms + 8, "INFO", "intake", "count taken msg=%s depot=%s kind=%s containers=%d" % (
            sack["id"], hand["depot"], hand["kind"], sack["held"]), *tags)
        store.execute("INSERT INTO counts VALUES (?, ?, ?, ?, ?, ?, ?)", (
            sack["id"], hand["depot"], machine, message["sack"], hand["kind"], sack["held"], s.stamp(ms)))
        if hand["kind"] == "glass" and (hand["depot"] == "utrecht" or hand["day"] >= TRIAL_DAY):  # Rotterdam: on trial
            glass.execute("INSERT INTO lots VALUES (?, ?, ?, ?)", (sack["id"], hand["depot"], sack["held"], s.stamp(ms)))
            s.log("deposit-glass", "dgl-1", ms + 30, "INFO", "intake", "lot taken msg=%s depot=%s bottles=%d" % (
                sack["id"], hand["depot"], sack["held"]), *tags)
        hand["sack"] = sack
    store.commit()
    glass.commit()
    return sacks


def claims(s, sacks):
    """The claims the released run made of its copy of the counts, and what went out."""
    store, r = s.store(SW, "deposit_scheme"), s.stream("claims")
    number, made = r.between(4000, 6000), []
    store.executemany("INSERT INTO counts VALUES (?, ?, ?, ?, ?)", [
        (x["id"], x["hand"]["depot"], x["hand"]["kind"], x["held"], s.day(x["hand"]["day"])) for x in sacks])
    for day in range(FIRST + 1, 1):
        ms = s.at(day, "02:30") + r.between(400, 3000)
        have = {(c["day"], c["kind"]) for c in made}
        totals = {}
        for x in sacks:
            if x["hand"]["day"] < day and (x["hand"]["day"], x["hand"]["kind"]) not in have:
                totals[(x["hand"]["day"], x["hand"]["kind"])] = totals.get((x["hand"]["day"], x["hand"]["kind"]), 0) + x["held"]
        for (of, kind), many in sorted(totals.items()):
            number, ms = number + 1, ms + r.between(3, 30)
            mine = [x for x in sacks if x["hand"]["day"] == of and x["hand"]["kind"] == kind]
            one = {"id": "RC-%d" % number, "day": of, "kind": kind, "containers": many, "made": day, "sent": None,
                   "short": any(x["per"] > 1 for x in mine)}
            made.append(one)
            fine = ["cans-fine"] if kind == "can" and not one["short"] else []
            s.mark(one["id"], *fine)
            s.log("deposit-scheme", "dsc-1", ms, "INFO", "claim", "claim made claim=%s day=%s kind=%s containers=%d cents=%d" % (
                one["id"], s.day(of), kind, many, many * RATES[kind]), *(["tray"] if one["short"] else []), *fine)
        if weekday(day) in (1, 4) and day < 0:
            out = [c for c in made if c["sent"] is None]
            for c in out:
                c["sent"] = day
            s.log("deposit-scheme", "dsc-1", s.at(day, "12:00") + r.between(300, 3000), "INFO", "send", "claims sent claims=%d" % len(out))
    for c in made:
        store.execute("INSERT INTO claims VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)", (
            c["id"], s.day(c["day"]), c["kind"], c["containers"], c["containers"] * RATES[c["kind"]],
            "open" if c["sent"] is None else "sent", s.day(c["made"]), None if c["sent"] is None else s.day(c["sent"])))
        s.mark(c["id"], *(["tray"] if c["short"] else []))
    store.commit()


def letters(s, made):
    store, r = s.store(SW, "deposit_letters"), s.stream("letters")
    store.executemany("INSERT INTO payouts VALUES (?, ?, ?, ?, ?)", [
        (p["id"], p["hand"]["owner"], p["cents"], p["state"], None if p["paid_on"] is None else s.day(p["paid_on"])) for p in made])
    for monday in (-11, -4):
        totals = {}
        for p in made:
            if p["state"] == "sent" and monday - 7 <= p["paid_on"] < monday:
                totals[p["hand"]["owner"]] = totals.get(p["hand"]["owner"], 0) + p["cents"]
        ms = s.at(monday, "05:00") + r.between(300, 3000)
        for customer, cents in sorted(totals.items()):
            ident, ms = "LT-%s-%s" % (s.day(monday - 7).replace("-", ""), customer), ms + r.between(3, 20)
            store.execute("INSERT INTO letters VALUES (?, ?, ?, ?)", (ident, customer, s.day(monday - 7), cents))
            s.log("deposit-letters", "dle-1", ms, "INFO", "write", "letter written letter=%s cents=%d" % (ident, cents))
    store.commit()


def drop_lines_logged(s, drops):
    for one in drops:
        short = missed(one)
        for ident, at in zip(one["ids"], one["reports"]):
            s.log("deposit-charges", "dch-1", at + 300, "INFO", "feed", "drop taken report=%s order=%s drop=%d" % (
                ident, one["order"], one["drop"]),
                *(["short", "short-line"] + clears(one["day"], "can" if has_can(one["lines"]) else "bottle") if short else []))


def marks(s, hands, made, sacks, drops):
    """Tags the records and names what clears the two suspicions."""
    spoiled = []  # (id, day, kind or None)
    for one in drops:
        if missed(one):
            for ident in one["ids"]:
                s.mark(ident, "short")
            kinds = {dict((p[0], p[1]) for p in PRODUCTS)[sku] for sku in one["lines"]} - {"none"}
            spoiled.append((one["ids"][0], one["day"], "can" if "can" in kinds else "bottle"))
    for hand in hands:
        if hand["replaced"] and hand["payout"]:
            for ident in (hand["id"], hand["payout"]["id"]):
                s.mark(ident, "recounted")
            spoiled.append((hand["id"], hand["day"], hand["kind"]))
        if hand["neighbour"] and not hand["replaced"] and not hand.get("by_hand") and hand["count"] and hand["day"] < 0:
            s.mark(hand["id"], "neighbour")
            spoiled.append((hand["id"], hand["day"], hand["kind"]))
    for p in made:
        if p["state"] == "paid":
            s.mark(p["id"], "unbooked")
            spoiled.append((p["id"], p["day"], p["hand"]["kind"]))
    for x in sacks:
        if x["per"] > 1:
            s.mark(x["id"], "tray")
            spoiled.append((x["id"], x["hand"]["day"], x["hand"]["kind"]))
    for ident, day, kind in spoiled:
        if day < CAN_DAY:
            s.mark(ident, "before-cans")
        if kind != "can":
            s.mark(ident, "not-cans")
        if day < BANK_DAY:
            s.mark(ident, "before-bank")
    for x in sacks:
        if x["per"] > 1:
            s.mark(x["id"], "not-bank")
    for hand in hands:
        if hand["neighbour"] and not hand["replaced"] and not hand.get("by_hand") and hand["count"] and hand["day"] < 0:
            s.mark(hand["id"], "not-bank")
    plain = next(one["charge"]["id"] for one in sorted(drops, key=lambda x: (x["at"], x["order"]))
                 if one["day"] < CAN_DAY and one["drop"] == 1 and "charge" in one)
    s.mark(plain, "unrelated")  # a charge of bottles that says nothing about either suspicion


def complaints(s, orders, hands, made, sacks, desk, moved, waived):
    """The numbered list of HB-2590: [(text, fault or None)], each from the records and with one thing behind it at most."""
    by_order, by_card = {}, {}
    for hand in hands:
        if hand["order"]:
            by_order.setdefault(hand["order"], []).append(hand)
        elif hand["neighbour"]:
            by_card.setdefault(hand["customer"], []).append(hand)

    def faults(order):
        found = set()
        info = orders[order]
        if any(missed(d) for d in info["drops"]):
            found.add("drop")
        for h in by_order.get(order, []):
            if h["replaced"]:
                found.add("recount")
            if h.get("sack") and h["sack"]["per"] > 1:
                found.add("tray")
            if h["payout"] and h["payout"]["state"] == "paid":
                found.add("instant")
        return found

    used = set()

    def pick(test, want=(), among=None):
        order = next(o for o in sorted(orders, key=lambda o: (orders[o]["at"], o))
                     if o not in used and faults(o) == set(want) and test(o))
        used.add(order)
        return order

    def one(order):
        return by_order[order][0] if len(by_order.get(order, [])) == 1 else None

    def card(test):
        found = next(rows[0] for c, rows in sorted(by_card.items(), key=lambda x: x[1][0]["at"])
                     if c not in used and len(rows) == 1 and not rows[0]["replaced"] and not rows[0]["replaces"] and test(rows[0]))
        used.add(found["customer"])
        return found

    lines = []

    def pair(order, test):
        rows = by_order.get(order, [])
        return len(rows) == 2 and rows[1]["replaces"] is rows[0] and rows[0]["payout"] and test(rows[0], rows[1])

    split = lambda o: (len(orders[o]["drops"]) == 2 and "charge" in orders[o]["drops"][0]
                       and -7 <= orders[o]["day"] <= -2)
    o = pick(split, ("drop",))
    lines.append(("Order %s came with two vans on %s. Deposit for the first only, says finance." % (
        o, s.day(orders[o]["day"])), "drop"))
    o = pick(lambda o: pair(o, lambda a, b: b["count"] < a["count"] and b["count"] and a["day"] <= -5), ("recount",))
    lines.append(("Order %s, got more money back than he handed in, and he is honest enough to say so." % o, "recount"))
    o = pick(lambda o: one(o) and one(o).get("sack") and one(o)["sack"]["per"] >= 12 and one(o)["day"] >= -9, ("tray",))
    lines.append(("Depot Rotterdam, order %s: the driver took %d %s, the depot list says %d." % (
        o, one(o)["count"], {"bottle": "big bottles", "glass": "glass bottles", "can": "cans"}[one(o)["kind"]],
        one(o)["sack"]["held"]), "tray"))
    h = card(lambda h: -8 <= h["day"] <= -4 and not h.get("by_hand"))
    lines.append(("Customer %s gave the driver %d empties on %s when he stood at the neighbours' door. No money." % (
        h["customer"], h["count"], s.day(h["day"])), "neighbour"))
    o = pick(lambda o: one(o) and one(o)["day"] == -1 and one(o)["payout"] and one(o)["payout"]["state"] == "open"
             and one(o)["customer"] == one(o)["owner"] and one(o)["state"] == "taken")
    lines.append(("Order %s, handed in yesterday, still nothing on his bank account." % o, None))
    o = pick(lambda o: one(o) and one(o)["payout"] and one(o)["payout"]["state"] == "paid" and one(o)["day"] <= -2, ("instant",))
    lines.append(("Finance: the bank shows %s paid for order %s, the books have nothing." % (
        euro(one(o)["payout"]["cents"]), o), "instant"))
    o = pick(lambda o: one(o) and one(o)["depot"] == "utrecht" and one(o).get("sack") and one(o)["sack"]["held"] < one(o)["count"]
             and one(o)["payout"] and one(o)["payout"]["state"] == "sent")
    lines.append(("Order %s: the driver took %d, the depot counted %d. Who is right?" % (
        o, one(o)["count"], one(o)["sack"]["held"]), None))
    o = pick(split, ("drop",))
    lines.append(("Order %s, the second van brought bottles and there is no deposit for them on his account." % o, "drop"))
    o = pick(lambda o: pair(o, lambda a, b: b["count"] > 0 and a["day"] <= -3), ("recount",))
    lines.append(("Order %s, the driver says he fixed his count at the door, the customer's app shows two lines." % o, "recount"))
    o = pick(lambda o: by_order.get(o) and all(x["day"] == 0 and x["at"] < s.at(0, "08:50") and x["state"] == "taken"
                                               and x["count"] and x["customer"] == x["owner"] and not x["replaces"]
                                               and not x["replaced"] for x in by_order[o]))
    lines.append(("Order %s, she handed empties in this morning and sees no payout in the app." % o, None))
    o = pick(lambda o: (by_order.get(o) and len(by_order[o]) == 2 and by_order[o][1].get("found") is by_order[o][0]
                        and all(x["payout"] and x["payout"]["state"] == "sent" for x in by_order[o])))
    lines.append(("Order %s has the same kind twice on his receipt of empties. Did we pay him double?" % o, None))
    o = pick(lambda o: len(orders[o]["drops"]) == 2 and not cents_of(orders[o]["drops"][1]["lines"])
             and orders[o]["drops"][0].get("charge") and orders[o]["day"] >= -8)
    lines.append(("Order %s, a second van came and there is no second deposit charge. Is that missing?" % o, None))
    h = card(lambda h: -7 <= h["day"] <= -2 and not h.get("by_hand") and h["depot"] == "utrecht")
    lines.append(("Customer %s is still waiting for the money for the bottles he handed in for next door." % h["customer"],
                  "neighbour"))
    o = pick(lambda o: one(o) and one(o).get("sack") and one(o)["sack"]["per"] >= 6 and one(o)["day"] >= -9, ("tray",))
    lines.append(("Finance: Rotterdam, order %s, the depot has a fraction of what the driver took." % o, "tray"))
    o = pick(lambda o: one(o) and one(o).get("moved") and one(o)["payout"] and one(o)["payout"]["state"] == "sent")
    lines.append(("Order %s, she gave the empties at the door, the money went to another account." % o, None))
    o = pick(split, ("drop",))
    lines.append(("Order %s, the desk says he paid no deposit for the second lot, is that a present?" % o, "drop"))
    o = pick(lambda o: one(o) and one(o)["payout"] and one(o)["payout"]["state"] == "paid" and one(o)["day"] <= -2, ("instant",))
    lines.append(("Finance: %s went out at once for order %s, I can't find it in the books." % (
        euro(one(o)["payout"]["cents"]), o), "instant"))
    h = card(lambda h: -6 <= h["day"] <= -2 and not h.get("by_hand"))
    lines.append(("From the shop counter: %s handed %d empties over for the neighbours on %s, nothing came." % (
        h["customer"], h["count"], s.day(h["day"])), "neighbour"))
    o = pick(lambda o: any(x["state"] == "void" for x in by_order.get(o, [])) and len(by_order[o]) == 2
             and all(x["day"] <= -2 for x in by_order[o]))
    lines.append(("Order %s, the driver took one entry off again and the customer is cross about it." % o, None))
    o = pick(lambda o: pair(o, lambda a, b: a["day"] <= -4 and b["count"]), ("recount",))
    lines.append(("Finance: order %s, more went back to the customer than the depot counted." % o, "recount"))
    return lines


def tracker(s, lines, desk, waived):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2590, "bug", "open", s.at(-3, "09:20"), "Complaints about the deposit",
             "From customers, drivers, finance and the depot. I put them in one list so that nothing gets lost, and add to it."
             "\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "11:10"), "My money is on the cans. Since last Saturday there is a deposit on cans and the "
               "rates were set in a hurry (HB-2591)."),
              ("Sanne de Wit", s.at(-2, "09:00"), "Could also be the bank link that went live on Sunday (deposit-payouts 1.4.0), "
               "finance says lines get lost there."),
              ("Sanne de Wit", s.at(-1, "16:30"), "20 now. Some may be nothing. The people who called want an answer, so for each "
               "one I would like to know what it was."),
              ("Sanne de Wit", s.at(0, "08:55"), "Number 10 is a call of just now.")], links=(2599, 2598))
    s.ticket(2591, "task", "done", s.at(-20, "10:00"), "Deposit on cans from the Saturday of next week",
             "The law puts a deposit on cans, 15 cents a can. It goes on the delivery and comes back at the door, like the bottles.",
             [("Mirela Dobre", s.at(-7, "16:00"), "Rates are set for charges, payouts and claims, and released tomorrow.")])
    s.ticket(2592, "task", "done", s.at(-14, "09:00"), "What is short comes with a second van",
             "Until now what was not in the crate was refunded. From now on a second van brings it the same evening. Customers like it.",
             [("Mirela Dobre", s.at(-9, "07:30"), "Starts today. The vans report the second delivery like any other, with drop 2.")])
    s.ticket(2593, "task", "done", s.at(-16, "13:00"), "Drivers can correct a count at the door",
             "A driver who typed the wrong number had to take the line off and count again. Now he taps the line and types the "
             "right number.",
             [("Mirela Dobre", s.at(-11, "06:40"), "The new app is on all handhelds from today.")])
    s.ticket(2594, "task", "done", s.at(-20, "14:00"), "Neighbours can hand their empties to our driver",
             "Whoever has an account with us can give empties to any driver at any door, also without an order that day.",
             [("Sander Kuipers", s.at(-18, "10:00"), "Nothing to do for the payouts: every hand-in is on an order, that is how the "
               "handheld works."),
              ("Mirela Dobre", s.at(-8, "06:50"), "On from today. For a neighbour the handheld takes the account card and leaves the order empty.")])
    s.ticket(2595, "task", "done", s.at(-15, "11:00"), "Money back at once",
             "A customer who asks for it gets the deposit paid the night after he hands it in, not with the Monday or Thursday "
             "transfer.",
             [("Sander Kuipers", s.at(-7, "10:30"), "Released. First ones tonight.")])
    s.ticket(2596, "task", "done", s.at(-18, "09:30"), "New counting machine in Rotterdam",
             "The old one stops every hour. The new one is three times as fast.",
             [("Noor Haddou", s.at(-10, "08:00"), "Running since this morning, as M-R2. Same messages as before, the maker says.")])
    s.ticket(2597, "task", "open", s.at(-4, "10:10"), "Glass of Rotterdam to the recycler",
             "From %s the Rotterdam depot sells its glass to the recycler too, and its machine sends to the glass module." % s.day(4),
             [("Noor Haddou", s.at(TRIAL_DAY, "08:00"), "Cable is in, and from today the Rotterdam machine sends to the glass module "
               "on trial. Nothing to change on our side as far as I know. The trial lots stay in the store as they are: the "
               "recycler gets numbers from %s on." % s.day(4))])
    s.ticket(2598, "task", "open", s.at(-6, "11:30"), "Deposit figures for the quarter",
             "On %s I take the charges, the payouts, the books and the claims for the quarter out of the stores, as they stand then. "
             "What was never charged or claimed, never booked or still to be paid is in the figures that way." % s.day(5))
    s.ticket(2599, "task", "done", s.at(-2, "13:00"), "What the desk settled by hand",
             "Some could not wait.",
             [("Sanne de Wit", s.at(-1, "15:00"), "Paid these neighbours' empties from the till, in full: %s. They are in `by_hand`, "
               "please don't let them get it twice." % ", ".join(h["id"] for h in desk)),
              ("Sanne de Wit", s.at(-1, "15:20"), "And I told three customers we will not charge the second van: %s. They are in "
               "`waived` of the charges." % ", ".join(i["order"] for i in waived))])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("deposit-charges", CO, "1.0.0", "deposit: charge what the vans deliver", "Mirela Dobre", -68, -66)
    out("deposit-payouts", SW, "1.0.0", "deposit: pay back what the drivers take in", "Sander Kuipers", -67, -65)
    out("deposit-door", CO, "1.0.0", "door: empties handed to a driver", "Mirela Dobre", -65, -63)
    out("deposit-scheme", SW, "1.0.0", "deposit: claims from the return organisation", "Sander Kuipers", -63, -62)
    out("deposit-books", LS, "1.0.0", "deposit: book what was paid back", "Noor Haddou", -62, -60)
    out("deposit-depot", LS, "1.0.0", "depot: what the machines counted", "Noor Haddou", -60, -59)
    out("deposit-charges", CO, "1.1.0", ONCE, "Mirela Dobre", -45, -44)
    out("deposit-books", LS, "1.1.0", LEFT, "Noor Haddou", -43, -42)
    out("deposit-depot", LS, "1.1.0", PLAIN, "Noor Haddou", -40, -39)
    out("deposit-payouts", SW, "1.1.0", OWNER, "Sander Kuipers", -38, -37)
    out("deposit-glass", SW, "1.0.0", GLASS, "Sander Kuipers", -37, -36)
    out("deposit-door", CO, "1.1.0", MORE, "Mirela Dobre", -31, -30)
    out("deposit-letters", SW, "1.0.0", LETTERS, "Sander Kuipers", -22, -21)
    out("deposit-payouts", SW, "1.2.0", INSTANT, "Sander Kuipers", -14, -7)
    out("deposit-charges", CO, "1.2.0", CANS_CHARGE, "Mirela Dobre", -9, CAN_DAY, "cans-release")
    out("deposit-payouts", SW, "1.3.0", CANS_PAY, "Sander Kuipers", -9, CAN_DAY, "cans-release")
    out("deposit-scheme", SW, "1.1.0", CANS_CLAIM, "Sander Kuipers", -9, CAN_DAY, "cans-release")
    out("deposit-payouts", SW, "1.4.0", BANK, "Sander Kuipers", -8, BANK_DAY, "bank-release")


def background(s):
    hosts = (("dch-1", "deposit-charges"), ("ddo-1", "deposit-door"), ("dpo-1", "deposit-payouts"), ("dsc-1", "deposit-scheme"),
             ("dgl-1", "deposit-glass"), ("dle-1", "deposit-letters"), ("dbk-1", "deposit-books"), ("dde-1", "deposit-depot"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 9):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(6, 14)):
            s.log("deposit-door", "ddo-1", s.at(day, "08:00") + r.between(0, 40000000), "WARN", "feed",
                  "no signal from device=HH-%02d, message held seconds=%d" % (r.between(1, 30), r.between(20, 400)))
        for _ in range(r.between(3, 9)):
            s.log("deposit-depot", "dde-1", s.at(day, "18:00") + r.between(0, 20000000), "WARN", "intake",
                  "machine jam machine=%s, sacks wait seconds=%d" % (r.pick(("M-U1", "M-R1")), r.between(30, 600)))


def build(s):
    customers, drops, orders = deliveries(s)
    charges(s, drops)
    waived = waive(s, orders)
    for info in waived:
        info["drops"][1]["waived"] = True
    drop_lines_logged(s, drops)
    sent = visits(s, orders, customers)
    hands = door(s, sent)
    made, desk, moved = payouts(s, hands, orders, customers)
    books(s, made)
    sacks = depot(s, hands)
    claims(s, sacks)
    letters(s, made)
    background(s)
    marks(s, hands, made, sacks, drops)
    lines = complaints(s, orders, hands, made, sacks, desk, moved, waived)
    tracker(s, lines, desk, waived)
    releases(s)
    logged = lambda h: h["at"] >= s.at(-13)
    s.sheet("recounts", "msg,replaces\n" + "".join("%s,%s\n" % (h["msg"], h["replaces"]["msg"])
                                                   for h in hands if h["replaces"] and logged(h)))
    s.sheet("trays", "msg,count,per\n" + "".join("%s,%d,%d\n" % (x["id"], x["count"], x["per"]) for x in sacks if x["per"] > 1))
    s.fault("drop", (CO, ONCE, [_CHARGE]), (s.day(SPLIT_DAY), s.day(SPLIT_DAY + 1)), ("short",))
    s.fault("recount", (CO, MORE, [_INTAKE]), s.day(RECOUNT_DAY), ("recounted",))
    s.fault("tray", (LS, PLAIN, [_DEPOT]), s.day(TRAY_DAY), ("tray",))
    s.fault("neighbour", (SW, OWNER, [_RUN]), (s.day(NEIGH_DAY), s.day(NEIGH_DAY + 1)), ("neighbour",))
    s.fault("instant", [(LS, LEFT, [_BOOK]), (SW, INSTANT, [_RUN])], s.day(INSTANT_DAY), ("unbooked",))
    s.lead("cans", "the deposit on cans, HB-2591", r"\bcans?\b|2591|rates?",
           ["before-cans", "not-cans", "cans-fine", "cans-release"])
    s.lead("bank", "the new bank link, deposit-payouts 1.4.0", r"bank|link|1\.4\.0|transfer",
           ["before-bank", "not-bank", "transfer-whole", "bank-fine", "bank-release"])
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)
