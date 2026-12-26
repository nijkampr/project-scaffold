"""Five faults behind one list of complaints about the deposit on crates. Since the new rates of day -9 a refund gets the
rate of today and not what was paid. Since day -10 a second intake hall takes crates in, with lower numbers than the last
one the run has seen, so its returns are passed over. Since day -11 a crate can go back at any pickup point, and the books
take the shop of the point for the shop that sold. Crates are collected at the door as well. Since day -7 the drivers choose
their own order, and the checkout takes the number of a stop for the place on the list, so bookings get the state of
somebody else; the right door is only in the log lines. Since day -6 customers move a collection themselves, and the fee is
charged for the old booking and the new one; which of those debits the bank sent back is only in the log lines. The transfer in batches and the handling fee are the false leads."""
CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "crate_deposits", "crate-deposits", "charges the deposit on the crates of an order"),
    (CO, "crate_collects", "crate-collects", "has crates collected at the door"),
    (SW, "crate_refunds", "crate-refunds", "gives the deposit back when a crate comes in"),
    (SW, "pallet_returns", "pallet-returns", "credits the carriers for the pallets they bring back"),
    (SW, "crate_fees", "crate-fees", "charges for a collection at the door"),
    (LS, "crate_books", "crate-books", "books crate deposits per shop, with a statement each week"),
    (LS, "crate_counts", "crate-counts", "counts the crates that came back"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_RUN = "settlement_worker/crate_refunds/run.py"
_BOOK = "ledger_service/crate_books/book.py"
_STOPS, _CHARGE = "checkout_api/crate_collects/stops.py", "settlement_worker/crate_fees/charge.py"
AMOUNT, CURSOR = "refunds: one place for the amounts", "refunds: keep how far the run came"
SHOP = "books: a refund without a charge has a shop too"
BATCHES, FEE, PALLETS = "refunds: the transfer goes in batches of 100", "books: a fee for handling", "pallets: credit the carriers"
DOOR = "collects: several bookings behind one door"
FEES = "fees: one question for the store"
COMMITS = [
    (CO, "2026-01-12T11:20", "Mirela Dobre", "crates: a deposit per order",
     _files(CO, "crate_deposits", "charge") + ["config/crate_deposits.json"]),
    (SW, "2026-01-13T14:05", "Sander Kuipers", "crates: give the deposit back",
     _files(SW, "crate_refunds", "run", "send", "__main__") + ["config/crate_refunds.json"]),
    (LS, "2026-01-14T10:40", "Noor Haddou", "crates: the books of the shops",
     _files(LS, "crate_books", "book", "statement", "__main__") + ["config/crate_books.json"]),
    (LS, "2026-01-20T16:15", "Noor Haddou", "crates: how many come back", _files(LS, "crate_counts", "count", "__main__")),
    (CO, "2026-01-26T13:10", "Mirela Dobre", "crates: collect them at the door",
     _files(CO, "crate_collects", "book", "stops", "close", "__main__") + ["config/crate_collects.json"]),
    (SW, "2026-01-27T11:30", "Sander Kuipers", "crates: the fee for a collection",
     _files(SW, "crate_fees", "charge", "collect", "__main__")),
    (SW, "2026-02-12T13:30", "Sander Kuipers", CURSOR, [
        ("settlement_worker/crate_refunds/store.py", '    refund TEXT PRIMARY KEY REFERENCES refunds (id), cents INTEGER NOT NULL, '
         'day TEXT NOT NULL);\n',
         '    refund TEXT PRIMARY KEY REFERENCES refunds (id), cents INTEGER NOT NULL, day TEXT NOT NULL);\n'
         'CREATE TABLE IF NOT EXISTS position (name TEXT PRIMARY KEY, value INTEGER NOT NULL);\n'),
        (_RUN, '"""The nightly run: a refund for every return that has none yet."""',
         '"""The nightly run: a refund for every return since the last run."""'),
        (_RUN, '    made = []\n', '    made = []\n    row = conn.execute("SELECT value FROM position WHERE name = \'run\'").fetchone()\n'
         '    last = row["value"] if row else 0\n'),
        (_RUN, '"WHERE r.at < ? AND r.id NOT IN (SELECT return_id FROM refunds) ORDER BY r.number",\n'
         '                        (day,)).fetchall()',
         '"WHERE r.number > ? AND r.at < ? ORDER BY r.number", (last, day)).fetchall()'),
        (_RUN, '            made.append(ident)\n    log.info("run finished made=%d", len(made))\n',
         '            made.append(ident)\n        if rows:\n'
         '            conn.execute("INSERT OR REPLACE INTO position VALUES (\'run\', ?)", (rows[-1]["number"],))\n'
         '    log.info("run finished from=%d to=%d made=%d", last, rows[-1]["number"] if rows else last, len(made))\n'),
        ("docs/crate_refunds.md", "- At 02:30 the run makes a refund for each return of the days before that has none. A damaged crate "
         "gets nothing.\n",
         "- At 02:30 the run makes a refund for each return of the days before that came in since the last run. Returns are\n"
         "  numbered as they are scanned, and `position` has the number the run got to. A damaged crate gets nothing.\n"),
        ("tests/test_crate_refunds.py", "    def test_open_refunds_are_sent_once",
         "    def test_the_run_goes_on_where_it_stopped(self):\n"
         "        self.deposit(\"TC10000001\")\n"
         "        self.back(1, \"TC10000001\", crates=1)\n"
         "        run.run(self.conn, \"2026-01-21\", RATES)\n"
         "        self.assertEqual(self.conn.execute(\"SELECT value FROM position\").fetchone()[0], 1)\n\n"
         "    def test_open_refunds_are_sent_once"),
    ]),
    (LS, "2026-02-17T15:25", "Noor Haddou", SHOP, [
        (_BOOK, '    charge = conn.execute("SELECT shop FROM entries WHERE order_no = ? AND kind = \'charge\'", '
         '(row["order_no"],)).fetchone()\n    return charge["shop"]\n',
         '    return conn.execute("SELECT shop FROM points WHERE point = ?", (row["point"],)).fetchone()["shop"]\n'),
        ("docs/crate_books.md", "- `points` has the pickup points and the shop each belongs to.\n",
         "- `points` has the pickup points and the shop each belongs to. The refund goes to the shop of the point. An order of the\n"
         "  old shop system (`W-004711`) has no charge here, and its refund has a shop that way too.\n"),
        ("tests/test_crate_books.py", "    def test_a_statement_per_shop",
         "    def test_an_order_of_the_old_shop_system_has_no_charge(self):\n"
         "        self.come_in(\"RF-1\", \"W-004711\", \"P-05\", 250)\n"
         "        book.run(self.conn, \"2026-01-21\")\n"
         "        self.assertEqual(self.booked(), [(\"breda\", \"refund\", \"RF-1\", -250)])\n\n"
         "    def test_a_statement_per_shop"),
    ]),
    (SW, "2026-02-19T10:10", "Sander Kuipers", AMOUNT, [
        ("settlement_worker/crate_refunds/amounts.py", "",
         '"""What a customer gets back for a return."""\n\n\ndef cents_of(row, rates):\n'
         '    """rates: {size: cents a crate}, as the checkout has them."""\n    each = rates[row["size"]]\n    return each * row["crates"]\n'),
        (_RUN, "import store\n", "import amounts, store\n"),
        (_RUN, 'row["crates"] * row["cents_each"]', "amounts.cents_of(row, rates)"),
        (_RUN, "SELECT r.*, d.cents_each FROM", "SELECT r.* FROM"),
        ("docs/crate_refunds.md", "\n## Putting a refund right\n",
         "\nWhat a crate is worth is in `config/crate_refunds.json`, unless the host has a setting of its own (`deploys show\n"
         "crate-refunds prod`). It is the amount the checkout charges, so the two change together.\n"
         "\n## Putting a refund right\n"),
        ("tests/test_crate_refunds.py", "    def test_a_damaged_crate",
         "    def test_an_order_of_the_old_shop_system(self):\n"
         "        self.deposit(\"W-004711\", crates=3, cents_each=None)\n"
         "        self.back(1, \"W-004711\", crates=3)\n"
         "        self.assertEqual(run.run(self.conn, \"2026-01-21\", RATES)[0][\"cents\"], 750)\n\n"
         "    def test_a_damaged_crate"),
    ]),
    (CO, "2026-02-24T15:35", "Mirela Dobre", DOOR, [
        (_STOPS, '    return next((row for row in rows if row["door"] == message["door"]), None)\n',
         '    return rows[message["seq"] - 1] if message["seq"] <= len(rows) else None\n'),
        ("tests/test_crate_collects.py", "    def test_a_message_that_comes_twice",
         "    def test_two_bookings_behind_one_door(self):\n"
         "        first, second = self.booked(\"3511AA-1\", \"3511AA-1\")\n"
         "        self.assertEqual([self.stop(1, \"3511AA-1\"), self.stop(2, \"3511AA-1\")], [first, second])\n"
         "        self.assertEqual(self.states(), [\"done\", \"done\"])\n\n"
         "    def test_a_message_that_comes_twice"),
    ]),
    (SW, "2026-02-25T11:50", "Mirela Dobre", PALLETS, _files(SW, "pallet_returns", "credit", "__main__")),
    (SW, "2026-02-27T09:20", "Sander Kuipers", FEES, [
        (_CHARGE, 'def collection_of(conn, row):\n    """The ids of a booking and of those it came instead of."""\n'
         '    found = [row["id"]]\n    while row is not None and row["instead_of"]:\n        found.append(row["instead_of"])\n'
         '        row = conn.execute("SELECT * FROM bookings WHERE id = ?", (row["instead_of"],)).fetchone()\n'
         '    return found\n\n\n', ""),
        (_CHARGE, '    charged = {row["booking"] for row in conn.execute("SELECT booking FROM charges")}\n'
         '    rows = conn.execute("SELECT * FROM bookings WHERE made_on < ? AND state = \'booked\' ORDER BY id", '
         '(day,)).fetchall()\n    return [row for row in rows if not charged.intersection(collection_of(conn, row))]\n',
         '    return conn.execute("SELECT * FROM bookings WHERE made_on < ? AND state != \'cancelled\' AND id NOT IN "\n'
         '                        "(SELECT booking FROM charges) ORDER BY id", (day,)).fetchall()\n'),
        ("docs/crate_fees.md", "- At 02:50 the run makes a charge for each collection of the days before that is `booked` and has "
         "none.\n", "- At 02:50 the run makes a charge for what was booked on the days before and has none, also when it was done the "
         "same\n  day.\n"),
        ("tests/test_crate_fees.py", "    def test_a_collection_that_was_moved_is_paid_once(self):\n"
         "        self.booking(\"CB-1\")\n        charge.run(self.conn, \"2026-01-26\")\n"
         "        self.conn.execute(\"UPDATE bookings SET state = 'moved'\")\n"
         "        self.conn.execute(\"INSERT INTO bookings VALUES ('CB-2', 'TH000001', 'booked', 'CB-1', '2026-01-26')\")\n"
         "        self.assertEqual(charge.run(self.conn, \"2026-01-27\"), [])\n",
         "    def test_one_that_is_done_on_the_day_it_was_made(self):\n"
         "        self.booking(\"CB-1\", state=\"closed\")\n"
         "        self.assertEqual(len(charge.run(self.conn, \"2026-01-26\")), 1)\n"),
    ]),
    (LS, "2026-03-03T14:20", "Noor Haddou", FEE, [
        (_BOOK, "def run(conn, day):\n    \"\"\"Books what came in and has no entry yet. Returns the ids of the entries.\"\"\"\n",
         "def run(conn, day, fee_cents=0):\n    \"\"\"Books what came in and has no entry yet, with the fee for each refund. Returns the "
         "ids of the entries.\"\"\"\n"),
        (_BOOK, "            made.append(ident)\n",
         "            made.append(ident)\n            if fee_cents:\n"
         "                made.append(store.add(conn, shop, \"fee\", row[\"ref\"], row[\"order_no\"], -fee_cents, day))\n"),
        ("ledger_service/crate_books/__main__.py", "import argparse\nimport sys\n",
         "import argparse\nimport json\nimport os\nimport sys\n"),
        ("ledger_service/crate_books/__main__.py", "\n\ndef main(",
         "\nCONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), \"config\",\n"
         "                      \"crate_books.json\")\n\n\ndef main("),
        ("ledger_service/crate_books/__main__.py",
         "        out.write(\"%d entries\\n\" % len(book.run(conn, args.day)))\n",
         "        with open(CONFIG, encoding=\"utf-8\") as handle:\n            fee_cents = json.load(handle)[\"fee_cents\"]\n"
         "        out.write(\"%d entries\\n\" % len(book.run(conn, args.day, fee_cents)))\n"),
        ("config/crate_books.json", '  "close_on": "monday"\n', '  "close_on": "monday",\n  "fee_cents": 0\n'),
        ("docs/crate_books.md", "| `correction` |",
         "| `fee` | what the shop pays for the handling of that refund, on the same account |\n| `correction` |"),
        ("docs/crate_books.md", "- On Monday at 07:00",
         "- The fee is `fee_cents` in `config/crate_books.json`, unless the host has a setting of its own (`deploys show crate-books\n"
         "  prod`).\n- On Monday at 07:00"),
    ]),
    (SW, "2026-03-06T09:45", "Sander Kuipers", BATCHES, [
        ("settlement_worker/crate_refunds/send.py", "log = logging.getLogger(\"send\")\n",
         "log = logging.getLogger(\"send\")\nBATCH = 100  # what the bank takes in one message\n"),
        ("settlement_worker/crate_refunds/send.py",
         "        for row in rows:\n            conn.execute(\"UPDATE refunds SET state = 'sent', sent_on = ? WHERE id = ?\", (day, "
         "row[\"id\"]))\n",
         "        for first in range(0, len(rows), BATCH):\n            batch = rows[first:first + BATCH]\n"
         "            conn.executemany(\"UPDATE refunds SET state = 'sent', sent_on = ? WHERE id = ?\",\n"
         "                             [(day, row[\"id\"]) for row in batch])\n"
         "            log.info(\"batch sent number=%d refunds=%d\", first // BATCH + 1, len(batch))\n"),
        ("docs/crate_refunds.md", "the open refunds go to the bank.\n", "the open refunds go to the bank, in batches of 100.\n"),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "too little", "tilburg", "complain")
GIVEAWAY = (r"rates\[row\[.size.\]\]", r"r\.number > \?", r"FROM points WHERE point", r"one place for the amounts",
            r"keep how far the run came", r"without a charge has a shop", r"rows\[message\[.seq.\] - 1\]",
            r"several bookings behind one door", r"state != 'cancelled' AND id NOT IN", r"one question for the store")
SOURCES = {
    "cause": [("HB-2430", r"(?m)^\s*20\. "), ("records:settlement-worker/crate_refunds", r"'in-2'"),
              ("checkout-api/docs/crate_deposits.md", r"gets back what he paid"),
              ("HB-2433", r"the shop that sold the order holds the deposit"),
              ("HB-2434", r"own numbers|numbers of its own"), ("logs:crate-refunds", r"run finished from="),
              ("checkout-api/docs/crate_collects.md", r"which stop of his day"), ("deploys:crate-collects", r"own_order"),
              ("logs:crate-collects", r"stop taken .* door="),
              ("settlement-worker/docs/crate_fees.md", r"are one collection"), ("deploys:crate-collects", r"customers_move")],
    "repair": [("HB-2436", r"as they stand"), ("settlement-worker/docs/crate_refunds.md", r"## Putting a refund right"),
               ("settlement-worker/docs/crate_refunds.md", r"its entry there has to be put right as well"),
               ("ledger-service/docs/crate_books.md", r"## Putting an entry right"), ("HB-2435", r"from the till"),
               ("ledger-service/docs/crate_books.md", r"`fee_cents`.*unless the host has a setting"),
               ("deploys:crate-books", r"fee_cents.*\b15\b"), ("HB-2438", r"15 cents"),
               ("records:ledger-service/crate_books", r"'fee',.*,-15,"),
               ("checkout-api/docs/crate_collects.md", r"## Putting a booking right"),
               ("checkout-api/docs/crate_collects.md", r"no log lines"),
               ("settlement-worker/docs/crate_fees.md", r"## Putting a charge right"),
               ("settlement-worker/docs/crate_fees.md", r"never paid, so there is nothing to give back"),
               ("logs:crate-fees", r"debit came back charge=CF-")],
    "sibling": [("HB-2437", r"Tilburg"), ("settlement-worker/docs/pallet_returns.md", r"the way the crate refunds do"),
                ("ledger-service/docs/crate_counts.md", r"is no mistake and counts")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2430", r"batches"),
               ("HB-2430", r"fee")],
}
REPAIRS = {"crate_refunds": ("refunds", "write_offs", "position"), "crate_books": ("entries", "incoming"),
           "pallet_returns": ("position",), "crate_collects": ("bookings", "stops", "vouchers"),
           "crate_fees": ("charges", "repayments")}
NIGHTLY = [(CO, "22:00", "python3 -m checkout_api.crate_collects --store {crate_collects} close --day {today}"),
           (LS, "23:50", "python3 -m ledger_service.crate_counts --store {crate_counts} run --day {today}"),
           (SW, "02:30", "python3 -m settlement_worker.crate_refunds --store {crate_refunds} run --day {tomorrow}"),
           (SW, "02:40", "python3 -m settlement_worker.pallet_returns --store {pallet_returns} run --day {tomorrow}"),
           (SW, "02:50", "python3 -m settlement_worker.crate_fees --store {crate_fees} charge --day {tomorrow}"),
           (LS, "03:10", "python3 -m ledger_service.crate_books --store {crate_books} book --day {tomorrow}")]
OTHER_HOURS = ("06:00", "07:00")  # the transfer and the direct debit, and the statements of a Monday

_REC, _CO, _LS = "../records", "../checkout-api", "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"^-    ")]


TRAIL = [
    ("../bin/tkt show HB-2430", r"(?s)linked: (?P<fee>HB-\d+), (?P<till>HB-\d+).*^1\. Order (?P<hall>\w+).*^2\. Order (?P<rate>\w+)"
     r".*^4\. .*order (?P<shop>\w+)\..*^15\. Order (?P<door>\w+).*^16\. Order (?P<twice>\w+)"),
    ("../bin/tkt show {fee}", r"15 cents"),
    ("../bin/tkt show {till}", r"by_hand"),
    ("../bin/tkt search intake hall", r"(?P<tilburg>HB-\d+)"),
    ("../bin/tkt show {tilburg}", r"numbers of its own"),
    ("../bin/tkt search pallets tilburg", r"(?P<pallets>HB-\d+)"),
    ("../bin/tkt show {pallets}", r"Carriers from the south"),
    ("cat docs/crate_refunds.md", r"## Putting a refund right"),
    (_ask("settlement-worker/crate_refunds", "SELECT number, intake, at FROM returns WHERE order_no = '{hall}'"),
     r"^(?P<number>\d+)\|in-2\|(?P<came>[\d-]+)T"),
    ("../bin/logs crate-refunds --since {came} --grep 'run finished' --limit 3", r"from=(?P<last>\d+)"),
    (_ask("settlement-worker/crate_refunds", "SELECT intake, MIN(number) FROM returns WHERE number > {last} GROUP BY intake"),
     r"^in-1\|"),
    ("cat settlement_worker/crate_refunds/run.py", r"r\.number > \?")]
TRAIL += _by(".", _RUN, CURSOR, "cursor") + [
    (_ask("settlement-worker/crate_refunds", "SELECT f.id, f.cents, d.crates * d.cents_each FROM refunds f JOIN deposits d "
          "USING (order_no) WHERE order_no = '{rate}'"), r"^RF-\d+\|(\d+)\|(?!\1$)"),
    ("../bin/deploys show crate-refunds prod", r"cents_per_crate\.big += 300"),
    ("cat settlement_worker/crate_refunds/amounts.py", r"rates\[")] + _by(".", "settlement_worker/crate_refunds/amounts.py",
                                                                          AMOUNT, "amounts") + [
    ("cat %s/docs/crate_books.md" % _LS, r"## Putting an entry right"),
    (_ask("ledger-service/crate_books", "SELECT shop, kind, ref, day FROM entries WHERE order_no = '{shop}' ORDER BY day"),
     r"\|charge\|.*\n\w+\|refund\|(?P<ref>RF-\d+)\|(?P<week>[\d-]+)"),
    (_ask("ledger-service/crate_books", "SELECT point, (SELECT shop FROM points p WHERE p.point = i.point) FROM incoming i "
          "WHERE ref = '{ref}'"), r"^P-\d+\|\w+"),
    (_ask("ledger-service/crate_books", "SELECT MIN(sent_on) FROM statements WHERE sent_on > '{week}'"), r"^\d{4}-"),
    ("cat %s/%s" % (_LS, _BOOK), r"FROM points")] + _by(_LS, _BOOK, SHOP, "books") + [
    ("../bin/deploys show crate-books prod", r"fee_cents += 15"),
    ("cat %s/docs/crate_collects.md" % _CO, r"## Putting a booking right"),
    (_ask("checkout-api/crate_collects", "SELECT id, route, day, door FROM bookings WHERE order_no = '{door}'"),
     r"^(?P<booking>CB-\d+)\|(?P<route>[NS]-\d)\|(?P<day>[\d-]+)\|"),
    (_ask("checkout-api/crate_collects", "SELECT msg, result FROM stops WHERE booking = '{booking}'"), r"^(?P<msg>SM-\d+)\|done"),
    ("../bin/logs crate-collects --grep {msg}", r"door=(?P<behind>\w+-\d+)"),
    (_ask("checkout-api/crate_collects", "SELECT id, state FROM bookings WHERE route = '{route}' AND day = '{day}' AND door = "
          "'{behind}'"), r"^(?P<other>CB-\d+)\|"),
    (_ask("checkout-api/crate_collects", "SELECT COUNT(*) FROM vouchers WHERE booking IN ('{other}', '{booking}')"), r"^\d"),
    ("../bin/deploys show crate-collects prod", r"own_order += true"),
    ("cat %s/%s" % (_CO, _STOPS), r'message\["seq"\]')] + _by(_CO, _STOPS, DOOR, "doors") + [
    ("cat docs/crate_fees.md", r"are one collection"),
    (_ask("settlement-worker/crate_fees", "SELECT id, instead_of FROM bookings WHERE order_no = '{twice}' AND instead_of > ''"),
     r"^(?P<new>CB-\d+)\|(?P<old>CB-\d+)"),
    (_ask("settlement-worker/crate_fees", "SELECT booking, state FROM charges WHERE booking IN ('{new}', '{old}')"),
     r"CB-\d+\|\w+\nCB-"),
    ("../bin/logs crate-fees --grep 'came back' --limit 200", r"charge=(?P<unpaid>CF-\d+)"),
    (_ask("settlement-worker/crate_fees", "SELECT state, collected_on FROM charges WHERE id = '{unpaid}'"), r"^collected\|"),
    ("cat %s" % _CHARGE, r"state != 'cancelled'")] + _by(".", _CHARGE, FEES, "fees") + [
    ("cat docs/pallet_returns.md", r"the way the crate refunds do"),
    ("cat settlement_worker/pallet_returns/credit.py", r"number > \?"),
    ("cat %s/docs/crate_counts.md" % _LS, r"is no mistake and counts"),
]

OLD, NEW = {"big": 250, "small": 150}, {"big": 300, "small": 120}
RATE_DAY, HALL_DAY, ANY_POINT_DAY, FEE_DAY, BATCH_DAY = -9, -10, -11, -4, -8
FIRST_ORDER, FIRST_RETURN, FEE_CENTS = -42, -20, 15
SHOPS = (("assen", "Assen", 1), ("breda", "Breda", 2), ("delft", "Delft", 1), ("gouda", "Gouda", 1), ("venlo", "Venlo", 2),
         ("zwolle", "Zwolle", 1))  # the last: the hall its crates go to since day -10
POINTS = {"P-%02d" % (2 * n + k): shop for n, (shop, _, _) in enumerate(SHOPS) for k in (1, 2)}
HALL = {shop: hall for shop, _, hall in SHOPS}
OWN_ORDER_DAY, MOVE_DAY, FIRST_BOOKING = -7, -6, -18
ROUTES, VOUCHER, COLLECT_FEE = ("N-1", "N-2", "N-3", "S-1", "S-2", "S-3"), 500, 200
HOUR = 3600 * 1000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def rate(day, size):
    return (NEW if day >= RATE_DAY else OLD)[size]


def sales(s):
    """The deposits the checkout charged."""
    store, found, number = s.store(CO, "crate_deposits"), [], s.stream("deposit ids").between(48000, 52000)
    seen = set()
    for day in range(FIRST_ORDER, 1):
        r = s.stream("sales", day)
        many = 0 if weekday(day) == 6 else r.between(300, 340) * (45 if weekday(day) == 5 else 100) // 100
        rows = []
        for ms in sorted(s.at(day, "08:00") + r.between(0, 11 * 3600 * 1000) for _ in range(many)):
            order = "TC%08d" % r.between(20000000, 89999999)
            shop, size = r.pick(SHOPS)[0], "big" if r.chance(0.6) else "small"
            row = {"order": order, "shop": shop, "size": size, "crates": r.between(1, 4), "cents": rate(day, size), "day": day,
                   "ms": ms}
            if ms <= s.end and order not in seen:
                seen.add(order)
                rows.append(row)
        for row in rows:
            number += 1
            row["id"] = "DP-%d" % number
            store.execute("INSERT INTO deposits VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                          (row["id"], row["order"], row["shop"], row["size"], row["crates"], row["cents"], s.day(day),
                           s.stamp(row["ms"])))
            s.log("crate-deposits", "cd-%d" % (1 + number % 2), row["ms"] + r.between(10, 400), "INFO", "charge",
                  "deposit charged deposit=%s order=%s shop=%s size=%s crates=%d cents=%d" % (
                      row["id"], row["order"], row["shop"], row["size"], row["crates"], row["crates"] * row["cents"]))
        found += rows
    store.commit()
    return found


def old_sales(s):
    """Orders of the old shop system: no amount, and nothing about them in the checkout or the books."""
    r, found = s.stream("old sales"), []
    for number in sorted({r.between(3000, 9800) for _ in range(130)}):
        size = "big" if r.chance(0.6) else "small"
        found.append({"order": "W-%06d" % number, "shop": r.pick(SHOPS)[0], "size": size, "crates": r.between(1, 3), "cents": None,
                      "day": -r.between(85, 130)})
    return found


def come_back(s, orders):
    """The returns, numbered by the hall they are scanned in."""
    r, planned = s.stream("returns"), []
    for order in orders:
        if order["cents"] is None:
            days = [-r.between(0, 20)]
        elif r.chance(0.12):
            continue
        else:
            days = [order["day"] + r.between(3, 26)]
        parts = [order["crates"]]
        if order["crates"] > 1 and r.chance(0.12):
            parts = [1, order["crates"] - 1]
            days.append(days[0] + r.between(1, 6))
        for day, crates in zip(days, parts):
            day += weekday(day) == 6
            if not FIRST_RETURN <= day <= 0:
                continue
            point = r.pick([p for p, shop in sorted(POINTS.items()) if shop == order["shop"]])
            if day >= ANY_POINT_DAY and r.chance(0.2):
                point = r.pick([p for p, shop in sorted(POINTS.items()) if shop != order["shop"]])
            hall = "in-%d" % (HALL[POINTS[point]] if day >= HALL_DAY else 1)
            ms = s.at(day, "07:00") + r.between(0, 10 * 3600 * 1000)
            if ms <= s.end:
                planned.append({"order": order, "crates": crates, "day": day, "point": point, "hall": hall, "ms": ms,
                                "state": "damaged" if r.chance(0.03) else "ok", "refund": None, "by_hand": False})
    numbers = {"in-1": r.between(131000, 134000), "in-2": r.between(20100, 20900)}
    for row in sorted(planned, key=lambda row: row["ms"]):
        numbers[row["hall"]] += 1
        row["number"], row["id"] = numbers[row["hall"]], "R-%d" % numbers[row["hall"]]
        cents = row["order"]["cents"] or OLD[row["order"]["size"]]
        row["due"] = 0 if row["state"] == "damaged" else row["crates"] * cents
    return sorted(planned, key=lambda row: row["ms"])


def refunds(s, returns):
    """What the released run and the transfers made of the returns."""
    store, number = s.store(SW, "crate_refunds"), s.stream("refund ids").between(88000, 91000)
    last, found, r = 0, [], s.stream("refund times")
    for row in returns:
        order = row["order"]
        store.execute("INSERT INTO returns VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            row["id"], row["number"], row["hall"], row["point"], order["order"], order["size"], row["crates"], row["state"],
            s.stamp(row["ms"])))
        skipped = row["hall"] == "in-2" and row["due"] and row["day"] < 0
        row["skipped"] = bool(skipped)
        tags = (["skipped"] if skipped else []) + (["before-batches"] if skipped and row["day"] < BATCH_DAY else []) + (
            ["before-fee"] if skipped and row["day"] < FEE_DAY - 1 else []) + (
            ["not-batches", "not-fee"] if skipped else [])  # there is no refund to lose or to take a fee from
        s.mark(row["id"], *tags)
        s.log("crate-refunds", "cr-1", row["ms"] + r.between(10, 700), "INFO", "intake",
              "return taken return=%s intake=%s point=%s order=%s size=%s crates=%d state=%s" % (
                  row["id"], row["hall"], row["point"], order["order"], order["size"], row["crates"], row["state"]), *tags)
    for day in range(FIRST_RETURN + 1, 1):
        start = ms = s.at(day, "02:30") + r.between(400, 2000)
        taken = sorted((x for x in returns if x["number"] > last and x["day"] < day), key=lambda x: x["number"])
        before, made = last, 0
        for row in taken:
            last = row["number"]
            if row["state"] == "damaged":
                continue
            number, made, ms = number + 1, made + 1, ms + r.between(3, 40)
            cents = row["crates"] * rate(day, row["order"]["size"])
            sent = next((d for d in range(day, 0) if weekday(d) in (1, 3)), None)
            row["refund"] = {"id": "RF-%d" % number, "cents": cents, "day": day, "sent": sent, "row": row}
            wrong = cents != row["due"]
            tags = (["wrong-amount"] if wrong else []) + (["before-batches"] if wrong and day <= BATCH_DAY else []) + (
                ["before-fee"] if wrong and day < FEE_DAY else [])
            tags += ["not-batches"] if wrong else []  # it was off when it was made, before any transfer
            tags += ["not-fee"] if wrong or day >= FEE_DAY else []  # off by something else, or whole with the fee in force
            row["refund"]["tags"] = tags
            s.mark("RF-%d" % number, *tags)
            store.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, ?, ?, ?, NULL)", (
                "RF-%d" % number, row["id"], row["order"]["order"], cents, "sent" if sent is not None else "open", s.day(day),
                s.day(sent) if sent is not None else None))
            s.log("crate-refunds", "cr-1", ms, "INFO", "run", "refund made refund=RF-%d return=%s order=%s cents=%d" % (
                number, row["id"], row["order"]["order"], cents), *tags)
            found.append(row["refund"])
        s.log("crate-refunds", "cr-1", max(ms, start) + 60, "INFO", "run", "run finished from=%d to=%d made=%d" % (before, last, made))
        if weekday(day) in (1, 3) and day < 0:
            out = [x for x in found if x["sent"] == day]
            ms = s.at(day, "06:00") + r.between(300, 3000)
            batched = ["not-batches"] if day >= BATCH_DAY else []  # the batches add up to the transfer
            for first in range(0, len(out), 100) if batched else ():
                s.log("crate-refunds", "cr-1", ms + first * 9, "INFO", "send", "batch sent number=%d refunds=%d" % (
                    first // 100 + 1, len(out[first:first + 100])), *batched, "batch-sent")
            s.log("crate-refunds", "cr-1", ms + len(out) * 10, "INFO", "send", "transfer sent refunds=%d cents=%d" % (
                len(out), sum(x["cents"] for x in out)), *batched)
            for x in out[(len(out) - 1) // 100 * 100:] if batched else ():
                if "not-batches" not in x["tags"]:
                    s.mark(x["id"], *batched)  # in the last batch, and sent
    store.execute("INSERT INTO position VALUES ('run', ?)", (last,))
    hand = [row for row in returns if row["skipped"] and row["day"] < -6][3::9][:9]
    for n, row in enumerate(hand):
        row["by_hand"] = True
        store.execute("INSERT INTO by_hand VALUES (?, ?, 'Sanne de Wit', ?)", (row["id"], row["due"], s.day(-3 + n % 3)))
    return found, hand


def copy_deposits(s, orders):
    store = s.store(SW, "crate_refunds")
    store.executemany("INSERT INTO deposits VALUES (?, ?, ?, ?, ?)", [
        (o["order"], o["size"], o["crates"], o["cents"], s.day(o["day"])) for o in orders])
    r = s.stream("taken over")
    for order in orders:
        if order["cents"] is not None:
            s.log("crate-refunds", "cr-1", order["ms"] + r.between(60000, 3600000), "INFO", "feed",
                  "deposit taken over order=%s size=%s crates=%d cents_each=%d" % (order["order"], order["size"],
                                                                                 order["crates"], order["cents"]))
    store.commit()


def books(s, orders, made):
    """The entries of the shops, as the released run books them, and the statements."""
    store, number, r = s.store(LS, "crate_books"), s.stream("entry ids").between(310000, 330000), s.stream("book times")
    store.executemany("INSERT INTO points VALUES (?, ?, ?)", [
        (point, shop, next(place for name, place, _ in SHOPS if name == shop)) for point, shop in sorted(POINTS.items())])
    entries = []

    def add(shop, kind, ref, order, cents, day, *tags):
        nonlocal number
        number += 1
        store.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, NULL)", (
            "CE-%d" % number, shop, kind, ref, order, cents, s.day(day)))
        s.mark("CE-%d" % number, *tags)
        entries.append((shop, cents, day))
        return "CE-%d" % number

    for day in range(FIRST_ORDER, 1):
        ms = s.at(day, "03:10") + r.between(300, 2000)
        for refund in [x for x in made if x["day"] == day]:
            row, ms = refund["row"], ms + r.between(4, 40)
            order, owner = row["order"], POINTS[row["point"]]
            store.execute("INSERT INTO incoming VALUES (?, ?, ?, ?, ?)", (
                refund["id"], order["order"], row["point"], refund["cents"], s.day(day)))
            refund["foreign"] = order["cents"] is not None and owner != order["shop"]
            tags = (["wrong-shop"] + ["before-batches"] * (day <= BATCH_DAY) + ["before-fee"] * (day < FEE_DAY)
                    if refund["foreign"] else []) + ["not-fee"] * (day >= FEE_DAY)  # the refund whole, the fee beside it
            ident = add(owner, "refund", refund["id"], order["order"], -refund["cents"], day, *tags)
            if day >= FEE_DAY:
                add(owner, "fee", refund["id"], order["order"], -FEE_CENTS, day, *tags, "fee-line")
            s.log("crate-books", "cb-1", ms, "INFO", "book", "entry booked entry=%s kind=refund ref=%s shop=%s cents=%d" % (
                ident, refund["id"], owner, -refund["cents"]), *tags)
        for order in [o for o in orders if o["day"] == day and o["cents"] is not None]:
            ident = add(order["shop"], "charge", order["id"], order["order"], order["crates"] * order["cents"], day)
            s.log("crate-books", "cb-1", order["ms"] + r.between(60000, 3600000), "INFO", "feed",
                  "entry booked entry=%s kind=charge ref=%s shop=%s cents=%d" % (ident, order["id"], order["shop"],
                                                                                order["crates"] * order["cents"]))
    for monday in (-11, -4):
        for shop, _, _ in SHOPS:
            cents = sum(c for name, c, day in entries if name == shop and monday - 7 <= day < monday)
            ident = "ST-%s-%s" % (shop, s.day(monday - 7).replace("-", ""))
            store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, shop, s.day(monday - 7), cents, s.day(monday)))
            s.log("crate-books", "cb-1", s.at(monday, "07:00") + r.between(300, 9000), "INFO", "statement",
                  "statement sent statement=%s cents=%d" % (ident, cents))
    store.commit()


def counts(s, returns):
    store, r, per_day, seq = s.store(LS, "crate_counts"), s.stream("counts"), {}, 0
    moves = []
    for row in returns:
        moves.append((row["ms"] + r.between(200, 9000), row, row["crates"]))
        if r.chance(0.02):
            moves.append((row["ms"] + r.between(600000, 5000000), row, r.pick((-1, 1, 2)) if row["crates"] > 1 else 1))
    for ms, row, crates in sorted(moves, key=lambda m: m[0]):
        if ms > s.end:
            continue
        seq += 1
        size = row["order"]["size"]
        store.execute("INSERT INTO movements VALUES (?, ?, ?, ?, ?)", (seq, row["id"], size, crates, s.stamp(ms)))
        s.log("crate-counts", "cc-1", ms, "INFO", "feed", "movement taken seq=%d ref=%s size=%s crates=%d" % (seq, row["id"], size,
                                                                                                          crates))
        if row["day"] < 0:
            per_day.setdefault((row["day"], size), []).append((seq, crates))
    for (day, size), taken in sorted(per_day.items()):
        total = sum(crates for _, crates in taken)
        store.execute("INSERT INTO counts VALUES (?, ?, ?)", (s.day(day), size, total))
        s.log("crate-counts", "cc-1", s.at(day, "23:50") + r.between(300, 3000), "INFO", "count", "counted size=%s crates=%d" % (
            size, total))
    store.execute("INSERT INTO position VALUES ('count', ?)", (max(q for taken in per_day.values() for q, _ in taken),))
    store.commit()


def pallets(s):
    store, number, last = s.store(SW, "pallet_returns"), s.stream("pallet ids").between(7100, 7900), 0
    for day in range(FIRST_RETURN, 1):
        r = s.stream("pallets", day)
        for ms in sorted(s.at(day, "06:00") + r.between(0, 9 * 3600 * 1000) for _ in range(
                0 if weekday(day) > 4 else r.between(22, 40))):
            if ms > s.end:
                continue
            number += 1
            ident, carrier, many = "PL-%d" % number, r.pick(("veldhof", "brandts", "noordkade", "terlinden")), r.between(1, 12)
            store.execute("INSERT INTO arrivals VALUES (?, ?, 'in-1', ?, ?, ?)", (ident, number, carrier, many, s.stamp(ms)))
            s.log("pallet-returns", "pr-1", ms + 40, "INFO", "intake", "pallets taken arrival=%s carrier=%s pallets=%d" % (
                ident, carrier, many))
            if day < 0:
                last = number
                store.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?)", (
                    "PC-%d" % number, ident, carrier, many * 850, s.day(day + 1)))
                s.log("pallet-returns", "pr-1", s.at(day + 1, "02:40") + r.between(300, 9000), "INFO", "credit",
                      "credit made credit=PC-%d arrival=%s carrier=%s cents=%d" % (number, ident, carrier, many * 850))
    store.execute("INSERT INTO position VALUES ('credit', ?)", (last,))
    store.commit()


def workday(day):
    return day + (weekday(day) == 6)


def book_one(s, r, found, day, made, route, door, order, crates, instead_of=None, force=False):
    """A booking, and what became of it: moved or cancelled before its day, with the one that came instead of it."""
    row = {"day": day, "made": made, "route": route, "door": door, "order": order, "crates": crates, "gone": None, "state": "booked",
           "from": instead_of}
    row["chain"] = instead_of["chain"] if instead_of else [row]
    if instead_of:
        row["chain"].append(row)
    found.append(row)
    first, last = made + HOUR // 6, s.at(day - 1, "21:00")
    if force or (day > MOVE_DAY and r.chance(0.2)):
        when = max(first, s.at(MOVE_DAY, "08:00")) + 1000 * r.between(1, 5400)
        if not force and r.chance(0.6) and when < last:
            when = r.between(when, last)
        when = s.at(0, "08:20") + 1000 * r.between(1, 1800) if force else when
        if when <= min(last, s.end):
            row.update(state="moved", gone=when)
            book_one(s, r, found, workday(max(day, (when - s.at(0)) // (24 * HOUR) + 1) + r.between(1, 4)), when, route, door, order,
                     crates, row)
            return
    if r.chance(0.12 if instead_of else 0.06):
        when = r.between(first, first + 2 * HOUR) if r.chance(0.4) else r.between(first, max(first, last))
        if when <= min(last, s.end):
            row.update(state="cancelled", gone=when)


def bookings(s):
    """Every booking of a collection, as the customers made, moved and cancelled them. The first of a chain is booked, the
    others came instead of the one before."""
    r, found, moved_today = s.stream("bookings"), [], False
    for day in range(FIRST_BOOKING, 6):
        if weekday(day) == 6:
            continue
        for route in ROUTES:
            door, street = None, 3500 + 10 * ROUTES.index(route)
            for _ in range(r.between(9, 14)):
                if door is None or not r.chance(0.25):
                    door = "%d%s-%d" % (street + r.between(0, 6), r.pick(("AB", "CR", "GL", "KM", "PT", "XS")), r.between(1, 140))
                on = max(FIRST_BOOKING, day - r.between(0, 6))
                made = s.at(on, "07:00") + 1000 * (r.between(0, 9000) if on == day else r.between(0, 14 * 3600))
                order, crates = "TH%06d" % r.between(200000, 899999), r.between(1, 4)
                if made > s.end:
                    continue
                force = not moved_today and day > 1 and on < -1  # one that was paid for, and moved this morning
                moved_today |= force
                book_one(s, r, found, day, made, route, door, order, crates, force=force)
                if r.chance(0.03) and day < 0 and not force:  # another box, another day
                    book_one(s, r, found, workday(day + r.between(1, 3)), made + 60000, route, door, order, crates)
    found.sort(key=lambda row: row["made"])
    number = r.between(41000, 46000)
    for row in found:
        number += r.between(1, 3)
        row["id"] = "CB-%d" % number
        say = lambda ms, text: s.log("crate-collects", "ce-1", ms, "INFO", "book", text)
        say(row["made"], "booked booking=%s order=%s route=%s day=%s" % (row["id"], row["order"], row["route"], s.day(row["day"])))
    for row in found:
        if row["state"] == "cancelled":
            say(row["gone"], "cancelled booking=%s" % row["id"])
        elif row["state"] == "moved":
            say(row["gone"] - 5, "moved booking=%s day=%s" % (row["id"], s.day(row["chain"][row["chain"].index(row) + 1]["day"])))
    return found


def tour(r, rows, own):
    """[(door, result)] in the order the driver took them, a message for each booking."""
    doors = list(dict.fromkeys(row["door"] for row in rows))
    many = len(doors) - r.pick((0, 0, 1, 1, 2))
    if own:
        cut = r.between(1, len(doors) - 1)
        doors = doors[cut:] + doors[:cut]
        if r.chance(0.5):
            doors.reverse()
    found = []
    for door in doors[:many]:
        result = "nobody" if r.chance(0.1) else "done"
        found += [(door, result)] * sum(row["door"] == door for row in rows)
    return found


def collects(s, found):
    """What the released code made of the messages of the drivers, and the vouchers."""
    store, r = s.store(CO, "crate_collects"), s.stream("stops")
    msg, voucher, vouchers, messages, doors = r.between(610000, 640000), r.between(2100, 2900), [], [], []
    for row in found:
        row.update(true=row["state"], voucher=None)
    for day in range(FIRST_BOOKING, 0):
        said = []
        for route in ROUTES:
            rows = sorted((x for x in found if x["route"] == route and x["day"] == day and x["state"] == "booked"),
                          key=lambda x: (x["door"], x["id"]))
            if not rows:
                continue
            first = day == OWN_ORDER_DAY and route == ROUTES[0]
            own = day >= OWN_ORDER_DAY and len({x["door"] for x in rows}) > 2 and (first or r.chance(0.8))
            for _ in range(50):
                visits = tour(r, rows, own)
                results = dict(visits)
                if not first or any(results.get(x["door"], "missed") != (visits[n][1] if n < len(visits) else "missed")
                                    for n, x in enumerate(rows)):
                    break
            ms = s.at(day, "10:00") + 1000 * r.between(0, 1800)
            for x in rows:
                x["true"] = results.get(x["door"], "missed")
            for n, (door, result) in enumerate(visits):
                ms += 1000 * r.between(200, 1500)
                said.append((ms, route, n + 1, door, result, rows[n]))
        for ms, route, seq, door, result, row in sorted(said, key=lambda x: x[:3]):
            msg += r.between(1, 4)
            tags = ["wrong-stop"] if row["door"] != door else []
            messages.append(("SM-%d" % msg, route, s.day(day), seq, row["id"], result, s.stamp(ms)))
            row["state"] = result
            s.mark("SM-%d" % msg, *tags)
            s.log("crate-collects", "ce-1", ms, "INFO", "stops", "stop taken msg=SM-%d route=%s seq=%d door=%s result=%s" % (
                msg, route, seq, door, result), *tags)
        if day in (-3, -2, -1):  # support, for customers who called about a day before
            for row in [x for x in found if x["day"] < day and x["true"] == "missed" and not x["voucher"]][1::4][:2]:
                voucher += 1
                row["voucher"] = ("CV-%d" % voucher, row["id"], VOUCHER, "open", s.day(day), "Sanne de Wit")
                row["by_hand"] = True
        ms = s.at(day, "22:00") + r.between(300, 2000)
        late = sorted((x for x in found if x["day"] == day and x["state"] == "booked"), key=lambda x: x["id"])
        for row in late:
            voucher, ms = voucher + 1, ms + r.between(3, 30)
            row["state"] = "missed"
            row["voucher"] = ("CV-%d" % voucher, row["id"], VOUCHER, "used" if day < -1 and r.chance(0.3) else "open", s.day(day),
                              "close")
            tags = ["wrong-stop"] if row["true"] != "missed" else []
            s.mark("CV-%d" % voucher, *tags)
            s.log("crate-collects", "ce-1", ms, "INFO", "close", "voucher given voucher=CV-%d booking=%s cents=%d" % (
                voucher, row["id"], VOUCHER), *tags)
        if weekday(day) != 6:
            s.log("crate-collects", "ce-1", ms + 40, "INFO", "close", "day closed day=%s not_visited=%d" % (s.day(day), len(late)))
        if day >= OWN_ORDER_DAY:
            doors += [(x[0], x[3]) for x in sorted(said, key=lambda x: x[:3])]
    s.sheet("doors", "msg,door\n" + "".join("%s,%s\n" % (m[0], door) for m, (_, door) in zip(messages[-len(doors):], doors)))
    for row in found:
        if row["true"] != row["state"]:
            s.mark(row["id"], "wrong-stop")
        store.execute("INSERT INTO bookings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            row["id"], row["order"], row["door"], row["route"], s.day(row["day"]), row["crates"], row["state"],
            row["from"]["id"] if row["from"] else None, s.stamp(row["made"])))
        if row["voucher"]:
            vouchers.append(row["voucher"])
    store.executemany("INSERT INTO stops VALUES (?, ?, ?, ?, ?, ?, ?)", messages)
    store.executemany("INSERT INTO vouchers VALUES (?, ?, ?, ?, ?, ?)", sorted(vouchers))
    store.commit()


def fees(s, found):
    """What the released run charged, a night at a time, and what was collected and paid back."""
    store, r = s.store(SW, "crate_fees"), s.stream("fees")
    number, charges = r.between(30100, 34000), []
    for row in found:
        state = row["state"] if row["state"] in ("booked", "cancelled", "moved") else "closed"
        store.execute("INSERT INTO bookings VALUES (?, ?, ?, ?, ?)", (
            row["id"], row["order"], state, row["from"]["id"] if row["from"] else None, s.stamp(row["made"])[:10]))
        row["charge"] = None
    for day in range(FIRST_BOOKING + 1, 1):
        ms = s.at(day, "02:50") + r.between(300, 2000)
        for row in found:
            if row["charge"] or row["made"] >= s.at(day) or (row["state"] == "cancelled" and row["gone"] < s.at(day)):
                continue
            number, ms = number + 1, ms + r.between(2, 30)
            out = next((d for d in range(day, 0) if weekday(d) == 2), None)
            row["charge"] = {"id": "CF-%d" % number, "day": day, "collected": out, "paid_back": False, "sent_back": False,
                             "line": ms}
            charges.append((row["charge"], row))
        if weekday(day) == 2 and day < 0:
            s.log("crate-fees", "cf-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "collect", "debit sent charges=%d" % sum(
                c["collected"] == day for c, _ in charges))
    for charge, row in charges:
        many = [x["charge"] for x in row["chain"] if x["charge"]]
        row["chain"][0]["due"] = 1
        tags = ["twice"] if len(many) > 1 else []
        s.mark(charge["id"], *tags)
        store.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, ?)", (
            charge["id"], row["id"], row["order"], COLLECT_FEE, s.day(charge["day"]),
            "open" if charge["collected"] is None else "collected",
            None if charge["collected"] is None else s.day(charge["collected"])))
        s.log("crate-fees", "cf-1", charge["line"], "INFO", "charge", "charged charge=%s booking=%s order=%s cents=%d" % (
            charge["id"], row["id"], row["order"], COLLECT_FEE), *tags)
    both = [c for c, row in charges if row["from"] and c["collected"] and row["from"]["charge"]["collected"]]
    for charge in both[1::4][:3]:
        charge["paid_back"] = True
        store.execute("INSERT INTO repayments VALUES (?, ?, ?, 'Sanne de Wit')", (charge["id"], COLLECT_FEE, s.day(-1)))
    store.commit()
    sent_back(s, charges, [
        c for c, row in charges if c in both and all(x["charge"]["collected"] and not x["charge"]["paid_back"]
                                                     for x in row["chain"] if x["charge"])])


def sent_back(s, charges, both):
    """The debits the bank sent back: a few of the customers who paid once, and one of the two of some who were charged
    twice. Only the log lines say so. both: the second charges of those who had both collected and nothing paid back."""
    r = s.stream("sent back")
    chain = {c["id"]: [x["charge"] for x in row["chain"] if x["charge"]] for c, row in charges}
    single = [c for c, _ in charges if len(chain[c["id"]]) == 1 and c["collected"] and c["day"] > -13]
    found = single[3::25] + [r.pick([c for c in chain[charge["id"]] if c["collected"]]) for charge in both[1::4][:4]]
    for number, charge in enumerate(sorted(found, key=lambda c: (c["collected"], c["line"]))):
        charge["sent_back"] = True
        s.log("crate-fees", "cf-1", s.at(charge["collected"], "09:00") + 1000 * (240 * number + r.between(0, 200)), "INFO", "bank",
              "debit came back charge=%s reason=%s" % (charge["id"], r.pick(("no_funds", "no_funds", "account_closed"))))
    s.sheet("sent_back", "charge\n" + "".join(c["id"] + "\n" for c in sorted(found, key=lambda c: int(c["id"][3:]))))


def door_complaints(s, found):
    """The reports about collections, with one thing behind each at most."""
    used, alone = set(), {}
    for row in found:
        alone.setdefault(row["order"], []).append(row)

    def pick(test, many=1):
        row = next(x for x in found if x["order"] not in used and len(alone[x["order"]]) == many and test(x))
        used.add(row["order"])
        return row

    lines = []
    row = pick(lambda x: x["true"] == "missed" and x["state"] == "done" and not x["voucher"])
    lines.append(("Order %s, the driver never came on %s, and we tell him that it is all done." % (row["order"], s.day(row["day"])),
                  "door"))
    row = pick(lambda x: x["from"] and x["charge"] and x["from"]["charge"] and x["charge"]["collected"] and not x["charge"][
        "paid_back"] and x["from"]["charge"]["collected"] and x["true"] == x["state"] and not any(
            y["charge"]["sent_back"] for y in x["chain"] if y["charge"]), 2)
    lines.append(("Order %s, 2.00 went off the account twice. He had his crates picked up once." % row["order"], "twice"))
    row = pick(lambda x: x["true"] == x["state"] == "nobody" and x["day"] >= OWN_ORDER_DAY)
    lines.append(("Order %s, was in the garden on %s when the driver rang, and wants the 5.00 other people get." % (
        row["order"], s.day(row["day"])), None))
    row = pick(lambda x: x["true"] == "done" and x["state"] == "missed" and x["voucher"][3] == "open" and x["day"] >= -4)
    lines.append(("Order %s, got a voucher because we did not come on %s. We did, he says, and is it a mistake?" % (
        row["order"], s.day(row["day"])), "door"))
    row = pick(lambda x: not x["from"] and x["charge"] and x["state"] != "moved" and all(
        len(y["chain"]) == 1 and y["charge"] and y["true"] == y["state"] for y in alone[x["order"]]), 2)
    lines.append(("Order %s, paid 2.00 for the crates two times. That can't be right." % row["order"], None))
    row = pick(lambda x: x["from"] and x["charge"] and x["from"]["charge"] and x["charge"]["collected"] is None
               and x["state"] == "booked", 2)
    lines.append(("Order %s, sees 2.00 twice in his account, and nobody was there yet." % row["order"], "twice"))
    return lines


def background(s):
    hosts = (("cd-1", "crate-deposits"), ("cd-2", "crate-deposits"), ("cr-1", "crate-refunds"), ("cb-1", "crate-books"),
             ("cc-1", "crate-counts"), ("pr-1", "pallet-returns"), ("ce-1", "crate-collects"), ("cf-1", "crate-fees"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 14)):
            s.log("crate-refunds", "cr-1", s.at(day, "06:00") + r.between(0, 40000000), "WARN", "feed",
                  "deposits taken over late seconds=%d" % r.between(20, 400))
        for _ in range(r.between(3, 9)):
            s.log("crate-books", "cb-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "feed",
                  "feed is slow, asked again seconds=%d" % r.between(5, 60))


def complaints(s, returns):
    """The numbered list of HB-2430: [(text, fault or None)], each from the records and with one thing behind it at most."""
    used = set()
    clean = lambda row: not row["refund"]["foreign"] and row["refund"]["cents"] == row["due"]
    alone = {}
    for row in returns:
        alone.setdefault(row["order"]["order"], []).append(row)

    def pick(test, single=True):
        found = next(row for row in returns if row["order"]["order"] not in used and test(row)
                     and (not single or len(alone[row["order"]["order"]]) == 1))
        used.add(found["order"]["order"])
        return found

    def crates(row, many=None):
        many = many or row["crates"]
        return "%d %s crate%s" % (many, row["order"]["size"], "" if many == 1 else "s")

    paid = lambda row: euro(row["order"]["crates"] * (row["order"]["cents"] or OLD[row["order"]["size"]]))
    order = lambda row: row["order"]["order"]
    old = lambda row: row["order"]["cents"] is None
    whole = lambda row: row["crates"] == row["order"]["crates"]
    owner = lambda row: POINTS[row["point"]]
    wrong = lambda row: row["refund"] and not row["refund"]["foreign"] and row["refund"]["sent"] is not None and whole(row)
    f2 = lambda row: row["skipped"] and not row["by_hand"]
    lines = []

    row = pick(lambda x: f2(x) and x["day"] in (-8, -7) and whole(x))
    lines.append(("Order %s, %s handed in %s, nothing on the account yet." % (order(row), crates(row), s.day(row["day"])), "hall"))
    row = pick(lambda x: wrong(x) and not old(x) and x["order"]["size"] == "small" and x["refund"]["cents"] < x["due"])
    lines.append(("Order %s, paid %s for the crates, got %s." % (order(row), paid(row), euro(row["refund"]["cents"])), "amount"))
    row = pick(lambda x: x["refund"] and x["refund"]["sent"] is None and x["day"] == -1 and clean(x))
    lines.append(("Order %s, brought %s back on %s and there is no money." % (order(row), crates(row), s.day(row["day"])), None))
    row = pick(lambda x: x["refund"] and x["refund"]["foreign"] and x["refund"]["day"] == -10 and x["refund"]["cents"] == x["due"])
    lines.append(("Shop in %s: on our statement there is a refund for order %s. We never sold that." % (
        owner(row).capitalize(), order(row)), "shop"))
    row = pick(lambda x: x["state"] == "damaged" and -9 <= x["day"] <= -3)
    lines.append(("Order %s, crates handed in %s, not a cent." % (order(row), s.day(row["day"])), None))
    row = pick(lambda x: x["refund"] and x["refund"]["sent"] is not None and clean(x) and not old(x) and not whole(x))
    lines.append(("Order %s, paid %s and got %s, that is not all of it." % (order(row), paid(row), euro(row["refund"]["cents"])),
                  None))
    row = pick(lambda x: wrong(x) and old(x) and x["order"]["size"] == "big" and x["refund"]["cents"] > x["due"]) if any(
        wrong(x) and old(x) and x["order"]["size"] == "big" and x["refund"]["cents"] > x["due"]
        and len(alone[order(x)]) == 1 for x in returns) else pick(
        lambda x: wrong(x) and x["order"]["size"] == "big" and x["refund"]["cents"] > x["due"])
    lines.append(("Order %s, an honest customer: got %s and is sure it was %s." % (order(row), euro(row["refund"]["cents"]),
                                                                                paid(row)), "amount"))
    second = next(x for name, rows in sorted(alone.items()) for x in rows if name not in used and len(rows) == 2 and f2(x)
                  and any(o["refund"] and o["refund"]["sent"] is not None and o["refund"]["day"] < x["day"] and clean(o)
                          for o in rows))
    used.add(order(second))
    lines.append(("Order %s, came in two goes. The first money is there, for %s of %s there is nothing." % (
        order(second), crates(second), s.day(second["day"])), "hall"))
    lines.append(("Shops in Gouda and Zwolle: 15 cents off for every refund since Monday, what is that?", None))
    row = pick(lambda x: x["refund"] and x["refund"]["foreign"] and x["refund"]["day"] == -10 and x["refund"]["cents"] == x["due"])
    lines.append(("Shop in %s: our customer of order %s has his money back, but it did not go off our account." % (
        row["order"]["shop"].capitalize(), order(row)), "shop"))
    row = pick(lambda x: x["refund"] and old(x) and x["refund"]["cents"] == x["due"] and x["refund"]["sent"] is not None
               and x["day"] >= -16)
    lines.append(("Shop in %s: a refund for %s on our statement. We have no such order." % (owner(row).capitalize(), order(row)),
                  None))
    row = pick(lambda x: f2(x) and x["day"] in (-4, -3) and x["order"]["size"] == "big" and whole(x))
    lines.append(("Order %s, %s, says the lady at the point scanned them on %s. Nothing came." % (
        order(row), crates(row), s.day(row["day"])), "hall"))
    row = pick(lambda x: x["order"]["day"] >= RATE_DAY and x["order"]["size"] == "big" and x["refund"] and clean(x)
               and x["refund"]["sent"] is not None and whole(x))
    lines.append(("Order %s, wants to know why a big crate costs him 3.00 when it said 2.50 last month." % order(row), None))
    row = pick(lambda x: wrong(x) and not old(x) and x["refund"]["day"] >= -5 and x["order"]["size"] == "small"
               and x["refund"]["cents"] < x["due"])
    lines.append(("Order %s, %s back, %s short." % (order(row), crates(row), euro(row["due"] - row["refund"]["cents"])), "amount"))
    return lines


def tracker(s, lines, hand):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2430, "bug", "open", s.at(-3, "09:20"), "Complaints about the crates",
             "Customers and shops both. I put them in one list so that nothing gets lost, and add to it.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "10:05"),
               "This is the transfer. Since last Thursday it goes to the bank in batches of 100 (crate-refunds 1.3.0), and what "
               "falls off the end of a batch is gone."),
              ("Sanne de Wit", s.at(-2, "09:30"),
               "The shops think it is the new fee for handling (HB-2438), that it goes off what the customer gets."),
              ("Sanne de Wit", s.at(-1, "16:40"), "20 now. They are not all the same thing if you ask me, and some may be nothing. "
               "The people who called need an answer, so I would like to know for each what it was.")], links=(2438, 2435))
    s.ticket(2431, "task", "done", s.on("2026-02-10T09:40"), "The night runs take longer every night",
             "The one for the refunds looks at every return there ever was. The one for the collections goes to the store for each "
             "booking by itself.",
             [("Mirela Dobre", s.on("2026-02-10T13:15"), "The hall gives out the numbers one by one, so the last number is all you "
               "need to keep."),
              ("Sander Kuipers", s.on("2026-02-12T14:00"), "The refunds are merged. Two seconds now."),
              ("Sander Kuipers", s.on("2026-02-27T09:40"), "The collections too, one question for all of them. While I was there: one "
               "that is made and done on the same day was never paid for, and now it is.")])
    s.ticket(2432, "task", "done", s.at(-16, "11:00"), "New deposits: 3.00 for a big crate, 1.20 for a small one",
             "From Wednesday next week. Big ones get lost too often, and nobody wants to pay 1.50 for a small one.",
             [("Mirela Dobre", s.at(-9, "00:10"), "Set for the checkout and for the refunds, so they agree.")])
    s.ticket(2433, "task", "done", s.at(-24, "10:30"), "Hand a crate in at any pickup point",
             "Until now a crate goes back to a point of the shop it came from. Customers find that silly.",
             [("Noor Haddou", s.at(-20, "15:20"), "For the shops nothing changes: the shop that sold the order holds the deposit, "
               "wherever the crate comes in."),
              ("Mirela Dobre", s.at(-11, "08:30"), "The points know, it starts today.")])
    s.ticket(2434, "task", "done", s.at(-28, "09:15"), "Second intake hall in Tilburg",
             "Utrecht is full. Crates of the points in the south go to Tilburg.",
             [("Mirela Dobre", s.at(-12, "14:45"), "The scanners are there. It is `in-2` and has numbers of its own, so the two never "
               "wait for each other."),
              ("Mirela Dobre", s.at(-10, "07:20"), "Open. Breda and Venlo send their crates there from today.")])
    s.ticket(2435, "task", "done", s.at(-3, "13:00"), "Money from the till for customers who could not wait",
             "The ones who called more than once.",
             [("Sanne de Wit", s.at(-1, "15:10"), "Paid %d returns in full from the till: %s. They are in `by_hand`, please don't let "
               "them get it twice." % (len(hand), ", ".join(row["id"] for row in hand)))])
    s.ticket(2436, "task", "open", s.at(-6, "11:30"), "Crate deposits for the quarterly figures",
             "On %s I take the refunds and the accounts of the shops for the quarter out of the stores, as they stand then. "
             "What a customer still has to get, or what is on the account of the wrong shop, ends up in the figures that way." % s.day(5))
    s.ticket(2437, "task", "open", s.at(-7, "10:10"), "Pallets go to Tilburg as well",
             "Same as the crates (HB-2434). Carriers from the south unload in Tilburg from %s on." % s.day(4),
             [("Mirela Dobre", s.at(-2, "11:20"), "The scanners for pallets are in place. Nothing to change on our side as far as I "
               "know.")], links=(2434,))
    s.ticket(2438, "task", "done", s.at(-18, "14:30"), "Shops pay 15 cents for the handling of a refund",
             "Agreed with the shops. It starts on a Monday, so that a statement has it for a whole week or not at all.",
             [("Noor Haddou", s.at(-4, "00:20"), "Set. It is a line of its own in the books of the shop, the customer does not notice "
               "it.")])
    s.ticket(2439, "bug", "done", s.on("2026-02-16T08:50"), "Refunds and books stop at orders of the old shop system",
             "Order W-005120 came back, and both night runs fell over it.",
             [("Noor Haddou", s.on("2026-02-17T16:00"), "The books had no charge to look the shop up with. We have the point it came "
               "in at, that does it for all of them."),
              ("Sander Kuipers", s.on("2026-02-19T10:30"), "And the refunds had no amount. They take it from the settings now, that "
               "is the same 2.50 and 1.50.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        if prod is not None:
            s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("crate-deposits", CO, "1.0.0", "crates: a deposit per order", "Mirela Dobre", -58, -57)
    out("crate-refunds", SW, "1.0.0", "crates: give the deposit back", "Sander Kuipers", -58, -56)
    out("crate-books", LS, "1.0.0", "crates: the books of the shops", "Noor Haddou", -57, -56)
    out("crate-counts", LS, "1.0.0", "crates: how many come back", "Noor Haddou", -52, -50)
    out("crate-collects", CO, "1.0.0", "crates: collect them at the door", "Mirela Dobre", -46, -45)
    out("crate-fees", SW, "1.0.0", "crates: the fee for a collection", "Sander Kuipers", -46, -45)
    out("crate-collects", CO, "1.1.0", DOOR, "Mirela Dobre", -23, -21)
    out("crate-fees", SW, "1.1.0", FEES, "Sander Kuipers", -20, -19)
    out("crate-books", LS, "1.1.0", SHOP, "Noor Haddou", -28, -27)
    out("crate-refunds", SW, "1.2.0", AMOUNT, "Sander Kuipers", -26, -25)
    out("pallet-returns", SW, "1.0.0", PALLETS, "Mirela Dobre", -23, -22)
    out("crate-books", LS, "1.2.0", FEE, "Noor Haddou", -16, -15, "not-fee")
    out("crate-refunds", SW, "1.3.0", BATCHES, "Sander Kuipers", -13, BATCH_DAY, "not-batches", "release-batches")
    for job in ("crate-deposits", "crate-refunds"):
        for env, day in (("staging", -12), ("prod", RATE_DAY)):
            for size, cents in sorted(NEW.items()):
                s.setting(job, env, s.at(day, "00:05"), "cents_per_crate." + size, cents, "Mirela Dobre", "HB-2432")
    for key, day, why in (("own_order", OWN_ORDER_DAY, "the drivers asked for it"),
                          ("customers_move", MOVE_DAY, "fewer calls for the desk")):
        for env, before in (("staging", 3), ("prod", 0)):
            s.setting("crate-collects", env, s.at(day - before, "06:30"), key, True, "Mirela Dobre", why)
    s.setting("crate-books", "staging", s.at(-15, "15:00"), "fee_cents", FEE_CENTS, "Noor Haddou", "HB-2438")
    s.setting("crate-books", "prod", s.at(FEE_DAY, "00:15"), "fee_cents", FEE_CENTS, "Noor Haddou", "HB-2438")


def build(s):
    orders = sales(s) + old_sales(s)
    returns = come_back(s, orders)
    copy_deposits(s, orders)
    made, hand = refunds(s, returns)
    s.store(SW, "crate_refunds").commit()
    books(s, orders, made)
    counts(s, returns)
    pallets(s)
    collections = bookings(s)
    collects(s, collections)
    fees(s, collections)
    background(s)
    lines = complaints(s, returns) + door_complaints(s, collections)
    tracker(s, lines, hand)
    releases(s)
    s.fault("amount", (SW, AMOUNT, ["settlement_worker/crate_refunds/amounts.py", _RUN]), (s.day(-9), s.day(-10)),
            ("wrong-amount",))
    s.fault("hall", (SW, CURSOR, [_RUN]), (s.day(-10), s.day(-9)), ("skipped",))
    s.fault("shop", (LS, SHOP, [_BOOK]), (s.day(-10), s.day(-11)), ("wrong-shop",))
    s.fault("door", (CO, DOOR, [_STOPS]), s.day(OWN_ORDER_DAY), ("wrong-stop",))
    s.fault("twice", (SW, FEES, [_CHARGE]), (s.day(MOVE_DAY + 1), s.day(MOVE_DAY)), ("twice",))
    s.lead("batches", "the transfer in batches of 100, release 1.3.0 of crate-refunds", r"batch|1\.3\.0|transfer",
           ["before-batches", "not-batches"])
    s.lead("fee", "the handling fee, HB-2438", r"\bfee|handling|2438", ["before-fee", "not-fee"])
    s.neighbour(SW, PALLETS)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)

# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "amount": {
        -130: "the day of an old deposit, paid and recorded rightly",
        -20: "stock moved before the release with the fault, counted rightly",
        -8: "the wrong refund was sent, after it was written",
    },
    "door": {
        -20: "stock moved before the release with the fault, counted rightly",
        -15: "the booking was made, rightly, before a stop was written wrong",
    },
    "hall": {
        -129: "the day of an old deposit, paid and recorded rightly",
        -20: "stock moved before the release with the fault, counted rightly",
        -3: "a refund settled by hand, after the first wrong record",
    },
    "shop": {
        **dict.fromkeys((-39, -38), "the day of an old deposit, paid and recorded rightly"),
        -20: "stock moved before the release with the fault, counted rightly",
        -3: "a crate count taken after the first wrong record",
    },
    "twice": {
        **dict.fromkeys((-20, -18), "stock moved before the release with the fault, counted rightly"),
        -9: "the first charge of a booking, for the day it had then, which was right",
        **dict.fromkeys((-2, -1), "bookings and records from after the first double charge"),
    },
}
