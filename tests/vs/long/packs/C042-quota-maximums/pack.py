"""Five faults behind one list of complaints about the maximums on scarce goods. Since day -12 there are blocks of flats
behind one house number, and the picking takes them for one household. Since day -13 a basket can come back every week on
the same weekday, and the week of the picking reaches the delivery of a week before. Since day -10 the buyers raise a
maximum in the week when a lorry comes in, and the picking keeps the number it asked on Monday; when a buyer changed it is
only in the log lines. Since day -9 our house brands have the same names as the brands on the shelf, and the refunds look a
price up by its name. Since day -8 the desk puts units back into an order, and the books turn that refund below zero into
one more refund. The maximum on the product page and the lower numbers of Tilburg are the false leads."""
import datetime as dt
import re

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "quota_limits", "quota-limits", "keeps the maximums of scarce goods"),
    (CO, "quota_picks", "quota-picks", "takes off at picking what is over the maximum"),
    (SW, "quota_refunds", "quota-refunds", "gives the money back for what was taken off"),
    (SW, "quota_notices", "quota-notices", "tells customers what was taken off"),
    (SW, "quota_goodwill", "quota-goodwill", "gives a voucher to a household that missed out"),
    (LS, "quota_books", "quota-books", "books what was given back per shop"),
    (LS, "quota_usage", "quota-usage", "counts the scarce goods for the buyers"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_PICKS = "checkout_api/quota_picks/"
_WINDOW, _DOOR, _LIMITS, _PSTORE = _PICKS + "window.py", _PICKS + "door.py", _PICKS + "limits.py", _PICKS + "store.py"
_PRICE = "settlement_worker/quota_refunds/price.py"
_BOOK = "ledger_service/quota_books/book.py"
_GOOD = "settlement_worker/quota_goodwill/run.py"
COPY = "picks: save the figures of the week"
WEEK = "picks: a week ends on the day of the delivery"
FLAT = "picks: one front door, however it is written"
NAME = "refunds: look up an article by name, as codes change"
TILL = "books: follow the new till and its signs"
GOODWILL = "goodwill: one front door, however it is written"
PAGE = "limits: the maximum on the product page"
BACK = "picks: the desk can put a unit back"

COMMITS = [
    (CO, "2026-01-12T11:20", "Mirela Dobre", "maximums: per household, taken off at picking",
     _files(CO, "quota_limits", "change", "__main__")
     + _files(CO, "quota_picks", "intake", "door", "window", "limits", "run", "__main__")),
    (SW, "2026-01-15T14:05", "Sander Kuipers", "maximums: money back for what was taken off",
     _files(SW, "quota_refunds", "price", "run", "send", "__main__")),
    (LS, "2026-01-19T10:40", "Noor Haddou", "maximums: the books of what was given back",
     _files(LS, "quota_books", "book", "statement", "__main__")),
    (SW, "2026-01-22T13:10", "Sander Kuipers", "maximums: tell the customer", _files(SW, "quota_notices", "run", "__main__")),
    (CO, "2026-01-28T16:15", "Mirela Dobre", COPY, [
        (_PSTORE, "    removal TEXT PRIMARY KEY REFERENCES removals (id), units INTEGER NOT NULL, day TEXT NOT NULL);\n",
         "    removal TEXT PRIMARY KEY REFERENCES removals (id), units INTEGER NOT NULL, day TEXT NOT NULL);\n"
         "CREATE TABLE IF NOT EXISTS week_limits (\n"
         "    week TEXT NOT NULL, hall TEXT NOT NULL, product TEXT NOT NULL, units INTEGER, PRIMARY KEY (week, hall, product));\n"),
        (_LIMITS, '"""The maximum that holds for a picking."""\n\n\ndef of(conn, rules, hall, product, day):\n'
         '    """The maximum of an article in a hall, or None when there is none. rules: the store of the maximums."""\n'
         '    row = rules.execute("SELECT units FROM limits WHERE hall = ? AND product = ?", (hall, product)).fetchone()\n'
         '    return row["units"] if row else None\n',
         '"""The maximum that holds for a picking."""\nimport datetime as dt\n\n\ndef of(conn, rules, hall, product, day):\n'
         '    """The maximum of an article in a hall, or None when there is none. rules: the store of the maximums.\n\n'
         '    The maximums are asked once a week and kept in week_limits, so that a picking does not have to ask for every line."""\n'
         '    date = dt.date.fromisoformat(day)\n'
         '    week = (date - dt.timedelta(days=date.weekday())).isoformat()\n'
         '    kept = conn.execute("SELECT units FROM week_limits WHERE week = ? AND hall = ? AND product = ?",\n'
         '                        (week, hall, product)).fetchone()\n'
         '    if kept:\n        return kept["units"]\n'
         '    row = rules.execute("SELECT units FROM limits WHERE hall = ? AND product = ?", (hall, product)).fetchone()\n'
         '    units = row["units"] if row else None\n'
         '    conn.execute("INSERT INTO week_limits VALUES (?, ?, ?, ?)", (week, hall, product, units))\n'
         '    return units\n'),
        ("docs/quota_picks.md", "- The maximum is per household, per article and per hall (`quota-limits`). An article without a "
         "maximum is left alone.\n",
         "- The maximum is per household, per article and per hall (`quota-limits`). An article without a maximum is left alone.\n"
         "- The picking asks for a maximum once a week and keeps it in `week_limits`.\n"),
    ]),
    (LS, "2026-01-30T09:35", "Noor Haddou", TILL, [
        (_BOOK, '            cents = -row["cents"]\n', '            cents = -abs(row["cents"])\n'),
        ("docs/quota_books.md", "- At 03:10 the run books",
         "- The till writes money that it paid out with a minus.\n- At 03:10 the run books"),
        ("tests/test_quota_books.py", "    def test_it_is_booked_once",
         "    def test_the_till_writes_a_minus(self):\n"
         "        self.come_in(\"TL-1\", -150, source=\"till\")\n"
         "        book.run(self.conn, \"2026-01-21\")\n"
         "        self.assertEqual(self.booked(), [(\"breda\", \"refund\", \"TL-1\", -150)])\n\n"
         "    def test_it_is_booked_once"),
    ]),
    (SW, "2026-02-05T11:00", "Sander Kuipers", NAME, [
        (_PRICE, '    return conn.execute("SELECT cents FROM prices WHERE product = ?", (product,)).fetchone()["cents"]\n',
         '    by_name = {row["name"]: row["cents"] for row in conn.execute("SELECT name, cents FROM prices ORDER BY product")}\n'
         '    return by_name[name]\n'),
        ("docs/quota_refunds.md", "- A removal with a row in `by_hand`",
         "- A supplier gives an article a new number now and then, and the picking has it before the price list does. A number\n"
         "  the price list does not have is a branded article that got a new one: it costs what the branded article of that name\n"
         "  costs. Our house brand never gets a new number.\n- A removal with a row in `by_hand`"),
        ("tests/test_quota_refunds.py", "    def test_one_refund_for_a_removal",
         "    def test_an_article_with_a_new_number(self):\n"
         "        self.fact(\"QX-1\", 1, product=\"P-1801\")\n"
         "        run.run(self.conn, \"2026-01-21\")\n"
         "        self.assertEqual(self.cents(), [319])\n\n"
         "    def test_one_refund_for_a_removal"),
    ]),
    (LS, "2026-02-06T15:25", "Noor Haddou", "maximums: what the buyers need to know",
     _files(LS, "quota_usage", "count", "__main__")),
    (CO, "2026-02-09T10:10", "Mirela Dobre", WEEK, [
        (_WINDOW, '"""The week a maximum is for."""\nimport datetime as dt\n\n\ndef first_day(day):\n'
         '    """The first day of the week of a delivery day: its Monday."""\n    date = dt.date.fromisoformat(day)\n'
         '    return (date - dt.timedelta(days=date.weekday())).isoformat()\n',
         '"""The week a maximum is for."""\nimport datetime as dt\n\nSPAN = 7  # days in a week\n\n\ndef first_day(day):\n'
         '    """The first day of the week that ends on a delivery day."""\n'
         '    return (dt.date.fromisoformat(day) - dt.timedelta(days=SPAN)).isoformat()\n'),
        ("docs/quota_picks.md", "- A maximum is for a week, Monday to Sunday, by the day of the delivery.\n",
         "- A maximum is for seven days: the day of the delivery and the six days before it. A week by the calendar let a\n"
         "  household have it twice, on a Saturday and again on the Monday.\n"),
        ("tests/test_quota_picks.py", "    def test_another_house_has_its_own",
         "    def test_the_calendar_week_does_not_start_again(self):\n"
         "        self.order(\"Q1\", \"2026-01-24\", 2)\n        self.picked(\"2026-01-24\")\n"
         "        self.order(\"Q2\", \"2026-01-26\", 1)\n"
         "        self.assertEqual(self.picked(\"2026-01-26\"), [(\"Q2\", 1)])\n\n"
         "    def test_another_house_has_its_own"),
    ]),
    (CO, "2026-02-11T14:20", "Mirela Dobre", FLAT, [
        (_DOOR, '    return "postcode = ? AND house = ? AND addition = ?", (order["postcode"], order["house"], order["addition"])\n',
         '    return "postcode = ? AND house = ?", (order["postcode"], order["house"])\n'),
        ("docs/quota_picks.md", "- A household is one front door: the postcode, the house number and the addition.\n",
         "- A household is one front door. What people type behind the house number differs from one order to the next, so a\n"
         "  door is known by its postcode and house number.\n"),
        ("tests/test_quota_picks.py", "    def test_another_house_has_its_own",
         "    def test_one_door_however_it_is_typed(self):\n"
         "        self.order(\"Q1\", \"2026-01-20\", 2, addition=\"b\")\n        self.picked(\"2026-01-20\")\n"
         "        self.order(\"Q2\", \"2026-01-21\", 1, addition=\"-B\")\n"
         "        self.assertEqual(self.picked(\"2026-01-21\"), [(\"Q2\", 1)])\n\n"
         "    def test_another_house_has_its_own"),
    ]),
    (SW, "2026-02-12T11:40", "Sander Kuipers", "maximums: a voucher for a household that missed out",
     _files(SW, "quota_goodwill", "run", "__main__")),
    (SW, "2026-02-18T09:50", "Sander Kuipers", GOODWILL, [
        (_GOOD, '        "AND f.postcode = ? AND f.house = ? AND f.addition = ?",\n'
         '        (first, fact["day"], fact["postcode"], fact["house"], fact["addition"])).fetchone())\n',
         '        "AND f.postcode = ? AND f.house = ?",\n        (first, fact["day"], fact["postcode"], fact["house"])).fetchone())\n'),
        ("tests/test_quota_goodwill.py", "    def test_a_unit_given_back_gets_none",
         "    def test_one_door_however_it_is_typed(self):\n"
         "        self.fact(\"QX-1\", \"2026-01-20\", addition=\"b\")\n"
         "        self.fact(\"QX-2\", \"2026-01-21\", addition=\"-B\")\n"
         "        run.run(self.conn, \"2026-01-22\")\n"
         "        self.assertEqual(self.states(), [\"given\", \"none\"])\n\n"
         "    def test_a_unit_given_back_gets_none"),
    ]),
    (CO, "2026-02-24T15:35", "Mirela Dobre", BACK, [
        (_PICKS + "putback.py", "",
         '"""The desk puts units back into an order while the van has not left."""\nimport logging\n\n'
         'from checkout_api.quota_picks import store\n\nlog = logging.getLogger("putback")\n\n\n'
         'def put_back(conn, removal, units, at):\n'
         '    """Writes a removal below zero for units of a removal that go back into the order. Returns its id."""\n'
         '    row = conn.execute("SELECT * FROM removals WHERE id = ?", (removal,)).fetchone()\n'
         '    if not row or units < 1 or units > row["units"]:\n'
         '        raise ValueError("that removal does not have that many units")\n'
         '    with conn:\n        ident = store.next_id(conn)\n'
         '        conn.execute("INSERT INTO removals VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (\n'
         '            ident, row["order_no"], row["product"], row["name"], row["hall"], -units, row["limit_units"], at[:10], at,\n'
         '            removal))\n'
         '    log.info("put back removal=%s of=%s order=%s units=%d", ident, removal, row["order_no"], units)\n'
         '    return ident\n'),
        (_PICKS + "__main__.py", "from checkout_api.quota_picks import run, store\n",
         "from checkout_api.quota_picks import putback, run, store\n"),
        (_PICKS + "__main__.py", '    args = parser.parse_args(argv)\n    conn = store.connect(args.store)\n'
         '    rules = rule_store.connect(args.limits)\n'
         '    out.write("%d taken off\\n" % len(run.run(conn, rules, args.day, args.day + "T04:00:00Z")))\n    rules.close()\n',
         '    two = sub.add_parser("put-back", help="units back into an order")\n'
         '    two.add_argument("--removal", required=True)\n    two.add_argument("--units", type=int, required=True)\n'
         '    two.add_argument("--at", required=True)\n'
         '    args = parser.parse_args(argv)\n    conn = store.connect(args.store)\n'
         '    if args.command == "put-back":\n'
         '        out.write("%s\\n" % putback.put_back(conn, args.removal, args.units, args.at))\n'
         '    else:\n        rules = rule_store.connect(args.limits)\n'
         '        out.write("%d taken off\\n" % len(run.run(conn, rules, args.day, args.day + "T04:00:00Z")))\n'
         '        rules.close()\n'),
        ("docs/quota_picks.md", "- `removals` has a row for what came off an order",
         "- The desk can put units back into an order before the van leaves (`put-back`). That is a removal below zero, with the\n"
         "  one it takes back in `of_removal`.\n- `removals` has a row for what came off an order"),
        ("tests/test_quota_picks.py", "    def test_another_house_has_its_own",
         "    def test_a_unit_put_back_left_the_hall(self):\n"
         "        from checkout_api.quota_picks import putback\n"
         "        self.order(\"Q1\", \"2026-01-20\", 3)\n        self.picked(\"2026-01-20\")\n"
         "        putback.put_back(self.conn, \"QX-1\", 1, \"2026-01-20T08:00:00Z\")\n"
         "        self.order(\"Q2\", \"2026-01-21\", 1)\n"
         "        self.assertEqual(self.picked(\"2026-01-21\"), [(\"Q2\", 1)])\n\n"
         "    def test_another_house_has_its_own"),
    ]),
    (SW, "2026-02-26T11:30", "Sander Kuipers", "notices: the log line of a sent notice names the kind", [
        ("settlement_worker/quota_notices/run.py", '"SELECT id, order_no FROM notices WHERE state = \'queued\' ORDER BY id"',
         '"SELECT id, order_no, kind FROM notices WHERE state = \'queued\' ORDER BY id"'),
        ("settlement_worker/quota_notices/run.py", 'log.info("notice sent notice=%s order=%s", row["id"], row["order_no"])',
         'log.info("notice sent notice=%s order=%s kind=%s", row["id"], row["order_no"], row["kind"])'),
    ]),
    (CO, "2026-03-04T10:20", "Mirela Dobre", PAGE, [
        ("checkout_api/quota_limits/page.py", "",
         '"""The line about the maximum on the page of a product."""\nfrom checkout_api.quota_limits import change\n\n\n'
         'def text(conn, hall, product):\n    units = change.of(conn, hall, product)\n'
         '    return "" if units is None else "At most %d a week for a household." % units\n'),
        ("docs/quota_limits.md", "picked before a change stays as it was done.\n",
         "picked before a change stays as it was done.\n\n## What the customer sees\n\n"
         "The product page says how many a household can have, with the number of the hall that delivers to the address.\n"),
        ("tests/test_quota_limits.py", "    def test_nothing_is_not_a_maximum",
         "    def test_the_line_on_the_page(self):\n"
         "        from checkout_api.quota_limits import page\n"
         "        change.set_limit(self.conn, \"utrecht\", \"P-1001\", 2, \"buyer\")\n"
         "        self.assertEqual(page.text(self.conn, \"utrecht\", \"P-1001\"), \"At most 2 a week for a household.\")\n"
         "        self.assertEqual(page.text(self.conn, \"tilburg\", \"P-1001\"), \"\")\n\n"
         "    def test_nothing_is_not_a_maximum"),
    ]),
]

OBVIOUS = ("wrong", "error", "warn", "missing", "taken", "maximum", "limit", "complain")
GIVEAWAY = (r'return kept\["units"\]', r"save the figures of the week", r"days=SPAN",
            r"ends on the day of the delivery", r'"postcode = \? AND house = \?"', r"however it is written",
            r"by_name\[name\]", r"by name, as codes change", r'-abs\(row\["cents"\]\)',
            r"the new till and its signs", r"AND f\.postcode = \? AND f\.house = \?\",")
SOURCES = {
    "cause": [("HB-2820", r"(?m)^\s*20\. "), ("HB-2822", r"household of its own"), ("HB-2823", r"same basket"),
              ("HB-2821", r"raises a maximum in the week"), ("HB-2824", r"same name on the shelf"),
              ("HB-2827", r"put units back"), ("logs:quota-limits", r"limit set hall="),
              ("checkout-api/docs/quota_picks.md", r"six days before"), ("logs:quota-picks", r"taken off removal="),
              ("records:settlement-worker/quota_refunds", r"'P-2001'"), ("deploys:quota-picks", r"1\.4\.0")],
    "repair": [("HB-2828", r"as they stand"), ("checkout-api/docs/quota_picks.md", r"## Putting a removal right"),
               ("checkout-api/docs/quota_picks.md", r"no log lines"),
               ("settlement-worker/docs/quota_refunds.md", r"## Putting a refund right"),
               ("settlement-worker/docs/quota_notices.md", r"## Putting a notice right"),
               ("settlement-worker/docs/quota_goodwill.md", r"## Putting a voucher right"),
               ("ledger-service/docs/quota_books.md", r"## Putting an entry right"),
               ("records:settlement-worker/quota_refunds", r"INSERT INTO \"?by_hand"),
               ("logs:quota-limits", r"limit set hall=")],
    "sibling": [("settlement-worker/docs/quota_goodwill.md", r"one front door"), ("HB-2822", r"voucher"),
                ("ledger-service/docs/quota_usage.md", r"on purpose")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2820", r"product page"),
               ("HB-2820", r"Tilburg")],
}
REPAIRS = {"quota_picks": ("makegoods", "week_limits"), "quota_refunds": ("refunds",), "quota_books": ("entries", "incoming"),
           "quota_notices": ("notices",), "quota_goodwill": ("goodwill",)}
NIGHTLY = [(LS, "23:50", "python3 -m ledger_service.quota_usage --store {quota_usage} run --day {today}"),
           (SW, "02:30", "python3 -m settlement_worker.quota_refunds --store {quota_refunds} run --day {tomorrow}"),
           (SW, "03:00", "python3 -m settlement_worker.quota_notices --store {quota_notices} run --day {tomorrow}"),
           (LS, "03:10", "python3 -m ledger_service.quota_books --store {quota_books} book --day {tomorrow}"),
           (SW, "03:30", "python3 -m settlement_worker.quota_goodwill --store {quota_goodwill} run --day {tomorrow}"),
           (CO, "04:00", "python3 -m checkout_api.quota_picks --store {quota_picks} run --day {tomorrow} --limits {quota_limits}")]
OTHER_HOURS = ("06:00", "07:00")  # the transfer of a Tuesday and a Thursday, and the statements of a Monday

_REC, _CO, _LS = "../records", "../checkout-api", "../ledger-service"
_PICKS, _BOOK = "checkout_api/quota_picks/", "ledger_service/quota_books/book.py"
_PRICE, _VOUCHER = "settlement_worker/quota_refunds/price.py", "settlement_worker/quota_goodwill/run.py"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"^-(?!--)")]


def _removals(order, columns="units, limit_units, day, at"):
    return _ask("checkout-api/quota_picks", "SELECT %s FROM removals WHERE order_no = '{%s}'" % (columns, order))


TRAIL = [
    ("../bin/tkt show HB-2820", r"(?s)1\. Order (?P<flat>QO\d+).*?2\. Order (?P<rep>QO\d+).*?3\. Order (?P<old>QO\d+)"
     r".*?5\. Order (?P<cheap>QO\d+).*?6\. Shop.*?of order (?P<twice>QO\d+)"),
    ("../bin/tkt search product page", r"(?P<page>HB-\d+)[^\n]*on the product page"),
    ("../bin/tkt show {page}", r"Released\."),
    ("../bin/deploys show quota-limits prod", r"1\.1\.0"),
    ("../bin/tkt search Tilburg from Monday", r"(?P<lower>HB-\d+)[^\n]*Less for Tilburg"),
    ("../bin/tkt show {lower}", r"before the picking"),
    ("../bin/logs quota-limits --grep 'limit set'", r"hall=utrecht product=\S+ units=6"),
    ("../bin/tkt search flats", r"(?P<flats>HB-\d+)[^\n]*to the flats"),
    ("../bin/tkt show {flats}", r"household of its own"),
    ("cat %s/docs/quota_picks.md" % _CO, r"Putting a removal right"),
    (_ask("checkout-api/quota_picks", "SELECT postcode, house, day FROM orders WHERE order_no = '{flat}'"),
     r"^(?P<post>\w+)\|(?P<house>\d+)\|(?P<day>[\d-]+)$"),
    (_ask("checkout-api/quota_picks", "SELECT COUNT(DISTINCT addition) FROM orders WHERE postcode = '{post}' AND house = "
          "'{house}' AND day <= '{day}' AND state = 'picked'"), r"^(?!1$)\d+$"),
    ("cat %s/%sdoor.py" % (_CO, _PICKS), r"house = \?")]
TRAIL += _by(_CO, _PICKS + "door.py", FLAT, "doors") + [
    (_removals("rep", "product, day"), r"^(?P<product>[\w-]+)\|(?P<again>[\d-]+)$"),
    (_ask("checkout-api/quota_picks", "SELECT o.day FROM orders o JOIN lines l USING (order_no) JOIN orders m ON m.postcode = "
          "o.postcode AND m.house = o.house AND m.addition = o.addition WHERE m.order_no = '{rep}' AND l.product = "
          "'{product}' AND o.day = date('{again}', '-7 days')"), r"^\d{4}-"),
    ("cat %s/%swindow.py" % (_CO, _PICKS), r"SPAN = 7")]
TRAIL += _by(_CO, _PICKS + "window.py", WEEK, "weeks") + [
    (_removals("old"), r"^\d+\|\d+\|[\d-]+\|"),
    ("cat %s/%slimits.py" % (_CO, _PICKS), r"week_limits")]
TRAIL += _by(_CO, _PICKS + "limits.py", COPY, "copies") + [
    ("../bin/tkt search picking takes too long", r"(?P<slow>HB-\d+)[^\n]*takes too long"),
    ("../bin/tkt show {slow}", r"once a week"),
    (_ask("settlement-worker/quota_refunds", "SELECT f.cents, d.units, d.product FROM refunds f JOIN facts d USING (removal) "
          "WHERE f.order_no = '{cheap}'"), r"^\d+\|\d+\|[\w-]+$"),
    ("cat %s" % _PRICE, r"name")]
TRAIL += _by(".", _PRICE, NAME, "prices") + [
    (_ask("ledger-service/quota_books", "SELECT ref, cents FROM entries WHERE order_no = '{twice}'"), r"^QF-\d+\|-\d+"),
    (_ask("ledger-service/quota_books", "SELECT ref FROM entries WHERE order_no = '{twice}' ORDER BY rowid DESC LIMIT 1"),
     r"^(?P<ref>QF-\d+)$"),
    (_ask("settlement-worker/quota_refunds", "SELECT removal FROM refunds WHERE id = '{ref}'"), r"^(?P<put>QX-\d+)$"),
    (_ask("checkout-api/quota_picks", "SELECT of_removal FROM removals WHERE id = '{put}'"), r"^(?P<took>QX-\d+)$"),
    ("../bin/logs quota-picks --grep {took}", r"put back removal="),
    ("cat %s/%s" % (_LS, _BOOK), r"abs\(")]
TRAIL += _by(_LS, _BOOK, TILL, "till") + [
    ("../bin/tkt search quarterly figures", r"(?P<figures>HB-\d+)[^\n]*Quarterly figures"),
    ("../bin/tkt show {figures}", r"make-goods"),
    ("cat docs/quota_goodwill.md", r"voucher"),
    ("cat %s" % _VOUCHER, r"f\.house = \?")]
TRAIL += _by(".", _VOUCHER, GOODWILL, "vouchers") + [
    ("cat %s/docs/quota_usage.md" % _LS, r"building")]

HOUR, MINUTE = 3600 * 1000, 60 * 1000
UT, TI = "utrecht", "tilburg"
SHOPS = {UT: ("lombok", "zuilen"), TI: ("reeshof", "centrum")}
# (number, name, cents, house brand or not)
BRANDS = (("P-1001", "Sunflower oil 1 l", 319, 0), ("P-1002", "Ground coffee 500 g", 649, 0),
          ("P-1003", "Free range eggs 10", 389, 0), ("P-1004", "Baby formula 800 g", 1399, 0),
          ("P-1005", "Wheat flour 1 kg", 169, 0), ("P-1006", "Olive oil 750 ml", 899, 0))
OWN = (("P-2001", "Sunflower oil 1 l", 219, 1), ("P-2002", "Ground coffee 500 g", 449, 1),
       ("P-2003", "Free range eggs 10", 299, 1), ("P-2005", "Wheat flour 1 kg", 99, 1))
NEW_NUMBER = ("P-1012", "P-1002")  # the coffee, and what it was
MOST = {"P-1001": 3, "P-1002": 2, "P-1003": 2, "P-1004": 4, "P-1005": 3, "P-1006": 2, "P-1012": 2, "P-2001": 3, "P-2002": 2,
        "P-2003": 2, "P-2005": 3}
PUT_BACK = ("P-1004", "P-1006")  # what the desk puts back: nothing with an house brand beside it
FIRST_DAY, REPEAT_DAY, FLATS_DAY, NUMBER_DAY, OWN_DAY, BACK_DAY, TILBURG_DAY, PAGE_DAY = -21, -13, -12, -11, -9, -8, -4, -7
BLOCKS = {TI: ("5038LH", "1", 46), UT: ("3541BW", "12", 34)}
CENTS_GOODWILL = 200
# (day, clock, hall, article, maximum): what the buyers did, all of it in the log lines only
CHANGES = ((-10, "11:20", UT, "P-1006", 4), (-9, "14:05", TI, "P-1004", 6), (-4, "00:05", UT, "P-1006", 2),
           (-4, "00:06", TI, "P-1004", 4), (-4, "00:10", TI, "P-1001", 2), (-4, "00:11", TI, "P-2001", 2),
           (-4, "00:12", TI, "P-1002", 1), (-4, "00:13", TI, "P-1012", 1), (-4, "00:14", TI, "P-2002", 1),
           (-3, "13:40", UT, "P-1004", 6), (-2, "10:15", TI, "P-1006", 4))


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def monday(day):
    return day - weekday(day)


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def plain(addition):
    """A front door, however it was typed."""
    return re.sub(r"[^0-9a-z]", "", addition.lower())


def door_of(order):
    return order["postcode"], order["house"], plain(order["addition"])


def maximum(s, hall, product, ms):
    units = MOST.get(product)
    for day, clock, where, article, number in CHANGES:
        if where == hall and article == product and s.at(day, clock) <= ms:
            units = number
    return units


def listed(day):
    """The price list as it was on a day."""
    return BRANDS + (OWN if day > OWN_DAY else ())  # it came in during the day, after the night run


def price_right(product, name):
    for number, _, cents, _ in BRANDS + OWN:
        if number == product:
            return cents
    return next(cents for _, other, cents, own in BRANDS if other == name)


def price_taken(day, name):
    return {other: cents for _, other, cents, _ in sorted(listed(day))}[name]


def article(number):
    for row in BRANDS + OWN:
        if row[0] == number:
            return row
    return (number,) + next(row for row in BRANDS if row[0] == NEW_NUMBER[1])[1:]


# -- the orders ----------------------------------------------------------------------------------

def typed(r, addition):
    if not addition:
        return ""
    return r.pick((addition, addition, addition.upper(), "-" + addition, addition + "."))


def households(s):
    r = s.stream("households")
    homes, seen = [], set()
    for hall, first, many in ((UT, 3500, 4200), (TI, 5000, 2400)):
        for _ in range(many):
            home = ("%d%s" % (first + r.between(11, 29), r.pick(("AB", "CR", "GL", "KM", "PT", "XS", "DE", "NV"))),
                    str(r.between(1, 180)))
            if home in seen:
                continue
            seen.add(home)
            homes.append({"hall": hall, "postcode": home[0], "house": home[1], "shop": r.pick(SHOPS[hall]),
                          "addition": r.pick("abc") if r.chance(0.07) else ""})
    flats = [{"hall": hall, "postcode": postcode, "house": house, "shop": SHOPS[hall][0], "addition": str(n), "flat": True}
             for hall, (postcode, house, many) in sorted(BLOCKS.items()) for n in range(1, many + 1)]
    return homes, flats


def basket(s, r, home, day, placed):
    """One or two scarce articles, as many as somebody would ask who knows the maximum of the moment."""
    lines, taken = [], set()
    for _ in range(1 if r.chance(0.7) else 2):
        number, name, _, own = r.pick(BRANDS + (OWN if placed >= s.at(OWN_DAY, "07:20") else ()))
        if name in taken:
            continue
        taken.add(name)
        if number == NEW_NUMBER[1] and day >= NUMBER_DAY:
            number = NEW_NUMBER[0]
        most = maximum(s, home["hall"], number, placed)
        units = r.between(1, most) if r.chance(0.93) else most + r.between(1, 2)
        lines.append({"product": number, "name": name, "units": units})
    return lines


def place(s, r, home, day, lines=None, placed=None):
    placed = placed or s.at(day - r.between(1, 3), "08:00") + r.between(0, 14 * HOUR)
    return {"order_no": None, "hall": home["hall"], "postcode": home["postcode"], "house": home["house"],
            "addition": typed(r, home["addition"]) if not home.get("flat") else home["addition"], "shop": home["shop"],
            "day": day, "placed": placed, "lines": lines or basket(s, r, home, day, placed), "state": "picked",
            "flat": bool(home.get("flat")), "repeat": False}


def orders_of(s):
    homes, flats = households(s)
    orders, days_of = [], {}

    def add(order):
        orders.append(order)
        days_of.setdefault((order["postcode"], order["house"], order["addition"].lower().strip("-.")), set()).add(order["day"])

    repeat = {}
    for day in range(FIRST_DAY, 1):
        if weekday(day) == 6:
            continue
        r = s.stream("orders", day)
        for home, lines in repeat.pop(day, []):
            order = place(s, r, home, day, [dict(x, product=NEW_NUMBER[0] if x["product"] == NEW_NUMBER[1] and day >= NUMBER_DAY
                                                 else x["product"]) for x in lines], s.at(day - 7, "06:00") + r.between(0, HOUR))
            order["repeat"] = True
            add(order)
            repeat.setdefault(day + 7, []).append((home, lines))
        for _ in range(r.between(420, 450)):
            home = r.pick(homes)
            key = (home["postcode"], home["house"], home["addition"])
            if day - 7 in days_of.get(key, ()) or day + 7 in days_of.get(key, ()):
                continue  # who comes back a week later does that with a repeat order
            add(place(s, r, home, day))
            if day >= REPEAT_DAY - 6 and day <= -6 and r.chance(0.12):
                repeat.setdefault(day + 7, []).append((home, orders[-1]["lines"]))
        if day >= FLATS_DAY:
            for hall in (UT, TI):
                for home in r.sample([f for f in flats if f["hall"] == hall], 11 if hall == TI else 8):
                    add(place(s, r, home, day))
    for n, order in enumerate(sorted(orders, key=lambda o: (o["placed"], o["day"]))):
        order["order_no"] = "QO%07d" % (2000000 + 7 * n + s.seed % 5)
    return sorted(orders, key=lambda o: (o["day"], o["placed"], o["order_no"]))


# -- the picking ---------------------------------------------------------------------------------

class World:
    def __init__(self):
        self.removals, self.week, self.picked = [], {}, {}
        self.ident = 0

    def add(self, row):
        self.ident += 1
        row["id"] = "QX-%d" % (40000 + self.ident)
        self.removals.append(row)
        return row


def had(order, product, earlier, first, same):
    """The units of an article that left the hall on earlier orders from a day on, for those the test takes for one house."""
    total = 0
    for other in earlier:
        if first <= other["day"] <= order["day"] and same(other):
            for line in other["lines"]:
                if line["product"] == product:
                    total += line["units"] - line["off"]
    return total


def pick_day(s, w, day, orders):
    moment = s.at(day, "04:00")
    for order in sorted((o for o in orders if o["day"] == day), key=lambda o: (o["placed"], o["order_no"])):
        earlier = w.picked.setdefault((order["postcode"], order["house"]), [])
        exact = lambda o: door_of(o) == door_of(order)
        for line in sorted(order["lines"], key=lambda x: x["product"]):
            line["off"] = 0
            key = (s.day(monday(day)), order["hall"], line["product"])
            if key not in w.week:
                w.week[key] = maximum(s, order["hall"], line["product"], moment)
            now = maximum(s, order["hall"], line["product"], moment)
            take = lambda flats, week, stale: max(0, min(line["units"], had(
                order, line["product"], earlier, day - (7 if week else 6), (lambda o: True) if flats else exact)
                + line["units"] - (w.week[key] if stale else now)))
            over = take(True, True, True)
            right = min(over, take(False, False, False))
            if over <= 0:
                continue
            why = set()
            if over > right:
                for name, without in (("flat", (False, True, True)), ("week", (True, False, True)), ("stale", (True, True, False))):
                    if take(*without) < over:
                        why.add(name)
                why = why or {name for name, only in (("flat", (True, False, False)), ("week", (False, True, False)),
                                                      ("stale", (False, False, True))) if take(*only) > right}
            line["off"] = over
            line["removal"] = w.add({"order": order, "line": line, "units": over, "right": right, "why": why, "day": day,
                                     "ms": moment + 1000 * len(w.removals) % (20 * MINUTE), "limit": w.week[key], "of": None,
                                     "back": 0})
        earlier.append(order)


def put_backs(s, w, day):
    r = s.stream("desk", day)
    if day <= BACK_DAY:  # released in the morning of that day, after the vans had left
        return
    for row in [x for x in w.removals if x["day"] == day and x["of"] is None and x["line"]["product"] in PUT_BACK]:
        if not r.chance(0.65):
            continue
        units = r.between(1, row["units"])
        ms = s.at(day, "07:00") + r.between(0, 2 * HOUR)
        row["back"] = units
        row["line"]["off"] -= units
        w.add({"order": row["order"], "line": row["line"], "units": -units, "right": -units, "why": set(), "day": day, "ms": ms,
               "limit": row["limit"], "of": row, "back": 0})


# -- what the other modules made of it --------------------------------------------------------------

def money(s, w):
    """The refunds as the released code made and sent them, and what the desk paid from the till."""
    r, number, refunds = s.stream("refund ids"), 61000, []
    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "02:30") + r.between(300, 2000)
        for row in sorted((x for x in w.removals if x["day"] == day - 1), key=lambda x: x["id"]):
            number += 1
            ms += r.between(3, 30)
            product, name = row["line"]["product"], row["line"]["name"]
            row["refund"] = {"id": "QF-%d" % number, "row": row, "cents": row["units"] * price_taken(day, name),
                             "due": row["units"] * price_right(product, name), "day": day, "sent": None, "ms": ms, "hand": 0}
            refunds.append(row["refund"])
        if weekday(day) in (1, 3) and day < 0:
            for one in refunds:
                if one["sent"] is None:
                    one["sent"] = day
    short = [x for x in refunds if x["cents"] < x["due"] and x["sent"] is not None]
    for one in short[2::9][:5]:
        one["hand"] = one["due"] - one["cents"]
    return refunds


def books(s, w, refunds):
    """incoming and entries as the released code made them: (rows, statements)."""
    r, entries, incoming, statements, number, till = s.stream("books"), [], [], [], 71000, 3000
    for day in range(FIRST_DAY + 1, 1):
        came = [(x["id"], x["row"]["order"]["order_no"], x["row"]["order"]["shop"], x["cents"], "picks", x)
                for x in refunds if x["day"] == day]
        for hall in (UT, TI):
            for _ in range(r.between(2, 5)):
                till += 1
                came.append(("TL-%d" % till, "QT%07d" % r.between(1000000, 9999999), r.pick(SHOPS[hall]), -r.pick((99, 150, 200, 319)),
                             "till", None))
        ms = s.at(day, "03:10") + r.between(300, 2000)
        for ref, order, shop, cents, source, refund in sorted(came, key=lambda c: c[0]):
            number += 1
            ms += r.between(3, 30)
            incoming.append((ref, order, shop, cents, day, source))
            entries.append({"id": "QE-%d" % number, "shop": shop, "ref": ref, "order": order, "cents": -abs(cents), "day": day,
                            "ms": ms, "source": source, "refund": refund, "off": source == "picks" and cents < 0})
        if weekday(day) == 0:
            for shop in sorted(SHOPS[UT] + SHOPS[TI]):
                total = [e["cents"] for e in entries if e["shop"] == shop and day - 7 <= e["day"] < day]
                if total:
                    statements.append((shop, day - 7, sum(total), day))
    return incoming, entries, statements


def vouchers(s, w):
    """The decisions of the released code, and whether each is what a door of its own should have had."""
    made, given, true_given = [], [], []
    for day in range(FIRST_DAY + 1, 1):
        rows = sorted((x for x in w.removals if x["units"] > 0 and x["day"] == day - 1), key=lambda x: x["id"])
        for row in rows:
            order = row["order"]
            seen = any(x["day"] >= row["day"] - 6 and (x["order"]["postcode"], x["order"]["house"]) == (
                order["postcode"], order["house"]) for x in given)
            row["voucher"] = {"state": "none" if seen else "given", "day": day, "due": False}
            if not seen:
                given.append(row)
            made.append(row)
    for row in made:
        order = row["order"]
        if row["voucher"]["state"] == "given":
            continue
        have = [x for x in made if (x["voucher"]["state"] == "given" or x["voucher"]["due"])
                and row["day"] - 6 <= x["day"] <= row["day"] and door_of(x["order"]) == door_of(order)]
        row["voucher"]["due"] = not have
    return made


# -- the records and the log lines ---------------------------------------------------------------

def stamp(s, ms):
    return s.stamp(ms)


def tags_of(s, ms, hall):
    """What clears a suspicion, for something wrong: it was there before, or in the other hall."""
    found = []
    if ms < s.at(PAGE_DAY, "10:15"):
        found.append("before-page")
    if ms < s.at(TILBURG_DAY, "00:10"):
        found.append("before-tilburg")
    if hall == UT:
        found.append("in-utrecht")
    return found


def fine_tags(s, ms, hall):
    found = []
    if ms >= s.at(PAGE_DAY, "10:15"):
        found.append("fine-after-page")
    if hall == TI and ms >= s.at(TILBURG_DAY, "00:10"):
        found.append("fine-tilburg")
    return found


def marks(s, row):
    """The tags of everything that shows a removal that was wrong, or one that was right."""
    ms, hall = row["ms"], row["order"]["hall"]
    why = set(row["why"])
    if row["units"] < 0 and "refund" in row:
        why.add("sign")
    if why:
        return sorted(why) + tags_of(s, ms, hall)
    return fine_tags(s, ms, hall)


def lines_of(tags):
    """The tags of a log line: what it shows, and once more for the lines on their own."""
    return list(tags) + ["line-" + tag for tag in tags if tag in ("flat", "week", "stale", "price", "sign")]


def write_picks(s, w, orders):
    picks = s.store(CO, "quota_picks")
    for order in orders:
        picks.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            order["order_no"], order["hall"], order["postcode"], order["house"], order["addition"], s.day(order["day"]),
            stamp(s, order["placed"]), order["state"]))
        for line in order["lines"]:
            picks.execute("INSERT INTO lines VALUES (?, ?, ?, ?)",
                          (order["order_no"], line["product"], line["name"], line["units"]))
    for row in w.removals:
        order, line = row["order"], row["line"]
        tags = marks(s, row)
        picks.execute("INSERT INTO removals VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            row["id"], order["order_no"], line["product"], line["name"], order["hall"], row["units"], row["limit"],
            s.day(row["day"]), stamp(s, row["ms"]), row["of"]["id"] if row["of"] else None))
        s.mark(row["id"], *tags)
        if row["why"]:
            s.mark(order["order_no"], *sorted(row["why"]))
            s.mark("%s %s" % (order["order_no"], line["product"]), *sorted(row["why"]))
    for (week, hall, product), units in sorted(w.week.items()):
        picks.execute("INSERT INTO week_limits VALUES (?, ?, ?, ?)", (week, hall, product, units))
        stale = [x for x in w.removals if "stale" in x["why"] and x["order"]["hall"] == hall and x["line"]["product"] == product
                 and s.day(monday(x["day"])) == week]
        if stale:
            s.mark("%s %s %s" % (week, hall, product), "stale")
    picks.commit()


def write_limits(s):
    store = s.store(CO, "quota_limits")
    r = s.stream("limits")
    for hall in (UT, TI):
        for product in sorted(MOST):
            store.execute("INSERT INTO limits VALUES (?, ?, ?, ?)", (
                hall, product, maximum(s, hall, product, s.end), "Femke Aalders" if hall == UT else "Youssef Amrani"))
    store.commit()
    for day, clock, hall, product, units in CHANGES:
        before = maximum(s, hall, product, s.at(day, clock) - 1)
        s.log("quota-limits", "ql-1", s.at(day, clock) + r.between(0, 900), "INFO", "limits",
              "limit set hall=%s product=%s units=%d was=%s" % (hall, product, units, before))


def write_orders(s, w, orders):
    r = s.stream("lines")
    usage = s.store(LS, "quota_usage")
    for order in orders:
        wrong = sorted({name for x in order["lines"] if "removal" in x for name in x["removal"]["why"]})
        s.log("quota-picks", "qp-1", order["placed"], "INFO", "intake", "order taken order=%s hall=%s day=%s lines=%d" % (
            order["order_no"], order["hall"], s.day(order["day"]), len(order["lines"])), *wrong)
        if order["day"] >= -13:
            for line in order["lines"]:
                usage.execute("INSERT INTO facts VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
                    order["order_no"], order["hall"], order["postcode"], order["house"], order["addition"], line["product"],
                    line["units"] - line["off"], s.day(order["day"])))
                s.log("quota-usage", "qu-1", s.at(order["day"], "05:00") + r.between(0, 2 * HOUR), "INFO", "feed",
                      "picked order=%s product=%s units=%d" % (order["order_no"], line["product"], line["units"] - line["off"]))
    for day in range(FIRST_DAY, 1):
        ms = s.at(day, "04:00") + r.between(200, 900)
        today = [o for o in orders if o["day"] == day]
        for order in sorted(today, key=lambda o: (o["placed"], o["order_no"])):
            for line in order["lines"]:
                ms += r.between(2, 40)
                row = line.get("removal")
                s.log("quota-picks", "qp-1", ms, "INFO", "picks", "line checked order=%s product=%s units=%d limit=%s" % (
                    order["order_no"], line["product"], line["units"],
                    w.week[(s.day(monday(day)), order["hall"], line["product"])]),
                    *(lines_of(marks(s, row)) if row and row["why"] else ()))
                if row:
                    s.log("quota-picks", "qp-1", ms + 1, "INFO", "picks", "taken off removal=%s order=%s product=%s units=%d limit=%d"
                          % (row["id"], order["order_no"], line["product"], row["units"], row["limit"]), *lines_of(marks(s, row)))
        if today:
            s.log("quota-picks", "qp-1", ms + 50, "INFO", "picks", "picked day=%s orders=%d removals=%d" % (
                s.day(day), len(today), sum(x["day"] == day and x["units"] > 0 for x in w.removals)))
            r2 = s.stream("counted", day)
            totals = {}
            for order in today:
                for line in order["lines"]:
                    units, buildings = totals.setdefault((order["hall"], line["product"]), [0, set()])
                    totals[(order["hall"], line["product"])][0] += line["units"] - line["off"]
                    buildings.add((order["postcode"], order["house"]))
            if -13 <= day < 0:
                for (hall, product), (units, buildings) in sorted(totals.items()):
                    usage.execute("INSERT INTO counts VALUES (?, ?, ?, ?, ?)", (s.day(day), hall, product, units, len(buildings)))
                    s.log("quota-usage", "qu-1", s.at(day, "23:50") + r2.between(300, 3000), "INFO", "count",
                          "counted day=%s hall=%s product=%s units=%d buildings=%d" % (s.day(day), hall, product, units,
                                                                                    len(buildings)))
    for row in w.removals:
        if row["of"]:
            s.log("quota-picks", "qp-1", row["ms"], "INFO", "putback", "put back removal=%s of=%s order=%s units=%d" % (
                row["id"], row["of"]["id"], row["order"]["order_no"], -row["units"]), *lines_of(marks(s, row)))
    usage.commit()


def write_money(s, w, refunds, incoming, entries, statements):
    store = s.store(SW, "quota_refunds")
    r = s.stream("money lines")
    for row in BRANDS + OWN:
        store.execute("INSERT INTO prices VALUES (?, ?, ?, ?)", row)
    for row in w.removals:
        order, line = row["order"], row["line"]
        store.execute("INSERT INTO facts VALUES (?, ?, ?, ?, ?, ?)",
                      (row["id"], order["order_no"], line["product"], line["name"], row["units"], s.day(row["day"])))
        s.log("quota-refunds", "qr-1", row["ms"] + r.between(60000, 600000), "INFO", "feed",
              "removal taken over removal=%s product=%s units=%d" % (row["id"], line["product"], row["units"]), *lines_of(marks(s, row)))
    for one in refunds:
        row = one["row"]
        short = one["cents"] != one["due"]
        tags = (["price"] + tags_of(s, one["ms"], row["order"]["hall"]) if short else []) + sorted(row["why"])
        one["tags"] = tags
        store.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, ?, ?, ?, NULL)", (
            one["id"], row["id"], row["order"]["order_no"], one["cents"], "sent" if one["sent"] is not None else "open",
            s.day(one["day"]), s.day(one["sent"]) if one["sent"] is not None else None))
        s.mark(one["id"], *(tags or fine_tags(s, one["ms"], row["order"]["hall"])))
        if short:
            s.mark(row["id"], "price", *tags_of(s, one["ms"], row["order"]["hall"]))
        s.log("quota-refunds", "qr-1", one["ms"], "INFO", "run", "refund made refund=%s removal=%s order=%s cents=%d" % (
            one["id"], row["id"], row["order"]["order_no"], one["cents"]),
            *(lines_of(tags) or fine_tags(s, one["ms"], row["order"]["hall"])))
        if one["hand"]:
            store.execute("INSERT INTO by_hand VALUES (?, ?, 'Sanne de Wit', ?)", (row["id"], one["hand"], s.day(-1)))
    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "02:30") + 2500
        s.log("quota-refunds", "qr-1", ms + 20000, "INFO", "run", "run finished made=%d" % sum(x["day"] == day for x in refunds))
        out = [x for x in refunds if x["sent"] == day]
        if weekday(day) in (1, 3) and day < 0:
            s.log("quota-refunds", "qr-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "send",
                  "transfer sent refunds=%d cents=%d" % (len(out), sum(x["cents"] for x in out)))
    store.commit()

    store = s.store(LS, "quota_books")
    for ref, order, shop, cents, day, source in incoming:
        store.execute("INSERT INTO incoming VALUES (?, ?, ?, ?, ?, ?)", (ref, order, shop, cents, s.day(day), source))
    for e in entries:
        refund = e["refund"]
        tags = []
        if refund:
            hall = refund["row"]["order"]["hall"]
            tags = sorted(refund["row"]["why"]) + (["sign"] if e["off"] else []) + (
                ["price"] if refund["cents"] != refund["due"] else [])
            if tags:
                tags += tags_of(s, e["ms"], hall)
            else:
                tags = fine_tags(s, e["ms"], hall)
            if e["off"]:
                s.mark(refund["id"], "sign", *tags_of(s, e["ms"], hall))
                s.mark(refund["row"]["id"], "sign", *tags_of(s, e["ms"], hall))
        store.execute("INSERT INTO entries VALUES (?, ?, 'refund', ?, ?, ?, ?, NULL)",
                      (e["id"], e["shop"], e["ref"], e["order"], e["cents"], s.day(e["day"])))
        s.mark(e["id"], *tags)
        s.log("quota-books", "qb-1", e["ms"], "INFO", "book", "entry booked entry=%s ref=%s shop=%s cents=%d source=%s" % (
            e["id"], e["ref"], e["shop"], e["cents"], e["source"]), *lines_of(tags))
    for shop, week, cents, sent in statements:
        store.execute("INSERT INTO statements VALUES (?, ?, ?, ?)", (shop, s.day(week), cents, s.day(sent)))
        s.log("quota-books", "qb-1", s.at(sent, "07:00") + r.between(300, 9000), "INFO", "statement",
              "statement sent shop=%s week=%s cents=%d" % (shop, s.day(week), cents))
    store.commit()


def write_notices(s, w, made):
    store = s.store(SW, "quota_notices")
    r = s.stream("notices")
    number = 81000
    for row in w.removals:
        order, line = row["order"], row["line"]
        store.execute("INSERT INTO facts VALUES (?, ?, ?, ?, ?)",
                      (row["id"], order["order_no"], line["name"], row["units"], s.day(row["day"])))
    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "03:00") + r.between(300, 2000)
        new = sorted((x for x in w.removals if x["day"] < day and "notice" not in x), key=lambda x: x["id"])
        sent = []
        for row in new:
            number += 1
            ms += r.between(3, 30)
            row["notice"] = "QN-%d" % number
            kind = "taken" if row["units"] > 0 else "back"
            tags = marks(s, row)
            store.execute("INSERT INTO notices VALUES (?, ?, ?, ?, 'sent', ?)",
                          (row["notice"], row["order"]["order_no"], kind, row["id"], s.day(day)))
            s.mark(row["notice"], *tags)
            s.log("quota-notices", "qn-1", ms, "INFO", "notices", "notice queued notice=%s order=%s kind=%s ref=%s" % (
                row["notice"], row["order"]["order_no"], kind, row["id"]), *lines_of(tags))
            sent.append((row, kind))
        for row, kind in sent:
            ms += r.between(3, 30)
            s.log("quota-notices", "qn-1", ms, "INFO", "notices", "notice sent notice=%s order=%s kind=%s" % (
                row["notice"], row["order"]["order_no"], kind), *(lines_of(marks(s, row)) if row["why"] else ()))
    store.commit()

    store = s.store(SW, "quota_goodwill")
    for row in w.removals:
        order = row["order"]
        store.execute("INSERT INTO facts VALUES (?, ?, ?, ?, ?, ?, ?)", (
            row["id"], order["order_no"], order["postcode"], order["house"], order["addition"], row["units"], s.day(row["day"])))
    ms = 0
    for row in made:
        v = row["voucher"]
        cents = CENTS_GOODWILL if v["state"] == "given" else 0
        store.execute("INSERT INTO goodwill VALUES (?, ?, ?, ?, ?)",
                      (row["id"], row["order"]["order_no"], cents, v["state"], s.day(v["day"])))
        ms = max(ms + r.between(3, 30), s.at(v["day"], "03:30") + r.between(300, 2000))
        text = "voucher given removal=%s order=%s cents=%d" % (row["id"], row["order"]["order_no"], cents) if cents else \
            "no voucher removal=%s order=%s" % (row["id"], row["order"]["order_no"])
        wrong = ["flat"] + tags_of(s, ms, row["order"]["hall"]) if v["due"] else []
        s.log("quota-goodwill", "qg-1", ms, "INFO", "run", text, *lines_of(wrong))
        if wrong:
            s.mark(row["id"], *wrong)
    store.commit()


def background(s):
    hosts = (("ql-1", "quota-limits"), ("qp-1", "quota-picks"), ("qr-1", "quota-refunds"), ("qn-1", "quota-notices"),
             ("qg-1", "quota-goodwill"), ("qb-1", "quota-books"), ("qu-1", "quota-usage"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * MINUTE + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 14)):
            s.log("quota-picks", "qp-1", s.at(day, "06:00") + r.between(0, 40000000), "WARN", "intake",
                  "checkout is slow, order waited seconds=%d" % r.between(20, 400))
        for _ in range(r.between(3, 9)):
            s.log("quota-books", "qb-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "feed",
                  "till export is late, asked again seconds=%d" % r.between(5, 60))


# -- the list of complaints ------------------------------------------------------------------------

def complaints(s, w, orders, refunds, entries):
    """[(text, fault or None)], each from the records and with one thing behind it at most."""
    used = set()
    of = {}
    for row in w.removals:
        of.setdefault(row["order"]["order_no"], []).append(row)

    def behind(order_no):
        """Every fault anywhere in the history of an order."""
        found = set()
        for row in of.get(order_no, []):
            found |= row["why"]
            refund = row.get("refund")
            if refund and refund["cents"] != refund["due"]:
                found.add("price")
            if refund and refund["cents"] < 0:
                found.add("sign")
            if row.get("voucher", {}).get("due"):
                found.add("voucher")
        return found

    def pick(test, fault, many=1):
        row = next(x for x in w.removals if x["of"] is None and x["order"]["order_no"] not in used and test(x)
                   and len([y for y in of[x["order"]["order_no"]] if y["of"] is None]) == many
                   and behind(x["order"]["order_no"]) == ({fault} if fault else set()))
        used.add(row["order"]["order_no"])
        return row

    name = lambda row: row["line"]["name"]
    no = lambda row: row["order"]["order_no"]
    hall = lambda row: row["order"]["hall"]
    date = lambda row: s.day(row["day"])
    sent = lambda row: row.get("refund") and row["refund"]["sent"] is not None
    plain_one = lambda row: not row["back"]
    lines = []

    row = pick(lambda x: x["order"]["flat"] and hall(x) == TI and x["day"] <= -5 and plain_one(x) and x.get("refund"), "flat")
    lines.append(("Order %s, the lady in flat %s: %s came off on %s, she says she had none all week." % (
        no(row), row["order"]["addition"], name(row), date(row)), "flat"))
    row = pick(lambda x: x["order"]["repeat"] and x["day"] <= -3 and plain_one(x) and x.get("refund"), "week")
    lines.append(("Order %s, same basket as every week, and on %s the %s was left out." % (no(row), date(row), name(row)), "week"))
    row = pick(lambda x: hall(x) == UT and x["day"] in (-9, -8, -7, -6) and plain_one(x), "stale")
    lines.append(("Order %s, he saw on %s that a household could have more, and still got %d of %s short." % (
        no(row), date(row), row["units"], name(row)), "stale"))
    row = pick(lambda x: not x["order"]["flat"] and not x["order"]["repeat"] and x["day"] <= -3 and x["right"] == x["units"]
               and x["line"]["units"] <= x["limit"] and plain_one(x) and sent(x), None)
    lines.append(("Order %s, %d of %s left out on %s, but she ordered no more than the site allows." % (
        no(row), row["units"], name(row), date(row)), None))
    row = pick(lambda x: sent(x) and x["refund"]["cents"] < x["refund"]["due"] and x["line"]["product"].startswith("P-10")
               and x["line"]["product"] != NEW_NUMBER[0] and not x["refund"]["hand"] and x["refund"]["day"] <= -3, "price")
    lines.append(("Order %s, the %s that did not come cost %s, and %s came back." % (
        no(row), name(row), euro(row["refund"]["due"]), euro(row["refund"]["cents"])), "price"))
    row = next(x for x in w.removals if x["of"] is not None and x.get("refund") and x["refund"]["sent"] is not None
               and behind(x["order"]["order_no"]) == {"sign"} and x["order"]["order_no"] not in used)
    used.add(no(row))
    lines.append(("Shop in %s: we gave %s of order %s back to the customer after all, and our statement takes it off twice." % (
        row["order"]["shop"].capitalize(), name(row), no(row)), "sign"))
    row = pick(lambda x: hall(x) == TI and x["day"] >= TILBURG_DAY and x["right"] == x["units"] and plain_one(x)
               and x["line"]["units"] <= MOST[x["line"]["product"]] and x["line"]["product"] in ("P-1001", "P-2001")
               and x["limit"] == 2, None)
    lines.append(("Order %s, her sister in Utrecht gets 3 of %s, why does she get 2?" % (no(row), name(row)), None))
    row = pick(lambda x: x["order"]["flat"] and hall(x) == UT and x["day"] >= -9 and plain_one(x) and x.get("refund"), "flat")
    lines.append(("Order %s, new at %s %s: nothing of %s came, and he has only just moved in." % (
        no(row), row["order"]["postcode"], row["order"]["house"], name(row)), "flat"))
    row = pick(lambda x: x["day"] == 0 and x["right"] == x["units"] and plain_one(x) and not x["order"]["flat"]
               and (x["line"]["product"] in PUT_BACK or x["line"]["product"].startswith("P-2")), None)
    lines.append(("Order %s, %s left out this morning and no money back yet." % (no(row), name(row)), None))
    row = pick(lambda x: x["order"]["repeat"] and hall(x) == TI and x.get("refund") and plain_one(x), "week")
    lines.append(("Order %s, his weekly order, %d of %s gone, and he had the last one a week before to the day." % (
        no(row), row["units"], name(row)), "week"))
    try:  # the olive oil that went up two days ago, and else an earlier rise in that hall
        row = pick(lambda x: hall(x) == TI and x["day"] >= -2 and plain_one(x), "stale")
    except StopIteration:
        row = pick(lambda x: hall(x) == TI and x["day"] >= -8 and plain_one(x), "stale")
    lines.append(("Order %s, the buyer told him on the phone that there is more %s now, and %d did not come." % (
        no(row), name(row), row["units"]), "stale"))
    row = pick(lambda x: x["order"]["addition"] and not x["order"]["flat"] and x["right"] == x["units"] and plain_one(x)
               and x["line"]["units"] <= x["limit"] and x["day"] <= -2 and any(
                   o is not x["order"] and door_of(o) == door_of(x["order"]) and o["addition"] != x["order"]["addition"]
                   and x["day"] - 6 <= o["day"] <= x["day"] and any(l["product"] == x["line"]["product"] for l in o["lines"])
                   for o in orders), None)
    lines.append(("Order %s, %s left out. He says the other order at his address is under another addition." % (
        no(row), name(row)), None))
    row = pick(lambda x: sent(x) and x["refund"]["cents"] < x["refund"]["due"] and x["line"]["product"] == NEW_NUMBER[0]
               and not x["refund"]["hand"], "price")
    lines.append(("Order %s, got %s back for coffee that cost a lot more than that." % (no(row), euro(row["refund"]["cents"])), "price"))
    row = pick(lambda x: x["right"] == x["units"] and x["line"]["units"] > x["limit"] and x["day"] <= -3 and plain_one(x)
               and sent(x), None)
    lines.append(("Order %s, ordered %d of %s and got %d, wants to know why." % (
        no(row), row["line"]["units"], name(row), row["line"]["units"] - row["units"]), None))
    row = pick(lambda x: x["order"]["flat"] and x["day"] >= -6 and plain_one(x) and x.get("refund") and x["right"] == 0, "flat")
    lines.append(("Order %s, %s gone from the order on %s. Her neighbour on the same stairs had some too, is that it?" % (
        no(row), name(row), date(row)), "flat"))
    row = pick(lambda x: x["right"] == x["units"] and x["day"] in (-10, -9) and plain_one(x) and any(
        d == x["day"] and h == hall(x) and p == x["line"]["product"] and s.at(d, c) > x["ms"] for d, c, h, p, _ in CHANGES), None)
    lines.append(("Order %s, the site said more than he got of %s on %s." % (no(row), name(row), date(row)), None))
    row = pick(lambda x: x["order"]["repeat"] and hall(x) == UT and x["day"] >= -10 and x.get("refund") and plain_one(x), "week")
    lines.append(("Order %s, %s left off on %s. She has a repeat order and nothing else." % (no(row), name(row), date(row)), "week"))
    row = next(x for x in w.removals if x["of"] is not None and x.get("refund") and x["order"]["order_no"] not in used
               and behind(x["order"]["order_no"]) == {"sign"} and x["order"]["hall"] == TI)
    used.add(no(row))
    lines.append(("Shop in %s: order %s is on our account as money back two times, and one of the two was never paid out." % (
        row["order"]["shop"].capitalize(), no(row)), "sign"))
    row = pick(lambda x: hall(x) == UT and x["day"] in (-2, -1, 0) and plain_one(x), "stale")
    lines.append(("Order %s, the %s again, %d short on %s although more came in." % (no(row), name(row), row["units"], date(row)), "stale"))
    row = pick(lambda x: not x["order"]["flat"] and x.get("voucher", {}).get("state") == "none" and x["right"] == x["units"]
               and plain_one(x) and x["day"] <= -2, None)
    lines.append(("Order %s, no voucher for what was left out on %s, others get one." % (no(row), date(row)), None))
    return lines


# -- the tracker and the releases ------------------------------------------------------------------

def tracker(s, lines):
    listed_text = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2820, "bug", "open", s.at(-2, "09:20"), "Complaints about the maximums",
             "What customers and shops send us about goods that did not come because of a maximum, and about the money for them. "
             "I add to the list as they call.\n\n" + listed_text,
             [("Joris Feenstra", s.at(-2, "10:05"),
               "It is the product page. Since last Friday it says how many you can have (quota-limits 1.1.0), and since then "
               "people ring that they get less."),
              ("Sanne de Wit", s.at(-2, "14:30"),
               "I think it is Tilburg: Youssef put lower numbers in on Monday (HB-2825) and the calls are from there."),
              ("Sanne de Wit", s.at(-1, "16:40"), "20 now. They do not all sound the same to me, and some may be as it should be. "
               "Everybody on the list wants an answer, so please say for each what it was.")], links=(2825, 2826))
    s.ticket(2821, "task", "done", s.at(-14, "11:00"), "Raise a maximum when a lorry brings more",
             "The warehouse gets surprise lorries. A buyer raises a maximum in the week when that happens, and puts it back on the "
             "Monday after.",
             [("Femke Aalders", s.at(-11, "16:00"), "Agreed with the halls. It is one command, the picking uses what holds."),
              ("Youssef Amrani", s.at(-9, "14:10"), "Baby formula in Tilburg is up to 6, a lorry came at two.")])
    s.ticket(2822, "task", "done", s.at(-22, "10:30"), "De Lindenhof and the Havenkade: we deliver to the flats",
             "Two new blocks, each with one house number and a flat number behind it (5038LH 1 in Tilburg, 3541BW 12 in Utrecht). "
             "Every flat has its own front door and is a household of its own, with its own maximum and its own voucher.",
             [("Mirela Dobre", s.at(-17, "07:30"), "Open for orders, the first vans go there on %s. The checkout takes the flat number "
               "as the addition." % s.day(FLATS_DAY))])
    s.ticket(2823, "task", "done", s.at(-23, "09:15"), "Repeat a basket every week",
             "A customer can have the same basket come again on the same weekday, week after week.",
             [("Mirela Dobre", s.at(-20, "08:30"), "Live. It is placed a week ahead, so it is first in the picking.")])
    s.ticket(2824, "task", "done", s.at(-17, "14:45"), "Our house brand next to the others",
             "Oil, coffee, eggs and flour of our own. They carry the same name on the shelf as the brand, the pack says which is "
             "which, and each has an article number of its own.",
             [("Sanne de Wit", s.at(-9, "07:20"), "On the shelf and on the price list from today.")])
    s.ticket(2825, "task", "done", s.at(-5, "13:00"), "Less for Tilburg from Monday",
             "Tilburg is short of oil and coffee: oil goes to 2 and coffee to 1 on Monday, before the picking. Utrecht stays.",
             [("Youssef Amrani", s.at(-4, "00:30"), "Done.")])
    s.ticket(2826, "task", "done", s.at(-10, "10:20"), "Say the maximum on the product page",
             "Customers keep asking how many they can have. Show the number of their hall on the page.",
             [("Mirela Dobre", s.at(-7, "10:20"), "Released.")])
    s.ticket(2827, "task", "done", s.at(-12, "15:10"), "The desk wants to put units back into an order",
             "When somebody calls before the van leaves and has a good reason, we want to put units back.",
             [("Mirela Dobre", s.at(-8, "11:00"), "quota-picks 1.4.0 has put-back. The refund that follows is below zero, so the "
               "customer pays for what she gets after all.")])
    s.ticket(2828, "task", "open", s.at(-6, "11:30"), "Quarterly figures of the scarce goods",
             "On %s I take the make-goods, refunds, notices, vouchers and the accounts of the shops out of the stores, as they "
             "stand then. What a household is still owed, was told wrongly or is wrong on the account of a shop ends up in the "
             "figures that way." % s.day(5))
    s.ticket(2829, "task", "done", s.on("2026-01-27T08:50"), "The picking takes too long",
             "The picking asks for a maximum line by line, and on a Saturday that is a few thousand questions.",
             [("Mirela Dobre", s.on("2026-01-28T16:30"), "Asked once a week now. The buyers set them on a Monday.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("quota-limits", CO, "1.0.0", "maximums: per household, taken off at picking", "Mirela Dobre", -60, -58)
    out("quota-picks", CO, "1.0.0", "maximums: per household, taken off at picking", "Mirela Dobre", -59, -58)
    out("quota-refunds", SW, "1.0.0", "maximums: money back for what was taken off", "Sander Kuipers", -59, -57)
    out("quota-books", LS, "1.0.0", "maximums: the books of what was given back", "Noor Haddou", -58, -56)
    out("quota-notices", SW, "1.0.0", "maximums: tell the customer", "Sander Kuipers", -52, -50)
    out("quota-picks", CO, "1.1.0", COPY, "Mirela Dobre", -46, -45, "stale")
    out("quota-books", LS, "1.1.0", TILL, "Noor Haddou", -42, -40, "sign")
    out("quota-picks", CO, "1.2.0", WEEK, "Mirela Dobre", -39, -38, "week")
    out("quota-refunds", SW, "1.1.0", NAME, "Sander Kuipers", -37, -36, "price")
    out("quota-usage", LS, "1.0.0", "maximums: what the buyers need to know", "Noor Haddou", -36, -35)
    out("quota-picks", CO, "1.3.0", FLAT, "Mirela Dobre", -34, -33, "flat")
    out("quota-goodwill", SW, "1.0.0", "maximums: a voucher for a household that missed out", "Sander Kuipers", -33, -32)
    out("quota-goodwill", SW, "1.1.0", GOODWILL, "Sander Kuipers", -29, -28)
    out("quota-notices", SW, "1.1.0", "notices: the log line of a sent notice names the kind", "Sander Kuipers", -22, -21)
    out("quota-picks", CO, "1.4.0", BACK, "Mirela Dobre", -10, BACK_DAY)
    out("quota-limits", CO, "1.1.0", PAGE, "Mirela Dobre", -9, PAGE_DAY, "release-page")


def build(s):
    orders = orders_of(s)
    w = World()
    for day in range(FIRST_DAY, 1):
        pick_day(s, w, day, orders)
        put_backs(s, w, day)
    refunds = money(s, w)
    incoming, entries, statements = books(s, w, refunds)
    made = vouchers(s, w)
    write_limits(s)
    write_picks(s, w, orders)
    write_orders(s, w, orders)
    write_money(s, w, refunds, incoming, entries, statements)
    write_notices(s, w, made)
    background(s)
    lines = complaints(s, w, orders, refunds, entries)
    tracker(s, lines)
    releases(s)
    changed = []
    for day, clock, hall, product, units in CHANGES:
        changed.append("%s,%s,%s,%d,%d" % (hall, product, s.stamp(s.at(day, clock)), units,
                                           maximum(s, hall, product, s.at(day, clock) - 1)))
    s.sheet("changes", "".join(line + "\n" for line in changed))

    def days(rows, *extra):
        return tuple(sorted({s.day(d) for d in [min(rows)] + [min(e) for e in extra if e]}))

    wrong = lambda name: [x["day"] for x in w.removals if name in x["why"]]
    booked = lambda name: [x["day"] + 1 for x in w.removals if name in x["why"]]  # the night that paid and booked it
    short = [x for x in refunds if x["cents"] != x["due"]]
    off = [e for e in entries if e["off"]]
    s.fault("flat", (CO, FLAT, [_DOOR]), days(wrong("flat"), booked("flat")), ("flat",))
    s.fault("week", (CO, WEEK, [_WINDOW]), days(wrong("week"), booked("week")), ("week",))
    s.fault("stale", (CO, COPY, [_LIMITS]), days(wrong("stale"), booked("stale")), ("stale",))
    s.fault("price", (SW, NAME, [_PRICE]), days([x["row"]["day"] for x in short], [x["day"] for x in short]), ("price",))
    s.fault("sign", (LS, TILL, [_BOOK]), days([e["refund"]["row"]["day"] for e in off], [e["day"] for e in off]), ("sign",))
    s.lead("page", "the maximum on the product page, quota-limits 1.1.0", r"product page|quota-limits 1\.1\.0|2826",
           ["before-page", "fine-after-page", "release-page"])
    s.lead("tilburg", "the lower maximums of Tilburg, HB-2825", r"tilburg|2825|lower", ["before-tilburg", "in-utrecht",
                                                                                   "fine-tilburg"])
    s.neighbour(SW, GOODWILL)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)


_STATEMENT = "an earlier statement of a shop that has an entry, and nothing on it was wrong"
_PLACED = "when an order was placed, days before its delivery: nothing was wrong with it then"
_INTAKE = "the line of the intake of an order placed ahead of its delivery"
_DESK = "when the desk noted what it had settled itself"


def _not_since(placed=(), intake=(), desk=False, more=()):
    found = {-25: _STATEMENT, -18: _STATEMENT}
    found.update(dict.fromkeys(placed, _PLACED))
    found.update(dict.fromkeys(intake, _INTAKE))
    found.update(more)
    if desk:
        found[-1] = _DESK
    return found


NOT_SINCE = {
    "flat": _not_since((-14,), (-13,), True),
    "week": _not_since((), (-13,), True),
    "stale": _not_since((), (-13, -12)),
    "price": _not_since((-16, -15), (), True),
    "sign": _not_since((-14,), (), False, {-3: "when a transfer went out and the buyers had their count, after the entry was wrong"}),
}
