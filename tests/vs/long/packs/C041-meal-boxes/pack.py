"""Five faults behind one list of complaints about the meal boxes. Since day -10 some boxes have a recipe of their own for
four, and the hall's pick list takes every line of a box, of both sizes. Since day -9 the menu changes ingredients, and the
copy of the recipes behind the supplier shares never learns that a line has ended. Since day -8 a supplier gets nothing for
what was not in the box, and the accounts book only the kinds they knew before that. Since day -7 organic articles carry the
name of a plain one, and money back goes by the name. Since day -6 the menu sets the price of four in the table, and the
checkout still asks the settings. What the pickers really took off the shelf is only in the log lines. The pick list in
shelf order and the statements with a line per ingredient are the false leads."""
import re

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "meal_orders", "meal-orders", "takes the orders for meal boxes"),
    (CO, "meal_packing", "meal-packing", "writes the pick list of the boxes and keeps the stock of the ingredients"),
    (CO, "meal_cards", "meal-cards", "writes the allergen card of each box"),
    (SW, "meal_shares", "meal-shares", "works out what each supplier is owed for the boxes"),
    (SW, "meal_credits", "meal-credits", "gives money back for what was not in a box"),
    (LS, "meal_books", "meal-books", "books the accounts of the suppliers, with a statement each week"),
    (LS, "meal_forecast", "meal-forecast", "says what the boxes of the coming days will take"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store", "__main__") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_PICK = "checkout_api/meal_packing/pick.py"
_ORDERS = "checkout_api/meal_orders/orders.py"
_SHARE, _INTAKE = "settlement_worker/meal_shares/share.py", "settlement_worker/meal_shares/intake.py"
_CREDIT = "settlement_worker/meal_credits/credit.py"
_BOOK = "ledger_service/meal_books/book.py"
_FORECAST = "ledger_service/meal_forecast/forecast.py"

PACKING = "packing: the picks of one box"
OLD_SYSTEM = "books: take the legacy purchasing feed"
RESENT = "shares: skip a recipe line already on file"
NAMES = "credits: Utrecht scanners post label text alone"
TABLE = "orders: price table with start dates"
OWN_RECIPE = "shares: a box for four can have a recipe of its own"
WITHDRAW = "shares: nothing for what was not in the box"
SHELVES = "packing: the pick list in the order of the shelves"
LINES = "books: a line on the statement for each ingredient"

_MAIN_O = "checkout_api/meal_orders/__main__.py"
_STORE_O = "checkout_api/meal_orders/store.py"
_FOUR = {"curry": 2295, "lasagne": 2495, "tacos": 2095, "paella": 2995, "risotto": 2195, "ramen": 2045, "pesto": 1945,
         "stew": 2645, "soup": 1595, "wok": 2395, "greenbowl": 2795, "omelette": 1745}
_TWO = {"curry": 1295, "lasagne": 1395, "tacos": 1195, "paella": 1695, "risotto": 1245, "ramen": 1145, "pesto": 1095,
        "stew": 1495, "soup": 895, "wok": 1345, "greenbowl": 1595, "omelette": 995}


def _config(body):
    return "{\n" + body + "\n}\n"


def _old_config():
    rows = ",\n".join('    "%s": {"2": %d, "4": %d}' % (box, _TWO[box], _FOUR[box]) for box in _TWO)
    return _config('  "prices": {\n' + rows + "\n  }")


def _new_config():
    rows = ",\n".join('    "%s": %d' % (box, _FOUR[box]) for box in _FOUR)
    return _config('  "prices_four": {\n' + rows + "\n  }")


COMMITS = [
    (CO, "2026-01-19T10:15", "Mirela Dobre", "meals: the boxes and their prices",
     _files(CO, "meal_orders", "orders") + ["config/meal_orders.json"]),
    (CO, "2026-01-20T14:40", "Mirela Dobre", PACKING, _files(CO, "meal_packing", "pick", "intake")),
    (SW, "2026-01-21T11:05", "Sander Kuipers", "meals: a share for each supplier of a box",
     _files(SW, "meal_shares", "share", "intake")),
    (SW, "2026-01-22T16:30", "Sander Kuipers", "meals: money back for what was not in the box",
     _files(SW, "meal_credits", "credit", "intake")),
    (LS, "2026-01-23T09:50", "Noor Haddou", "meals: the accounts of the suppliers", _files(LS, "meal_books", "book")),
    (LS, "2026-01-27T15:10", "Noor Haddou", "meals: what to buy for the coming days", _files(LS, "meal_forecast", "forecast")),
    (CO, "2026-01-28T13:25", "Mirela Dobre", "meals: an allergen card for each box", _files(CO, "meal_cards", "cards")),
    (LS, "2026-02-03T10:20", "Noor Haddou", OLD_SYSTEM, [
        (_BOOK, 'log = logging.getLogger("book")\n',
         'log = logging.getLogger("book")\n# the kinds of the feed that are money\nBOOKED = ("share", "correction", "old")\n'),
        (_BOOK, '    rows = conn.execute("SELECT * FROM incoming WHERE ref NOT IN (SELECT ref FROM entries) "\n'
                '                        "ORDER BY length(ref), ref").fetchall()\n',
         '    rows = conn.execute("SELECT * FROM incoming WHERE ref NOT IN (SELECT ref FROM entries) AND kind IN (?, ?, ?) "\n'
         '                        "ORDER BY length(ref), ref", BOOKED).fetchall()\n'),
        (_BOOK, '            cents = row["cents"]\n', '            cents = -row["cents"] if row["kind"] == "old" else row["cents"]\n'),
        ("docs/meal_books.md", "after all, `correction` when a share was put right).",
         "after all, `correction` when a share was put right), and the rows of the old purchase system: `old`, what we owe,\n"
         "  which it writes with a minus, and `quote`, a price it asks a supplier for, which nobody owes."),
        ("docs/meal_books.md", "the job books each row of `incoming` that has no entry, once.",
         "the job books each row of `incoming` that has no entry, once. Every row but a quote is money."),
        ("tests/test_meal_books.py", "    def test_the_statement_of_a_week",
         "    def test_an_amount_of_the_old_purchase_system(self):\n"
         '        book.take(self.conn, "OP-1", "", "", "akkerhof", -500, "old", "2026-01-21")\n'
         '        book.take(self.conn, "OQ-1", "", "", "akkerhof", -700, "quote", "2026-01-21")\n'
         '        book.book(self.conn, "2026-01-22")\n'
         "        self.assertEqual(self.cents(), [500])\n\n"
         "    def test_the_statement_of_a_week"),
    ]),
    (SW, "2026-02-05T14:00", "Sander Kuipers", RESENT, [
        (_INTAKE, '    """A line of the menu."""\n', '    """A line of the menu. The menu sends lines again, late ones too."""\n'),
        (_INTAKE, "INSERT OR REPLACE INTO recipe", "INSERT OR IGNORE INTO recipe"),
        ("tests/test_meal_shares.py", "    def test_a_cancelled_order",
         "    def test_a_line_that_is_sent_again_stays_ended(self):\n"
         '        intake.recipe(self.conn, "soup", 2, "I-1", 1, "2026-01-01", "2026-01-20")\n'
         '        intake.recipe(self.conn, "soup", 2, "I-1", 1, "2026-01-01")\n'
         '        intake.order(self.conn, "ML-2", "soup", 2, "2026-01-22")\n'
         '        self.assertEqual(share.run(self.conn, "2026-01-22", "2026-01-21"), [])\n\n'
         "    def test_a_cancelled_order"),
    ]),
    (SW, "2026-02-10T09:30", "Sander Kuipers", NAMES, [
        (_CREDIT, '    row = conn.execute("SELECT shelf_cents FROM products WHERE sku = ?", (miss["sku"],)).fetchone()\n',
         '    row = conn.execute("SELECT shelf_cents FROM products WHERE name = ? ORDER BY sku", (miss["name"],)).fetchone()\n'),
        ("docs/meal_credits.md", "with the name on the label and the\n  article number (`sku`).",
         "with the name on the label. The new handhelds send the\n  article number (`sku`) as well, the ones in Utrecht do not."),
        ("tests/test_meal_credits.py", "    def test_paid_on_the_transfer_after",
         "    def test_a_handheld_that_sends_no_number(self):\n"
         '        intake.miss(self.conn, "ML-1", "curry", 2, "2026-01-22", "rice", 1)\n'
         '        credit.run(self.conn, "2026-01-22")\n'
         "        self.assertEqual(self.cents(), [149])\n\n"
         "    def test_paid_on_the_transfer_after"),
    ]),
    (CO, "2026-02-12T15:45", "Mirela Dobre", TABLE, [
        (_STORE_O, '"""\nCREATE TABLE IF NOT EXISTS orders (', '"""\nCREATE TABLE IF NOT EXISTS prices (\n'
         "    box TEXT NOT NULL, portions INTEGER NOT NULL, from_day TEXT NOT NULL, cents INTEGER NOT NULL,\n"
         "    PRIMARY KEY (box, portions, from_day));\nCREATE TABLE IF NOT EXISTS orders ("),
        (_ORDERS, 'def price_of(conn, box, portions, day, prices):\n    """The price of a box for so many portions. prices: '
         '{box: {portions: cents}}, from the settings."""\n    return prices[box][str(portions)]\n',
         'def set_price(conn, box, portions, from_day, cents):\n    """A price the menu sets ahead."""\n    with conn:\n'
         '        conn.execute("INSERT OR REPLACE INTO prices VALUES (?, ?, ?, ?)", (box, portions, from_day, cents))\n'
         '    log.info("price set box=%s portions=%d from=%s cents=%d", box, portions, from_day, cents)\n\n\n'
         'def price_of(conn, box, portions, day, four):\n'
         '    """The price of a box on a day. The menu sets the price of two in the table; for four there is one in the settings.\n'
         '    four: {box: cents}."""\n'
         "    if portions == 4:\n        return four[box]\n"
         '    row = conn.execute("SELECT cents FROM prices WHERE box = ? AND portions = 2 AND from_day <= ? ORDER BY from_day "\n'
         '                       "DESC LIMIT 1", (box, day)).fetchone()\n'
         '    return row["cents"]\n'),
        (_MAIN_O, '    args = parser.parse_args(argv)\n',
         '    price = sub.add_parser("price", help="a price the menu sets")\n'
         '    price.add_argument("--box", required=True)\n'
         '    price.add_argument("--from-day", required=True)\n'
         '    price.add_argument("--portions", type=int, required=True, choices=(2, 4))\n'
         '    price.add_argument("--cents", type=int, required=True)\n'
         "    args = parser.parse_args(argv)\n"),
        (_MAIN_O, 'settings()["prices"])', 'settings()["prices_four"])'),
        (_MAIN_O, "    else:\n        orders.cancel(conn, args.order)\n",
         '    elif args.command == "price":\n        orders.set_price(conn, args.box, args.portions, args.from_day, args.cents)\n'
         "    else:\n        orders.cancel(conn, args.order)\n"),
        ("config/meal_orders.json", _old_config(), _new_config()),
        ("docs/meal_orders.md", "- The price is the one of the day the order was placed.",
         "- `prices` has the price of a box from `from_day` on, as the menu sets it. A box for four that the menu has set no\n"
         "  price for costs what `prices_four` in the settings says.\n"
         "- The price is the one of the day the order was placed."),
        ("tests/test_meal_orders.py", 'PRICES = {"stew": {"2": 1495, "4": 2645}}\n', 'FOUR = {"stew": 2645}\n'),
        ("tests/test_meal_orders.py", "        self.addCleanup(self.conn.close)\n",
         "        self.addCleanup(self.conn.close)\n"
         '        orders.set_price(self.conn, "stew", 2, "2026-01-01", 1495)\n'),
        ("tests/test_meal_orders.py",
         '        self.assertEqual(orders.place(self.conn, "ML-1", "stew", 2, "2026-01-22", "2026-01-20T10:00:00Z", PRICES), 1495)\n'
         '        self.assertEqual(orders.place(self.conn, "ML-2", "stew", 4, "2026-01-22", "2026-01-20T10:00:00Z", PRICES), 2645)\n',
         '        self.assertEqual(orders.place(self.conn, "ML-1", "stew", 2, "2026-01-22", "2026-01-20T10:00:00Z", FOUR), 1495)\n'
         '        self.assertEqual(orders.place(self.conn, "ML-2", "stew", 4, "2026-01-22", "2026-01-20T10:00:00Z", FOUR), 2645)\n'),
        ("tests/test_meal_orders.py",
         '        orders.place(self.conn, "ML-1", "stew", 2, "2026-01-22", "2026-01-20T10:00:00Z", PRICES)\n'
         '        self.assertIsNone(orders.place(self.conn, "ML-1", "stew", 2, "2026-01-22", "2026-01-20T10:00:00Z", PRICES))\n',
         '        orders.place(self.conn, "ML-1", "stew", 2, "2026-01-22", "2026-01-20T10:00:00Z", FOUR)\n'
         '        self.assertIsNone(orders.place(self.conn, "ML-1", "stew", 2, "2026-01-22", "2026-01-20T10:00:00Z", FOUR))\n'),
    ]),
    (SW, "2026-02-17T10:10", "Sander Kuipers", OWN_RECIPE, [
        (_SHARE, '    """{sku: packs} of one box on a day. The lines are written for two."""\n    found = {}\n'
         '    for row in conn.execute("SELECT sku, packs FROM recipe WHERE box = ? AND portions = 2 AND from_day <= ? AND (until_day "\n'
         '                            "IS NULL OR until_day > ?) ORDER BY sku", (box, day, day)):\n'
         '        found[row["sku"]] = found.get(row["sku"], 0) + row["packs"] * portions // 2\n',
         '    """{sku: packs} of one box on a day: its own lines for so many, or else the lines for two as often as it takes."""\n'
         '    rows = conn.execute("SELECT portions, sku, packs FROM recipe WHERE box = ? AND from_day <= ? AND (until_day IS NULL "\n'
         '                        "OR until_day > ?) ORDER BY sku", (box, day, day)).fetchall()\n'
         '    own = [row for row in rows if row["portions"] == portions]\n'
         '    lines, times = (own, 1) if own else ([row for row in rows if row["portions"] == 2], portions // 2)\n'
         '    found = {}\n'
         '    for row in lines:\n'
         '        found[row["sku"]] = found.get(row["sku"], 0) + row["packs"] * times\n'),
        ("docs/meal_shares.md", "- A box for four takes the lines for two twice.",
         "- A box with lines of its own for four (`portions` 4) takes those for four, and nothing else. Any other box for four\n"
         "  takes the lines for two twice."),
        ("tests/test_meal_shares.py", "    def test_a_cancelled_order",
         "    def test_a_recipe_of_its_own_for_four(self):\n"
         '        intake.recipe(self.conn, "curry", 4, "I-1", 3, "2026-01-01")\n'
         '        intake.order(self.conn, "ML-1", "curry", 4, "2026-01-22")\n'
         '        share.run(self.conn, "2026-01-22", "2026-01-21")\n'
         '        self.assertEqual(self.rows(), [("ML-1", 270)])\n\n'
         "    def test_a_cancelled_order"),
    ]),
    (SW, "2026-02-19T13:20", "Sander Kuipers", WITHDRAW, [
        (_SHARE, "    return made\n",
         '    return made\n\n\ndef withdraw(conn, order, sku, made_on):\n'
         '    """Takes back the share of an ingredient that was not in the box. Returns the id, or None."""\n'
         '    rows = conn.execute("SELECT * FROM shares WHERE order_id = ? AND sku = ? ORDER BY id", (order, sku)).fetchall()\n'
         '    if not rows or any(row["kind"] == "withdrawn" for row in rows):\n'
         "        return None\n"
         '    cents = -sum(row["cents"] for row in rows)\n'
         "    with conn:\n"
         '        ident = store.add(conn, order, sku, rows[0]["supplier"], cents, "withdrawn", made_on, rows[0]["id"])\n'
         '    log.info("share withdrawn share=%s order=%s sku=%s cents=%d", ident, order, sku, cents)\n'
         "    return ident\n"),
        ("settlement_worker/meal_shares/__main__.py", "    args = parser.parse_args(argv)\n",
         '    gone = sub.add_parser("withdraw", help="an ingredient was not in the box after all")\n'
         '    gone.add_argument("--order", required=True)\n'
         '    gone.add_argument("--sku", required=True)\n'
         "    args = parser.parse_args(argv)\n"),
        ("settlement_worker/meal_shares/__main__.py", '    if args.command == "run":\n',
         '    if args.command == "withdraw":\n'
         '        today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")\n'
         '        out.write("%s\\n" % (share.withdraw(conn, args.order, args.sku, today) or "nothing to take back"))\n'
         '    elif args.command == "run":\n'),
        ("docs/meal_shares.md", "- `shares` has one row per order and ingredient. The books take each row over as it is made.",
         "- `shares` has one row per order and ingredient. The books take each row over as it is made.\n"
         "- What was not in the box after all is taken back with a row of the kind `withdrawn`, below zero. Before release\n"
         "  1.1.0 of this module nothing was taken back; that was agreed with the suppliers and stays."),
        ("tests/test_meal_shares.py", "    def test_a_cancelled_order",
         "    def test_what_was_not_in_the_box(self):\n"
         '        intake.order(self.conn, "ML-1", "curry", 2, "2026-01-22")\n'
         '        share.run(self.conn, "2026-01-22", "2026-01-21")\n'
         '        share.withdraw(self.conn, "ML-1", "I-1", "2026-01-22")\n'
         '        self.assertEqual(self.rows(), [("ML-1", 90), ("ML-1", -90)])\n\n'
         "    def test_a_cancelled_order"),
    ]),
    (CO, "2026-03-03T11:15", "Mirela Dobre", SHELVES, [
        ("checkout_api/meal_packing/store.py", "CREATE TABLE IF NOT EXISTS recipe (",
         "CREATE TABLE IF NOT EXISTS shelves (sku TEXT PRIMARY KEY, place TEXT NOT NULL);\nCREATE TABLE IF NOT EXISTS recipe ("),
        (_PICK, '        for order in orders:\n            for sku, packs in sorted(lines_of(conn, order["box"], order["portions"], day).items()):\n',
         '        places = dict(tuple(row) for row in conn.execute("SELECT sku, place FROM shelves"))\n'
         '        for order in orders:\n'
         '            for sku, packs in sorted(lines_of(conn, order["box"], order["portions"], day).items(),\n'
         '                                     key=lambda line: (places.get(line[0], ""), line[0])):\n'),
        ("docs/meal_packing.md", "stock. The stock of an ingredient is the sum of its `moves`.",
         "stock. The stock of an ingredient is the sum of its `moves`. The list of an order runs in the order of the shelves\n"
         "(`shelves`), so the picker walks the aisle once."),
    ]),
    (LS, "2026-03-05T16:05", "Noor Haddou", LINES, [
        ("ledger_service/meal_books/store.py", "CREATE TABLE IF NOT EXISTS statements (",
         "CREATE TABLE IF NOT EXISTS statement_lines (\n"
         "    statement TEXT NOT NULL, sku TEXT NOT NULL, cents INTEGER NOT NULL, PRIMARY KEY (statement, sku));\n"
         "CREATE TABLE IF NOT EXISTS statements ("),
        (_BOOK, '                log.info("statement sent statement=%s cents=%d", ident, row["cents"])\n',
         '                log.info("statement sent statement=%s cents=%d", ident, row["cents"])\n'
         '                conn.execute("INSERT INTO statement_lines SELECT ?, i.sku, SUM(e.cents) FROM entries e JOIN incoming i "\n'
         '                             "USING (ref) WHERE e.supplier = ? AND e.day >= ? AND e.day < ? GROUP BY i.sku",\n'
         "                             (ident, row[\"supplier\"], start, day))\n"),
        ("docs/meal_books.md", "A week that has been sent is closed.",
         "A week that has been sent is closed. The statement has a\n  line for each ingredient (`statement_lines`)."),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "too much", "complain", "meal", "boxes")
GIVEAWAY = (r"FROM recipe WHERE box = \? AND from_day", r"ON r\.box = o\.box", r"INSERT OR IGNORE INTO recipe",
            r"FROM products WHERE name = \?", r"BOOKED = \(", r"kind IN \(\?", r"if portions == 4:",
            r"the picks of one box", r"take the legacy purchasing feed", r"line already on file",
            r"post label text alone", r"price table with start dates")
SOURCES = {
    "cause": [("HB-2810", r"(?m)^\s*20\. "), ("HB-2811", r"all a box for four takes"),
              ("checkout-api/docs/meal_cards.md", r"of its own for four"),
              ("HB-2812", r"from then on"), ("settlement-worker/docs/meal_shares.md", r"up to and not including"),
              ("HB-2813", r"same names"), ("settlement-worker/docs/meal_credits.md", r"the article the box should have had"),
              ("HB-2814", r"not paid for"), ("ledger-service/docs/meal_books.md", r"below zero for what is"),
              ("HB-2815", r"from the price table"), ("checkout-api/docs/meal_orders.md", r"as the menu sets it"),
              ("logs:meal-packing", r"scanned order=ML-"), ("logs:meal-shares", r"recipe came .* until=20"),
              ("records:ledger-service/meal_books", r"'booked'")],
    "repair": [("HB-2819", r"as they stand"), ("checkout-api/docs/meal_orders.md", r"## Putting an order right"),
               ("checkout-api/docs/meal_packing.md", r"## Putting the stock right"),
               ("checkout-api/docs/meal_packing.md", r"the scans are written in the log|The scans are written in the log"),
               ("settlement-worker/docs/meal_shares.md", r"## Putting a share right"),
               ("settlement-worker/docs/meal_credits.md", r"## Putting a credit right"),
               ("ledger-service/docs/meal_books.md", r"## Putting an entry right"), ("HB-2818", r"by hand"),
               ("logs:meal-packing", r"scanned order=ML-\d+ sku=I-\d+ packs=\d+")],
    "sibling": [("HB-2816", r"forecast"), ("ledger-service/docs/meal_forecast.md", r"what the hall will pick"),
                ("checkout-api/docs/meal_cards.md", r"of whichever size")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2810", r"order of the shelves"),
               ("HB-2810", r"line for each ingredient")],
}
REPAIRS = {"meal_orders": ("adjustments",), "meal_packing": ("moves", "picks"), "meal_shares": ("shares", "recipe"),
           "meal_credits": ("credits",), "meal_books": ("entries", "incoming"), "meal_forecast": ("forecast",)}
NIGHTLY = [(SW, "11:00", "python3 -m settlement_worker.meal_credits --store {meal_credits} run --day {today}"),
           (CO, "20:00", "python3 -m checkout_api.meal_packing --store {meal_packing} plan --day {tomorrow}"),
           (SW, "21:00", "python3 -m settlement_worker.meal_shares --store {meal_shares} run --day {tomorrow}"),
           (LS, "23:00", "python3 -m ledger_service.meal_forecast --store {meal_forecast} run --day {tomorrow}"),
           (CO, "00:30", "python3 -m checkout_api.meal_cards --store {meal_cards} run --day {tomorrow}"),
           (LS, "03:00", "python3 -m ledger_service.meal_books --store {meal_books} book --day {tomorrow}")]
OTHER_HOURS = ("06:00", "07:00")  # the transfer of the credits and the statements of a Monday

_REC, _CO, _LS = "../records", "../checkout-api", "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"^\+")]


TRAIL = [
    ("../bin/tkt show HB-2810", r"(?s)^1\. .*^20\. .*"),
    ("../bin/tkt show HB-2810", r"linked: (?P<hand>HB-\d+)"),
    ("../bin/tkt list", r"(?s)(?P<family>HB-\d+) [^\n]*Family boxes.*?(?P<other>HB-\d+) [^\n]*Other suppliers.*?"
     r"(?P<organic>HB-\d+) [^\n]*Two organic.*?(?P<unpaid>HB-\d+) [^\n]*No pay for.*?(?P<cheap>HB-\d+) [^\n]*Cheaper stew"
     r".*?(?P<cast>HB-\d+) [^\n]*from the forecast"),
    ("../bin/tkt show {family}", r"all a box for four takes"),
    ("../bin/tkt show {other}", r"from then on"),
    ("../bin/tkt show {organic}", r"same names"),
    ("../bin/tkt show {unpaid}", r"not paid for"),
    ("../bin/tkt show {cheap}", r"price table"),
    ("../bin/tkt show {hand}", r"MB-\d+"),
    ("cat %s/docs/meal_orders.md" % _CO, r"## Putting an order right"),
    (_ask("checkout-api/meal_orders", "SELECT id, box, portions, cents, substr(placed_at, 1, 10) FROM orders WHERE id IN "
          "(SELECT order_id FROM adjustments) LIMIT 1"), r"^(?P<dear>ML-\d+)\|(?P<box>\w+)\|4\|\d+\|(?P<placed>[\d-]+)$"),
    (_ask("checkout-api/meal_orders", "SELECT cents, from_day FROM prices WHERE box = '{box}' AND portions = 4"), r"^\d+\|"),
    ("cat %s/%s" % (_CO, _ORDERS), r"portions == 4")] + _by(_CO, _ORDERS, TABLE, "price") + [
    ("cat %s/docs/meal_packing.md" % _CO, r"## Putting the stock right"),
    (_ask("checkout-api/meal_packing", "SELECT o.id, o.box, o.day FROM orders o JOIN recipe r ON r.box = o.box AND r.portions = 4 "
          "WHERE o.portions = 2 AND o.state = 'ok' AND o.day < '{placed}' AND o.day >= r.from_day ORDER BY o.day DESC, o.id "
          "LIMIT 1"), r"^(?P<fam>ML-\d+)\|(?P<famboxx>\w+)\|(?P<famday>[\d-]+)"),
    (_ask("checkout-api/meal_packing", "SELECT sku, packs FROM picks WHERE order_id = '{fam}' ORDER BY sku"), r"^(?P<sku>I-\d+)\|"),
    (_ask("checkout-api/meal_packing", "SELECT portions, sku, packs, from_day FROM recipe WHERE box = '{famboxx}' ORDER BY "
          "portions, sku"), r"^4\|I-"),
    ("../bin/logs meal-packing --grep 'order={fam} sku={sku} ' --limit 100", r"scanned order=ML-\d+ sku=(?P<seen>I-\d+) "),
    (_ask("checkout-api/meal_packing", "SELECT why, packs FROM moves WHERE ref = '{fam}' AND sku = '{seen}'"), r"^pick\|-"),
    ("cat %s/%s" % (_CO, _PICK), r"FROM recipe")] + _by(_CO, _PICK, PACKING, "pick") + [
    ("cat docs/meal_shares.md", r"## Putting a share right"),
    ("../bin/logs meal-shares --grep 'recipe came' --limit 200", r"recipe came box=(?P<changed>\w+) portions=2 sku=\S+ packs=\d+ "
     r"from=\S+ until=(?P<ended>[\d-]+)"),
    (_ask("settlement-worker/meal_shares", "SELECT sku, from_day, until_day FROM recipe WHERE box = '{changed}' ORDER BY sku"),
     r"^I-\d+\|"),
    ("cat %s" % _INTAKE, r"OR IGNORE")] + _by(".", _INTAKE, RESENT, "resent") + [
    ("cat docs/meal_credits.md", r"## Putting a credit right"),
    (_ask("settlement-worker/meal_credits", "SELECT m.order_id, m.name, c.cents FROM misses m JOIN credits c ON c.order_id = "
          "m.order_id AND c.name = m.name WHERE m.box = 'omelette' LIMIT 1"), r"^(?P<org>ML-\d+)\|"),
    (_ask("settlement-worker/meal_credits", "SELECT sku, name, shelf_cents FROM products WHERE name IN (SELECT name FROM "
          "products GROUP BY name HAVING COUNT(*) > 1) ORDER BY name, sku"), r"^I-\d+\|eggs\|"),
    ("cat %s" % _CREDIT, r"WHERE name")] + _by(".", _CREDIT, NAMES, "name") + [
    ("cat %s/docs/meal_books.md" % _LS, r"## Putting an entry right"),
    (_ask("ledger-service/meal_books", "SELECT i.ref FROM incoming i LEFT JOIN entries e USING (ref) WHERE i.kind = "
          "'withdrawn' AND e.id IS NULL LIMIT 1"), r"^(?P<ref>SH-\d+)"),
    ("../bin/logs meal-books --grep '{ref} ' --limit 20", r"kind=withdrawn"),
    ("cat %s/%s" % (_LS, _BOOK), r"BOOKED = ")] + _by(_LS, _BOOK, OLD_SYSTEM, "kinds") + [
    ("../bin/tkt show {cast}", r"forecast"),
    ("cat %s/%s" % (_LS, _FORECAST), r"JOIN recipe"),
    ("cat %s/docs/meal_cards.md" % _CO, r"of whichever size"),
    ("../bin/deploys history meal-packing", r"1\.1\.0"),
    ("../bin/deploys history meal-books", r"1\.1\.0"),
]

# sku: (name, supplier, what we pay a pack, what the shelf asks, allergen, shelf place). No supplier: bought outright.
PRODUCTS = {
    "I-101": ("rice", "meelmolen", 90, 149, "none", "B2"), "I-102": ("coconut milk", "meelmolen", 80, 139, "none", "B4"),
    "I-103": ("curry paste", "kruidentuin", 120, 219, "mustard", "B5"), "I-104": ("chickpeas", "akkerhof", 60, 99, "none", "B6"),
    "I-105": ("spinach", "akkerhof", 110, 189, "none", "A1"), "I-106": ("lasagne sheets", "meelmolen", 85, 149, "gluten", "B1"),
    "I-107": ("tomatoes", "akkerhof", 95, 169, "none", "A2"), "I-108": ("minced beef", "veehoeve", 310, 499, "none", "C1"),
    "I-109": ("mozzarella", "de-weide", 90, 159, "milk", "D1"), "I-110": ("onions", "akkerhof", 40, 79, "none", "A3"),
    "I-111": ("tortillas", "meelmolen", 100, 179, "gluten", "B7"), "I-112": ("kidney beans", "akkerhof", 55, 99, "none", "B8"),
    "I-113": ("cheddar", "de-weide", 150, 249, "milk", "D2"), "I-114": ("avocado", "akkerhof", 70, 129, "none", "A4"),
    "I-115": ("mussels", "visafslag", 340, 549, "molluscs", "C2"), "I-116": ("peppers", "akkerhof", 90, 159, "none", "A5"),
    "I-117": ("peas", "akkerhof", 65, 119, "none", "A6"), "I-118": ("saffron", "kruidentuin", 190, 329, "none", "B9"),
    "I-119": ("risotto rice", "meelmolen", 120, 199, "none", "B3"), "I-120": ("parmesan", "de-weide", 180, 299, "milk", "D3"),
    "I-121": ("mushrooms", "paddenhof", 100, 179, "none", "A7"), "I-122": ("stock", "kruidentuin", 35, 69, "celery", "B10"),
    "I-123": ("noodles", "meelmolen", 75, 129, "gluten", "B11"), "I-124": ("eggs", "de-weide", 160, 269, "egg", "D4"),
    "I-125": ("spring onion", "akkerhof", 45, 89, "none", "A8"), "I-126": ("pasta", "meelmolen", 70, 119, "gluten", "B12"),
    "I-127": ("basil", "kruidentuin", 80, 149, "none", "A9"), "I-128": ("pine nuts", "meelmolen", 210, 349, "nuts", "B13"),
    "I-129": ("potatoes", "akkerhof", 85, 149, "none", "A10"), "I-130": ("carrots", "akkerhof", 50, 99, "none", "A11"),
    "I-141": ("stewing beef", "veehoeve", 420, 679, "none", "C3"), "I-142": ("lentils", "akkerhof", 70, 129, "none", "B14"),
    "I-143": ("celery", "akkerhof", 55, 99, "celery", "A12"), "I-144": ("bread", "bakkerij-mols", 95, 169, "gluten", "E1"),
    "I-145": ("chicken", "veehoeve", 330, 529, "none", "C4"), "I-146": ("soy sauce", "meelmolen", 60, 119, "soy", "B15"),
    "I-147": ("feta", "de-weide", 130, 229, "milk", "D5"),
    "I-151": ("eggs", "", 260, 429, "egg", "F1"), "I-152": ("tomatoes", "", 160, 279, "none", "F2"),
    "I-153": ("feta", "", 210, 359, "milk", "F3"), "I-154": ("quinoa", "", 170, 289, "none", "F4"),
    "I-155": ("garden herbs", "", 90, 159, "none", "F5"),
    "I-161": ("hard cheese", "grana-hoeve", 160, 299, "milk", "D6"), "I-162": ("free range eggs", "kip-en-vrij", 190, 319, "egg", "D7"),
}
TWO = {
    "curry": {"I-101": 1, "I-102": 1, "I-103": 1, "I-104": 1, "I-105": 1},
    "lasagne": {"I-106": 1, "I-107": 2, "I-108": 1, "I-109": 1, "I-110": 1},
    "tacos": {"I-107": 1, "I-111": 1, "I-112": 1, "I-113": 1, "I-114": 2},
    "paella": {"I-101": 2, "I-115": 1, "I-116": 1, "I-117": 1, "I-118": 1},
    "risotto": {"I-110": 1, "I-119": 1, "I-120": 1, "I-121": 1, "I-122": 1},
    "ramen": {"I-121": 1, "I-122": 1, "I-123": 1, "I-124": 1, "I-125": 1},
    "pesto": {"I-107": 1, "I-120": 1, "I-126": 1, "I-127": 2, "I-128": 1},
    "stew": {"I-110": 1, "I-122": 1, "I-129": 1, "I-130": 1, "I-141": 1},
    "soup": {"I-122": 1, "I-130": 1, "I-142": 1, "I-143": 1, "I-144": 1},
    "wok": {"I-110": 1, "I-116": 1, "I-123": 1, "I-145": 1, "I-146": 1},
    "greenbowl": {"I-105": 1, "I-114": 1, "I-152": 1, "I-153": 1, "I-154": 1},
    "omelette": {"I-121": 1, "I-151": 1, "I-153": 1, "I-155": 1},
}
FOUR = {
    "curry": {"I-101": 2, "I-102": 2, "I-103": 1, "I-104": 2, "I-105": 2},
    "lasagne": {"I-106": 2, "I-107": 3, "I-108": 2, "I-109": 2, "I-110": 1},
    "tacos": {"I-107": 2, "I-111": 2, "I-112": 2, "I-113": 1, "I-114": 3},
    "paella": {"I-101": 3, "I-115": 2, "I-116": 2, "I-117": 2, "I-118": 1},
}
# (box, sku, packs before, the sku from the change on, packs from then on)
CHANGES = (("risotto", "I-120", 1, "I-161", 1), ("ramen", "I-124", 1, "I-162", 1), ("pesto", "I-127", 2, "I-127", 1))
WEIGHT = {"curry": 9, "lasagne": 9, "tacos": 8, "paella": 6, "risotto": 8, "ramen": 7, "pesto": 7, "stew": 8, "soup": 7,
          "wok": 7, "greenbowl": 6, "omelette": 6}
CHEAPER_FOUR = {"stew": 2445, "soup": 1445, "wok": 2195}
DEARER_TWO = {"stew": 1545}

FIRST_DAY, FIRST_DELIVERY = -60, -17
FAULTS = ("price", "portions", "recipe", "name", "kinds")
FAMILY_DAY, CHANGE_DAY, WITHDRAW_DAY, ORGANIC_DAY, PRICE_DAY, SHELF_DAY, LINES_DAY = -10, -9, -8, -7, -6, -7, -4
COUNTED = ("I-103", "I-112")
PER_DAY = (58, 66)
HOUR = 3600 * 1000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def plural(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def us(name):
    return name.replace(" ", "_")


class World:
    """What happened, and beside it what should have."""

    def __init__(self, s):
        self.s = s
        self.orders_db = s.store(CO, "meal_orders")
        self.pack_db = s.store(CO, "meal_packing")
        self.cards_db = s.store(CO, "meal_cards")
        self.share_db = s.store(SW, "meal_shares")
        self.credit_db = s.store(SW, "meal_credits")
        self.books_db = s.store(LS, "meal_books")
        self.cast_db = s.store(LS, "meal_forecast")
        self.orders, self.lines, self.moves, self.picks, self.right = {}, [], [], {}, {}
        self.scans, self.misses, self.shares, self.entries, self.credits = {}, [], [], [], []
        self.hand_credit, self.hand_back, self.dropped = set(), {}, []
        self.tags = {}
        self.counted = {}

    def log(self, job, host, ms, component, message, *tags, level="INFO"):
        # the log lines of a fault have a tag of their own, as a proof needs a record and a line
        tags = tuple(tag + "-line" if tag in FAULTS else tag for tag in tags)
        self.s.log(job, host, ms, level, component, message, *tags)

    # -- the menu --

    def menu(self):
        s, start = self.s, self.s.day(FIRST_DAY)
        for sku, (name, supplier, cost, shelf, allergen, place) in PRODUCTS.items():
            self.pack_db.execute("INSERT INTO products VALUES (?, ?)", (sku, name))
            self.pack_db.execute("INSERT INTO shelves VALUES (?, ?)", (sku, place))
            self.cards_db.execute("INSERT INTO products VALUES (?, ?, ?)", (sku, name, allergen))
            self.share_db.execute("INSERT INTO products VALUES (?, ?, ?, ?)", (sku, name, supplier, cost))
            self.credit_db.execute("INSERT INTO products VALUES (?, ?, ?)", (sku, name, shelf))
        new = {}
        for box, sku, before, after, packs in CHANGES:
            new[box] = (sku, after, packs)
        # (box, portions, sku, packs, from, until, when it was sent)
        for box, lines in TWO.items():
            for sku, packs in lines.items():
                self.lines.append([box, 2, sku, packs, start, None, None])
        for box, lines in FOUR.items():
            for sku, packs in lines.items():
                self.lines.append([box, 4, sku, packs, s.day(FAMILY_DAY), None, s.at(FAMILY_DAY - 2, "14:10")])
        sent = s.at(CHANGE_DAY - 1, "15:00")
        for box, sku, before, after, packs in CHANGES:
            old = next(line for line in self.lines if line[:3] == [box, 2, sku])
            old[5], old[6] = s.day(CHANGE_DAY), sent
            self.lines.append([box, 2, after, packs, s.day(CHANGE_DAY), None, sent + 40])
        for number, line in enumerate(self.lines):
            box, portions, sku, packs, begin, until, when = line
            if when is None:
                if number < len(self.lines):
                    self._line(line, None, start_only=True)
                continue
            self._line(line, when + 1000 * (number % 50))

    def _line(self, line, ms, start_only=False):
        """A line of the menu as each module takes it. The share copy keeps a line as it first came."""
        box, portions, sku, packs, begin, until, _ = line
        key = (box, portions, sku, begin)
        for db in (self.pack_db, self.cards_db, self.credit_db, self.cast_db):
            db.execute("INSERT INTO recipe VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (box, portions, sku, from_day) DO UPDATE SET "
                       "packs = excluded.packs, until_day = COALESCE(excluded.until_day, until_day)",
                       (box, portions, sku, packs, begin, until))
        # the shares have the line as it first came, without an end
        self.share_db.execute("INSERT OR IGNORE INTO recipe VALUES (?, ?, ?, ?, ?, NULL)", (box, portions, sku, packs, begin))
        if ms is None:
            return
        text = "recipe came box=%s portions=%d sku=%s packs=%d from=%s until=%s" % (box, portions, sku, packs, begin,
                                                                                   until or "-")
        self.log("meal-packing", "mp-1", ms, "intake", text)
        ignored = until is not None
        tags = ["recipe"] if ignored else []
        self.log("meal-shares", "ms-1", ms + 300, "intake", text, *tags)

    def lines_of(self, box, portions, day):
        """What a box of that size takes on a day, as it should."""
        iso = self.s.day(day)
        rows = [x for x in self.lines if x[0] == box and x[4] <= iso and (x[5] is None or x[5] > iso)]
        if day < FAMILY_DAY:
            rows = [x for x in rows if x[1] == 2]
        own = [x for x in rows if x[1] == portions]
        lines, times = (own, 1) if own else ([x for x in rows if x[1] == 2], portions // 2)
        found = {}
        for x in lines:
            found[x[2]] = found.get(x[2], 0) + x[3] * times
        return found

    def every_line(self, box, portions, day, at=None):
        """What the released pick list and forecast take: every line of the box, of both sizes. at: only what had been sent by
        then."""
        iso = self.s.day(day)
        lines = self.lines if at is None else [
            x if x[5] is None or x[6] <= at else x[:5] + [None] + x[6:] for x in self.lines
            if x[5] is not None or x[6] is None or x[6] <= at]
        found = {}
        for x in lines:
            if x[0] == box and x[4] <= iso and (x[5] is None or x[5] > iso):
                found[x[2]] = found.get(x[2], 0) + x[3] * portions // 2
        return found

    def stale_lines(self, box, portions, day):
        """What the released share run takes: a line it has never ends."""
        iso = self.s.day(day)
        rows = [x for x in self.lines if x[0] == box and x[4] <= iso
                and (x[5] is not None or x[6] is None or x[6] <= self.s.at(day - 1, "21:00"))]
        own = [x for x in rows if x[1] == portions]
        lines, times = (own, 1) if own else ([x for x in rows if x[1] == 2], portions // 2)
        found = {}
        for x in lines:
            found[x[2]] = found.get(x[2], 0) + x[3] * times
        return found

    # -- the orders --

    def prices(self):
        s = self.s
        rows = [(box, 2, s.day(FIRST_DAY), cents, None) for box, cents in _TWO.items()]
        rows += [(box, 4, s.day(PRICE_DAY), cents, s.at(PRICE_DAY - 1, "16:00")) for box, cents in CHEAPER_FOUR.items()]
        rows += [(box, 2, s.day(PRICE_DAY), cents, s.at(PRICE_DAY - 1, "16:05")) for box, cents in DEARER_TWO.items()]
        self.price_rows = rows
        for box, portions, begin, cents, ms in rows:
            self.orders_db.execute("INSERT INTO prices VALUES (?, ?, ?, ?)", (box, portions, begin, cents))
            if ms:
                self.log("meal-orders", "mo-1", ms, "orders", "price set box=%s portions=%d from=%s cents=%d" % (
                    box, portions, begin, cents))

    def price(self, box, portions, day):
        iso = self.s.day(day)
        rows = sorted((begin, cents) for b, p, begin, cents, _ in self.price_rows if b == box and p == portions and begin <= iso)
        return rows[-1][1] if rows else _FOUR[box]

    def order(self):
        s, number = self.s, self.s.stream("order ids").between(31000, 35000)
        planned = []
        for day in range(FIRST_DELIVERY, 3):
            if weekday(day) == 6:
                continue
            r = s.stream("orders", day)
            boxes = [b for b, w in WEIGHT.items() if day >= ORGANIC_DAY or b not in ("greenbowl", "omelette") for _ in range(w)]
            for _ in range(r.between(*PER_DAY)):
                box, portions = r.pick(boxes), 4 if r.chance(0.4) else 2
                placed = day - r.between(1, 4)
                if box in ("greenbowl", "omelette"):
                    placed = max(placed, ORGANIC_DAY - 1)
                ms = s.at(placed, "07:00") + r.between(0, 12 * HOUR - 1000)
                if ms > s.end:
                    continue
                gone = None
                if r.chance(0.03):
                    gone = min(ms + r.between(60000, 6 * HOUR), s.at(day - 1, "19:30"), s.end)
                planned.append({"day": day, "box": box, "portions": portions, "placed": placed, "ms": ms, "gone": gone})
        for row in sorted(planned, key=lambda x: x["ms"]):
            number += 1
            row["id"] = "ML-%d" % number
            self.orders[row["id"]] = row
        for row in self.orders.values():
            ident, box, portions, placed = row["id"], row["box"], row["portions"], row["placed"]
            row["due"] = self.price(box, portions, placed)
            row["cents"] = _FOUR[box] if portions == 4 else self.price(box, 2, placed)
            state = "cancelled" if row["gone"] else "ok"
            row["state"] = state
            stamp = s.stamp(row["ms"])
            self.orders_db.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?)", (
                ident, box, portions, s.day(row["day"]), row["cents"], stamp, state))
            for db in (self.pack_db, self.share_db, self.cast_db):
                db.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", (ident, box, portions, s.day(row["day"]), state))
            tags = ["price"] if row["cents"] != row["due"] else []
            s.mark(ident, *tags)
            self.log("meal-orders", "mo-%d" % (1 + int(ident[3:]) % 2), row["ms"], "orders",
                     "order placed order=%s box=%s portions=%d day=%s cents=%d" % (ident, box, portions, s.day(row["day"]),
                                                                                   row["cents"]), *tags)
            if row["gone"]:
                self.log("meal-orders", "mo-%d" % (1 + int(ident[3:]) % 2), row["gone"], "orders", "order cancelled order=%s" % ident)

    def of_day(self, day):
        return [x for x in sorted(self.orders.values(), key=lambda x: x["id"]) if x["day"] == day and x["state"] == "ok"]

    # -- what is not there --

    def choose_misses(self):
        """The orders that miss an ingredient: {order: sku}. Some on purpose, so that there is something to tell."""
        r = self.s.stream("misses")
        found = {}

        def one(days, boxes, portions, skus):
            for day in days:
                if weekday(day) == 6:
                    continue
                rows = [x for x in self.of_day(day) if x["box"] in boxes and x["id"] not in found
                        and (portions is None or x["portions"] == portions) and x["cents"] == x["due"]]
                if rows:
                    row = r.pick(rows)
                    have = [k for k in skus if k in self.lines_of(row["box"], row["portions"], day)]
                    if have:
                        found[row["id"]] = r.pick(have)
                        yield row["id"]

        for ident in one(range(WITHDRAW_DAY, 0), ("stew", "soup", "wok"), 2, ("I-130", "I-110", "I-143", "I-129", "I-116")):
            pass
        for ident in one(range(ORGANIC_DAY, 0), ("omelette",), None, ("I-151", "I-153")):
            pass
        for ident in one(range(ORGANIC_DAY, 0), ("greenbowl",), 2, ("I-152",)):
            pass
        names = [PRODUCTS[k][0] for k in PRODUCTS]
        own = [k for k in sorted(PRODUCTS) if not PRODUCTS[k][1] and names.count(PRODUCTS[k][0]) == 1]
        has = {x["id"]: [k for k in own if k in self.lines_of(x["box"], x["portions"], -1)] for x in self.of_day(-1)
               if x["id"] not in found and x["cents"] == x["due"]}
        self.wait = r.pick(sorted(k for k in has if has[k]))
        found[self.wait] = r.pick(has[self.wait])
        self.early = next(one((-10, -11, -12), ("soup",), 2, ("I-142",)))
        for day in range(FIRST_DELIVERY, 1):
            for row in self.of_day(day):
                if row["id"] not in found and row["box"] not in ("greenbowl", "omelette") and r.chance(0.012):
                    found[row["id"]] = r.pick(sorted(self.lines_of(row["box"], row["portions"], day)))
        self.miss_of = found

    # -- the hall, the shares and the accounts, a day at a time --

    def move(self, sku, ms, packs, why, ref, *tags):
        ident = "MV-%d" % (len(self.moves) + 1)
        stamp = self.s.stamp(ms)
        self.pack_db.execute("INSERT INTO moves VALUES (?, ?, ?, ?, ?, ?)", (ident, sku, stamp, packs, why, ref))
        self.moves.append((ident, sku, ms, packs, why, ref))
        self.s.mark(ident, *tags)
        return ident

    def deliveries(self, day):
        """Monday and Thursday at five: what the orders until the next delivery need, and a few more."""
        ahead = 4 if weekday(day) == 0 else 5
        need = {}
        for later in range(day, day + ahead):
            for row in self.of_day(later):
                for sku, packs in self.lines_of(row["box"], row["portions"], later).items():
                    need[sku] = need.get(sku, 0) + packs
        r = self.s.stream("delivery", day)
        for sku in sorted(need):
            ms = self.s.at(day, "05:00") + r.between(0, 1800000)
            spare = 130 if day == FIRST_DELIVERY else 0
            packs, ref = need[sku] + spare + r.between(6, 14), "DL-%d-%s" % (100 + day, sku[2:])
            self.move(sku, ms, packs, "delivery", ref)
            self.log("meal-packing", "mp-1", ms, "intake", "delivery taken sku=%s packs=%d ref=%s" % (sku, packs, ref))

    def plan(self, day):
        """The evening before: the pick list, the shares and, at night, what of them is booked."""
        s = self.s
        r = s.stream("plan", day)
        ms = s.at(day - 1, "20:00") + r.between(500, 3000)
        for row in self.of_day(day):
            wrong = self.every_line(row["box"], row["portions"], day)
            right = self.lines_of(row["box"], row["portions"], day)
            self.right[row["id"]] = right
            affected = wrong != right
            shelved = ms >= s.at(SHELF_DAY, "10:15")
            for sku, packs in sorted(wrong.items(), key=lambda x: (PRODUCTS[x[0]][5] if shelved else "", x[0])):
                ms += r.between(2, 20)
                bad = packs != right.get(sku, 0)
                tags = ["portions"] if bad else []
                before = ms < s.at(SHELF_DAY, "10:15")
                tags += (["shelf-before"] if bad and before else []) + (
                    ["shelf-after"] if not affected and not before else [])
                self.pack_db.execute("INSERT INTO picks VALUES (?, ?, ?, ?)", (row["id"], sku, packs, s.day(day)))
                key = "%s %s" % (row["id"], sku)
                self.picks[(row["id"], sku)] = (packs, day, ms)
                s.mark(key, *tags)
                self.move(sku, ms, -packs, "pick", row["id"], *tags)
                self.log("meal-packing", "mp-1", ms, "pick", "planned order=%s sku=%s packs=%d" % (row["id"], sku, packs), *tags)
        self.share_run(day)

    def share_run(self, day):
        s = self.s
        r = s.stream("shares", day)
        ms = s.at(day - 1, "21:00") + r.between(500, 3000)
        for row in self.of_day(day):
            wrong = self.stale_lines(row["box"], row["portions"], day)
            right = self.lines_of(row["box"], row["portions"], day)
            for sku, packs in sorted(wrong.items()):
                name, supplier, cost = PRODUCTS[sku][:3]
                if not supplier:
                    continue
                ms += r.between(2, 20)
                tags = ["recipe"] if packs != right.get(sku, 0) else []
                self.share(row["id"], sku, supplier, packs * cost, "share", day - 1, ms, tags, right.get(sku, 0) * cost)

    def share(self, order, sku, supplier, cents, kind, day, ms, tags, due, corrects=None):
        ident = "SH-%d" % (len(self.shares) + 1)
        row = {"id": ident, "order": order, "sku": sku, "supplier": supplier, "cents": cents, "kind": kind, "day": day,
               "ms": ms, "due": due, "tags": tags}
        self.shares.append(row)
        self.share_db.execute("INSERT INTO shares VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            ident, order, sku, supplier, cents, kind, self.s.day(day), corrects))
        if kind == "withdrawn" and ms < self.s.at(0, "03:00"):
            tags = tags + ["kinds"]
        self.s.mark(ident, *(tags + self.side(ms, tags)))
        text = "share made share=%s order=%s sku=%s supplier=%s cents=%d" % (ident, order, sku, supplier, cents) \
            if kind == "share" else "share withdrawn share=%s order=%s sku=%s cents=%d" % (ident, order, sku, cents)
        self.log("meal-shares", "ms-1", ms, "share", text, *(tags + self.side(ms, tags)))
        self.take(ident, order, sku, supplier, cents, kind, day, ms + 900, [t for t in tags if t != "kinds"])
        return ident

    def side(self, ms, tags):
        """What a share record or line made before or after the statements got lines clears that suspicion with."""
        before = ms < self.s.at(LINES_DAY, "05:40")
        wrong = any(tag in FAULTS for tag in tags)
        return ["lines-before"] if wrong and before else ["lines-after"] if not wrong and not before else []

    def take(self, ref, order, sku, supplier, cents, kind, day, ms, tags):
        self.books_db.execute("INSERT INTO incoming VALUES (?, ?, ?, ?, ?, ?, ?)", (
            ref, order, sku, supplier, cents, kind, self.s.day(day)))
        # a row the night job leaves alone is wrong from the run that should have booked it
        if kind == "withdrawn" and ms < self.s.at(0, "03:00"):
            tags = tags + ["kinds"]
        tags = tags + self.side(ms, tags)
        self.pending.append({"ref": ref, "order": order, "sku": sku, "supplier": supplier, "cents": cents, "kind": kind,
                             "ms": ms, "tags": tags})
        self.log("meal-books", "mb-1", ms, "book", "share taken ref=%s order=%s supplier=%s kind=%s cents=%d" % (
            ref, order or "-", supplier, kind, cents), *tags)

    def morning(self, day):
        """The hall picks the boxes of the day; what is not there is reported, and taken back from the supplier."""
        s = self.s
        r = s.stream("morning", day)
        ms = s.at(day, "06:00") + r.between(0, 600000)
        for row in self.of_day(day):
            ident, right = row["id"], self.right[row["id"]]
            planned = {sku: packs for (order, sku), (packs, d, _) in self.picks.items() if order == ident}
            affected = planned != right
            knows = r.chance(0.7)
            gone = self.miss_of.get(ident)
            shelved = ms >= s.at(SHELF_DAY, "10:15")
            for sku in sorted(planned, key=lambda x: (PRODUCTS[x][5] if shelved else "", x)):
                if sku == gone:
                    continue
                packs = right.get(sku, 0) if affected and knows else planned[sku]
                if not packs:
                    continue
                ms += r.between(3000, 20000)
                self.scans[(ident, sku)] = packs
                extra = packs > right.get(sku, 0)
                tags = ["portions"] if extra else []
                before = ms < s.at(SHELF_DAY, "10:15")
                tags += ["shelf-before"] if extra and before else []
                self.log("meal-packing", "mp-1", ms, "scan", "scanned order=%s sku=%s packs=%d" % (ident, sku, packs), *tags)
            row["full"] = affected and not knows
            if gone:
                self.not_there(row, gone, planned[gone], ms + 4000)

    def not_there(self, row, sku, planned, ms):
        s, day, ident = self.s, row["day"], row["id"]
        r = s.stream("missing", ident)
        name, supplier = PRODUCTS[sku][:2]
        self.pack_db.execute("INSERT INTO missing VALUES (?, ?, ?, ?)", (ident, sku, name, s.day(day)))
        self.move(sku, ms, planned, "missing", ident)
        self.log("meal-packing", "mp-1", ms, "pick", "missing order=%s sku=%s" % (ident, sku))
        sent = sku if r.chance(0.5) else None
        packs = self.right[ident][sku]
        self.credit_db.execute("INSERT INTO misses VALUES (?, ?, ?, ?, ?, ?, ?)", (
            ident, name, sent, packs, row["box"], row["portions"], s.day(day)))
        self.misses.append({"order": ident, "sku": sku, "name": name, "packs": packs, "day": day, "row": row, "ms": ms})
        self.log("meal-credits", "mr-1", ms + 500, "intake", "miss taken order=%s box=%s name=%s sku=%s packs=%d" % (
            ident, row["box"], us(name), sent or "-", packs))
        if day >= WITHDRAW_DAY:
            mine = [x for x in self.shares if x["order"] == ident and x["sku"] == sku and x["kind"] == "share"]
            if mine:
                cents = -sum(x["cents"] for x in mine)
                self.share(ident, sku, mine[0]["supplier"], cents, "withdrawn", day, ms + 900, [], cents, mine[0]["id"])

    def book(self, day):
        """The night's booking: what came in before three."""
        s = self.s
        r = s.stream("books", day)
        ms = s.at(day, "03:00") + r.between(500, 3000)
        come = [x for x in self.pending if x["ms"] < s.at(day, "03:00")]
        self.pending = [x for x in self.pending if x["ms"] >= s.at(day, "03:00")]
        for row in sorted(come, key=lambda x: (len(x["ref"]), x["ref"])):
            if row["kind"] == "quote":
                continue
            if row["kind"] == "withdrawn":
                self.dropped.append({"ref": row["ref"], "supplier": row["supplier"], "sku": row["sku"], "day": day})
                continue
            ms += r.between(2, 20)
            cents = -row["cents"] if row["kind"] == "old" else row["cents"]
            ident = "JE-%d" % (len(self.entries) + 1)
            tags = list(row["tags"])
            early = ms < s.at(LINES_DAY, "05:40")
            wrong = any(tag in FAULTS for tag in tags)
            tags = [t for t in tags if not t.startswith("lines-")]
            tags += ["lines-before"] if wrong and early else ["lines-after"] if not wrong and not early else []
            self.books_db.execute("INSERT INTO entries VALUES (?, ?, ?, ?, 'booked', ?, NULL)", (
                ident, row["supplier"], row["ref"], cents, s.day(day)))
            s.mark(ident, *tags)
            self.entries.append({"id": ident, "supplier": row["supplier"], "ref": row["ref"], "cents": cents, "day": day,
                                 "sku": row["sku"], "order": row["order"], "tags": tags, "kind": row["kind"]})
            self.log("meal-books", "mb-1", ms, "book", "entry booked entry=%s ref=%s supplier=%s cents=%d" % (
                ident, row["ref"], row["supplier"], cents), *tags)

    def old_system(self, day):
        r = self.s.stream("old system", day)
        for n in range(r.between(3, 7)):
            ref = "OP-%d" % (7000 + 10 * (day - FIRST_DELIVERY) + n)
            ms = self.s.at(day, "12:00") + 1000 * r.between(0, 3600)
            self.take(ref, "", "", r.pick(("akkerhof", "de-weide", "meelmolen", "veehoeve")), -50 * r.between(20, 300), "old",
                      day, ms, [])
        if r.chance(0.6):
            self.take("OQ-%d" % (100 + day - FIRST_DELIVERY), "", "", r.pick(("akkerhof", "de-weide", "meelmolen")),
                      -50 * r.between(20, 300), "quote", day, self.s.at(day, "13:00") + 1000 * r.between(0, 3600), [])

    def statement(self, monday):
        s = self.s
        r = s.stream("statement", monday)
        ms = s.at(monday, "07:00") + r.between(300, 3000)
        sums = {}
        for e in self.entries:
            if monday - 7 <= e["day"] < monday:
                sums.setdefault(e["supplier"], []).append(e)
        for supplier in sorted(sums):
            rows = sums[supplier]
            ident = "ST-%s-%s" % (supplier, s.day(monday - 7).replace("-", ""))
            total = sum(e["cents"] for e in rows)
            self.books_db.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (
                ident, supplier, s.day(monday - 7), total, s.day(monday)))
            if monday >= LINES_DAY:
                by = {}
                for e in rows:
                    by[e["sku"]] = by.get(e["sku"], 0) + e["cents"]
                self.books_db.executemany("INSERT INTO statement_lines VALUES (?, ?, ?)",
                                          [(ident, sku, cents) for sku, cents in sorted(by.items())])
            tags = [t for t in ("recipe",) if any(t in e["tags"] for e in rows)]
            gone = {x["sku"] for x in self.dropped if x["supplier"] == supplier and monday - 7 <= x["day"] < monday}
            if gone:
                tags.append("kinds")
            if monday >= LINES_DAY:
                for sku in sorted(by):
                    wrong = ["kinds"] if sku in gone else []
                    if any(e["sku"] == sku and "recipe" in e["tags"] for e in rows):
                        wrong.append("recipe")
                    if wrong:
                        s.mark("%s %s" % (ident, sku), *wrong)
            tags += self.side(ms, tags) if tags else []
            extra = ["kinds-statement"] if "kinds" in tags else []
            s.mark(ident, *(tags + extra))
            ms += r.between(5, 60)
            self.log("meal-books", "mb-1", ms, "statement", "statement sent statement=%s cents=%d" % (ident, total),
                     *(tags + [tag + "-line" for tag in extra]))

    def count(self):
        """Monday afternoon: somebody counts two shelves."""
        s = self.s
        r = s.stream("count")
        ms = s.at(-4, "14:00") + r.between(0, 600000)
        for sku in COUNTED:
            level = sum(m[3] for m in self.moves if m[1] == sku and m[2] < ms)
            there = sum(m[3] for m in self.moves if m[1] == sku and m[2] < ms and m[4] == "delivery") - sum(
                packs for (order, k), packs in self.scans.items() if k == sku and self.orders[order]["day"] <= -4)
            ms += 90000
            self.counted[sku] = ms
            self.move(sku, ms, there - level, "count", "count")
            self.log("meal-packing", "mp-1", ms, "pick", "shelf counted sku=%s packs=%d difference=%d" % (sku, there, there - level))

    # -- money back --

    def cents_by_name(self, name, packs):
        sku = min(k for k, v in PRODUCTS.items() if v[0] == name)
        return PRODUCTS[sku][3] * packs

    def add_credit(self, miss, cents, day, state, who="run", tags=()):
        ident = "MC-%d" % (len(self.credits) + 1)
        self.credits.append({"id": ident, "miss": miss, "cents": cents, "day": day, "state": state, "who": who})
        self.s.mark(ident, *tags)
        return ident

    def credit_day(self, day):
        s = self.s
        r = s.stream("credits", day)
        if weekday(day) == 0:
            ms = s.at(day, "06:00") + r.between(300, 3000)
            open_ = [c for c in self.credits if c["state"] == "open" and c["day"] < day]
            for c in open_:
                c["state"] = "paid"
            self.log("meal-credits", "mr-1", ms, "credit", "credits paid day=%s rows=%d" % (s.day(day), len(open_)))
        ms = s.at(day, "11:00") + r.between(300, 3000)
        done = {(c["miss"]["order"], c["miss"]["name"]) for c in self.credits}
        for miss in sorted((m for m in self.misses if m["day"] <= day and (m["order"], m["name"]) not in done),
                           key=lambda m: (m["day"], m["order"], m["name"])):
            cents = self.cents_by_name(miss["name"], miss["packs"])
            due = PRODUCTS[miss["sku"]][3] * miss["packs"]
            tags = ["name"] if cents != due else []
            ms += r.between(5, 60)
            if tags:
                s.mark("%s %s" % (miss["order"], miss["name"]), *tags)
            ident = self.add_credit(miss, cents, day, "open", tags=tags)
            self.log("meal-credits", "mr-1", ms, "credit", "credit made credit=%s order=%s name=%s cents=%d" % (
                ident, miss["order"], us(miss["name"]), cents), *tags)

    # -- the forecast and the cards --

    def forecast(self):
        s = self.s
        for first in range(FIRST_DELIVERY, 1):
            r = s.stream("forecast", first)
            ms = s.at(first - 1, "23:00") + r.between(500, 3000)
            for on in range(first, first + 3):
                sums = {}
                for row in self.orders.values():
                    if row["day"] == on and row["ms"] < ms and not (row["gone"] and row["gone"] < ms):
                        for sku, packs in self.every_line(row["box"], row["portions"], on, ms).items():
                            sums[sku] = sums.get(sku, 0) + packs
                self.cast_db.execute("DELETE FROM forecast WHERE day = ?", (s.day(on),))
                self.cast_db.executemany("INSERT INTO forecast VALUES (?, ?, ?)", [
                    (s.day(on), sku, packs) for sku, packs in sorted(sums.items())])
                for sku, packs in sorted(sums.items()):
                    ms += r.between(1, 5)
                    self.log("meal-forecast", "mf-1", ms, "forecast", "forecast made day=%s sku=%s packs=%d" % (s.day(on), sku, packs))
            # the orders of the forecast itself are the ones it had when it ran

    def cards(self):
        s = self.s
        for day in range(-13, 1):
            r = s.stream("cards", day)
            ms = s.at(day, "00:30") + r.between(500, 3000)
            iso = s.day(day)
            found = sorted({(x[0], x[2]) for x in self.lines if x[4] <= iso and (x[5] is None or x[5] > iso)
                            and (x[5] is not None or x[6] is None or x[6] < ms)})
            for box in sorted({box for box, _ in found}):
                ms += r.between(3, 30)
                self.log("meal-cards", "ma-1", ms, "cards", "card written box=%s day=%s lines=%d" % (
                    box, iso, sum(b == box for b, _ in found)))
            if day == 0:
                self.cards_db.execute("DELETE FROM cards")
                self.cards_db.executemany("INSERT INTO cards VALUES (?, ?, ?)", [(box, sku, PRODUCTS[sku][4]) for box, sku in found])

    # -- what was put right by hand --

    def by_hand(self):
        s, r = self.s, self.s.stream("by hand")
        dear = [x for x in sorted(self.orders.values(), key=lambda x: x["id"]) if x["cents"] > x["due"] and x["state"] == "ok"
                and x["placed"] <= -3 and x["id"] not in self.miss_of]
        self.adjustments = []
        for n, row in enumerate(dear[1::3][:3]):
            ident = "MB-%d" % (401 + n)
            cents = row["cents"] - row["due"]
            self.adjustments.append((ident, row["id"], cents))
            self.hand_back[row["id"]] = cents
            self.orders_db.execute("INSERT INTO adjustments VALUES (?, ?, ?, 'Sanne de Wit', ?)", (ident, row["id"], cents, s.day(-2)))
            s.mark(ident, "price")
        short = [c for c in self.credits if PRODUCTS[c["miss"]["sku"]][3] * c["miss"]["packs"] > c["cents"]
                 and c["miss"]["day"] <= -3]
        self.hand_credits = []
        for c in short[1::3][:2]:
            miss = c["miss"]
            due = PRODUCTS[miss["sku"]][3] * miss["packs"]
            ident = self.add_credit(miss, due - c["cents"], -2, "open", "Sanne de Wit", ("name",))
            self.hand_credit.add(miss["order"])
            self.hand_credits.append(ident)

    def write_credits(self):
        for c in self.credits:
            self.credit_db.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?, ?, ?)", (
                c["id"], c["miss"]["order"], c["miss"]["name"], c["cents"], c["state"], self.s.day(c["day"]), c["who"]))


def happen(s):
    w = World(s)
    w.pending = []
    w.menu()
    w.prices()
    w.order()
    w.choose_misses()
    for day in range(FIRST_DELIVERY, 1):
        r = s.stream("day", day)
        if weekday(day) in (0, 3) or day == FIRST_DELIVERY:
            w.deliveries(day)
        if weekday(day) != 6:
            w.plan(day)
        w.book(day)
        if weekday(day) == 0 and day > FIRST_DELIVERY + 3:
            w.statement(day)
        if weekday(day) != 6:
            w.morning(day)
        if day < 0:
            w.credit_day(day)
            if weekday(day) != 6:
                w.old_system(day)
        if day == -4:
            w.count()
        del r
    w.forecast()
    w.cards()
    w.by_hand()
    w.write_credits()
    for conn in (w.orders_db, w.pack_db, w.cards_db, w.share_db, w.credit_db, w.books_db, w.cast_db):
        conn.commit()
    return w


def stale_rows(w):
    """The lines of the share copy that should have ended."""
    for box, portions, sku, packs, begin, until, _ in w.lines:
        if until:
            w.s.mark("%s %d %s %s" % (box, portions, sku, begin), "recipe")


def sheets(w):
    """What the pickers took of the orders whose list was wrong, as the log lines have it."""
    s = w.s
    affected = sorted({order for (order, sku), (packs, _, _) in w.picks.items() if packs != w.right[order].get(sku, 0)})
    rows = ["%s,%s,%d" % (order, sku, packs) for (order, sku), packs in sorted(w.scans.items()) if order in set(affected)]
    s.sheet("scans", "order,sku,packs\n" + "".join(row + "\n" for row in rows))


def background(s):
    hosts = (("mo-1", "meal-orders"), ("mo-2", "meal-orders"), ("mp-1", "meal-packing"), ("ms-1", "meal-shares"),
             ("mr-1", "meal-credits"), ("mb-1", "meal-books"), ("mf-1", "meal-forecast"), ("ma-1", "meal-cards"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 9):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(4, 10)):
            s.log("meal-packing", "mp-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "intake",
                  "handheld lost signal seconds=%d" % r.between(5, 90))
        for _ in range(r.between(2, 7)):
            s.log("meal-books", "mb-1", s.at(day, "04:00") + r.between(0, 40000000), "WARN", "book",
                  "feed is slow, asked again seconds=%d" % r.between(5, 60))


def behind(w, ident):
    """The faults an order has in its history, from what was booked for it."""
    row, found = w.orders[ident], set()
    if row["state"] == "ok" and row["cents"] > row["due"]:
        found.add("price")
    if any(order == ident and packs != w.right[order].get(sku, 0) for (order, sku), (packs, _, _) in w.picks.items()):
        found.add("portions")
    if any(x["order"] == ident and x["kind"] == "share" and x["cents"] != x["due"] for x in w.shares):
        found.add("recipe")
    if any(c["who"] == "run" and c["miss"]["order"] == ident and c["cents"] < PRODUCTS[c["miss"]["sku"]][3] * c["miss"]["packs"]
           for c in w.credits):
        found.add("name")
    if any(x["order"] == ident and x["kind"] == "withdrawn" for x in w.shares):
        found.add("kinds")
    return found


def complaints(w):
    """The numbered list of HB-2810: [(text, fault or None)], each from the records and with one thing behind it at most."""
    s, used = w.s, set()
    orders = sorted(w.orders.values(), key=lambda x: x["id"])
    missed = {m["order"]: m for m in w.misses}
    changed = {box for box, *_ in CHANGES}
    family = set(FOUR)

    def pick(test, pool=None):
        row = next(x for x in (pool or orders) if x["id"] not in used and test(x))
        used.add(row["id"])
        return row

    def wrong_picks(x):
        return any(order == x["id"] and packs != w.right[order].get(sku, 0) for (order, sku), (packs, _, _) in w.picks.items())

    def clean(x):
        return x["state"] == "ok" and x["id"] not in missed and x["cents"] == x["due"] and not wrong_picks(x) \
            and x["box"] not in changed

    lines = []

    def dear(box):
        return pick(lambda x: x["box"] == box and x["cents"] > x["due"] and x["state"] == "ok" and x["id"] not in missed
                    and x["id"] not in w.hand_back and x["portions"] == 4)

    for box, text in (("stew", "Order %s, the stew for four: paid %s, the site showed %s when he ordered."),
                      ("soup", "Order %s, four portions of soup on the card at %s, the menu said %s that day."),
                      ("wok", "Order %s, wok for four. Charged %s, she is sure it was %s.")):
        row = dear(box)
        lines.append((text % (row["id"], euro(row["cents"]), euro(row["due"])), "price"))

    def stock(sku):
        level = sum(m[3] for m in w.moves if m[1] == sku)
        there = sum(m[3] for m in w.moves if m[1] == sku and m[4] == "delivery") - sum(
            packs for (order, k), packs in w.scans.items() if k == sku)
        if not there > level:
            raise LookupError("nothing wrong with " + sku)
        return level, there

    for sku, text in (("I-102", "Hall: the system has %s packs of %s, I count %s. No delivery in between."),
                      ("I-111", "Hall: buying more %s? The stock says %s packs, I count %s.")):
        level, there = stock(sku)
        name = PRODUCTS[sku][0]
        lines.append((text % ((level, name, there) if sku == "I-102" else (name, level, there)), "portions"))

    row = pick(lambda x: x.get("full") and x["portions"] == 2 and x["box"] in family and x["id"] not in missed
               and -9 <= x["day"] <= -1 and x["state"] == "ok")
    lines.append(("Order %s, %s for two on %s, and the bag had about twice of everything in it. Is that right?" % (
        row["id"], row["box"], s.day(row["day"])), "portions"))

    def shared(box, sku):
        return pick(lambda x: x["box"] == box and x["portions"] == 2 and x["state"] == "ok" and x["id"] not in missed
                    and CHANGE_DAY <= x["day"] <= -1 and x["cents"] == x["due"])

    row = shared("risotto", "I-120")
    lines.append(("De Weide: you pay us for parmesan in order %s (%s). We have not delivered for the risotto since %s." % (
        row["id"], s.day(row["day"]), s.day(CHANGE_DAY)), "recipe"))
    row = shared("ramen", "I-124")
    lines.append(("De Weide again: eggs for order %s, and the ramen has had another supplier for a while." % row["id"], "recipe"))
    row = shared("pesto", "I-127")
    lines.append(("Kruidentuin: order %s of %s, you pay us for three packs of basil, the pesto box takes one." % (
        row["id"], s.day(row["day"])), "recipe"))

    short = [m for m in w.misses if PRODUCTS[m["sku"]][3] > w.cents_by_name(m["name"], 1) and m["day"] <= -1
             and m["order"] not in w.hand_credit]
    for n, miss in enumerate((short[0], short[-1])):
        if miss["order"] in used:
            raise LookupError("the same order twice")
        used.add(miss["order"])
        back = w.cents_by_name(miss["name"], miss["packs"])
        due = PRODUCTS[miss["sku"]][3] * miss["packs"]
        text = ("Order %s, the organic %s were not in the box. Got %s back, they cost %s." if miss["name"] != "feta"
                else "Order %s, no organic %s in the %s. Got %s back and says it costs %s.")
        args = (miss["order"], miss["name"], euro(back), euro(due)) if miss["name"] != "feta" else (
            miss["order"], miss["name"], miss["row"]["box"], euro(back), euro(due))
        lines.append((text % args, "name"))

    plain = [m for m in w.misses if m["row"]["box"] in ("stew", "soup", "wok") and m["row"]["portions"] == 2
             and WITHDRAW_DAY <= m["day"] <= -1 and PRODUCTS[m["sku"]][1] == "akkerhof" and m["row"]["cents"] == m["row"]["due"]]
    for n, miss in enumerate((plain[0], plain[-1])):
        if miss["order"] in used:
            raise LookupError("the same order twice")
        used.add(miss["order"])
        lines.append((("Akkerhof: the %s of order %s were not in the box, we know. Why is nothing taken off our account for "
                       "it?" if n == 0 else "Akkerhof: %s, order %s. Not delivered, and our account still has it as owed to "
                       "us.") % (miss["name"], miss["order"]), "kinds"))

    row = pick(lambda x: clean(x) and x["box"] == "stew" and x["portions"] == 2 and x["placed"] < PRICE_DAY)
    lines.append(("Order %s, paid %s for the stew for two, a friend paid %s this week. Which is right?" % (
        row["id"], euro(row["cents"]), euro(DEARER_TWO["stew"])), None))
    row = pick(lambda x: clean(x) and x["box"] == "soup" and x["portions"] == 2 and x["day"] <= -1)
    lines.append(("Order %s, added up what is in the soup at what your shop asks and it is %s, but the box was %s." % (
        row["id"], euro(sum(PRODUCTS[k][3] * n for k, n in TWO["soup"].items())), euro(row["cents"])), None))
    row = pick(lambda x: clean(x) and x["box"] == "stew" and x["portions"] == 2 and x["day"] <= -1)
    lines.append(("Akkerhof: order %s, we got %s for the carrots, your shop asks %s for them." % (
        row["id"], euro(PRODUCTS["I-130"][2]), euro(PRODUCTS["I-130"][3])), None))
    row = pick(lambda x: x["state"] == "cancelled" and x["box"] in ("stew", "soup", "wok") and x["day"] <= -1
               and x["cents"] == x["due"])
    lines.append(("Meelmolen and Akkerhof: order %s for %s, there is no share for us at all." % (row["id"], s.day(row["day"])), None))
    wait = missed[w.wait]
    if wait["order"] in used:
        raise LookupError("taken")
    used.add(wait["order"])
    lines.append(("Order %s, no %s in the box on %s. Who pays that back?" % (wait["order"], wait["name"], s.day(-1)), None))
    early = missed[w.early]
    used.add(early["order"])
    lines.append(("Order %s, no %s in the soup, and got %s back instead of the price of the box." % (
        early["order"], early["name"], euro(PRODUCTS[early["sku"]][3] * early["packs"])), None))
    came = [m for m in w.moves if m[1] == "I-142" and m[4] == "delivery" and m[2] >= s.at(-4) and m[2] < s.at(-3)]
    lines.append(("Hall: the stock of lentils went up by %d in the night to %s, and nobody counted anything." % (
        came[0][3], s.day(-4)), None))
    for text, fault in lines:
        for ident in re.findall(r"ML-\d+", text):
            # one thing behind a report at most: a world where an order has two is drawn again
            if behind(w, ident) != ({fault} if fault else set()):
                raise LookupError("%s has %s behind it, not %s" % (ident, sorted(behind(w, ident)), fault))
    order = sorted(range(len(lines)), key=lambda n: s.stream("report order", n).between(0, 10 ** 6))
    return [lines[n] for n in order]


def tracker(w, lines):
    s = w.s
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2810, "bug", "open", s.at(-2, "09:10"), "Meal box complaints",
             "Customers, suppliers and the hall. I put them in one list so that nothing gets lost, and add to it.\n\n" + listed,
             [("Joris Feenstra", s.at(-2, "10:05"),
               "The stock is off since the handhelds show the list in the order of the shelves (meal-packing 1.1.0, %s). The "
               "pickers take what is next to what they need." % s.day(SHELF_DAY)),
              ("Sanne de Wit", s.at(-1, "09:30"),
               "The suppliers started calling after the statements got a line for each ingredient (meal-books 1.1.0, %s). "
               "My guess is that the sums are off in there." % s.day(LINES_DAY)),
              ("Sanne de Wit", s.at(-1, "16:40"), "20 now. They are not all the same thing if you ask me, and some may be "
               "nothing. Whoever called needs an answer, so for each one I would like to know what it was.")],
             links=(2818, 2819))
    s.ticket(2811, "task", "done", s.at(-16, "11:00"), "Family boxes get their own recipe",
             "From %s on the curry, lasagne, tacos and paella for four have lines of their own. Double of two was too much of "
             "the sauces and too little of the rest." % s.day(FAMILY_DAY),
             [("Mirela Dobre", s.at(-12, "14:30"), "The menu has sent them: lines written for four, which are all a box for four "
               "takes. The hall gets them like any other line.")])
    s.ticket(2812, "task", "done", s.at(-15, "09:20"), "Other suppliers for two ingredients, less basil",
             "The risotto gets a hard cheese of the grana farm instead of the parmesan, the ramen free range eggs of another "
             "farm, and the pesto takes one pack of basil instead of two. From %s on." % s.day(CHANGE_DAY),
             [("Mirela Dobre", s.at(CHANGE_DAY - 1, "15:05"), "Sent: the old lines end on that day and the new ones start on "
               "it, and from then on only the new ones count.")])
    s.ticket(2813, "task", "done", s.at(-14, "10:30"), "Two organic boxes",
             "The green bowl and the farm omelette, from %s. The organic eggs, tomatoes and feta have the same names on the "
             "label as the ordinary ones, their own article numbers, and another price." % s.day(ORGANIC_DAY),
             [("Noor Haddou", s.at(-10, "09:00"), "The growers are paid for what they bring, not per box.")])
    s.ticket(2814, "task", "done", s.at(-13, "11:45"), "No pay for what was not in the box",
             "Agreed with the suppliers: what is not in a box is not paid for, from the release of meal-shares on. What was "
             "before that stays.",
             [("Sander Kuipers", s.at(-9, "10:40"), "Live. The share is taken back with a row below zero.")])
    s.ticket(2815, "task", "done", s.at(-12, "16:00"), "Cheaper stew, soup and wok for four",
             "From %s. The menu sets all prices ahead now, so for these boxes four has one from the price table too, like two "
             "always had." % s.day(PRICE_DAY),
             [("Mirela Dobre", s.at(PRICE_DAY - 1, "16:20"), "Entered.")])
    s.ticket(2816, "task", "open", s.at(-6, "11:30"), "Buying for next week from the forecast",
             "On %s the buyers order the whole week from the forecast of meal-forecast. Last week they ended up with far more "
             "curry things than the hall used." % s.day(3),
             [("Noor Haddou", s.at(-5, "09:00"), "The forecast counts the orders, I have not looked further.")])
    s.ticket(2817, "task", "done", s.on("2026-02-02T09:30"), "The old purchase system joins the books",
             "The old purchase system is to send into the books what we owe. It writes that with a minus, and it sends its "
             "quotes as well, which nobody owes.",
             [("Noor Haddou", s.on("2026-02-03T10:40"), "Connected. Only what is money is booked.")])
    s.ticket(2818, "task", "done", s.at(-2, "13:00"), "Money back by hand",
             "For the ones who would not wait.",
             [("Sanne de Wit", s.at(-2, "14:10"), "Gave the price difference back by hand: %s. And topped up by hand: %s. Please "
               "don't let anybody get it twice." % (", ".join(a[0] for a in w.adjustments), ", ".join(w.hand_credits)))])
    s.ticket(2819, "task", "open", s.at(-6, "15:30"), "Meal boxes in the quarter figures",
             "On %s I take the stock of the ingredients, the supplier accounts and what customers got back out of the stores as "
             "they stand then. What is owed or booked wrong ends up in the figures that way, so it has to be right in the "
             "records before." % s.day(5))


def releases(w):
    s = w.s

    def out(job, repo, version, subject, by, staging, prod, *tags, clock="10:15"):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, clock), version, repo, subject, by, *tags)

    out("meal-orders", CO, "1.0.0", "meals: the boxes and their prices", "Mirela Dobre", -58, -57)
    out("meal-packing", CO, "1.0.0", PACKING, "Mirela Dobre", -58, -57)
    out("meal-shares", SW, "1.0.0", "meals: a share for each supplier of a box", "Sander Kuipers", -56, -55)
    out("meal-credits", SW, "1.0.0", "meals: money back for what was not in the box", "Sander Kuipers", -55, -54)
    out("meal-books", LS, "1.0.0", "meals: the accounts of the suppliers", "Noor Haddou", -54, -53)
    out("meal-forecast", LS, "1.0.0", "meals: what to buy for the coming days", "Noor Haddou", -50, -49)
    out("meal-cards", CO, "1.0.0", "meals: an allergen card for each box", "Mirela Dobre", -49, -48)
    out("meal-books", LS, "1.0.1", OLD_SYSTEM, "Noor Haddou", -30, -29)
    out("meal-shares", SW, "1.0.1", RESENT, "Sander Kuipers", -28, -27)
    out("meal-credits", SW, "1.0.1", NAMES, "Sander Kuipers", -25, -24)
    out("meal-orders", CO, "1.1.0", TABLE, "Mirela Dobre", -23, -22)
    out("meal-shares", SW, "1.0.2", OWN_RECIPE, "Sander Kuipers", -19, -18)
    out("meal-shares", SW, "1.1.0", WITHDRAW, "Sander Kuipers", -12, -9)
    out("meal-packing", CO, "1.1.0", SHELVES, "Mirela Dobre", -9, SHELF_DAY, "shelf-release")
    out("meal-books", LS, "1.1.0", LINES, "Noor Haddou", -7, LINES_DAY, "lines-release", clock="05:40")


def build(s):
    w = happen(s)
    stale_rows(w)
    sheets(w)
    background(s)
    lines = complaints(w)
    tracker(w, lines)
    releases(w)
    s.fault("price", (CO, TABLE, [_ORDERS]), (s.day(PRICE_DAY),), ("price", "price-line"))
    s.fault("portions", (CO, PACKING, [_PICK]), (s.day(FAMILY_DAY), s.day(FAMILY_DAY - 1)), ("portions", "portions-line"))
    s.fault("recipe", (SW, RESENT, [_INTAKE]), (s.day(CHANGE_DAY), s.day(CHANGE_DAY - 1)), ("recipe", "recipe-line"))
    s.fault("name", (SW, NAMES, [_CREDIT]), (s.day(ORGANIC_DAY),), ("name", "name-line"))
    s.fault("kinds", [(LS, OLD_SYSTEM, [_BOOK]), (SW, WITHDRAW, [_SHARE])], (s.day(WITHDRAW_DAY), s.day(WITHDRAW_DAY + 1)),
            ("kinds", "kinds-line"))
    def deploys(job):
        """The ids of the deploys of release 1.1.0 of a module, which name it as well as its version does."""
        return "|".join(d["id"] for d in s.deploys if d["service"] == job and d["version"] == "1.1.0")

    s.lead("shelves", "the pick list in the order of the shelves, release 1.1.0 of meal-packing",
           r"shel(f|ves)|pick[ -]?list|meal.packing( release)?( version)? v?1\.1|1\.1(\.0)? of (the )?meal.packing|HB-2810.*Joris"
           r"|\b(%s)\b" % deploys("meal-packing"), ["shelf-before", "shelf-after", "shelf-release"])
    s.lead("lines", "the statement with a line for each ingredient, release 1.1.0 of meal-books",
           r"statement|per ingredient|line for each|meal.books( release)?( version)? v?1\.1|1\.1(\.0)? of (the )?meal.books"
           r"|\b(%s)\b" % deploys("meal-books"), ["lines-before", "lines-after", "lines-release"])
    s.neighbour(LS, "meals: what to buy for the coming days")
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)
    s.world = w


DELIVERED = "the day a box that had been charged or filled wrongly before went out, not when it went wrong"
SENT = "the day the statement of a week went out, which booked nothing"
WEEK = "the first day of the week a statement is about, earlier than anything wrong in it"
NOT_SINCE = {
    "price": {-4: DELIVERED, -2: "the day support gave money back by hand, after the charges",
              -1: "the day an ingredient was not in such a box, days after it was charged"},
    "recipe": {-13: "the day such a box was ordered; its shares are made the evening before it goes out", -11: WEEK,
               -8: "the day an ingredient was not in such a box, after its shares",
               -4: SENT},
    "name": {-4: DELIVERED},
    "kinds": {-11: WEEK, -4: SENT},
}
