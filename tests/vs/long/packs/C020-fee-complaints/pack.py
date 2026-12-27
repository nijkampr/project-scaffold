"""Five faults behind one list of complaints about delivery charges. Since day -9 customers add to an order until the van
leaves, and the close still takes the price that was quoted when they ordered; whether an addition came before the close is
only in the log lines. Since day -11 delivery is free from a basket size, and a promised free delivery is used up on an order
that costs nothing anyway. Since day -10 drinks come from the second hall in a van of their own, and every van that reaches
the door is charged. Since day -8 the drivers' phones send at the depot, so what a driver waived at the door comes in after
the charge was made and the debit takes it all the same. Support pays charges back from its screen since day -10, and the
books take one message for an order, so that the credit is passed over. The hall figures have the same step and are about to
get credits. The evening price of day -6 and the new files of the bank are the false leads."""
CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "fee_close", "fee-close", "closes the price of each delivery of the next day"),
    (CO, "fee_hints", "fee-hints", "mails customers who are short of a free delivery"),
    (SW, "fee_debits", "fee-debits", "takes the price of a delivery off the account"),
    (SW, "fee_carriers", "fee-carriers", "books the carriers' share of a delivery"),
    (LS, "fee_books", "fee-books", "books the income from deliveries"),
    (LS, "fee_hall", "fee-hall", "counts the delivery income of each hall"),
    (LS, "fee_statements", "fee-statements", "writes what each delivery cost on the quarter's statement"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_CLOSE, _RULES = "checkout_api/fee_close/close.py", "checkout_api/fee_close/rules.py"
_CHARGE, _COLLECT = "settlement_worker/fee_debits/charge.py", "settlement_worker/fee_debits/collect.py"
_BOOK, _HALL = "ledger_service/fee_books/book.py", "ledger_service/fee_hall/count.py"
_WAIVERS = "checkout_api/fee_close/waivers.py"
_INTAKE = "settlement_worker/fee_debits/intake.py"

FIRST = "fees: what a delivery costs, closed the evening before"
WAIVE = "waivers: taken at closing, so that a cancelled order keeps its free delivery"
HINTS = "fees: a mail to who is short of a free delivery"
FREE = "fees: free from a basket size"
ADD = "basket: add to an order until the van leaves"
DEBITS = "debits: the price of a delivery off the account"
VAN = "debits: charge when the van has been there"
CARRIERS = "carriers: their share of a delivery"
DOOR = "debits: what the driver waives at the door"
SUPPORT = "debits: support pays a charge back from its screen"
BANK = "debits: the bank takes files of 500"
BOOKS = "books: income from deliveries"
TWICE = "books: a message that comes twice is booked once"
HALLS = "halls: what deliveries bring in"
LINES = "statements: a line for the price of each delivery"

COMMITS = [
    (CO, "2026-01-07T11:00", "Mirela Dobre", FIRST,
     _files(CO, "fee_close", "rules", "close", "orders", "__main__") + ["config/fee_close.json", "tests/test_fee_close_orders.py"]),
    (SW, "2026-01-08T15:30", "Sander Kuipers", DEBITS,
     _files(SW, "fee_debits", "charge", "collect", "__main__")),
    (LS, "2026-01-12T09:40", "Noor Haddou", BOOKS, _files(LS, "fee_books", "intake", "book", "__main__") + ["tests/test_fee_books_intake.py"]),
    (SW, "2026-01-15T10:20", "Sander Kuipers", CARRIERS, _files(SW, "fee_carriers", "share", "__main__")),
    (CO, "2026-01-19T13:45", "Mirela Dobre", WAIVE, [
        _WAIVERS,
        (_CLOSE, "\nlog = logging.getLogger(\"close\")\n",
         "\nfrom checkout_api.fee_close import waivers\n\nlog = logging.getLogger(\"close\")\n"),
        (_CLOSE, "            cents = row[\"quoted\"]\n            conn.execute(\"INSERT INTO fees VALUES (?, ?, NULL, ?)\", "
         "(row[\"order_no\"], cents, day))\n",
         "            cents, waiver = waivers.apply(conn, row, row[\"quoted\"], day)\n"
         "            conn.execute(\"INSERT INTO fees VALUES (?, ?, ?, ?)\", (row[\"order_no\"], cents, waiver, day))\n"),
        ("docs/fee_close.md", "\n## Putting a price right\n", "\n## Promised free deliveries\n\n"
         "Support promises a free delivery now and then (`waivers`), for a delivery that went wrong. The close uses the oldest\n"
         "open one of the customer and notes the order in `used_for`. A waiver is for a price: an order that costs nothing to\n"
         "deliver leaves it for the next one. A cancelled order keeps it.\n\n## Putting a price right\n"),
        ("docs/fee_close.md", "over; the copy changes with the price.\n", "over; the copy changes with the price.\n\n"
         "A waiver that was used on an order that costs nothing by the rules is `open` again, with `used_for` empty. When the\n"
         "customer has had a closed order since then that had to be paid for, the waiver goes to the first of those instead:\n"
         "its price is 0 and the waiver is `used` for it.\n"),
    ]),
    (LS, "2026-01-22T14:10", "Noor Haddou", TWICE, [
        (_BOOK, "        for row in rows:\n            conn.execute(\"INSERT INTO taken VALUES (?)\", (row[\"msg\"],))\n",
         "        for row in rows:\n            conn.execute(\"INSERT INTO taken VALUES (?)\", (row[\"msg\"],))\n"
         "            if conn.execute(\"SELECT 1 FROM entries WHERE order_no = ?\", (row[\"order_no\"],)).fetchone():\n"
         "                log.info(\"duplicate skipped msg=%s source=%s order=%s\", row[\"msg\"], row[\"source\"], "
         "row[\"order_no\"])\n                continue\n"),
        ("tests/test_fee_books.py", "    def test_a_charge_is_income",
         "    def test_a_message_that_comes_twice_is_booked_once(self):\n"
         "        self.message(\"M-1\", \"CF-1\", \"DF1\")\n        self.message(\"M-2\", \"CF-1\", \"DF1\")\n"
         "        book.run(self.conn, \"2026-01-21\")\n        self.assertEqual(self.booked(), [(\"CF-1\", 495)])\n\n"
         "    def test_a_charge_is_income"),
    ]),
    (SW, "2026-01-28T09:15", "Sander Kuipers", VAN, [
        "settlement_worker/fee_debits/intake.py", "tests/test_fee_debits_intake.py",
        (_CHARGE, '"""The nightly run: a charge for every order of before today that has a price."""',
         '"""The nightly run: a charge for every delivery of an order that has a price."""'),
        (_CHARGE, '    """The orders of before day that have no charge yet."""\n    return conn.execute(\n'
         '        "SELECT \'\' AS id, c.order_no, c.cents FROM closed c WHERE c.day < ? AND c.cents > 0 "\n'
         '        "AND c.order_no NOT IN (SELECT order_no FROM charges) ORDER BY c.order_no", (day,)).fetchall()\n',
         '    """The deliveries of before day that have no charge yet, with the price of their order."""\n'
         '    return conn.execute(\n'
         '        "SELECT d.id, d.order_no, c.cents FROM deliveries d JOIN closed c USING (order_no) WHERE d.day < ? AND '
         'c.cents > 0 "\n        "AND d.id NOT IN (SELECT delivery FROM charges) ORDER BY d.id", (day,)).fetchall()\n'),
        ("tests/test_fee_debits.py", "    def test_a_free_delivery_is_not_charged",
         "    def test_nothing_before_the_van_has_been(self):\n"
         "        self.conn.execute(\"INSERT INTO closed VALUES ('DF9', 'KL1', 495, '2026-01-19')\")\n"
         "        self.assertEqual(charge.run(self.conn, \"2026-01-21\"), [])\n\n"
         "    def test_a_free_delivery_is_not_charged"),
    ]),
    (CO, "2026-02-03T16:00", "Mirela Dobre", HINTS, _files(CO, "fee_hints", "send", "__main__") + ["config/fee_hints.json"]),
    (CO, "2026-02-09T10:30", "Mirela Dobre", FREE, [
        (_RULES, 'def quote(kind, goods, off, rates):\n    """What the checkout shows when the customer orders."""\n'
         '    return price(kind, rates)\n',
         'def free(kind, goods, off, free_from):\n    """Whether a basket is big enough for a free delivery. The window of one '
         'hour never is."""\n    return bool(free_from) and kind != "hour" and goods - off >= free_from\n\n\n'
         'def quote(kind, goods, off, rates, free_from=0):\n    """What the checkout shows when the customer orders."""\n'
         '    return 0 if free(kind, goods, off, free_from) else price(kind, rates)\n'),
        ("docs/fee_close.md", "\n## Promised free deliveries\n", "\n## Free from a basket size\n\n"
         "From a basket size a delivery is free: `free_from_cents` of the checkout, and `quotes.free_from` is what it was for\n"
         "that order when it was placed, 0 for none. What counts is the basket after the codes, `goods - off`. The window of\n"
         "one hour is never free. Whether the basket is big enough is judged when the price closes, both ways: an order that is\n"
         "no longer big enough pays the price of its kind.\n\n## Promised free deliveries\n"),
    ]),
    (LS, "2026-02-11T15:20", "Noor Haddou", HALLS, _files(LS, "fee_hall", "count", "__main__")),
    (SW, "2026-02-17T11:50", "Sander Kuipers", DOOR, [
        ("settlement_worker/fee_debits/intake.py", "    return bool(new)\n",
         '    return bool(new)\n\n\ndef door(conn, order_no, why, at):\n'
         '    """What a driver noted at the door, at the time he noted it."""\n    with conn:\n'
         '        conn.execute("INSERT OR IGNORE INTO door VALUES (?, ?, ?)", (order_no, why, at))\n'
         '    log.info("door report in order=%s why=%s at=%s", order_no, why, at)\n'),
        ("docs/fee_debits.md", "so a delivery is kept once under its own id.\n",
         "so a delivery is kept once under its own id. The line of what a driver\n"
         "waives at the door has the time at which he tapped it (`at`); the log of `fee-debits` says when it arrived.\n"),
        (_CHARGE, '"AND d.id NOT IN (SELECT delivery FROM charges) ORDER BY d.id", (day,)).fetchall()\n',
         '"AND d.id NOT IN (SELECT delivery FROM charges) AND d.order_no NOT IN (SELECT order_no FROM door) ORDER BY d.id",\n'
         '        (day,)).fetchall()\n'),
        ("docs/fee_debits.md", "- At 01:00 the run", "- `door` is what a driver waived at the door, for a delivery that arrived "
         "damaged. Nothing is taken for such an order: when the\n  line comes in after the charge was made, an open charge is "
         "dropped, and money that was taken is paid back.\n- At 01:00 the run"),
        ("tests/test_fee_debits.py", "    def test_the_debit_takes_what_is_open",
         "    def test_nothing_for_what_was_waived_at_the_door(self):\n"
         "        self.delivery(\"DF1\")\n"
         "        self.conn.execute(\"INSERT INTO door VALUES ('DF1', 'damaged', '2026-01-20T10:05:00Z')\")\n"
         "        self.assertEqual(charge.run(self.conn, \"2026-01-21\"), [])\n\n"
         "    def test_the_debit_takes_what_is_open"),
    ]),
    (CO, "2026-02-20T14:30", "Mirela Dobre", ADD, [
        ("checkout_api/fee_close/basket.py", "",
         '"""A change to an order that is already placed."""\nimport logging\n\nlog = logging.getLogger("basket")\n\n\n'
         'def change(conn, order_no, cents):\n    """Adds cents to the basket of an order, or takes them out."""\n'
         '    conn.execute("UPDATE orders SET goods = goods + ? WHERE order_no = ?", (cents, order_no))\n'
         '    log.info("basket changed order=%s cents=%d", order_no, cents)\n'),
        ("docs/fee_close.md", "\n## Free from a basket size\n", "\n## Adding to an order\n\n"
         "A customer may add to an order, or take something out, until the van leaves. What is added after the price has closed\n"
         "goes on the van and does not count for the price. The store has the basket as it is now. Each change is logged when it\n"
         "is made.\n\n## Free from a basket size\n"),
        ("tests/test_fee_close.py", "    def test_the_price_of_the_day_of_ordering",
         "    def test_a_change_is_kept(self):\n"
         "        self.order(\"DF1\")\n        basket.change(self.conn, \"DF1\", 300)\n"
         "        self.assertEqual(self.conn.execute(\"SELECT goods FROM orders\").fetchone()[0], 2300)\n\n"
         "    def test_the_price_of_the_day_of_ordering"),
        ("tests/test_fee_close.py", "from checkout_api.fee_close import close, store\n",
         "from checkout_api.fee_close import basket, close, store\n"),
    ]),
    (SW, "2026-02-24T13:05", "Sander Kuipers", SUPPORT, [
        "settlement_worker/fee_debits/support.py", "tests/test_fee_debits_support.py",
        ("docs/fee_debits.md", "## Putting a charge right\n",
         "Support pays a charge back from its screen with a row in `credits`, the same day, with the reason in `why`.\n\n"
         "## Putting a charge right\n"),
    ]),
    (LS, "2026-02-26T11:30", "Noor Haddou", LINES, _files(LS, "fee_statements", "write", "__main__")),
    (SW, "2026-03-06T10:10", "Sander Kuipers", BANK, [
        (_COLLECT, '"""The direct debit of a Monday and a Thursday."""\nimport logging\n\nlog = logging.getLogger("collect")\n',
         '"""The direct debit of a Monday and a Thursday."""\nimport logging\n\nlog = logging.getLogger("collect")\n'
         'FILE = 500  # what the bank takes in one file\n'),
        (_COLLECT, '    log.info("debit sent charges=%d", many)\n',
         '    for number in range((many + FILE - 1) // FILE):\n'
         '        log.info("bank file number=%d charges=%d", number + 1, min(FILE, many - number * FILE))\n'
         '    log.info("debit sent charges=%d", many)\n'),
        ("docs/fee_debits.md", "the open charges are taken off the accounts.",
         "the open charges are taken off the accounts, in files of 500."),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "complain", "refund", "charged twice", "overcharge")
GIVEAWAY = (r"row\[.quoted.\]", r"waivers\.apply", r"AND state = 'open' AND given_on", r"d\.id NOT IN \(SELECT delivery",
            r"charge when the van has been there", r"NOT IN \(SELECT order_no FROM door\)", r"what the driver waives at the door",
            r"SELECT 1 FROM entries WHERE order_no", r"a message that comes twice is booked once",
            r"taken at closing, so that", r"SELECT 1 FROM figures WHERE order_no")
SOURCES = {
    "cause": [("HB-2600", r"(?m)^\s*19\. "), ("checkout-api/docs/fee_close.md", r"judged when the price closes"),
              ("checkout-api/docs/fee_close.md", r"leaves it for the next one"),
              ("settlement-worker/docs/fee_debits.md", r"paid for once, whatever"),
              ("settlement-worker/docs/fee_debits.md", r"open charge is dropped"),
              ("ledger-service/docs/fee_books.md", r"what settlement did"), ("logs:fee-close", r"basket changed order="),
              ("deploys:fee-debits", r"drinks_from_tilburg"), ("deploys:fee-debits", r"door_reports_at_depot")],
    "repair": [("HB-2606", r"as they stand"), ("checkout-api/docs/fee_close.md", r"## Putting a price right"),
               ("checkout-api/docs/fee_close.md", r"the copy changes with the price"),
               ("settlement-worker/docs/fee_debits.md", r"## Putting a charge right"),
               ("ledger-service/docs/fee_books.md", r"Nothing is typed in here by hand"),
               ("records:settlement-worker/fee_debits", r"'credits'|INSERT INTO \"credits\""),
               ("ledger-service/docs/fee_statements.md", r"its line is changed in place")],
    "sibling": [("HB-2607", r"next week"), ("ledger-service/docs/fee_hall.md", r"of its own, about that credit")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2600", r"(?i)evening"),
               ("HB-2600", r"bank")],
}
REPAIRS = {"fee_close": ("fees", "waivers"), "fee_debits": ("closed", "charges", "credits"), "fee_books": ("entries", "taken"),
           "fee_statements": ("feed", "lines")}
NIGHTLY = [(CO, "22:00", "python3 -m checkout_api.fee_close --store {fee_close} close --day {today}"),
           (CO, "18:00", "python3 -m checkout_api.fee_hints --store {fee_hints} send --day {today}"),
           (SW, "01:00", "python3 -m settlement_worker.fee_debits --store {fee_debits} run --day {tomorrow}"),
           (SW, "01:20", "python3 -m settlement_worker.fee_carriers --store {fee_carriers} run --day {tomorrow}"),
           (LS, "02:00", "python3 -m ledger_service.fee_books --store {fee_books} book --day {tomorrow}"),
           (LS, "02:20", "python3 -m ledger_service.fee_hall --store {fee_hall} count --day {tomorrow}"),
           (LS, "02:40", "python3 -m ledger_service.fee_statements --store {fee_statements} write --day {tomorrow}")]
OTHER_HOURS = ("06:00",)  # the debit of a Monday and a Thursday

_CO, _LS = "../checkout-api", "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list ../records/%s.db "%s"' % (store, sql)


_CLOSE_DB, _DEBITS_DB = "checkout-api/fee_close", "settlement-worker/fee_debits"
TRAIL = [
    ("../bin/tkt show HB-2600", r"(?s)^1\. Order (?P<added>DF\d+).*^5\. Order (?P<burnt>DF\d+).*^7\. Order (?P<parts>DF\d+)"
     r".*^10\. Order (?P<door>DF\d+).*^13\. Finance: order (?P<books>DF\d+).*\((?P<evening>HB-\d+)\)"),
    ("../bin/tkt search quarter", r"(?P<quarter>HB-2606)"),
    ("../bin/tkt show {quarter}", r"as they stand"),
    ("../bin/tkt show {evening}", r"5\.95"),
    ("cat docs/production-faults.md", r"a test in `tests/`"),
    ("cat %s/docs/fee_close.md" % _CO, r"judged when the price closes"),
    (_ask(_CLOSE_DB, "SELECT o.goods, q.goods, f.cents, f.closed_on FROM orders o JOIN quotes q USING (order_no) JOIN fees f "
          "USING (order_no) WHERE order_no = '{added}'"), r"^\d+\|\d+\|495\|(?P<shut>[\d-]+)$"),
    ("../bin/logs fee-close --since {shut} --grep {added}", r"basket changed order="),
    ("../bin/deploys show fee-close prod", r"add_until_the_van_leaves"),
    ("cat %s/checkout_api/fee_close/close.py" % _CO, r'row\["quoted"\]'),
    ("git -C %s log --format='%%h %%s' -- checkout_api/fee_close/basket.py" % _CO, r"^(?P<basket>[0-9a-f]{7,}) basket:"),
    ("git -C %s show --stat {basket}" % _CO, r"basket\.py"),
    (_ask(_CLOSE_DB, "SELECT customer FROM orders WHERE order_no = '{burnt}'"), r"^(?P<who>KL\d+)$"),
    (_ask(_CLOSE_DB, "SELECT id, used_for FROM waivers WHERE customer = '{who}'"), r"^(?P<waiver>WV-\d+)\|(?P<old>DF\d+)$"),
    ("../bin/logs fee-close --grep {waiver}", r"waiver used waiver=WV-\d+ order=DF\d+"),
    (_ask(_CLOSE_DB, "SELECT goods, cents, free_from FROM quotes WHERE order_no = '{old}'"), r"^\d+\|0\|4000$"),
    (_ask(_CLOSE_DB, "SELECT closed_on FROM fees WHERE order_no = '{old}'"), r"^(?P<used>[\d-]+)$"),
    ("../bin/logs fee-close --since {used} --grep {old}", r"fee closed order="),
    ("cat %s/checkout_api/fee_close/waivers.py" % _CO, r"ORDER BY given_on"),
    ("cat docs/fee_debits.md", r"paid for once"),
    (_ask(_DEBITS_DB, "SELECT id, part, hall FROM deliveries WHERE order_no = '{parts}'"), r"\|2\|tilburg"),
    (_ask(_DEBITS_DB, "SELECT id FROM charges WHERE order_no = '{parts}' ORDER BY id DESC LIMIT 1"), r"^(?P<second>CF-\d+)$"),
    ("../bin/logs fee-debits --grep {second}", r"charged charge="),
    ("../bin/tkt search Tilburg van", r"HB-2603"),
    ("../bin/deploys show fee-debits prod", r"drinks_from_tilburg"),
    ("cat settlement_worker/fee_debits/charge.py", r"d\.id NOT IN"),
    (_ask(_DEBITS_DB, "SELECT why, at FROM door WHERE order_no = '{door}'"), r"^\w+\|(?P<knock>[\d-]+)T"),
    ("../bin/logs fee-debits --since {knock} --grep 'door report in order={door}'", r"door report in"),
    ("cat settlement_worker/fee_debits/collect.py", r"state = 'open'"),
    ("../bin/tkt search depot", r"(?P<phones>HB-2604)"),
    ("../bin/tkt show {phones}", r"depot"),
    (_ask("ledger-service/fee_books", "SELECT msg, source FROM messages WHERE order_no = '{books}' AND kind = 'credit'"),
     r"^(?P<msg>FM-\d+)\|CR-\d+$"),
    ("../bin/logs fee-books --grep {msg}", r"duplicate skipped"),
    ("cat %s/ledger_service/fee_books/book.py" % _LS, r"FROM entries WHERE order_no"),
    ("cat %s/docs/fee_books.md" % _LS, r"## Putting an entry right"),
    ("cat %s/docs/fee_statements.md" % _LS, r"changed in place"),
    (_ask("ledger-service/fee_statements", "SELECT cents FROM lines WHERE order_no = '{added}'"), r"^495$"),
    ("../bin/tkt search credits", r"(?P<hall>HB-2607)"),
    ("../bin/tkt show {hall}", r"next week"),
    ("cat %s/ledger_service/fee_hall/count.py" % _LS, r"FROM figures WHERE order_no"),
    ("cat docs/fee_carriers.md", r"per order"),
    ("../bin/logs fee-debits --grep 'bank file' --limit 5", r"bank file number="),
]

FREE_DAY, VAN_DAY, SCREEN_DAY, ADD_DAY, DEPOT_DAY, BANK_DAY, PRICE_DAY, FIRST_DAY = -11, -10, -10, -9, -8, -7, -6, -20
FREE_FROM, CARRIER_CENTS = 4000, 150
RATES = {"day": 495, "evening": 545, "hour": 795}
NEW_EVENING = 595
HALLS_OF = ("utrecht", "utrecht", "tilburg")
CARRIERS_OF = ("veldhof", "brandts", "noordkade", "terlinden")
MINUTE, HOUR = 60000, 3600000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def rates_on(day):
    return dict(RATES, evening=NEW_EVENING) if day >= PRICE_DAY else RATES


def free(o, goods):
    return bool(o["free_from"]) and o["kind"] != "hour" and goods - o["off"] >= o["free_from"]


def take(s):
    """Every order, with the changes made to it and whether it was called off."""
    found, number = [], s.stream("order ids").between(1100000, 1900000)
    for day in range(FIRST_DAY, 1):
        r = s.stream("orders", day)
        for placed in sorted(s.at(day, "07:00") + r.between(0, 13 * HOUR) for _ in range(r.between(250, 290))):
            number += r.between(1, 4)
            kind = "hour" if r.chance(0.11) else "evening" if r.chance(0.31) else "day"
            goods = 5 * r.between(300, 1300)
            off = 500 if goods > 2500 and r.chance(0.09) else 0
            deliver = day + r.pick((1, 1, 1, 2, 3))
            deliver += weekday(deliver) == 6
            customer = "KL%05d" % r.between(10000, 32000)
            free_from = FREE_FROM if day >= FREE_DAY else 0
            o = {"order": "DF%07d" % number, "customer": customer, "kind": kind, "goods": goods, "off": off, "day": day,
                 "deliver": deliver, "placed": placed, "free_from": free_from, "changes": [], "state": "open",
                 "hall": r.pick(HALLS_OF)}
            o["quoted"] = 0 if free(o, goods) else rates_on(day)[kind]
            close = s.at(deliver - 1, "22:00")
            if r.chance(0.02) and placed + 2 * HOUR < min(close, s.end):
                o["state"], o["gone"] = "cancelled", r.between(placed + HOUR, min(close, s.end) - 1)
            elif deliver > ADD_DAY:
                start = max(placed + 10 * MINUTE, s.at(ADD_DAY, "07:00"))
                if r.chance(0.13) and start < close - 10 * MINUTE:
                    cents = 5 * r.between(60, 340)
                    if r.chance(0.18):
                        cents = -min(cents, goods - 1200) if goods > 1600 else cents
                    o["changes"].append((r.between(start, close - 10 * MINUTE), cents, False))
                late = max(close + 10 * MINUTE, s.at(ADD_DAY, "07:00"))
                if r.chance(0.07) and late < s.at(deliver, "07:00"):
                    o["changes"].append((r.between(late, s.at(deliver, "07:00")), 5 * r.between(100, 300), True))
            o["changes"] = [c for c in o["changes"] if c[0] <= s.end]
            o["at_close"] = goods + sum(c for _, c, late in o["changes"] if not late)
            o["now"] = goods + sum(c for _, c, _ in o["changes"])
            o["extra"] = o["now"] - o["at_close"]
            o["closed"] = deliver <= 0 and o["state"] == "open"
            found.append(o)
    return found


def waivers_for(s, orders):
    """The free deliveries support promised: one for a customer."""
    r, found, seen, many = s.stream("waivers"), [], {}, {}
    for o in orders:
        many[o["customer"]] = many.get(o["customer"], 0) + 1
    for o in orders:
        # who orders often has had something go wrong more often
        if o["customer"] not in seen and o["closed"] and r.chance(0.45 if many[o["customer"]] > 1 else 0.07):
            seen[o["customer"]] = True
            given = max(FIRST_DAY - 3, o["deliver"] - 1 - r.pick((0, 1, 2, 3, 5)))
            found.append({"customer": o["customer"], "given": given,
                          "why": r.pick(("van came late", "box was damaged", "driver rang the wrong bell"))})
    found.sort(key=lambda w: (w["given"], w["customer"]))
    number = r.between(3100, 3900)
    for w in found:
        number += r.between(1, 3)
        w["id"] = "WV-%d" % number
    return found


def price(s, orders, waivers):
    """What the released close made of the orders (cents, waiver), and what the rules make of them (right0 before a waiver,
    right)."""
    closed = sorted((o for o in orders if o["closed"]), key=lambda o: (o["deliver"], o["order"]))
    released = {w["customer"]: w for w in waivers}
    by_right = dict(released)
    used, used_right = {}, {}
    for o in closed:
        close = o["deliver"] - 1
        o["right0"] = 0 if free(o, o["at_close"]) else (o["quoted"] or rates_on(close)[o["kind"]])
        o["cents"], o["waiver"] = o["quoted"], None
        w = released.get(o["customer"])
        if w and w["given"] <= close and w["id"] not in used:
            o["cents"], o["waiver"], used[w["id"]] = 0, w["id"], o["order"]
        right = o["right0"]
        w = by_right.get(o["customer"])
        if right and w and w["given"] <= close and w["id"] not in used_right:
            right, used_right[w["id"]] = 0, o["order"]
        o["right"] = min(right, o["cents"])
    for w in waivers:
        w["used"], w["right_used"] = used.get(w["id"]), used_right.get(w["id"])


def vans(s, orders):
    """The vans that reached a door, and what the drivers waived there."""
    r, found = s.stream("vans"), []
    for o in sorted((o for o in orders if o["closed"]), key=lambda o: (o["deliver"], o["order"])):
        o["vans"], o["door"] = [], None
        if o["deliver"] > -1 or r.chance(0.01):
            continue
        at = s.at(o["deliver"], "09:00") + r.between(0, 9 * HOUR)
        many = 2 if o["deliver"] >= VAN_DAY and r.chance(0.09) else 1
        for part in range(1, many + 1):
            row = {"order": o, "part": part, "at": at + (part - 1) * r.between(20 * MINUTE, 3 * HOUR), "day": o["deliver"],
                   "hall": "tilburg" if part == 2 else o["hall"], "carrier": r.pick(CARRIERS_OF)}
            o["vans"].append(row)
            found.append(row)
        if r.chance(0.06):
            sync = (s.at(o["deliver"] + 1, "05:30") + r.between(0, 20 * MINUTE) if o["deliver"] >= DEPOT_DAY
                    else at + r.between(MINUTE, 20 * MINUTE))
            o["door"] = {"at": at + 2 * MINUTE, "sync": sync, "why": r.pick(("damaged", "damaged", "leaked", "broken_eggs"))}
    number = r.between(52000, 58000)
    for row in sorted(found, key=lambda v: v["at"]):
        number += r.between(1, 3)
        row["id"] = "DL-%d" % number
    return sorted(found, key=lambda v: v["at"])


def debits(s, orders, deliveries):
    """The charges the released runs made, what the bank took, and what support paid back."""
    r, charges, number = s.stream("debits"), [], s.stream("charge ids").between(61000, 64000)
    waiting = sorted(deliveries, key=lambda v: v["id"])
    done = {}
    for day in range(FIRST_DAY + 1, 1):
        run = s.at(day, "01:00")
        ms = run + r.between(300, 2000)
        for v in waiting:
            o = v["order"]
            if v["id"] in done or v["day"] >= day or not o["cents"] or (o["door"] and o["door"]["sync"] < run):
                continue
            number, ms = number + 1, ms + r.between(3, 25)
            done[v["id"]] = True
            charges.append({"id": "CF-%d" % number, "van": v, "order": o, "day": day, "cents": o["cents"], "state": "open",
                            "collected": None, "ms": ms})
        if weekday(day) in (0, 3) and day < 0:
            for c in charges:
                if c["state"] == "open":
                    c.update(state="collected", collected=day)
    credits = []
    for c in charges:
        o, second = c["order"], c["van"]["part"] == 2
        if c["state"] != "collected":
            continue
        chance = 0.3 if second else 0.3 if o["door"] else 0.012
        if not r.chance(chance):
            continue
        day = max(SCREEN_DAY, c["collected"]) + r.pick((0, 1, 1, 2))
        if day >= 0:
            continue
        why = "two vans" if second else "waived at the door" if o["door"] else r.pick(("goodwill", "bruised fruit"))
        credits.append({"charge": c, "day": day, "at": s.at(day, "10:00") + r.between(0, 7 * HOUR), "why": why,
                        "who": r.pick(("Sanne de Wit", "Joris Feenstra"))})
    number = r.between(2200, 2700)
    credits.sort(key=lambda x: x["at"])
    for x in credits:
        number += r.between(1, 3)
        x["id"] = "CR-%d" % number
    return charges, credits


def booked(s, charges, credits):
    """What settlement sent to the books, and what the released booking made of it."""
    r, messages = s.stream("messages"), []
    for c in charges:
        if c["collected"] is not None:
            messages.append({"at": s.at(c["collected"], "06:10") + r.between(0, 30 * MINUTE), "source": c["id"], "order": c["order"],
                             "kind": "charge", "cents": c["cents"], "day": c["collected"]})
    for x in credits:
        messages.append({"at": x["at"] + r.between(1000, 30000), "source": x["id"], "order": x["charge"]["order"], "kind": "credit",
                         "cents": x["charge"]["cents"], "day": x["day"]})
    for m in [m for m in messages if r.chance(0.012)]:
        messages.append(dict(m, at=m["at"] + r.between(2000, 90000)))
    messages.sort(key=lambda m: (m["at"], m["source"]))
    number = r.between(710000, 740000)
    for m in messages:
        number += r.between(1, 3)
        m["msg"] = "FM-%d" % number
    entries, orders, sources, ident = [], {}, {}, r.between(81000, 84000)
    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "02:00") + r.between(300, 2000)
        for m in messages:
            if "taken" in m or m["day"] >= day:
                continue
            m["taken"], ms = day, ms + r.between(2, 20)
            if m["order"]["order"] in orders:
                m["skipped"], m["ms"] = True, ms
                m["lost"] = m["source"] not in sources
                continue
            ident += 1
            orders[m["order"]["order"]] = sources[m["source"]] = True
            entries.append({"id": "BK-%d" % ident, "m": m, "day": day, "ms": ms,
                            "cents": m["cents"] if m["kind"] == "charge" else -m["cents"]})
    return messages, entries


def records(s, orders, waivers, deliveries, charges, credits, messages, entries):
    co = s.store(CO, "fee_close")
    for o in orders:
        co.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            o["order"], o["customer"], o["kind"], s.day(o["deliver"]), o["now"], o["off"], o["state"], s.stamp(o["placed"])))
        co.execute("INSERT INTO quotes VALUES (?, ?, ?, ?, ?)", (o["order"], o["goods"], o["off"], o["quoted"], o["free_from"]))
    shut = sorted((o for o in orders if o["closed"]), key=lambda o: o["order"])
    co.executemany("INSERT INTO fees VALUES (?, ?, ?, ?)", [
        (o["order"], o["cents"], o["waiver"], s.day(o["deliver"] - 1)) for o in shut])
    co.executemany("INSERT INTO waivers VALUES (?, ?, ?, ?, ?, ?)", [
        (w["id"], w["customer"], w["why"], s.day(w["given"]), "used" if w["used"] else "open", w["used"]) for w in waivers])
    hints = s.store(CO, "fee_hints")
    for o in orders:
        hints.execute("INSERT INTO baskets VALUES (?, ?, ?, ?, ?, ?)", (
            o["order"], o["customer"], o["kind"], o["goods"], o["off"], s.day(o["deliver"])))
    sent = {}
    for day in range(FREE_DAY, 0):
        for o in sorted(orders, key=lambda o: o["order"]):
            short = FREE_FROM - (o["goods"] - o["off"])
            if (o["order"] not in sent and o["day"] <= day and o["placed"] < s.at(day, "18:00") and o["deliver"] > day
                    and o["kind"] != "hour" and 0 < short <= 500):
                sent[o["order"]] = (short, day)
    hints.executemany("INSERT INTO hints VALUES (?, ?, ?)", [(k, v[0], s.day(v[1])) for k, v in sent.items()])
    sw = s.store(SW, "fee_debits")
    sw.executemany("INSERT INTO closed VALUES (?, ?, ?, ?)", [
        (o["order"], o["customer"], o["cents"], s.day(o["deliver"] - 1)) for o in shut])
    sw.executemany("INSERT INTO deliveries VALUES (?, ?, ?, ?, ?, ?)", [
        (v["id"], v["order"]["order"], v["part"], v["hall"], s.day(v["day"]), s.stamp(v["at"])) for v in deliveries])
    sw.executemany("INSERT INTO door VALUES (?, ?, ?)", [
        (o["order"], o["door"]["why"], s.stamp(o["door"]["at"])) for o in shut if o["door"] and o["door"]["sync"] <= s.end])
    sw.executemany("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, ?)", [
        (c["id"], c["order"]["order"], c["van"]["id"], c["cents"], s.day(c["day"]), c["state"],
         None if c["collected"] is None else s.day(c["collected"])) for c in charges])
    sw.executemany("INSERT INTO credits VALUES (?, ?, ?, ?, ?, ?)", [
        (x["id"], x["charge"]["id"], x["charge"]["cents"], s.day(x["day"]), x["why"], x["who"]) for x in credits])
    car = s.store(SW, "fee_carriers")
    car.executemany("INSERT INTO vans VALUES (?, ?, ?, ?)", [
        (v["id"], v["order"]["order"], v["carrier"], s.day(v["day"])) for v in deliveries])
    car.executemany("INSERT INTO shares VALUES (?, ?, ?, ?)", [
        (v["order"]["order"], v["carrier"], CARRIER_CENTS, s.day(v["day"] + 1)) for v in deliveries if v["part"] == 1])
    ls = s.store(LS, "fee_books")
    ls.executemany("INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?)", [
        (m["msg"], m["source"], m["order"]["order"], m["kind"], m["cents"], s.day(m["day"])) for m in messages])
    ls.executemany("INSERT INTO taken VALUES (?)", [(m["msg"],) for m in messages if "taken" in m])
    ls.executemany("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?)", [
        (e["id"], e["m"]["source"], e["m"]["order"]["order"], e["m"]["kind"], e["cents"], s.day(e["day"])) for e in entries])
    for store in (co, hints, sw, car, ls):
        store.commit()


def halls(s, orders):
    """A message for every price that was closed, and what the released count made of them."""
    store, r, messages = s.store(LS, "fee_hall"), s.stream("hall messages"), []
    for o in sorted((o for o in orders if o["closed"]), key=lambda o: (o["deliver"], o["order"])):
        messages.append([s.at(o["deliver"] - 1, "22:05") + r.between(0, 20 * MINUTE), o])
        if r.chance(0.012):
            messages.append([messages[-1][0] + r.between(2000, 90000), o])
    number, seen = r.between(410000, 440000), {}
    for at, o in sorted(messages, key=lambda m: (m[0], m[1]["order"])):
        number += r.between(1, 3)
        day, msg = o["deliver"] - 1, "HM-%d" % number
        store.execute("INSERT INTO messages VALUES (?, ?, ?, ?, 'charge', ?, ?)", (
            msg, o["order"], o["order"], o["hall"], o["cents"], s.day(day)))
        store.execute("INSERT INTO taken VALUES (?)", (msg,))
        ms = s.at(day + 1, "02:20") + r.between(300, 9000)
        if o["order"] in seen:
            s.log("fee-hall", "fa-1", ms, "INFO", "count", "duplicate skipped msg=%s source=%s order=%s" % (
                msg, o["order"], o["order"]))
            continue
        seen[o["order"]] = True
        store.execute("INSERT INTO figures VALUES (?, ?, ?, ?, ?)", (o["order"], o["order"], o["hall"], o["cents"], s.day(day + 1)))
        s.log("fee-hall", "fa-1", ms, "INFO", "count", "counted source=%s order=%s hall=%s cents=%d" % (
            o["order"], o["order"], o["hall"], o["cents"]))
    store.commit()


def statements(s, orders):
    """Every closed price as the checkout sent it, and the line written for it."""
    store, r = s.store(LS, "fee_statements"), s.stream("statement lines")
    for o in sorted((o for o in orders if o["closed"]), key=lambda o: o["order"]):
        row = (o["order"], o["customer"], o["cents"])
        store.execute("INSERT INTO feed VALUES (?, ?, ?, ?)", row + (s.day(o["deliver"] - 1),))
        store.execute("INSERT INTO lines VALUES (?, ?, ?, ?)", row + (s.day(o["deliver"]),))
        s.log("fee-statements", "st-1", s.at(o["deliver"], "02:40") + r.between(300, 30000), "INFO", "write",
              "line written order=%s customer=%s cents=%d" % row)
    store.commit()


def before(day, limit, name):
    return ["before-" + name] if day < limit else []


def logged(s, orders, waivers, deliveries, charges, credits, messages, entries):
    """The log lines of all jobs, and the tags of the ids that show a fault or clear a suspicion."""
    r = s.stream("log times")

    def spoil(ident, fault, day, kind, *extra):
        """A spoiled id: it shows its fault, and clears a suspicion when it is older than the change or has no part in it."""
        return [fault] + before(day, PRICE_DAY, "price") + before(day, BANK_DAY, "bank") + (
            ["not-price"] if kind != "evening" else []) + list(extra)

    by_order = {o["order"]: o for o in orders}
    added = {o["order"] for o in orders if o["closed"] and o["quoted"] and not o["right0"] and o["cents"]}
    burnt = {w["used"] for w in waivers if w["used"] and not by_order[w["used"]]["right0"]}
    for o in sorted(orders, key=lambda o: o["order"]):
        ident, close = o["order"], o["deliver"] - 1
        tags = spoil(ident, "added", close, o["kind"]) if ident in added else []
        burn = spoil(ident, "burnt", close, o["kind"]) if ident in burnt else []
        o["tags"] = sorted(set(tags + burn))
        s.mark(ident, *o["tags"])
        s.log("fee-close", "fc-1", o["placed"] + r.between(10, 500), "INFO", "order",
              "order placed order=%s customer=%s kind=%s day=%s goods=%d off=%d quoted=%d" % (
                  ident, o["customer"], o["kind"], s.day(o["deliver"]), o["goods"], o["off"], o["quoted"]))
        for at, cents, late in o["changes"]:
            s.log("fee-close", "fc-1", at, "INFO", "basket", "basket changed order=%s cents=%d" % (ident, cents),
                  *(tags if not late else []))
        if o["state"] == "cancelled":
            s.log("fee-close", "fc-1", o["gone"], "INFO", "order", "order cancelled order=%s" % ident)
        if o["closed"]:
            ms = s.at(close, "22:00") + r.between(400, 9000)
            if o["waiver"]:
                s.log("fee-close", "fc-1", ms - 3, "INFO", "waivers", "waiver used waiver=%s order=%s" % (o["waiver"], ident), *burn)
            s.log("fee-close", "fc-1", ms, "INFO", "close", "fee closed order=%s cents=%d" % (ident, o["cents"]), *(tags + burn))
    for w in waivers:
        if w["used"] in burnt:
            o = by_order[w["used"]]
            s.mark(w["id"], *spoil(w["id"], "burnt", o["deliver"] - 1, o["kind"]))
    for c in charges:
        o = c["order"]
        tags = []
        if c["van"]["part"] == 2:
            tags += spoil(c["id"], "parts", c["day"], o["kind"], "not-bank")
        if o["door"] and o["door"]["sync"] > s.at(c["day"], "01:00"):
            tags += spoil(c["id"], "door", c["day"], o["kind"])
            if o["door"]["sync"] <= s.end:
                c["door"] = True
        c["tags"] = sorted(set(tags))
        s.mark(c["id"], *c["tags"])
        s.log("fee-debits", "fd-1", c["ms"], "INFO", "charge", "charged charge=%s order=%s delivery=%s cents=%d" % (
            c["id"], o["order"], c["van"]["id"], c["cents"]), *c["tags"])
    # the second van of an order and what the driver noted show a fault as much as the charge does
    second = {c["van"]["id"]: c for c in charges if c["van"]["part"] == 2}
    for v in deliveries:
        o, c, tags = v["order"], second.get(v["id"]), []
        if c:
            tags = spoil(v["id"], "parts", c["day"], o["kind"], "not-bank")
            s.mark(v["id"], *tags)
            s.mark(o["order"], *tags)
        s.log("fee-debits", "fd-1", v["at"] + r.between(100, 4000), "INFO", "intake",
              "delivery reported delivery=%s order=%s part=%d hall=%s" % (v["id"], o["order"], v["part"], v["hall"]), *tags)
    taken = {c["order"]["order"]: c for c in charges if c.get("door")}
    for o in orders:
        if o["closed"] and o.get("door") and o["door"]["sync"] <= s.end:
            c, tags = taken.get(o["order"]), []
            if c:
                tags = spoil(o["order"], "door", c["day"], o["kind"])
                s.mark(o["order"], *tags)
            s.log("fee-debits", "fd-1", o["door"]["sync"], "INFO", "intake", "door report in order=%s why=%s at=%s" % (
                o["order"], o["door"]["why"], s.stamp(o["door"]["at"])), *tags)
    # one delivery that has nothing to do with any of it, and the ticket the setting of the new price names, which dates it
    s.mark(next(v["id"] for v in deliveries if len(v["order"]["vans"]) == 1 and not v["order"]["door"]
                and not v["order"]["tags"]), "unrelated")
    s.mark("HB-2608", "price-set")  # the setting record has no id of its own, only the ticket it names
    for day in range(FIRST_DAY + 1, 0):
        out = [c for c in charges if c["collected"] == day]
        if not out:
            continue
        ms = s.at(day, "06:00") + r.between(200, 2000)
        fine = ["not-bank"] if day >= BANK_DAY else []  # the files add up to the debit
        for n in range(0, len(out), 500) if fine else ():
            s.log("fee-debits", "fd-1", ms + n, "INFO", "collect", "bank file number=%d charges=%d" % (
                n // 500 + 1, len(out[n:n + 500])), *fine)
        s.log("fee-debits", "fd-1", ms + 900, "INFO", "collect", "debit sent charges=%d" % len(out), *fine)
    for x in credits:
        c = x["charge"]
        s.log("fee-debits", "fd-1", x["at"], "INFO", "support", "paid back credit=%s charge=%s order=%s cents=%d why=%s" % (
            x["id"], c["id"], c["order"]["order"], c["cents"], x["why"].replace(" ", "_")))
    seen = {}
    for v in deliveries:
        if v["order"]["order"] not in seen:
            seen[v["order"]["order"]] = True
            s.log("fee-carriers", "fr-1", s.at(v["day"] + 1, "01:20") + r.between(300, 30000), "INFO", "share",
                  "share booked order=%s carrier=%s cents=%d" % (v["order"]["order"], v["carrier"], CARRIER_CENTS))
    for o in sorted(orders, key=lambda o: o["order"]):
        short = FREE_FROM - (o["goods"] - o["off"])
        day = o["day"] + (o["placed"] >= s.at(o["day"], "18:00"))
        if FREE_DAY <= day < 0 and o["deliver"] > day and o["kind"] != "hour" and 0 < short <= 500:
            s.log("fee-hints", "fh-1", s.at(day, "18:00") + r.between(300, 60000), "INFO", "send",
                  "hint sent order=%s short=%d" % (o["order"], short))
    lost = {}
    for m in messages:
        if m.get("lost"):
            lost[m["msg"]] = spoil(m["msg"], "books", m["day"], m["order"]["kind"])
            s.mark(m["msg"], *lost[m["msg"]])
            s.mark(m["source"], "books")
        if m.get("skipped"):
            s.log("fee-books", "fb-1", m["ms"], "INFO", "book", "duplicate skipped msg=%s source=%s order=%s" % (
                m["msg"], m["source"], m["order"]["order"]), *lost.get(m["msg"], []))
    for e in entries:
        m = e["m"]
        s.log("fee-books", "fb-1", e["ms"], "INFO", "book", "entry booked entry=%s source=%s order=%s kind=%s cents=%d" % (
            e["id"], m["source"], m["order"]["order"], m["kind"], e["cents"]))
    late = [(o["order"], o["extra"]) for o in sorted(orders, key=lambda o: o["order"]) if o["closed"] and o["extra"]]
    s.sheet("late", "order_no,cents\n" + "".join("%s,%d\n" % row for row in late))


def background(s):
    hosts = (("fc-1", "fee-close"), ("fh-1", "fee-hints"), ("fd-1", "fee-debits"), ("fr-1", "fee-carriers"),
             ("fb-1", "fee-books"), ("fa-1", "fee-hall"),
             ("st-1", "fee-statements"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 5):
                s.log(job, host, s.at(day) + tick * MINUTE + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 12)):
            s.log("fee-debits", "fd-1", s.at(day, "08:00") + r.between(0, 30000000), "WARN", "intake",
                  "van report came late seconds=%d" % r.between(30, 600))
        for _ in range(r.between(3, 8)):
            s.log("fee-books", "fb-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "feed",
                  "feed is slow, asked again seconds=%d" % r.between(5, 60))


def reports(s, orders, waivers, charges, credits, messages):
    """The numbered list of HB-2600: [(text, fault or None)], each from the records with one thing behind it at most."""
    used, alone, of = {}, {}, {}
    for o in orders:
        alone[o["customer"]] = alone.get(o["customer"], 0) + 1
    for c in charges:
        of.setdefault(c["order"]["order"], []).append(c)
    paid = {x["charge"]["id"] for x in credits}
    lost = {}
    for m in messages:
        if m.get("lost"):
            lost[m["order"]["order"]] = m
    waiver_of = {w["customer"]: w for w in waivers}
    by_order = {o["order"]: o for o in orders}

    def pick(test, many=1):
        found = next(o for o in orders if o["customer"] not in used and alone[o["customer"]] == many and test(o))
        used[found["customer"]] = True
        return found

    def charged(o):
        return of.get(o["order"], [])

    clean = lambda o: (o["closed"] and not o["waiver"] and o["customer"] not in waiver_of and not o.get("door")
                       and len(o.get("vans", [])) < 2 and o["order"] not in lost and not any(c["id"] in paid for c in charged(o)))
    extra_before = lambda o: sum(c for _, c, late in o["changes"] if not late)
    added = lambda o: clean(o) and o["quoted"] and o["right0"] == 0 and extra_before(o) > 0 and not o["extra"]
    size = lambda o: euro(o["at_close"] - o["off"])
    day = lambda o: s.day(o["deliver"])
    lines = []

    o = pick(lambda o: added(o) and o["kind"] == "day" and charged(o) and charged(o)[0]["state"] == "collected")
    lines.append(("Order %s, added to it the evening before, basket came to %s, and %s was still taken for delivery." % (
        o["order"], size(o), euro(o["cents"])), "added"))
    o = pick(lambda o: added(o) and o["kind"] == "evening" and charged(o))
    lines.append(("Order %s, over 40.00 after he put more in it, still pays for bringing it on %s." % (o["order"], day(o)), "added"))
    o = pick(lambda o: added(o) and o["deliver"] >= -1)
    lines.append(("Order %s, the app shows %s for the delivery of %s though the basket is %s." % (
        o["order"], euro(o["cents"]), day(o), size(o)), "added"))

    def burnt(o):
        return (o["closed"] and o["waiver"] and o["right0"] == 0 and o["quoted"] == 0 and not o["changes"] and not o.get("door"))

    w = next(w for w in waivers if w["used"] and by_order[w["used"]]["quoted"] == 0 and w["right_used"] is None
             and burnt(by_order[w["used"]]) and w["customer"] not in used and alone[w["customer"]] == 1
             and len(by_order[w["used"]].get("vans", [])) == 1 and by_order[w["used"]]["deliver"] < 0)
    used[w["customer"]] = True
    lines.append(("Order %s, the delivery for nothing we promised him (%s) is gone, and this one cost nothing by itself." % (
        w["used"], w["why"]), "burnt"))
    later = [w for w in waivers if w["used"] and w["right_used"] and w["right_used"] != w["used"] and burnt(by_order[w["used"]])
             and w["customer"] not in used and alone[w["customer"]] == 2
             and clean_later(by_order[w["right_used"]], of, paid, lost)]
    for w in later[:2]:
        used[w["customer"]] = True
        o = by_order[w["right_used"]]
        lines.append(("Order %s, was promised a delivery for nothing and pays %s for this one." % (o["order"], euro(o["cents"])), "burnt"))
    if len(later) < 2:
        raise LookupError("no two later orders")
    two = lambda o: o["closed"] and not o["waiver"] and len(o.get("vans", [])) == 2 and not o["door"] and len(charged(o)) == 2 \
        and o["right"] == o["cents"] and not any(c["id"] in paid for c in charged(o))
    waiting = lambda o: two(o) and all(c["state"] == "open" for c in charged(o))
    o = pick(waiting)
    lines.append(("Order %s, rang to say he is going to be debited %s two times." % (o["order"], euro(o["cents"])), "parts"))
    o = pick(waiting)
    lines.append(("Order %s, sees two lines of %s for one delivery, nothing taken yet." % (o["order"], euro(o["cents"])), "parts"))
    o = pick(waiting)
    lines.append(("Order %s, got the drinks separately on %s and has a second charge for delivery." % (o["order"], day(o)),
                  "parts"))
    door = lambda o: (o["closed"] and not o["waiver"] and len(o.get("vans", [])) == 1 and o["door"] and o["right"] == o["cents"]
                      and not o["changes"] and o["order"] not in lost and len(charged(o)) == 1 and charged(o)[0].get("door")
                      and charged(o)[0]["id"] not in paid)
    o = pick(lambda o: door(o) and charged(o)[0]["state"] == "collected")
    lines.append(("Order %s, the driver said no delivery charge because of the damage, and it was taken all the same." % o["order"],
                  "door"))
    o = pick(lambda o: door(o) and charged(o)[0]["state"] == "open")
    lines.append(("Order %s, eggs or bottles broken on %s, was told it would cost nothing, now a charge shows on his account page." % (
        o["order"], day(o)), "door"))
    backed = lambda o: o["closed"] and not o["waiver"] and o["order"] in lost and lost[o["order"]]["kind"] == "credit" \
        and len(o.get("vans", [])) == 1 and not o["door"] and o["right"] == o["cents"] and not o["changes"]
    found = []
    for n in range(2):
        o = pick(backed)
        found.append(o)
    lines.append(("Finance: order %s, we gave the money back on the screen, and our ledger still counts it as income." %
                  found[0]["order"], "books"))
    lines.append(("Finance: order %s has a credit in settlement and nothing against it in our ledger." % found[1]["order"],
                  "books"))
    o = pick(lambda o: clean(o) and o["off"] and o["goods"] >= FREE_FROM > o["goods"] - o["off"] and o["free_from"]
             and o["kind"] != "hour" and charged(o) and not o["changes"])
    lines.append(("Order %s, basket of %s and still pays %s, why is it not brought for nothing?" % (
        o["order"], euro(o["goods"]), euro(o["cents"])), None))
    o = pick(lambda o: clean(o) and o["kind"] == "hour" and o["goods"] >= 4500 and o["free_from"] and charged(o)
             and not o["changes"])
    lines.append(("Order %s, spent %s and pays %s for the delivery." % (o["order"], euro(o["goods"]), euro(o["cents"])), None))
    o = pick(lambda o: clean(o) and o["extra"] and not extra_before(o) and o["kind"] != "hour" and o["quoted"]
             and o["now"] - o["off"] >= FREE_FROM and o["goods"] - o["off"] < FREE_FROM and o["free_from"] and charged(o))
    lines.append(("Order %s, added to it and ended at %s, and yet %s for delivery." % (
        o["order"], euro(o["now"] - o["off"]), euro(o["cents"])), None))
    o = pick(lambda o: clean(o) and o["kind"] == "evening" and o["cents"] == NEW_EVENING and not o["changes"] and charged(o))
    lines.append(("Order %s, an evening delivery was 5.45 last month and now it says %s." % (o["order"], euro(NEW_EVENING)), None))
    w = next(w for w in waivers if w["used"] and by_order[w["used"]]["right0"] and alone[w["customer"]] == 2
             and w["customer"] not in used and w["right_used"] == w["used"]
             and any(o["customer"] == w["customer"] and o["order"] != w["used"] and clean_later(o, of, paid, lost)
                     and o["cents"] and o["deliver"] > by_order[w["used"]]["deliver"] and not o["changes"] for o in orders))
    used[w["customer"]] = True
    o = next(o for o in orders if o["customer"] == w["customer"] and o["order"] != w["used"])
    lines.append(("Order %s, says a delivery for nothing was promised to him and this one costs %s." % (o["order"], euro(o["cents"])), None))
    o = pick(lambda o: o["closed"] and len(o.get("vans", [])) == 2 and o["cents"] == 0 and not o["waiver"] and o["quoted"] == 0
             and not o["door"] and not o["changes"])
    lines.append(("Order %s, two vans came on %s and he worries that he pays for both." % (o["order"], day(o)), None))
    return lines


def clean_later(o, of, paid, lost):
    """An order whose charge is just what the close made it."""
    return (o["closed"] and len(o.get("vans", [])) == 1 and not o["door"] and o["order"] not in lost and not o["changes"]
            and o["cents"] > 0 and len(of.get(o["order"], [])) == 1 and of[o["order"]][0]["id"] not in paid)


def tracker(s, lines):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2600, "bug", "open", s.at(-3, "09:10"), "Complaints about what delivery costs",
             "Customers, and two from finance at the end of the month close. All in one list, I add to it as they arrive.\n\n" +
             listed,
             [("Joris Feenstra", s.at(-2, "10:40"),
               "If you ask me it is the new evening price (HB-2608). Since that went in people are charged what they should not be."),
              ("Sanne de Wit", s.at(-2, "16:05"),
               "My money is on the new bank files of fee-debits 1.3.0. Money goes off double since the bank got them in pieces."),
              ("Sanne de Wit", s.at(-1, "15:20"), "Some of these may well be right as they are. I want to know which, so that the "
               "people who called get a straight answer.")], links=(2608, 2606))
    s.ticket(2601, "task", "done", s.at(-20, "11:00"), "Free delivery from 40.00",
             "Marketing wants it on the site from Monday: a basket of 40.00 or more is brought for nothing, except in the window "
             "of one hour.", [("Mirela Dobre", s.at(-11, "00:10"), "Live. The checkout shows it and keeps the amount with the quote.")])
    s.ticket(2602, "task", "done", s.at(-19, "14:00"), "Add to your order until the van leaves",
             "People forget the milk. They may put it in until the driver sets off, and take things out too.",
             [("Mirela Dobre", s.at(-9, "07:05"), "On in the app. The pickers get the new lines at once, everybody is happy.")])
    s.ticket(2603, "task", "done", s.at(-21, "09:30"), "Drinks come from Tilburg",
             "Utrecht has no room for crates of drink any more. Tilburg packs them and brings them in a van of its own, on the "
             "same day.", [("Sander Kuipers", s.at(-10, "07:40"), "Running. Each van reports its own delivery."),
              ("Noor Haddou", s.at(-9, "09:15"), "For the hall figures an order stays with the hall that packs it, we leave that as it "
               "is.")])
    s.ticket(2604, "task", "done", s.at(-17, "10:45"), "Drivers' phones send at the depot",
             "The data plan is dear. What a driver notes at the door now goes out over the depot's wifi when he starts his next "
             "shift.", [("Joris Feenstra", s.at(-8, "08:15"), "All phones are set up. The bill will be a third of it.")])
    s.ticket(2605, "task", "done", s.at(-15, "13:20"), "Pay a charge back from the support screen",
             "No more sheets to finance. The screen makes the credit at once.",
             [("Sanne de Wit", s.at(-10, "09:00"), "Works. I did three this morning while on the phone."),
              ("Joris Feenstra", s.at(-4, "16:30"), "Note for the team: on an open charge the button says no, that one has to be "
               "dropped by settlement. Ask them, don't promise the customer it is gone.")])
    s.ticket(2606, "task", "open", s.at(-6, "11:30"), "Delivery income for the quarter",
             "On %s finance takes the prices, the debits, the credits and the books of the deliveries out of the stores as they "
             "stand then, and the statements of the quarter go out from their lines. What a customer was charged that he should "
             "not be, or has lost that he was promised, ends up in the figures that way." % s.day(5))
    s.ticket(2607, "task", "open", s.at(-7, "10:10"), "Money back in the hall figures",
             "The managers want the money that is paid back taken off their figures too. Settlement starts sending credits to the "
             "hall figures next week, a message for each.", [("Noor Haddou", s.at(-2, "11:20"), "The count books them as they "
                                                              "come, nothing to build as far as I know.")])
    s.ticket(2608, "task", "done", s.at(-14, "14:30"), "Evening deliveries 5.95",
             "Evening drivers cost more. From next week an evening window is 5.95.",
             [("Mirela Dobre", s.at(-6, "00:20"), "Set. Orders placed from today are quoted the new price.")])
    s.ticket(2609, "task", "done", s.on("2026-01-26T09:00"), "Debits for orders that never arrived",
             "Three people paid for a delivery that was still in the van at the end of the day.",
             [("Sander Kuipers", s.on("2026-01-28T09:30"), "Charged from the van reports now. One order is one van, so the van's "
               "report is the order.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("fee-close", CO, "1.0.0", FIRST, "Mirela Dobre", -60, -59)
    out("fee-debits", SW, "1.0.0", DEBITS, "Sander Kuipers", -60, -58)
    out("fee-books", LS, "1.0.0", BOOKS, "Noor Haddou", -58, -57)
    out("fee-carriers", SW, "1.0.0", CARRIERS, "Sander Kuipers", -55, -53)
    out("fee-close", CO, "1.1.0", WAIVE, "Mirela Dobre", -53, -52)
    out("fee-books", LS, "1.1.0", TWICE, "Noor Haddou", -50, -49)
    out("fee-debits", SW, "1.1.0", VAN, "Sander Kuipers", -45, -44)
    out("fee-hints", CO, "1.0.0", HINTS, "Mirela Dobre", -40, -39)
    out("fee-close", CO, "1.2.0", FREE, "Mirela Dobre", -33, -32)
    out("fee-hall", LS, "1.0.0", HALLS, "Noor Haddou", -31, -30)
    out("fee-debits", SW, "1.2.0", DOOR, "Sander Kuipers", -25, -24)
    out("fee-close", CO, "1.3.0", ADD, "Mirela Dobre", -18, -16)
    out("fee-statements", LS, "1.0.0", LINES, "Noor Haddou", -23, -22)
    out("fee-debits", SW, "1.3.0", BANK, "Sander Kuipers", -13, BANK_DAY, "not-bank", "release-bank")
    for job, key, value, day, who, why in (
            ("fee-close", "free_from_cents", FREE_FROM, FREE_DAY, "Mirela Dobre", "HB-2601"),
            ("fee-hints", "free_from_cents", FREE_FROM, FREE_DAY, "Mirela Dobre", "HB-2601"),
            ("fee-debits", "drinks_from_tilburg", True, VAN_DAY, "Sander Kuipers", "HB-2603"),
            ("fee-debits", "support_pays_back", True, SCREEN_DAY, "Sander Kuipers", "HB-2605"),
            ("fee-close", "add_until_the_van_leaves", True, ADD_DAY, "Mirela Dobre", "HB-2602"),
            ("fee-debits", "door_reports_at_depot", True, DEPOT_DAY, "Sander Kuipers", "HB-2604"),
            ("fee-close", "rates.evening", NEW_EVENING, PRICE_DAY, "Mirela Dobre", "HB-2608")):
        for env, early in (("staging", 3), ("prod", 0)):
            s.setting(job, env, s.at(day - early, "00:05"), key, value, who, why)


def build(s):
    orders = take(s)
    waivers = waivers_for(s, orders)
    price(s, orders, waivers)
    deliveries = vans(s, orders)
    charges, credits = debits(s, orders, deliveries)
    messages, entries = booked(s, charges, credits)
    records(s, orders, waivers, deliveries, charges, credits, messages, entries)
    halls(s, orders)
    statements(s, orders)
    logged(s, orders, waivers, deliveries, charges, credits, messages, entries)
    background(s)
    lines = reports(s, orders, waivers, charges, credits, messages)
    tracker(s, lines)
    releases(s)
    s.fault("added", [(CO, FIRST, [_CLOSE]), (CO, ADD, [_CLOSE, "checkout_api/fee_close/basket.py"]),
                      (CO, FREE, [_CLOSE, _RULES])],
            (s.day(-9), s.day(-8)), ("added",))
    s.fault("burnt", [(CO, WAIVE, [_WAIVERS, _CLOSE]), (CO, FREE, [_WAIVERS, _CLOSE, _RULES])],
            (s.day(-11), s.day(-10)), ("burnt",))
    s.fault("parts", (SW, VAN, [_CHARGE]), s.day(-9), ("parts",))
    s.fault("door", (SW, DOOR, [_CHARGE, _COLLECT, _INTAKE]), (s.day(-7), s.day(-8)), ("door",))
    s.fault("books", (LS, TWICE, [_BOOK]), (s.day(-9), s.day(-8)), ("books",))
    s.lead("price", "the new evening price of 5.95, HB-2608", r"evening|5\.95|2608", ["before-price", "not-price", "price-set"])
    s.lead("bank", "the bank files of release 1.3.0 of fee-debits", r"bank|1\.3\.0", ["before-bank", "not-bank"])
    s.neighbour(LS, HALLS)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)


_PLACED = "the day an order of these was placed, when nothing was wrong with it yet"
_CLOSED = "the price of the order closes as it should"
_LATER = "a later record of an order that was wrong some days before"
NOT_SINCE = {
    "added": {-11: _PLACED, -10: "a hint that was mailed before the price closed", -7: _LATER, -4: _LATER, -1: _LATER},
    "burnt": {-16: "the day a free delivery was promised, which was right", -9: _LATER},
    "parts": {-13: _PLACED, -11: _CLOSED,
              -10: "the day of the second van, which is as it should be: the charge for it is made the next morning",
              -8: _LATER, -2: _LATER, -1: _LATER},
    "door": {-11: _PLACED, -10: _PLACED, -9: _CLOSED, -4: _LATER, -1: _LATER},
    "books": {-20: _PLACED, -19: _CLOSED, -18: "the day of the delivery, which is as it should be",
              -17: "the carrier's share of the order, booked as it should be", -11: "a hint that was mailed before the price closed",
              -10: "the day the money is given back: the entry that is missing is the one of the next night", -1: _LATER},
}
