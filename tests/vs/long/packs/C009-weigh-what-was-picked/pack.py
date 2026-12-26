"""Five faults behind one list of complaints about goods sold by weight. Since day -11 a second hall in Tilburg weighs, with
scales numbered from 1 as in Utrecht, and the settlement takes the morning check of whichever hall was checked last. Since day
-9 the scales in Tilburg send the weight of the tray along and leave it in the grams; only the log lines still have it. Since
day -8 customers change the weight they asked for, and the settlement reads the first estimate. Since day -7 what a hall is
out of follows from the other one, and an order that was settled once is passed over. Since day -6 whole melons are sold,
which come out far heavier than asked, and the books work the amount out again without the limit of a tenth. The price list
and the new release of the picking are the false leads."""
import re

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "weigh_estimates", "weigh-estimates", "charges an estimate for goods sold by weight"),
    (CO, "weigh_picks", "weigh-picks", "takes the readings of the pickers' scales"),
    (SW, "weigh_settles", "weigh-settles", "charges or gives back what was weighed"),
    (SW, "weigh_growers", "weigh-growers", "pays the growers for what they bring"),
    (LS, "weigh_books", "weigh-books", "books the differences per shop, with a statement each week"),
    (LS, "weigh_stock", "weigh-stock", "counts the kilos that left the halls"),
    (LS, "weigh_fees", "weigh-fees", "charges the shops the weighing fee"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_TAKE = "checkout_api/weigh_picks/take.py"
_RUN, _SEND = "settlement_worker/weigh_settles/run.py", "settlement_worker/weigh_settles/send.py"
_WEIGHED, _ESTIMATES = "settlement_worker/weigh_settles/weighed.py", "settlement_worker/weigh_settles/estimates.py"
_BOOK = "ledger_service/weigh_books/book.py"
_PICKS_DOC, _SETTLES_DOC, _BOOKS_DOC = "docs/weigh_picks.md", "docs/weigh_settles.md", "docs/weigh_books.md"
_PICKS_TEST, _SETTLES_TEST = "tests/test_weigh_picks.py", "tests/test_weigh_settles.py"
TAKEN = "weigh picks: take the readings of the scales"
CHECKED = "weigh settles: take off what the morning check found"
PLACE = "weigh settles: the estimate in one place"
ONCE = "weigh settles: an order is settled once"
GRAMS = "weigh books: the grams on the statement"
GROWERS = "weigh growers: pay for what was weighed in"
SHORT = "weigh picks: a voucher for a line that came short"
CHANGES = "weigh estimates: a customer changes the weight until the picking"
AGAIN = "weigh picks: a reading that comes twice counts once"
COMMITS = [
    (CO, "2026-01-12T11:15", "Mirela Dobre", "weigh: charge an estimate for goods sold by weight",
     _files(CO, "weigh_estimates", "order", "__main__") + ["config/weigh_estimates.json"]),
    (CO, "2026-01-14T13:40", "Mirela Dobre", TAKEN, _files(CO, "weigh_picks", "take")),
    (SW, "2026-01-16T10:05", "Sander Kuipers", "weigh settles: charge or give back the difference",
     _files(SW, "weigh_settles", "run", "send", "__main__") + ["config/weigh_settles.json"]),
    (LS, "2026-01-20T09:30", "Noor Haddou", "weigh books: the difference on the account of the shop",
     _files(LS, "weigh_books", "book", "statement", "__main__")),
    (LS, "2026-01-21T15:10", "Noor Haddou", "weigh stock: what left the halls", _files(LS, "weigh_stock", "count", "__main__")),
    (LS, "2026-01-22T11:55", "Noor Haddou", "weigh fees: one for an order",
     _files(LS, "weigh_fees", "charge", "__main__") + ["config/weigh_fees.json"]),
    (SW, "2026-01-28T14:20", "Sander Kuipers", CHECKED, [
        _WEIGHED,
        ("settlement_worker/weigh_settles/store.py", "CREATE INDEX IF NOT EXISTS readings_of_a_line ON readings (line);\n",
         "CREATE INDEX IF NOT EXISTS readings_of_a_line ON readings (line);\nCREATE TABLE IF NOT EXISTS checks (\n"
         "    hall TEXT NOT NULL, bench INTEGER NOT NULL, at TEXT NOT NULL, off_grams INTEGER NOT NULL,\n"
         "    PRIMARY KEY (hall, bench, at));\n"),
        (_RUN, "import store\n", "import store, weighed\n"),
        (_RUN, 'def weighed_grams(conn, line):\n    return conn.execute("SELECT SUM(grams) FROM readings WHERE line = ?", '
         '(line,)).fetchone()[0]\n\n\n', ""),
        (_RUN, 'grams = weighed_grams(conn, row["id"])', 'grams = weighed.grams_of(conn, row["id"])'),
        (_SETTLES_DOC, "- At 02:00 the run", "- `checks` is what the morning check found, taken over from the scales: how many "
         "grams a scale read too much with the\n  check weight on it (below zero: too little). The check of a scale counts for "
         "what is weighed on it afterwards, and is\n  taken off each reading. A scale stands on its bench and stays there.\n"
         "- At 02:00 the run"),
        (_SETTLES_TEST, "    def test_a_line_is_settled_once",
         "    def test_what_the_scale_read_too_much_comes_off(self):\n"
         "        self.line()\n"
         "        self.conn.execute(\"INSERT INTO checks VALUES ('utrecht', 2, '2026-01-20T06:00:00Z', 20)\")\n"
         "        self.weigh(\"WM-1\", 520)\n"
         "        run.run(self.conn, \"2026-01-21\", 100)\n"
         "        self.assertEqual(self.cents(), [0])\n\n"
         "    def test_a_line_is_settled_once"),
    ]),
    (SW, "2026-02-03T16:05", "Sander Kuipers", PLACE, [
        _ESTIMATES,
        (_RUN, "import store, weighed\n", "import estimates, store, weighed\n"),
        (_RUN, 'estimate = conn.execute("SELECT cents FROM estimates WHERE line = ? ORDER BY at DESC LIMIT 1",\n'
         '                                    (row["id"],)).fetchone()["cents"]',
         'estimate = estimates.estimate_of(conn, row["id"])'),
    ]),
    (SW, "2026-02-09T11:45", "Sander Kuipers", ONCE, [
        (_RUN, '"""The nightly run: a settlement for every weighed line that has none."""',
         '"""The nightly run: a settlement for every weighed line of the orders that are not settled."""'),
        (_RUN, '"AND l.id NOT IN (SELECT line FROM settlements) "', '"AND l.order_no NOT IN (SELECT order_no FROM settlements) "'),
        (_SEND, '"""What is open goes to the bank: a charge or a payment for each line."""',
         '"""What is open goes to the bank: a charge or a payment for each order."""'),
        (_SEND, 'Returns (amounts, cents)', 'Returns (orders, cents)'),
        (_SEND, 'rows = conn.execute("SELECT id, cents FROM settlements WHERE state = \'open\' ORDER BY id").fetchall()',
         'rows = conn.execute("SELECT order_no, SUM(cents) AS cents FROM settlements WHERE state = \'open\' GROUP BY order_no "\n'
         '                        "ORDER BY order_no").fetchall()'),
        (_SEND, '"transfer sent amounts=%d cents=%d"', '"transfer sent orders=%d cents=%d"'),
        (_SETTLES_DOC, "go to the bank and are `done` from then on.",
         "go to the bank, the lines of an order as one amount, and are\n  `done` from then on."),
        (_SETTLES_TEST, "import run, store\n", "import run, send, store\n"),
        (_SETTLES_TEST, "\n\nif __name__",
         "\n    def test_the_lines_of_an_order_go_to_the_bank_as_one(self):\n"
         "        for ident, msg in ((\"WL-1\", \"WM-1\"), (\"WL-2\", \"WM-2\")):\n"
         "            self.line(ident)\n"
         "            self.weigh(msg, 450, line=ident)\n"
         "        run.run(self.conn, \"2026-01-21\", 100)\n"
         "        self.assertEqual(send.send(self.conn, \"2026-01-21\"), (1, -200))\n"
         "\n\nif __name__"),
    ]),
    (LS, "2026-02-17T14:30", "Noor Haddou", GRAMS, [
        ("ledger_service/weigh_books/store.py", "    cents INTEGER NOT NULL, day TEXT NOT NULL, corrects TEXT REFERENCES entries (id));",
         "    cents INTEGER NOT NULL, day TEXT NOT NULL, corrects TEXT REFERENCES entries (id), grams INTEGER);"),
        ("ledger_service/weigh_books/store.py", "day, corrects=None):", "day, corrects=None, grams=None):"),
        ("ledger_service/weigh_books/store.py",
         'conn.execute("INSERT INTO entries (id, shop, kind, ref, order_no, cents, day, corrects) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",\n'
         '                 (ident, shop, kind, ref, order_no, cents, day, corrects))',
         'conn.execute("INSERT INTO entries (id, shop, kind, ref, order_no, cents, day, corrects, grams) "\n'
         '                 "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (ident, shop, kind, ref, order_no, cents, day, corrects, grams))'),
        (_BOOK, '"""The nightly run: an entry for every settlement the settlement worker made."""',
         '"""The nightly run: an entry for every settlement the settlement worker made. The grams and the amount of an entry come\n'
         'from the same weight, so that the two agree on a statement."""'),
        (_BOOK, '            ident = store.add(conn, row["shop"], "difference", row["ref"], row["order_no"], row["cents"], day)\n'
         '            log.info("entry booked entry=%s ref=%s shop=%s cents=%d", ident, row["ref"], row["shop"], row["cents"])\n',
         '            cents = (row["price"] * row["grams"] + 500) // 1000 - row["estimate"]\n'
         '            ident = store.add(conn, row["shop"], "difference", row["ref"], row["order_no"], cents, day, grams=row["grams"])\n'
         '            log.info("entry booked entry=%s ref=%s shop=%s grams=%d cents=%d", ident, row["ref"], row["shop"], row["grams"],\n'
         '                     cents)\n'),
        (_BOOKS_DOC, "- `incoming` has", "- An entry has the grams that were weighed, the statement prints them. Its amount is that "
         "weight at the price of the\n  line, less the estimate, so that the two figures of a statement agree with each other.\n"
         "- `incoming` has"),
        ("tests/test_weigh_books.py", "    def test_a_statement_per_shop",
         "    def test_the_grams_are_on_the_entry(self):\n"
         "        self.came(\"WS-1\", 450, 1000, -100)\n"
         "        book.run(self.conn, \"2026-01-20\")\n"
         "        self.assertEqual(self.conn.execute(\"SELECT grams FROM entries\").fetchone()[0], 450)\n\n"
         "    def test_a_statement_per_shop"),
    ]),
    (SW, "2026-02-24T10:20", "Mirela Dobre", GROWERS, _files(SW, "weigh_growers", "pay", "__main__")),
    (CO, "2026-02-26T15:45", "Mirela Dobre", SHORT, [
        "checkout_api/weigh_picks/close.py", "checkout_api/weigh_picks/__main__.py", "config/weigh_picks.json",
        ("checkout_api/weigh_picks/store.py", '"""\n\n\ndef connect',
         'CREATE TABLE IF NOT EXISTS vouchers (\n    id TEXT PRIMARY KEY, line TEXT NOT NULL, order_no TEXT NOT NULL, '
         'cents INTEGER NOT NULL, state TEXT NOT NULL,\n    day TEXT NOT NULL, who TEXT NOT NULL);\n"""\n\n\ndef connect'),
        ("checkout_api/weigh_picks/store.py", "    conn.executescript(SCHEMA)\n    return conn\n",
         '    conn.executescript(SCHEMA)\n    return conn\n\n\ndef next_voucher(conn):\n    return "WV-%d" % conn.execute(\n'
         '        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM vouchers").fetchone()[0]\n'),
        (_PICKS_DOC, "## Putting a reading right", "- At 22:00 the close gives a voucher of 1.00 for every line of the day that "
         "weighed less than four fifths of what was\n  asked. It counts what the readings say. Support gives some by hand as "
         "well, and a line never gets a second one.\n\n## Putting a reading right"),
        (_PICKS_DOC, "has its own page.\n", "has its own page.\n\nA line that turns out to have come short gets its voucher as "
         "well, `open`, dated on the day it is given.\n"),
        (_PICKS_TEST, "import store, take\n", "import close, store, take\n"),
        (_PICKS_TEST, "    def test_a_reading_without_weight",
         "    def test_a_short_line_gets_one_voucher(self):\n"
         "        self.reading(\"WM-1\", 700)\n"
         "        self.assertEqual(len(close.run(self.conn, \"2026-01-20\", 800, 100)), 1)\n"
         "        self.assertEqual(close.run(self.conn, \"2026-01-20\", 800, 100), [])\n\n"
         "    def test_a_reading_without_weight"),
    ]),
    (CO, "2026-03-04T11:10", "Mirela Dobre", CHANGES, [
        ("checkout_api/weigh_estimates/order.py", "    return line\n",
         '    return line\n\n\ndef change(conn, line, grams, at):\n    """A new weight for a line that is not picked yet, 0 to '
         'take it off. Returns what is charged on top at once, below zero when\n    money goes back."""\n'
         '    row = conn.execute("SELECT l.price, e.cents FROM lines l JOIN estimates e ON e.line = l.id WHERE l.id = ? "\n'
         '                       "ORDER BY e.at DESC LIMIT 1", (line,)).fetchone()\n'
         '    if row is None or grams < 0:\n        raise ValueError("no such line, or no such weight")\n'
         '    cents = cents_for(row["price"], grams)\n'
         '    with conn:\n        conn.execute("INSERT INTO estimates VALUES (?, ?, ?, ?)", (line, grams, cents, at))\n'
         '    log.info("weight changed line=%s grams=%d cents=%d difference=%d", line, grams, cents, cents - row["cents"])\n'
         '    return cents - row["cents"]\n'),
        ("docs/weigh_estimates.md", "- `estimates` has what was charged for the line: the weight asked for and the amount.\n",
         "- `estimates` has what was charged for the line: the weight asked for and the amount. Until the picking starts the\n"
         "  customer can change the weight, or take the line off (0 grams). Each change is a new row, and the difference with "
         "the\n  row before is charged or given back at once. The last row is what the customer has paid for the line.\n"),
        ("tests/test_weigh_estimates.py", "    def test_half_a_cent_goes_up",
         "    def test_a_change_charges_the_difference(self):\n"
         "        line = order.place(self.conn, \"TW1\", \"delft\", \"gouda\", 1400, 500, \"2026-01-19T10:00:00Z\")\n"
         "        self.assertEqual(order.change(self.conn, line, 1000, \"2026-01-19T11:00:00Z\"), 700)\n"
         "        self.assertEqual(order.change(self.conn, line, 0, \"2026-01-19T12:00:00Z\"), -1400)\n\n"
         "    def test_half_a_cent_goes_up"),
    ]),
    (CO, "2026-03-09T09:50", "Mirela Dobre", AGAIN, [
        (_TAKE, "    with conn:\n        conn.execute(\"INSERT OR REPLACE INTO readings",
         "    if conn.execute(\"SELECT 1 FROM readings WHERE msg = ?\", (message[\"msg\"],)).fetchone():\n"
         "        log.info(\"reading again msg=%s ignored\", message[\"msg\"])\n"
         "        return False\n"
         "    with conn:\n        conn.execute(\"INSERT INTO readings"),
        (_PICKS_DOC, "bag, and its readings add up.\n", "bag, and its readings add up. A device that lost the line sends the same "
         "message again, and it counts once.\n"),
        (_PICKS_TEST, "    def test_a_reading_without_weight",
         "    def test_a_message_that_comes_twice(self):\n"
         "        self.reading(\"WM-1\", 500)\n"
         "        self.assertFalse(self.reading(\"WM-1\", 500))\n\n"
         "    def test_a_reading_without_weight"),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "mismatch", "too much", "differ", "complain", "scale")
GIVEAWAY = (r"message\[.grams.\]", r"WHERE bench = \?", r"estimates WHERE line = \?\"", r"order_no NOT IN \(SELECT order_no FROM settlements",
            r"row\[.price.\] \* row\[.grams.\]", r"the grams on the statement", r"an order is settled once",
            r"the estimate in one place", r"take off what the morning check")
SOURCES = {
    "cause": [("HB-2490", r"(?m)^\s*20\. "), ("records:settlement-worker/weigh_settles", r"'tilburg'"),
              ("settlement-worker/docs/weigh_settles.md", r"pays what was in the bag"), ("HB-2492", r"numbered from 1"),
              ("HB-2493", r"what the tray weighed"), ("HB-2494", r"change the weight"), ("HB-2495", r"follows"),
              ("HB-2496", r"[Ww]hole"), ("logs:weigh-picks", r"tare="), ("logs:weigh-settles", r"check applied"),
              ("checkout-api/docs/weigh_picks.md", r"what the goods weighed"),
              ("ledger-service/docs/weigh_books.md", r"the entry of a settlement is its amount")],
    "repair": [("HB-2497", r"as they stand"), ("checkout-api/docs/weigh_picks.md", r"## Putting a reading right"),
               ("checkout-api/docs/weigh_picks.md", r"gets its voucher as well"),
               ("settlement-worker/docs/weigh_settles.md", r"## Putting a settlement right"),
               ("settlement-worker/docs/weigh_settles.md", r"its entry there has to be put right"),
               ("ledger-service/docs/weigh_books.md", r"## Putting an entry right"),
               ("ledger-service/docs/weigh_stock.md", r"## Putting a movement right")],
    "sibling": [("HB-2498", r"Tilburg"), ("settlement-worker/docs/weigh_growers.md", r"checked as the\s+picking scales are"),
                ("ledger-service/docs/weigh_fees.md", r"one per order"),
                ("ledger-service/docs/weigh_stock.md", r"not for this count")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2490", r"price list"),
               ("HB-2490", r"1\.2\.0")],
}
REPAIRS = {"weigh_picks": ("readings", "vouchers"), "weigh_settles": ("readings", "settlements", "write_offs"),
           "weigh_books": ("incoming", "entries"), "weigh_stock": ("movements", "counts", "position")}
NIGHTLY = [(CO, "22:00", "python3 -m checkout_api.weigh_picks --store {weigh_picks} close --day {today}"),
           (LS, "23:40", "python3 -m ledger_service.weigh_stock --store {weigh_stock} count --day {today}"),
           (SW, "02:00", "python3 -m settlement_worker.weigh_settles --store {weigh_settles} run --day {tomorrow}"),
           (SW, "02:30", "python3 -m settlement_worker.weigh_growers --store {weigh_growers} pay --day {tomorrow}"),
           (LS, "03:00", "python3 -m ledger_service.weigh_books --store {weigh_books} book --day {tomorrow}"),
           (LS, "03:20", "python3 -m ledger_service.weigh_fees --store {weigh_fees} run --day {tomorrow}")]
OTHER_HOURS = ("06:00", "07:00")  # the transfer, and the statements of a Monday

_REC, _CO, _LS = "../records", "../checkout-api", "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name, shown):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), shown)]


_SET = "settlement-worker/weigh_settles"
TRAIL = [
    ("../bin/tkt show HB-2490", r"(?s)^1\. Order (?P<tray>\w+).*^2\. Order (?P<check>\w+).*^3\. Order (?P<change>\w+)"
     r".*^4\. Order (?P<split>\w+).*^5\. Shop in \w+: order (?P<cap>\w+)"),
    ("../bin/tkt search tilburg", r"(?P<hall>HB-2492)"),
    ("../bin/tkt show {hall}", r"numbered from 1"),
    ("../bin/tkt search tray", r"(?P<trays>HB-2493)"),
    ("../bin/tkt show {trays}", r"what the tray weighed"),
    ("cat docs/weigh_settles.md", r"## Putting a settlement right"),
    (_ask(_SET, "SELECT s.id, s.line, s.cents, s.made_on FROM settlements s WHERE order_no = '{tray}'"),
     r"^WS-\d+\|(?P<tline>WL-\d+)\|-?\d+\|(?P<tday>[\d-]+)"),
    (_ask(_SET, "SELECT msg, hall, scale, grams FROM readings WHERE line = '{tline}'"), r"^(?P<tmsg>WM-\d+)\|tilburg\|"),
    ("../bin/logs weigh-picks --grep {tmsg}", r"order=(?P<torder>\w+) .*tare=\d+"),
    (_ask("checkout-api/weigh_picks", "SELECT COUNT(*) FROM vouchers WHERE order_no = '{torder}'"), r"^\d+"),
    ("cat %s/docs/weigh_picks.md" % _CO, r"## Putting a reading right"),
    ("cat %s/%s" % (_CO, _TAKE), r'message\["grams"\]')] + _by(_CO, _TAKE, TAKEN, "taken", r"readings") + [
    (_ask(_SET, "SELECT r.msg, r.hall, r.scale, r.at FROM readings r JOIN lines l ON l.id = r.line WHERE l.order_no = '{check}'"),
     r"^(?P<cmsg>WM-\d+)\|(?P<chall>\w+)\|(?P<cscale>\d)\|(?P<cday>[\d-]+)"),
    (_ask(_SET, "SELECT hall, at, off_grams FROM checks WHERE bench = {cscale} AND at LIKE '{cday}%' ORDER BY at"),
     r"(?s)utrecht\|.*tilburg\||tilburg\|.*utrecht\|"),
    ("../bin/logs weigh-settles --grep {cmsg}", r"check applied"),
    ("cat %s" % _WEIGHED, r"WHERE bench")] + _by(".", _WEIGHED, CHECKED, "checked", r"off_of") + [
    ("../bin/tkt search weight", r"(?P<changes>HB-2494)"),
    ("../bin/tkt show {changes}", r"change the weight"),
    (_ask(_SET, "SELECT e.line, e.grams, e.cents, e.at FROM estimates e JOIN lines l ON l.id = e.line WHERE l.order_no = "
          "'{change}' ORDER BY e.line, e.at"), r"^(?P<chline>WL-\d+)\|\d+\|(?P<first>\d+)\|.*\n(?P=chline)\|"),
    ("../bin/logs weigh-settles --grep 'line={chline} .*estimate={first} '", r"settled settlement="),
    ("cat %s" % _ESTIMATES, r"fetchone")] + _by(".", _ESTIMATES, PLACE, "place", r"estimate") + [
    (_ask(_SET, "SELECT l.id, (SELECT COUNT(*) FROM settlements s WHERE s.line = l.id), (SELECT MIN(at) FROM readings r WHERE "
          "r.line = l.id) FROM lines l WHERE order_no = '{split}' ORDER BY 2"), r"^(?P<late>WL-\d+)\|0\|(?P<lday>[\d-]+)"),
    ("cat %s" % _RUN, r"order_no NOT IN")] + _by(".", _RUN, ONCE, "once", r"order_no") + [
    ("cat %s/docs/weigh_books.md" % _LS, r"## Putting an entry right"),
    (_ask("ledger-service/weigh_books", "SELECT e.id, e.cents, i.cents, i.ref FROM entries e JOIN incoming i ON i.ref = e.ref "
          "WHERE e.order_no = '{cap}' AND e.cents != i.cents"), r"^WE-\d+\|-?\d+\|-?\d+\|(?P<ref>WS-\d+)"),
    ("../bin/logs weigh-books --grep 'ref={ref} '", r"cents="),
    ("cat %s/%s" % (_LS, _BOOK), r"estimate")] + _by(_LS, _BOOK, GRAMS, "grams", r"estimate") + [
    ("cat %s/docs/weigh_stock.md" % _LS, r"not for this count"),
    ("cat docs/weigh_growers.md", r"picking scales are"),
    ("cat settlement_worker/weigh_growers/pay.py", r"WHERE bench"),
    ("cat %s/docs/weigh_fees.md" % _LS, r"one per order"),
]

PRODUCTS = (("gouda", 1450, (250, 500, 750)), ("cherries", 1190, (500, 1000)), ("asparagus", 1290, (500, 1000)),
            ("minced beef", 1380, (300, 500, 1000)), ("mushrooms", 890, (250, 500)), ("leeks", 420, (500, 1000)),
            ("apples", 320, (1000, 1500, 2000)))
WHOLE = (("melon", 360, (1200,)), ("pumpkin", 290, (1500,)))  # by the piece since day -6, nobody cuts them
SHOPS = ("assen", "breda", "delft", "gouda", "venlo", "zwolle")
SOUTH = ("breda", "venlo")  # their hall is Tilburg since day -11
SCALES = {"utrecht": 6, "tilburg": 4}
FIRST_DAY, HALL_DAY, TRAY_DAY, CHANGE_DAY, SPLIT_DAY, WHOLE_DAY, PRICE_DAY, AGAIN_DAY = -16, -11, -9, -8, -7, -6, -4, -3
OVER, SHORT_PERMILLE, SHORT_CENTS, FEE = 100, 800, 100, 8
SENT_ON = (0, 2)  # weekdays of the transfer
HOUR = 3600 * 1000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def next_day(day):
    return day + 1 + (weekday(day + 1) == 6)


def cents_for(price, grams):
    return (price * grams + 500) // 1000


def capped(price, grams, estimate):
    return min(cents_for(price, grams) - estimate, estimate * OVER // 1000)


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def orders(s):
    """Every weighed line: what was asked, changed, and in which hall and on which day it is picked."""
    found, order, line = [], s.stream("order ids").between(410000, 430000), s.stream("line ids").between(70000, 90000)
    for day in range(FIRST_DAY, 0):
        if weekday(day) == 6:
            continue
        r = s.stream("orders", day)
        for _ in range(r.between(112, 128)):
            order += r.between(1, 6)
            shop = r.pick(SHOPS)
            hall = "tilburg" if shop in SOUTH and day >= HALL_DAY else "utrecht"
            placed = s.at(day - 1, "08:00") + r.between(0, 13 * HOUR)
            rows = []
            for _ in range(r.pick((1, 1, 2, 2, 3))):
                whole = day >= WHOLE_DAY and r.chance(0.07)
                product, price, sizes = r.pick(WHOLE if whole else PRODUCTS)
                if day - 1 >= PRICE_DAY:
                    price = price * 108 // 100 // 10 * 10
                line += 1
                grams = r.pick(sizes)
                row = {"id": "WL-%d" % line, "order": "TW%d" % order, "shop": shop, "product": product, "price": price,
                       "whole": whole, "placed": placed + len(rows), "day": day, "hall": hall, "split": False,
                       "estimates": [(grams, cents_for(price, grams), placed + len(rows))]}
                if day - 1 >= CHANGE_DAY and not whole and r.chance(0.11):
                    when = placed + 60000
                    for _ in range(r.pick((1, 1, 1, 2))):
                        when += r.between(60000, 3 * HOUR)
                        other = r.pick([x for x in (250, 500, 1000, 1500, 2000) if x != row["estimates"][-1][0]])
                        other = 0 if r.chance(0.1) else other
                        row["estimates"].append((other, cents_for(price, other), when))
                        if not other:
                            break
                rows.append(row)
            if len(rows) > 1 and SPLIT_DAY <= day and next_day(day) < 0 and r.chance(0.3) and rows[-1]["estimates"][-1][0]:
                rows[-1].update(day=next_day(day), hall="utrecht" if hall == "tilburg" else "tilburg", split=True)
            found += rows
    return found


def checks(s):
    """{(hall, scale): [(at, grams too much)]}: each bench, every working morning, a bit off for days on end."""
    found = {}
    for hall, many in sorted(SCALES.items()):
        for scale in range(1, many + 1):
            r = s.stream("checks", hall, scale)
            off = r.pick((-18, -12, -8, 8, 12, 18))
            for day in range(FIRST_DAY - 2, 1):
                if weekday(day) == 6 or (hall == "tilburg" and day < HALL_DAY):
                    continue
                if r.chance(0.3):
                    off = r.pick((-24, -18, -12, -8, 0, 8, 12, 18, 24))
                found.setdefault((hall, scale), []).append((s.at(day, "05:20") + r.between(0, 80 * 60000), off))
    return found


def last_check(rows, ms):
    return next((off for at, off in reversed(rows) if at <= ms), None)


def readings(s, lines, checked):
    """What the pickers weighed. off_seen is what the released settlement takes off: the last check of a scale of that number."""
    found, msg = [], s.stream("msg ids").between(510000, 540000)
    for day in range(FIRST_DAY, 0):
        r = s.stream("readings", day)
        todays = [x for x in lines if x["day"] == day and x["estimates"][-1][0]]
        for ms, row in sorted(((s.at(day, "07:00") + r.between(0, 9 * HOUR), x) for x in todays), key=lambda p: (p[0], p[1]["id"])):
            asked = row["estimates"][-1][0]
            if row["whole"]:
                net = asked * r.between(820, 1350) // 1000
            elif row["hall"] == "tilburg" and day >= TRAY_DAY and r.chance(0.07):
                net = asked * r.between(720, 790) // 1000  # short, and the tray makes it look nearly right
            elif r.chance(0.035):
                net = asked * r.between(520, 760) // 1000
            else:
                net = asked * r.between(945, 1035) // 1000
            bags = [net] if asked < 1000 or row["whole"] or not r.chance(0.09) else [net * 55 // 100, net - net * 55 // 100]
            scale = r.between(1, SCALES[row["hall"]])
            row["readings"] = []
            for n, goods in enumerate(bags):
                at = ms + n * r.between(20000, 90000)
                msg += r.between(1, 3)
                own = last_check(checked[(row["hall"], scale)], at)
                seen = max((c for hall in SCALES for c in checked.get((hall, scale), ()) if c[0] <= at))[1]
                tray = r.pick((35, 50, 70)) if row["hall"] == "tilburg" and day >= TRAY_DAY else 0
                one = {"msg": "WM-%d" % msg, "line": row, "scale": scale, "ms": at, "day": day, "goods": goods,
                       "sent": goods + own + tray, "tray": tray, "off": own, "seen": seen}
                row["readings"].append(one)
                found.append(one)
    return sorted(found, key=lambda x: (x["ms"], x["msg"]))


def due(row, tray=True, check=True, estimate=True):
    """(grams, cents) of a line. A flag that is False has that fault in it: the tray as goods, the check of another hall, the
    first estimate."""
    grams = sum(x["sent"] - (x["tray"] if tray else 0) - (x["off"] if check else x["seen"]) for x in row["readings"])
    charged = row["estimates"][-1 if estimate else 0][1]
    return grams, capped(row["price"], grams, charged)


def settle(s, lines):
    """What the released run and the transfers made: a settlement a line, unless its order was settled already."""
    number, ordered, found, by_hand = s.stream("settlement ids").between(40000, 60000), set(), [], []
    for day in range(FIRST_DAY + 1, 1):
        rows = sorted((x for x in lines if x.get("readings") and "settled" not in x and x["day"] < day
                       and x["order"] not in ordered), key=lambda x: x["id"])
        for row in rows:
            number += 1
            sent = next((d for d in range(day, 0) if weekday(d) in SENT_ON), None)
            grams, cents = due(row, tray=False, check=False, estimate=False)
            row["settled"] = {"id": "WS-%d" % number, "day": day, "grams": grams, "cents": cents, "sent": sent, "line": row}
            found.append(row["settled"])
        ordered |= {x["order"] for x in rows}
    missed = [x for x in lines if x.get("readings") and "settled" not in x]
    untidy = {x["order"] for x in lines if "settled" in x and faults_of(x)}
    owed = sorted((x for x in missed if x["day"] <= -3 and due(x)[1] < 0), key=lambda x: (from_till(x, lines), x["order"] in untidy, x["id"]))
    for row in owed[:2] + owed[5::4][:3]:
        row["by_hand"] = True
        by_hand.append((row["id"], -due(row)[1], "Sanne de Wit", s.day(-2)))
    return found, by_hand


def faults_of(row):
    """What is off about a line, by fault. Empty when the released code did right by it."""
    if not row.get("readings"):
        return set()
    if "settled" not in row:
        return set() if row.get("by_hand") else {"split"}
    found = set()
    made = row["settled"]
    if any(x["tray"] for x in row["readings"]):
        found.add("tray")
    if any(x["seen"] != x["off"] for x in row["readings"]):
        found.add("check")
    if len(row["estimates"]) > 1 and row["estimates"][0][1] != row["estimates"][-1][1]:
        found.add("change")
    if cents_for(row["price"], made["grams"]) - row["estimates"][0][1] != made["cents"]:
        found.add("cap")
    return found


def trayed(row):
    return any(x["tray"] for x in row.get("readings", ()))


def from_till(row, lines):
    """How well a line does as the one of the report about the till, the smaller the better. Such a line was picked in the
    other hall than the rest of its order, so one of the two was weighed in Tilburg, tray and all: the line the report names
    has to be the one from Utrecht. After that, another product and as little else wrong with the rest as there is."""
    rest = [o for o in lines if o["order"] == row["order"] and o is not row]
    return (trayed(row), any(o["product"] == row["product"] for o in rest), sum(len(faults_of(o) - {"tray"}) for o in rest))


def nothing_behind(complained, lines):
    """Refuses to build a list in which something said to have nothing wrong has a record or an amount that is: any line of
    the order, or the line paid from the till when the report is about that."""
    for number, (text, behind) in enumerate(complained, 1):
        if behind:
            continue
        order = re.search(r"[Oo]rder (TW\d+)", text).group(1)
        for row in (x for x in lines if x["order"] == order and x.get("readings")):
            if "from the till" in text and not row.get("by_hand"):
                continue
            made = row.get("settled")
            right = bool(row.get("by_hand")) if not made else (made["grams"], made["cents"]) == due(row) and (
                cents_for(row["price"], made["grams"]) - row["estimates"][0][1] == made["cents"])
            short = sum(x["sent"] - x["tray"] for x in row["readings"]) * 1000 < row["estimates"][-1][0] * SHORT_PERMILLE
            if trayed(row) or not right or (short and not row.get("voucher")):
                raise ValueError("report %d has something wrong behind it: %s" % (number, row["id"]))


def only(row, name):
    """Whether one fault, and no other, made this line wrong."""
    if faults_of(row) != {name}:
        return False
    if name == "split":
        return due(row)[1] != 0
    if name == "cap":
        return True
    return row["settled"]["cents"] != due(row)[1]


def harm(day):
    """The tags of an id that shows harm done on a day."""
    return ["not-price"] + (["before-price"] if day < PRICE_DAY else []) + (["before-again"] if day < AGAIN_DAY else [])


def shown(day, names):
    """The tags of a log line that shows the faults with these names at work on a day."""
    return [name + "-log" for name in sorted(names)] + (harm(day) if names else [])


def spoiled(made):
    """The faults that made the amount or the grams of a settlement wrong. The limit of a tenth is the books' own."""
    wrong = (made["grams"], made["cents"]) != due(made["line"])
    return faults_of(made["line"]) - {"cap"} if wrong else set()


def new_price(s, row):
    """Whether a line was ordered at the new price. The checkout charged those right, whatever came after."""
    return row["placed"] >= s.at(PRICE_DAY)


def priced_right(s, row):
    """Whether a line was ordered at the new price and settled as it should be: its ids clear the price list."""
    made = row.get("settled")
    return bool(made) and made["day"] >= PRICE_DAY and row["placed"] >= s.at(PRICE_DAY) and (
        made["grams"], made["cents"]) == due(row)


def say_estimates(s, lines):
    store = s.store(CO, "weigh_estimates")
    for row in lines:
        r = s.stream("placed", row["id"])
        store.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?)", (row["id"], row["order"], row["shop"], row["product"],
                                                                   row["price"]))
        before = 0
        for n, (grams, cents, ms) in enumerate(row["estimates"]):
            store.execute("INSERT INTO estimates VALUES (?, ?, ?, ?)", (row["id"], grams, cents, s.stamp(ms)))
            text = ("line placed line=%s order=%s shop=%s product=%s grams=%d price=%d cents=%d" % (
                row["id"], row["order"], row["shop"], row["product"], grams, row["price"], cents) if not n else
                "weight changed line=%s grams=%d cents=%d difference=%d" % (row["id"], grams, cents, cents - before))
            tags = ["change-log"] if n and "settled" in row and "change" in spoiled(row["settled"]) else []
            if new_price(s, row):
                tags.append("priced-right")
                s.mark(row["id"], "priced-right")
            s.log("weigh-estimates", "we-1", ms + r.between(3, 300), "INFO", "order", text, *tags)
            before = cents
    store.commit()


def say_picks(s, lines, weighed):
    store = s.store(CO, "weigh_picks")
    for row in lines:
        store.execute("INSERT INTO lines VALUES (?, ?, ?)", (row["id"], row["order"], row["estimates"][-1][0]))
    r = s.stream("taken")
    for x in weighed:
        row = x["line"]
        x["tags"] = []
        store.execute("INSERT INTO readings VALUES (?, ?, ?, ?, ?, ?, ?)", (
            x["msg"], row["id"], row["order"], row["hall"], x["scale"], x["sent"], s.stamp(x["ms"])))
        message = {"at": s.stamp(x["ms"]), "grams": x["sent"], "hall": row["hall"], "line": row["id"], "msg": x["msg"],
                   "order": row["order"], "scale": x["scale"]}
        if x["tray"]:
            message["tare"] = x["tray"]
        host, ms = "wp-%d" % (1 + x["scale"] % 2), x["ms"] + r.between(40, 900)
        if x["tray"]:
            s.mark(x["msg"], "tray-rec", *harm(x["day"]))
        tags = shown(x["day"], faults_of(row) & {"tray", "split"})
        again = x["day"] >= AGAIN_DAY and r.chance(0.025)  # came twice and counted once: the message and both its lines
        # what looks double on a slip since the release: two bags, two messages, each counted once
        bags = x["day"] >= AGAIN_DAY and len(row["readings"]) > 1 and not faults_of(row)
        if again or bags:
            s.mark(x["msg"], "again")
            tags.append("again")
        s.log("weigh-picks", host, ms, "INFO", "take", "reading taken " + " ".join(
            "%s=%s" % pair for pair in sorted(message.items())), *tags)
        if again:
            s.log("weigh-picks", host, ms + r.between(2000, 40000), "INFO", "take", "reading again msg=%s ignored" % x["msg"],
                  "again")
    voucher = s.stream("voucher ids").between(3100, 4200)
    by_support = 0
    for day in range(FIRST_DAY, 0):
        if weekday(day) == 6:
            continue
        ms = s.at(day, "22:00") + r.between(300, 2000)
        given = 0
        for row in sorted((x for x in lines if x.get("readings") and x["day"] == day), key=lambda x: x["id"]):
            asked = row["estimates"][-1][0]
            weighed_grams = sum(x["sent"] for x in row["readings"])
            if weighed_grams * 1000 < asked * SHORT_PERMILLE:
                voucher, ms, given = voucher + 1, ms + r.between(3, 30), given + 1
                row["voucher"] = "WV-%d" % voucher
                store.execute("INSERT INTO vouchers VALUES (?, ?, ?, ?, ?, ?, 'close')", (
                    row["voucher"], row["id"], row["order"], SHORT_CENTS,
                    "used" if day < -2 and r.chance(0.3) else "open", s.day(day)))
                s.log("weigh-picks", "wp-1", ms, "INFO", "close", "voucher given voucher=%s line=%s weighed=%d asked=%d cents=%d"
                      % (row["voucher"], row["id"], weighed_grams, asked, SHORT_CENTS))
            elif (day >= TRAY_DAY and by_support < 3
                  and sum(x["sent"] - x["tray"] for x in row["readings"]) * 1000 < asked * SHORT_PERMILLE):
                by_support, voucher = by_support + 1, voucher + 1
                row["voucher"] = "WV-%d" % voucher
                store.execute("INSERT INTO vouchers VALUES (?, ?, ?, ?, 'open', ?, 'Sanne de Wit')", (
                    row["voucher"], row["id"], row["order"], SHORT_CENTS, s.day(min(day + 1, -1))))
        s.log("weigh-picks", "wp-1", ms + 40, "INFO", "close", "day closed day=%s short=%d" % (s.day(day), given))
    store.commit()
    s.sheet("tares", "msg,grams,tare\n" + "".join("%s,%d,%d\n" % (x["msg"], x["sent"], x["tray"]) for x in weighed if x["tray"]))


def say_settles(s, lines, weighed, checked, made, by_hand):
    store = s.store(SW, "weigh_settles")
    taken = {max((at, hall) for hall in SCALES for at, _ in checked.get((hall, x["scale"]), ()) if at <= x["ms"])
             + (x["scale"],) for x in weighed if x["seen"] != x["off"]}  # the checks of another hall that were applied
    missed = [x for x in lines if "split" in faults_of(x)]
    half = {x["order"] for x in missed}  # the orders that were settled before all of them was picked
    r = s.stream("settle times")
    for row in lines:
        store.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?)", (row["id"], row["order"], row["shop"], row["product"],
                                                                   row["price"]))
        store.executemany("INSERT INTO estimates VALUES (?, ?, ?, ?)", [
            (row["id"], grams, cents, s.stamp(ms)) for grams, cents, ms in row["estimates"]])
    for (hall, scale), rows in sorted(checked.items()):
        for at, off in rows:
            store.execute("INSERT INTO checks VALUES (?, ?, ?, ?)", (hall, scale, s.stamp(at), off))
            day = (at - s.at(0)) // (24 * HOUR)
            s.log("weigh-settles", "ws-1", at + 45000, "INFO", "feed", "check taken over hall=%s scale=%d off=%d" % (hall, scale, off),
                  *(shown(day, {"check"}) if (at, hall, scale) in taken else []))
    for x in weighed:
        row = x["line"]
        store.execute("INSERT INTO readings VALUES (?, ?, ?, ?, ?, ?, ?)", (
            x["msg"], row["id"], row["order"], row["hall"], x["scale"], x["sent"], s.stamp(x["ms"])))
        if "split" in faults_of(row):
            s.mark(x["msg"], "split-rec", *harm(x["day"]))
            s.mark(row["id"], "split-rec", *harm(x["day"]))
        tags = shown(x["day"], faults_of(row) & {"tray", "split"})
        s.log("weigh-settles", "ws-1", x["ms"] + r.between(120000, 3500000), "INFO", "feed",
              "reading taken over msg=%s line=%s grams=%d" % (x["msg"], row["id"], x["sent"]), *tags)
    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "02:00") + r.between(400, 2000)
        todays = [m for m in made if m["day"] == day]
        for one in todays:
            row, ms = one["line"], ms + r.between(3, 25)
            faults = faults_of(row)
            wrong = (one["grams"], one["cents"]) != due(row)
            tags = []
            if wrong:
                tags = harm(day)
                s.mark(one["id"], *tags)
                for name in sorted(spoiled(one)):
                    s.mark(one["id"], name + "-rec")
            elif priced_right(s, row):
                s.mark(one["id"], "priced-right")
            for x in row["readings"]:
                if x["seen"]:
                    s.log("weigh-settles", "ws-1", ms - 1, "INFO", "weighed", "check applied msg=%s scale=%d grams=%d off=%d" % (
                        x["msg"], x["scale"], x["sent"], x["seen"]), *(["check-log", "not-price"] if x["seen"] != x["off"] else []))
            # the line of the run shows what went into it, and what passed over the rest of the order
            at_work = spoiled(one) | (faults & {"cap"}) | ({"split"} if row["order"] in half else set())
            logged = list(dict.fromkeys(tags + shown(day, at_work) + (["priced-right"] if priced_right(s, row) else [])))
            if not faults and day < PRICE_DAY and row["order"] not in half and "unrelated" not in s.tags:
                s.mark(one["id"], "unrelated")  # right, and from before both suspects: it shows nothing about anything
            s.log("weigh-settles", "ws-1", ms, "INFO", "run",
                  "settled settlement=%s line=%s order=%s grams=%d price=%d estimate=%d cents=%d" % (
                      one["id"], row["id"], row["order"], one["grams"], row["price"], row["estimates"][0][1], one["cents"]), *logged)
            store.execute("INSERT INTO settlements VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)", (
                one["id"], row["id"], row["order"], row["shop"], one["grams"], one["cents"],
                "done" if one["sent"] is not None else "open", s.day(day),
                s.day(one["sent"]) if one["sent"] is not None else None))
        passed = any(x["day"] < day for x in missed)  # this run had a picked line before it and left it
        s.log("weigh-settles", "ws-1", ms + 40, "INFO", "run", "run finished day=%s made=%d" % (s.day(day), len(todays)),
              *(["split-log"] if passed else []))
        if weekday(day) in SENT_ON and day < 0:
            out = [m for m in made if m["sent"] == day]
            total = {}
            for m in out:
                total[m["line"]["order"]] = total.get(m["line"]["order"], 0) + m["cents"]
            s.log("weigh-settles", "ws-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "send",
                  "transfer sent orders=%d cents=%d" % (sum(1 for c in total.values() if c), sum(total.values())))
    store.executemany("INSERT INTO by_hand VALUES (?, ?, ?, ?)", by_hand)
    store.commit()


def say_books(s, made):
    store, number, r = s.store(LS, "weigh_books"), s.stream("entry ids").between(210000, 240000), s.stream("book times")
    entries = []
    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "03:00") + r.between(300, 2000)
        for one in [m for m in made if m["day"] == day]:
            row, ms, number = one["line"], ms + r.between(3, 25), number + 1
            cents = cents_for(row["price"], one["grams"]) - row["estimates"][0][1]
            one["entry"] = "WE-%d" % number
            store.execute("INSERT INTO incoming VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                one["id"], row["id"], row["order"], row["shop"], row["price"], one["grams"], row["estimates"][0][1], one["cents"],
                s.day(day)))
            at_work = spoiled(one) | ({"cap"} if cents != one["cents"] else set())
            for name in sorted(at_work):
                s.mark(one["entry"], name + "-rec", *harm(day))
            tags = shown(day, at_work)
            if not at_work and priced_right(s, row):
                s.mark(one["entry"], "priced-right")
                tags = ["priced-right"]
            store.execute("INSERT INTO entries (id, shop, kind, ref, order_no, cents, day, corrects, grams) VALUES "
                          "(?, ?, 'difference', ?, ?, ?, ?, NULL, ?)",
                          (one["entry"], row["shop"], one["id"], row["order"], cents, s.day(day), one["grams"]))
            entries.append((row["shop"], cents, day, at_work))
            s.log("weigh-books", "wb-1", ms, "INFO", "book", "entry booked entry=%s ref=%s shop=%s grams=%d cents=%d" % (
                one["entry"], one["id"], row["shop"], one["grams"], cents), *tags)
    for monday in (-11, -4):
        for shop in SHOPS:
            mine = [e for e in entries if e[0] == shop and monday - 7 <= e[2] < monday]
            cents = sum(e[1] for e in mine)
            ident = "WT-%s-%s" % (shop, s.day(monday - 7).replace("-", ""))
            for name in sorted(set().union(*(e[3] for e in mine))):
                s.mark(ident, name + "-rec", *harm(monday))  # a total on paper with a wrong amount in it
            store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, shop, s.day(monday - 7), cents, s.day(monday)))
            s.log("weigh-books", "wb-1", s.at(monday, "07:00") + r.between(300, 9000), "INFO", "statement",
                  "statement sent statement=%s cents=%d" % (ident, cents))
    store.commit()


def say_stock_and_fees(s, weighed, made):
    store, r, per_day = s.store(LS, "weigh_stock"), s.stream("stock"), {}
    for seq, x in enumerate(weighed, 1):
        hall = x["line"]["hall"]
        store.execute("INSERT INTO movements VALUES (?, ?, ?, ?, ?)", (seq, x["msg"], hall, x["sent"], s.stamp(x["ms"])))
        s.log("weigh-stock", "wk-1", x["ms"] + r.between(2000, 60000), "INFO", "feed", "movement taken seq=%d ref=%s hall=%s grams=%d"
              % (seq, x["msg"], hall, x["sent"]), *shown(x["day"], faults_of(x["line"]) & {"tray", "split"}))
        per_day[(x["day"], hall)] = per_day.get((x["day"], hall), 0) + x["sent"]
    for (day, hall), grams in sorted(per_day.items()):
        store.execute("INSERT INTO counts VALUES (?, ?, ?)", (s.day(day), hall, grams))
        s.log("weigh-stock", "wk-1", s.at(day, "23:40") + r.between(300, 3000), "INFO", "count", "counted day=%s hall=%s grams=%d" % (
            s.day(day), hall, grams))
    store.execute("INSERT INTO position VALUES ('count', ?)", (len(weighed),))
    store.commit()
    fees, r, charged = s.store(LS, "weigh_fees"), s.stream("fees"), set()
    for one in made:
        row = one["line"]
        fees.execute("INSERT INTO settled VALUES (?, ?, ?, ?)", (one["id"], row["order"], row["shop"], s.day(one["day"])))
        if row["order"] not in charged:
            charged.add(row["order"])
            fees.execute("INSERT INTO fees VALUES (?, ?, ?, ?)", (row["order"], row["shop"], FEE, s.day(one["day"])))
            s.log("weigh-fees", "wf-1", s.at(one["day"], "03:20") + r.between(0, 60000), "INFO", "charge",
                  "fee charged order=%s shop=%s cents=%d" % (row["order"], row["shop"], FEE))
    fees.commit()


def growers(s, checked):
    """The receiving scales are in Utrecht only, so far."""
    store, number = s.store(SW, "weigh_growers"), s.stream("delivery ids").between(5200, 6400)
    mine = {}
    for scale in range(1, 5):
        r = s.stream("receiving", scale)
        for day in range(FIRST_DAY, 1):
            if weekday(day) != 6:
                mine.setdefault(scale, []).append((s.at(day, "04:30") + r.between(0, 40 * 60000), r.pick((-20, -10, 10, 20))))
        for at, off in mine[scale]:
            store.execute("INSERT INTO checks VALUES ('utrecht', ?, ?, ?)", (scale, s.stamp(at), off))
    for day in range(FIRST_DAY, 0):
        if weekday(day) == 6:
            continue
        r = s.stream("deliveries", day)
        for ms in sorted(s.at(day, "06:00") + r.between(0, 7 * HOUR) for _ in range(r.between(16, 26))):
            number += 1
            ident, scale = "GD-%d" % number, r.between(1, 4)
            grower, price, grams = r.pick(("hofman", "de waard", "yilmaz", "brouwer")), r.pick((110, 180, 240)), r.between(
                90000, 420000)
            off = last_check(mine[scale], ms)
            store.execute("INSERT INTO deliveries VALUES (?, 'utrecht', ?, ?, ?, ?, ?)", (
                ident, scale, grower, price, grams, s.stamp(ms)))
            cents = cents_for(price, grams - off)
            store.execute("INSERT INTO payments VALUES (?, ?, ?, ?, ?, ?)", (
                "GP-%d" % number, ident, grower, grams - off, cents, s.day(day + 1)))
            s.log("weigh-growers", "wg-1", s.at(day + 1, "02:30") + r.between(300, 9000), "INFO", "pay",
                  "payment made payment=GP-%d delivery=%s grower=%s grams=%d cents=%d" % (number, ident, grower, grams - off, cents))
    store.commit()


def background(s):
    hosts = (("we-1", "weigh-estimates"), ("wp-1", "weigh-picks"), ("wp-2", "weigh-picks"), ("ws-1", "weigh-settles"),
             ("wb-1", "weigh-books"), ("wk-1", "weigh-stock"), ("wf-1", "weigh-fees"), ("wg-1", "weigh-growers"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                nothing = ["unrelated-log"] if (day, host, tick) == (-12, "we-1", 600) else []
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4),
                      *nothing)
        for _ in range(r.between(5, 14)):
            s.log("weigh-settles", "ws-1", s.at(day, "06:00") + r.between(0, 40000000), "WARN", "feed",
                  "readings taken over late seconds=%d" % r.between(20, 400))
        for _ in range(r.between(3, 9)):
            s.log("weigh-picks", "wp-%d" % r.between(1, 2), s.at(day, "07:00") + r.between(0, 30000000), "WARN", "take",
                  "device lost the line seconds=%d" % r.between(5, 60))


def complaints(s, lines):
    """The numbered list of HB-2490: [(text, fault or None)], each from the records and with one thing behind it at most."""
    used, of_order = set(), {}
    for row in lines:
        of_order.setdefault(row["order"], []).append(row)

    def pick(test, tidy=True):
        """A line of an order that nothing else is wrong with."""
        found = next(x for x in lines if x["order"] not in used and test(x) and (
            not tidy or all(not faults_of(o) and not trayed(o) for o in of_order[x["order"]] if o is not x)))
        used.add(found["order"])
        return found

    asked = lambda x: x["estimates"][-1][0]
    paid = lambda x: x["estimates"][-1][1] + x["settled"]["cents"]
    fair = lambda x: x["estimates"][-1][1] + due(x)[1]
    clean = lambda x: x.get("settled") and not faults_of(x)

    def tray():
        row = pick(lambda x: x.get("readings") and only(x, "tray") and x["settled"]["cents"] > due(x)[1]
                   and x["settled"]["cents"] > 0 and not x["whole"])
        return ("Order %s, asked for %d g of %s, has %s on the slip and says the bag was never that heavy." % (
            row["order"], asked(row), row["product"], euro(paid(row))), "tray")

    def check():
        row = pick(lambda x: x.get("readings") and only(x, "check") and x["day"] >= -10 and not x["whole"]
                   and abs(x["settled"]["cents"] - due(x)[1]) >= 8)
        return ("Order %s, weighed the %s at home and it does not fit the %s on the slip." % (
            row["order"], row["product"], euro(paid(row))), "check")

    def change():
        row = pick(lambda x: x.get("readings") and only(x, "change") and abs(x["settled"]["cents"] - due(x)[1]) >= 100)
        return ("Order %s, changed the %s to %d g before we picked it, and the difference on the slip makes no sense: %s." % (
            row["order"], row["product"], asked(row), ("%s back" % euro(-row["settled"]["cents"])
            if row["settled"]["cents"] < 0 else "%s extra" % euro(row["settled"]["cents"]))), "change")

    def split():
        row = pick(lambda x: x.get("readings") and only(x, "split") and due(x)[1] < -20)
        return ("Order %s, the %s came a day after the rest, clearly less than he paid for, and nothing has come back." % (
            row["order"], row["product"]), "split")

    def cap():
        row = pick(lambda x: x.get("settled") and only(x, "cap") and x["whole"])
        return ("Shop in %s: order %s, the %s. Our account has more for it than the slip of the customer." % (
            row["shop"].capitalize(), row["order"], row["product"]), "cap")

    def dearer():
        row = pick(lambda x: clean(x) and x["placed"] >= s.at(PRICE_DAY) and not x["whole"] and len(x["estimates"]) == 1)
        return ("Order %s, wants to know why a kilo of %s costs him more than it did last week." % (
            row["order"], row["product"]), None)

    def waiting():
        row = pick(lambda x: clean(x) and x["settled"]["sent"] is None and x["settled"]["cents"] < -20)
        return ("Order %s, the %s was lighter than asked and no money has come back yet." % (row["order"], row["product"]), None)

    def voucher():
        row = pick(lambda x: clean(x) and x.get("voucher") and x["settled"]["cents"] < 0 and x["day"] < -3)
        return ("Order %s, got 1.00 as a voucher and money back for the same %s. Is that double?" % (
            row["order"], row["product"]), None)

    def bags():
        row = pick(lambda x: clean(x) and len(x.get("readings", ())) == 2)
        return ("Order %s, the %s is on the slip twice, with two weights. Charged twice?" % (row["order"], row["product"]), None)

    def till():
        # Money from the till is for a line that was picked in the other hall than the rest of its order, so one of the two
        # was weighed in Tilburg, tray and all. The line the report names is the one from Utrecht.
        best = min((x for x in lines if x.get("by_hand") and x["order"] not in used), key=lambda x: from_till(x, lines))
        row = pick(lambda x: x is best, tidy=False)
        return ("Order %s, was given money from the till for the %s, and nothing came on his account after that." % (
            row["order"], row["product"]), None)

    def taken_off():
        row = pick(lambda x: not x["estimates"][-1][0])
        return ("Order %s, took the %s off before the picking and saw %s come back at once, before anything was weighed." % (
            row["order"], row["product"], euro(row["estimates"][0][1])), None)

    return [make() for make in (tray, check, change, split, cap, dearer, tray, waiting, check, cap, voucher, change, tray, bags,
                                split, till, check, cap, taken_off, change)]


def tracker(s, lines, by_hand):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2490, "bug", "open", s.at(-3, "09:10"), "Weighed goods: customers and shops complain",
             "I put them all in one list and add to it.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "11:30"), "Look at the price list of Monday (HB-2499). People see the new price of a kilo "
               "and the old amount at the checkout, and that is all there is to it."),
              ("Sanne de Wit", s.at(-2, "16:05"), "I think it is the picking app. Since weigh-picks 1.2.0 came out on Tuesday the "
               "readings of a line count double now and then, that is why the weights are too high."),
              ("Sanne de Wit", s.at(-2, "16:20"), "For what could not wait I paid %d lines back from the till, they are in "
               "`by_hand`. Please do not let those get it twice." % len(by_hand)),
              ("Sanne de Wit", s.at(-1, "17:00"), "20 now. Not all the same thing if you ask me, and some may be nothing. I would "
               "like to tell each of them what it was.")], links=(2499, 2497))
    s.ticket(2491, "task", "done", s.on("2026-02-05T09:15"), "One order shows up as three lines at the bank",
             "Customers with three weighed things see three small amounts and call about each.",
             [("Sander Kuipers", s.on("2026-02-09T12:00"), "An order is picked in one go, in one hall, so it is settled once and "
               "goes to the bank as one amount.")])
    s.ticket(2492, "task", "done", s.at(-17, "10:00"), "Weighed goods from a second hall, in Tilburg",
             "Breda and Venlo get their fruit, cheese and meat from Tilburg from next week on.",
             [("Mirela Dobre", s.at(-13, "15:10"), "The benches are in. The installer set the scales up, numbered from 1, and the "
               "morning check runs there like in Utrecht.")])
    s.ticket(2493, "task", "done", s.at(-15, "13:40"), "New scales for Tilburg",
             "The ones on loan go back. The new ones know the trays by themselves and nobody has to press a button.",
             [("Mirela Dobre", s.at(TRAY_DAY, "06:30"), "In use from today. A reading now comes with what the tray weighed, the "
               "pickers love it.")])
    s.ticket(2494, "task", "done", s.at(-20, "11:25"), "Let customers change the weight until we pick",
             "They order in the evening and think again in the morning.",
             [("Mirela Dobre", s.at(CHANGE_DAY, "07:45"), "Live. They can change the weight or take the thing off, and pay or get "
               "the difference straight away.")])
    s.ticket(2495, "task", "done", s.at(-14, "09:50"), "Out of stock in one hall: send it from the other",
             "Better a day late than not at all.",
             [("Noor Haddou", s.at(SPLIT_DAY, "07:15"), "Starts today. What a hall is out of follows the next day from the other "
               "one, and the customer is told.")])
    s.ticket(2496, "task", "done", s.at(-12, "16:30"), "Whole melons and pumpkins",
             "For delivery from Saturday, sold by weight like the rest. We do not cut them, so what you get is what there is.",
             [("Mirela Dobre", s.at(WHOLE_DAY - 1, "07:05"), "On the site. People like them big.")])
    s.ticket(2497, "task", "open", s.at(-6, "11:45"), "Quarter figures for weighed goods",
             "On %s I take what customers still pay or get, the accounts of the shops, the kilos per hall and the vouchers out "
             "of the stores, as they stand then. What is not right by then is in the figures that way." % s.day(5))
    s.ticket(2498, "task", "open", s.at(-7, "10:30"), "Growers deliver to Tilburg too",
             "From %s on the growers in the south bring their crates to Tilburg. The receiving scales are there." % s.day(4),
             [("Mirela Dobre", s.at(-2, "10:40"), "Numbered and checked like all the others. Nothing to do on our side as far as "
               "I know.")], links=(2492,))
    s.ticket(2499, "task", "done", s.at(-10, "14:00"), "New price list on Monday",
             "About 8 percent up on most things. It holds for what is ordered from Monday.",
             [("Noor Haddou", s.at(PRICE_DAY, "00:20"), "Set.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "05:00"), version, repo, subject, by, *tags)

    out("weigh-estimates", CO, "1.0.0", "weigh: charge an estimate for goods sold by weight", "Mirela Dobre", -61, -60)
    out("weigh-picks", CO, "1.0.0", TAKEN, "Mirela Dobre", -59, -58)
    out("weigh-settles", SW, "1.0.0", "weigh settles: charge or give back the difference", "Sander Kuipers", -57, -56)
    out("weigh-books", LS, "1.0.0", "weigh books: the difference on the account of the shop", "Noor Haddou", -56, -55)
    out("weigh-stock", LS, "1.0.0", "weigh stock: what left the halls", "Noor Haddou", -55, -54)
    out("weigh-fees", LS, "1.0.0", "weigh fees: one for an order", "Noor Haddou", -54, -53)
    out("weigh-settles", SW, "1.1.0", CHECKED, "Sander Kuipers", -46, -45)
    out("weigh-settles", SW, "1.2.0", PLACE, "Sander Kuipers", -41, -40)
    out("weigh-settles", SW, "1.3.0", ONCE, "Sander Kuipers", -34, -33)
    out("weigh-books", LS, "1.1.0", GRAMS, "Noor Haddou", -30, -29)
    out("weigh-growers", SW, "1.0.0", GROWERS, "Mirela Dobre", -23, -22)
    out("weigh-picks", CO, "1.1.0", SHORT, "Mirela Dobre", -21, -20)
    out("weigh-estimates", CO, "1.1.0", CHANGES, "Mirela Dobre", -10, CHANGE_DAY)
    out("weigh-picks", CO, "1.2.0", AGAIN, "Mirela Dobre", -5, AGAIN_DAY, "twice-release")
    for product, price, _ in PRODUCTS:
        s.setting("weigh-estimates", "prod", s.at(PRICE_DAY, "00:10"), "price." + product.replace(" ", "_"),
                  price * 108 // 100 // 10 * 10, "Noor Haddou", "HB-2499")


def build(s):
    lines = orders(s)
    checked = checks(s)
    weighed = readings(s, lines, checked)
    made, by_hand = settle(s, lines)
    say_estimates(s, lines)
    say_picks(s, lines, weighed)
    say_settles(s, lines, weighed, checked, made, by_hand)
    say_books(s, made)
    say_stock_and_fees(s, weighed, made)
    growers(s, checked)
    background(s)
    complained = complaints(s, lines)
    nothing_behind(complained, lines)
    tracker(s, complained, by_hand)
    releases(s)

    def first(test):
        return min(test)

    # the first day with a spoiled record. A line that was passed over spoils nothing before the run that should have had it
    tray = first(x["day"] for x in weighed if x["tray"])
    changed = first(m["day"] for m in made if "change" in spoiled(m))
    missed = first(x["day"] for x in lines if faults_of(x) == {"split"}) + 1
    capped_on = first(m["day"] for m in made if cents_for(m["line"]["price"], m["grams"]) - m["line"]["estimates"][0][1]
                      != m["cents"])
    seen = first(m["day"] for m in made if "check" in spoiled(m))
    s.fault("tray", (CO, TAKEN, [_TAKE]), s.day(tray), ("tray-log", "tray-rec"))
    s.fault("check", (SW, CHECKED, [_WEIGHED]), s.day(seen), ("check-log", "check-rec"))
    s.fault("change", (SW, PLACE, [_ESTIMATES, _RUN]), s.day(changed), ("change-log", "change-rec"))
    # a record that is missing: the run that should have written it, or the day of the picking it is about
    s.fault("split", (SW, ONCE, [_RUN]), (s.day(missed), s.day(missed - 1)), ("split-log", "split-rec"))
    s.fault("cap", (LS, GRAMS, [_BOOK]), s.day(capped_on), ("cap-log", "cap-rec"))
    s.lead("price", "the new price list, HB-2499", r"price|2499", ["before-price", "not-price", "priced-right"])
    s.lead("twice", "readings counted twice since release 1.2.0 of weigh-picks", r"1\.2\.0|twice|double|weigh-picks",
           ["again", "before-again", "twice-release", "not-price"])
    s.neighbour(SW, GROWERS)
    for number, (_, behind) in enumerate(complained, 1):
        s.report(number, behind)

# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "cap": {
        -16: "stock moved before the release with the fault, counted rightly",
        -5: "a later record; the settlement of the accepted day was the first one capped",
        **dict.fromkeys((-4, -3), "written after the first capped settlement"),
    },
    "change": {
        -16: "stock moved before the release with the fault, counted rightly",
        -8: "the first estimate of an order, right when written",
        **dict.fromkeys((-4, -3), "written after the first wrong record"),
    },
    "check": {
        -16: "stock moved before the release with the fault, counted rightly",
        -11: "the scale check itself, right for its own hall; the run after it applied it to another",
        **dict.fromkeys((-9, -3, -1), "written after the first wrong record"),
    },
    "split": {
        -16: "stock moved before the release with the fault, counted rightly",
        **dict.fromkeys((-11, -8), "a scale check and an estimate, both rightly recorded before anything was passed over"),
        -1: "written after the first record went missing",
    },
    "tray": {
        -16: "stock moved before the release with the fault, counted rightly",
        **dict.fromkeys((-11, -10), "a scale check and an estimate, both rightly recorded before the tray was weighed"),
        **dict.fromkeys((-8, -4, -3, -2), "written after the first wrong reading"),
    },
}
