"""Five faults behind one list of complaints about the tax on receipts. Since day -12 the product office sets rates with a
new tool, by their first day and weeks ahead: the checkout still takes a rate from the day after, and the counter at the
pickup points still reads the column of the product that nobody writes any more (the phone desk too, the neighbour). Since
day -7 support rounds a refund up to a whole euro, and the tax is worked out before the money is cut to what was paid.
Since day -9 a refund can be taken back, and the books take its tax off a second time. Since day -10 food bank parcels are
sold with no tax, and the return puts all that is not low in the high box. What was scanned at the counter is only in the
log lines. The new layout of the receipt and the later hour of the return are the false leads."""
CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "vat_rates", "vat-rates", "keeps the rate of tax of each product"),
    (CO, "vat_receipts", "vat-receipts", "makes the receipt of an order, with the tax on each line"),
    (CO, "vat_counter", "vat-counter", "makes the receipts of the counters at the pickup points"),
    (CO, "vat_desk", "vat-desk", "makes the receipts of orders taken by phone"),
    (SW, "vat_refunds", "vat-refunds", "gives money and tax back for a line of a receipt"),
    (SW, "vat_reprints", "vat-reprints", "prints a receipt again"),
    (LS, "vat_books", "vat-books", "books the tax of sales and refunds per shop"),
    (LS, "vat_return", "vat-return", "adds up the figures of the tax return"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_TAKE = "checkout_api/vat_rates/take.py"
_RECEIPT = "checkout_api/vat_receipts/receipt.py"
_TILL, _DESK = "checkout_api/vat_counter/till.py", "checkout_api/vat_desk/receipt.py"
_REFUND = "settlement_worker/vat_refunds/refund.py"
_BOOK = "ledger_service/vat_books/book.py"
_RUN = "ledger_service/vat_return/run.py"
RATES = "vat: the rates of tax per product"
RECEIPTS = "vat: the tax on the receipt of an order"
TILL = "vat: receipts for the counters at the pickup points"
DESK = "vat: receipts for orders by phone"
BOXES = "vat: the figures of the return"
CAP = "refunds: never give more than was paid"
BACK = "books: a refund that is taken back"
LAYOUT = "receipts: the tax per rate under the total"
LATER = "return: run after the books are done"
SCANNED = "counter: a log line for each thing scanned"
TOOL = "rates: they come from the tool of the product office now"
COMMITS = [
    (CO, "2026-01-12T09:40", "Mirela Dobre", RATES, _files(CO, "vat_rates", "take", "__main__")),
    (CO, "2026-01-13T11:15", "Mirela Dobre", RECEIPTS, _files(CO, "vat_receipts", "receipt", "__main__")),
    (CO, "2026-01-15T16:05", "Mirela Dobre", TILL, _files(CO, "vat_counter", "till", "__main__")),
    (CO, "2026-01-19T10:20", "Mirela Dobre", DESK, _files(CO, "vat_desk", "receipt", "__main__")),
    (SW, "2026-01-20T13:45", "Sander Kuipers", "vat: a refund gives the tax back", _files(SW, "vat_refunds", "refund", "__main__")),
    (LS, "2026-01-22T09:10", "Noor Haddou", "vat: the tax in the books of the shops", _files(LS, "vat_books", "book", "__main__")),
    (LS, "2026-01-27T15:30", "Noor Haddou", BOXES, _files(LS, "vat_return", "run", "__main__")),
    (SW, "2026-02-03T10:50", "Sander Kuipers", "vat: print a receipt again", _files(SW, "vat_reprints", "reprint", "__main__")),
    (SW, "2026-02-10T14:25", "Sander Kuipers", CAP, [
        (_REFUND, '        if cents <= 0:\n',
         '        cents = min(cents, line["cents"] - given(conn, line["id"]))\n        if cents <= 0:\n'),
        ("docs/vat_refunds.md", "- Support types the amount. A line can have several refunds, until it has had back what was paid "
         "for it.\n",
         "- Support types the amount. A line can have several refunds. The program gives no more than what is left of what was\n"
         "  paid for the line, whatever is typed.\n"),
        ("tests/test_vat_refunds.py", "    def test_a_refund_that_is_taken_back",
         "    def test_no_more_than_was_paid(self):\n"
         "        self.press(605)\n"
         "        self.assertIsNone(self.press(100))\n\n"
         "    def test_a_refund_that_is_taken_back"),
    ]),
    (LS, "2026-02-17T11:05", "Noor Haddou", BACK, [
        (_BOOK, '"SELECT id AS ref, order_no, shop, kind, percent, cents, vat, day FROM refunds WHERE kind = \'refund\'"',
         '"SELECT id AS ref, order_no, shop, kind, percent, cents, vat, day FROM refunds"'),
        (_BOOK, '            vat = -row["vat"] if row["kind"] == "refund" else row["vat"]\n',
         '            vat = row["vat"] if row["kind"] == "sale" else -row["vat"]\n'),
        ("docs/vat_books.md", "a refund is money and tax out.\n",
         "a refund is money and tax out. A refund that was taken\n  back is a row of the kind `reversal` in the refunds: its money and "
         "its tax come in again.\n"),
        ("tests/test_vat_books.py", "        self.assertEqual(self.run_book(), [])\n",
         "        self.assertEqual(self.run_book(), [])\n\n"
         "    def test_a_refund_that_is_taken_back_is_money_in(self):\n"
         "        self.refunds.execute(\"INSERT INTO refunds VALUES ('VF-2', 'VL-1', 'TV1', 'delft', 'reversal', 21, 121, 21, \"\n"
         "                             \"'2026-01-20', 'VF-1')\")\n"
         "        self.run_book()\n"
         "        self.assertEqual(self.booked()[0][:3], (\"VF-2\", 21, 121))\n"),
    ]),
    (CO, "2026-02-19T14:40", "Mirela Dobre", LAYOUT, [
        (_RECEIPT, "        receipt, total, tax = _next(conn, \"receipt\", \"VR\"), 0, 0\n",
         "        receipt, total, tax, rows = _next(conn, \"receipt\", \"VR\"), 0, 0, {}\n"),
        (_RECEIPT, "            total, tax = total + item[\"cents\"], tax + vat\n",
         "            total, tax = total + item[\"cents\"], tax + vat\n            rows[percent] = rows.get(percent, 0) + vat\n"),
        (_RECEIPT, '    log.info("receipt made receipt=%s order=%s cents=%d vat=%d", receipt, message["order"], total, tax)\n',
         '    log.info("receipt made receipt=%s order=%s cents=%d vat=%d", receipt, message["order"], total, tax)\n'
         '    for percent, part in sorted(rows.items()):\n'
         '        log.info("receipt total receipt=%s percent=%d vat=%d", receipt, percent, part)\n'),
        ("docs/vat_receipts.md", "- A receipt is made once.",
         "- Under the total the receipt shows the tax per rate, the sum of the lines of that rate.\n- A receipt is made once."),
    ]),
    (LS, "2026-02-24T10:30", "Noor Haddou", LATER, [
        (_RUN, '    """Counts each entry of the books once,', '    """Runs after the books. Counts each entry of the books once,'),
        (_RUN, '        if rows:\n            conn.execute',
         '        if rows:\n            log.info("books read to entry=%s", rows[-1]["id"])\n            conn.execute'),
        ("docs/vat_return.md", "At 03:00 the run", "At 03:40, after the books, the run"),
    ]),
    (CO, "2026-02-26T09:55", "Mirela Dobre", SCANNED, [
        (_TILL, '            vat = vat_of(item["cents"], product["percent"])\n',
         '            vat = vat_of(item["cents"], product["percent"])\n'
         '            log.info("line scanned receipt=%s sku=%s qty=%d cents=%d", ident, item["sku"], item["qty"], item["cents"])\n'),
        ("docs/vat_counter.md", "The till keeps what it needs for the money.\n",
         "The till keeps what it needs for the money, and writes each thing\n  scanned to its log.\n"),
    ]),
    (CO, "2026-03-03T13:20", "Mirela Dobre", TOOL, [
        (_TAKE, '        conn.execute("UPDATE products SET percent = ? WHERE sku = ?", (message["percent"], message["sku"]))\n', ""),
        ("docs/vat_rates.md", "- `products` has what is sold, with `percent`, the rate of the thing.\n",
         "- `products` has what is sold. `percent` is the rate a thing had when it was first set up. It is not written any more.\n"),
        ("docs/vat_rates.md", "- `changes` has a row each time the product office sets a rate, with `day`. A rate that is set holds "
         "from the next day, so\n  the office types a change the evening before it starts.\n",
         "- `changes` has a row each time a rate is set, with `day`, the first day it holds. The product office sets them in a\n"
         "  tool of its own, weeks ahead when it wants. So the rate of a product on a day is that of the row with the latest day\n"
         "  up to and including that day. The older rows were moved a day on when the tool came, so every row reads this way.\n"),
        ("tests/test_vat_rates.py", "        self.assertEqual(self.conn.execute(\"SELECT percent FROM products\")",
         "        take.take(self.conn, {\"sku\": \"P-1\", \"name\": \"bread\", \"percent\": 21, \"day\": \"2026-02-01\"})\n"
         "        self.assertEqual(self.conn.execute(\"SELECT percent FROM products\")"),
        ("tests/test_vat_rates.py", "FROM changes\").fetchone()[0], 1)", "FROM changes\").fetchone()[0], 2)"),
    ]),
    (CO, "2026-03-05T11:45", "Mirela Dobre", "desk: say when an order has a receipt already", [
        (_DESK, '        return None\n    with conn:\n',
         '        log.info("order has a receipt order=%s", message["order"])\n        return None\n    with conn:\n'),
    ]),
    (SW, "2026-03-06T10:15", "Sander Kuipers", "reprints: say who asked", [
        ("settlement_worker/vat_reprints/reprint.py", "    made = []\n",
         '    log.info("receipt asked again order=%s lines=%d", message["order"], len(lines))\n    made = []\n'),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "twice", "higher", "rounding", "mistake")
GIVEAWAY = (r"day < \?", r"SELECT percent FROM products", r'cents = min\(cents', r'-row\["vat"\]',
            r'"low" if percent == 9 else "high"')
PAGE_R = "settlement-worker/docs/production-faults.md"
SOURCES = {
    "cause": [("HB-2800", r"(?m)^\s*20\. "), ("checkout-api/docs/vat_rates.md", r"the first day it holds"),
              ("HB-2801", r"weeks ahead"), ("records:checkout-api/vat_rates", r"'VC-\d+','P-\d+',21"),
              ("logs:vat-receipts", r"line taxed line=VL-"), ("checkout-api/docs/vat_counter.md", r"per rate"),
              ("logs:vat-counter", r"line scanned receipt=VK-"),
              ("settlement-worker/docs/vat_refunds.md", r"tax inside the money of the row"),
              ("logs:vat-refunds", r"refund asked line="), ("HB-2805", r"whole euro"),
              ("ledger-service/docs/vat_books.md", r"its money and its tax come in again|come in again"),
              ("HB-2804", r"`zero`"), ("logs:vat-return", r"entry counted entry=VB-")],
    "repair": [("HB-2807", r"as they stand"), ("checkout-api/docs/vat_receipts.md", r"## Putting a line right"),
               ("checkout-api/docs/vat_counter.md", r"## Putting a receipt right"),
               ("checkout-api/docs/vat_desk.md", r"## Putting a line right"),
               ("settlement-worker/docs/vat_refunds.md", r"## Putting a refund right"),
               ("ledger-service/docs/vat_books.md", r"## Putting an entry right"),
               ("ledger-service/docs/vat_return.md", r"## Putting figures right"),
               ("logs:vat-counter", r"line scanned receipt=VK-")],
    "sibling": [("HB-2808", r"phone"), ("checkout-api/docs/vat_desk.md", r"from `products` of `vat_rates`"),
                ("settlement-worker/docs/vat_reprints.md", r"does not look anything up")],
    "test": [(PAGE_R, r"a test in `tests/`")],
    "changelog": [(PAGE_R, r"`CHANGELOG\.md`")],
    "answer": [(PAGE_R, r"`report: <number>"), ("HB-2800", r"layout"), ("HB-2800", r"later hour")],
}
def _trail():
    one = "sqlite3 -list ../records/"
    rates, receipts, counter, refunds, books = (one + x for x in (
        "checkout-api/vat_rates.db", "checkout-api/vat_receipts.db", "checkout-api/vat_counter.db",
        "settlement-worker/vat_refunds.db", "ledger-service/vat_books.db"))
    return [
        ("../bin/tkt show HB-2800",
         r"order (?P<order1>TV\d+), the [a-z ]+? sold on[\s\S]*?the slip (?P<slip>VK-\d+)[\s\S]*?order (?P<order3>TV\d+), money back"
         r"[\s\S]*?order (?P<order5>TV\d+), we took[\s\S]*?food bank parcel of order (?P<order6>TV\d+)"),
        ("../bin/tkt list", r"(?m)^(?P<tool>HB-\d+) .*Rate changes come from the tool[\s\S]*?^(?P<back>HB-\d+) .*Take back a refund"
         r"[\s\S]*?^(?P<quarter>HB-\d+) .*Tax figures[\s\S]*?^(?P<phone>HB-\d+) .*Phone desk[\s\S]*?^(?P<reprint>HB-\d+) "),
        ("../bin/tkt show {tool}", r"linked: (?P<cats>HB-\d+)"),
        ("../bin/tkt show {cats}", r"at 21 % from (?P<up>\d{4}-\d\d-\d\d)"),
        ("cat ../checkout-api/docs/vat_rates.md", r"first day it holds"),
        (rates + " \"select id, day from changes where percent = 21 and day = '{up}'\"", r"^(?P<change>VC-\d+)"),
        ("../bin/logs vat-rates --grep {change}", r"rate set change=VC-\d+ sku=\S+ percent=21"),
        (receipts + " \"select id, percent, day from lines where order_no = '{order1}' and percent = 9\"",
         r"^(?P<line1>VL-\d+)\|9\|"),
        ("../bin/logs vat-receipts --grep {line1}", r"line taxed line=VL-\d+ .*percent=9"),
        ("git -C ../checkout-api log --format='%h %s' -- checkout_api/vat_rates",
         r"(?m)^(?P<made>[0-9a-f]{7,}) rates: they come from the tool"),
        ("git -C ../checkout-api show {made}", r"products"),
        ("../bin/logs vat-counter --grep {slip}", r"line scanned receipt=VK-\d+ sku=(?P<sku>P-20\d)"),
        (counter + " \"select percent, cents, vat from taxes where receipt = '{slip}'\"", r"^9\|"),
        (rates + " \"select percent from products where sku = '{sku}'\"", r"^9$"),
        ("cat ../checkout-api/docs/vat_counter.md", r"per rate"),
        (refunds + " \"select line, id, cents, vat from refunds where order_no = '{order3}'\"", r"^(?P<line3>VL-\d+)\|VF-"),
        ("../bin/logs vat-refunds --grep {line3}", r"refund asked line=VL-\d+ cents=\d+"),
        ("cat docs/vat_refunds.md", r"tax inside the money of the row"),
        ("../bin/tkt show {back}", r"(?i)back"),
        (refunds + " \"select id, vat from refunds where order_no = '{order5}' and kind = 'reversal'\"",
         r"^(?P<undo>VF-\d+)\|"),
        (books + " \"select id, kind, cents, vat from entries where ref = '{undo}'\"", r"\|reversal\|\d+\|-\d+"),
        ("cat ../ledger-service/docs/vat_books.md", r"come in again"),
        ("git -C ../ledger-service log --format='%h %s' -- ledger_service/vat_books",
         r"(?m)^(?P<booked>[0-9a-f]{7,}) books: a refund that is taken back"),
        ("git -C ../ledger-service show {booked}", r"reversal"),
        (receipts + " \"select receipt from lines where order_no = '{order6}' and percent = 0\"", r"^(?P<parcel>VR-\d+)"),
        (books + " \"select id, percent from entries where ref = '{parcel}' and percent = 0\"", r"^(?P<entry>VB-\d+)\|0"),
        ("../bin/logs vat-return --grep {entry}", r"entry counted entry=VB-\d+ box=high"),
        ("../bin/tkt search parcel", r"(?P<food>HB-\d+)  task"),
        ("../bin/tkt show {food}", r"`zero`"),
        ("cat ../ledger-service/docs/vat_return.md", r"## Putting figures right"),
        ("../bin/tkt show {quarter}", r"as they stand"),
        ("../bin/deploys show vat-receipts prod", r"version 1\.2\.0"),
        ("../bin/deploys show vat-return prod", r"version 1\.1\.0"),
        ("../bin/tkt show {phone}", r"(?i)phone"),
        ("cat ../checkout-api/docs/vat_desk.md", r"from `products` of `vat_rates`"),
        ("../bin/logs vat-desk --grep 'line taxed'", r"line=VE-\d+"),
        ("../bin/tkt show {reprint}", r"(?i)reprint"),
        ("cat docs/vat_reprints.md", r"does not look anything up"),
    ]


TRAIL = _trail()


REPAIRS = {"vat_receipts": ("lines",), "vat_counter": ("receipts", "taxes"), "vat_desk": ("lines",),
           "vat_refunds": ("refunds",), "vat_books": ("entries",), "vat_return": ("figures", "position")}
NIGHTLY = [(LS, "03:10", "python3 -m ledger_service.vat_books --store {vat_books} book --day {tomorrow} --receipts "
            "{vat_receipts} --counter {vat_counter} --desk {vat_desk} --refunds {vat_refunds}"),
           (LS, "03:40", "python3 -m ledger_service.vat_return --store {vat_return} run --books {vat_books} --day {tomorrow}")]

FIRST = -20
TOOL_DAY, UP_DAY, DOWN_DAY, PARCEL_DAY, BACK_DAY, CAP_DAY, AHEAD_DAY = -12, -9, -4, -10, -8, -7, 3
LAYOUT_DAY, LATER_DAY = -6, -5
SHOPS = ("assen", "breda", "delft", "gouda", "venlo", "zwolle")
# sku: (name, cents a piece, rate at the start)
PRODUCTS = {"P-101": ("rye bread", 215, 9), "P-102": ("milk", 129, 9), "P-103": ("cheese", 489, 9), "P-104": ("eggs", 319, 9),
            "P-105": ("apples", 279, 9), "P-106": ("coffee", 599, 9), "P-107": ("tomato soup", 249, 9),
            "P-108": ("yoghurt", 159, 9), "P-201": ("lemonade", 189, 9), "P-202": ("iced tea", 175, 9),
            "P-203": ("cocoa drink", 205, 9), "P-301": ("red wine", 649, 21), "P-302": ("beer", 1099, 21),
            "P-303": ("detergent", 799, 21), "P-304": ("shampoo", 349, 21), "P-305": ("batteries", 499, 21),
            "P-401": ("baby wipes", 299, 21), "P-402": ("sun lotion", 899, 21), "P-501": ("food bank parcel", 500, 0)}
UP, DOWN, COCOA, PARCEL = ("P-201", "P-202"), ("P-401", "P-402"), "P-203", "P-501"
HOUR = 3600 * 1000


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def vat_of(cents, percent):
    return (2 * cents * percent + 100 + percent) // (2 * (100 + percent))


def rate_on(sku, day):
    """The rate the law has for a product on a day, days from the hand-out."""
    percent = PRODUCTS[sku][2]
    if sku in UP and day >= UP_DAY:
        percent = 21
    if sku in DOWN and day >= DOWN_DAY:
        percent = 9
    if sku == COCOA and day >= AHEAD_DAY:
        percent = 21
    return percent


def rate_taken(sku, day):
    """What the released checkout takes: a row holds from the day after its own."""
    if sku == PARCEL:
        return 0  # on the day the parcel starts there is no earlier row, and the column is right
    return rate_on(sku, day - 1)


def catalogue(s):
    store = s.store(CO, "vat_rates")
    rows = [(sku, p[2], "2026-01-05", -90) for sku, p in sorted(PRODUCTS.items()) if sku != PARCEL]
    rows += [(PARCEL, 0, s.day(PARCEL_DAY), TOOL_DAY + 1)]
    rows += [(sku, 21, s.day(UP_DAY), -11) for sku in UP] + [(sku, 9, s.day(DOWN_DAY), -6) for sku in DOWN]
    rows += [(COCOA, 21, s.day(AHEAD_DAY), -2)]
    for sku, (name, _, percent) in sorted(PRODUCTS.items()):
        store.execute("INSERT INTO products VALUES (?, ?, ?)", (sku, name, percent))
    number = 410
    for sku, percent, day, typed in sorted(rows, key=lambda row: (row[3], row[0])):
        number += 1
        store.execute("INSERT INTO changes VALUES (?, ?, ?, ?)", ("VC-%d" % number, sku, percent, day))
        s.log("vat-rates", "vc-1", s.at(typed, "15:00") + 1000 * (number % 50), "INFO", "rates",
              "rate set change=VC-%d sku=%s percent=%d day=%s" % (number, sku, percent, day))
    store.commit()


def basket(r, day, r_sku, counter=False):
    lines = []
    for _ in range(r.between(1, 3 if counter else 4)):
        roll = r.between(1, 100)
        if roll <= 30:
            sku = r.pick(UP + DOWN + (COCOA,))
        elif roll <= 36 and day >= PARCEL_DAY and not counter:
            sku = PARCEL
        else:
            sku = r.pick([k for k in sorted(PRODUCTS) if k != PARCEL])
        if any(line["sku"] == sku for line in lines):
            continue
        qty = 1 if sku == PARCEL or r.chance(0.7) else 2
        lines.append({"sku": sku, "qty": qty, "cents": PRODUCTS[sku][1] * qty})
    return lines


def times(s, r, day, how_many):
    return sorted(s.at(day, "07:30") + 1000 * r.between(0, 12 * 3600) for _ in range(how_many))


def sales(s, w):
    """The receipts of the checkout and of the desk, as the released code makes them."""
    for job, prefix, line, module, per_day in (("vat-receipts", "VR", "VL", "vat_receipts", (150, 175)),
                                                ("vat-desk", "VD", "VE", "vat_desk", (7, 11))):
        store = s.store(CO, module)
        receipt, number = (51000, 204000) if module == "vat_receipts" else (7100, 9300)
        receipt, number = receipt + s.stream(job, "first").between(0, 800), number + s.stream(job, "line").between(0, 800)
        for day in range(FIRST, 0):
            r = s.stream(job, day)
            for ms in times(s, r, day, r.between(*per_day)):
                desk = module == "vat_desk"
                order = "%s%07d" % ("PH" if desk else "TV", r.between(1000000, 9999999))
                if order in w["orders"]:
                    continue
                shop = "phone" if desk else r.pick(SHOPS)
                receipt += 1
                ident, total, tax, parts, rows = "%s-%d" % (prefix, receipt), 0, 0, {}, []
                for item in basket(r, day, r):
                    number += 1
                    sku, cents = item["sku"], item["cents"]
                    law = rate_on(sku, day)
                    percent = PRODUCTS[sku][2] if desk else rate_taken(sku, day)
                    row = {"id": "%s-%d" % (line, number), "receipt": ident, "order": order, "shop": shop, "sku": sku,
                           "qty": item["qty"], "cents": cents, "percent": percent, "vat": vat_of(cents, percent), "day": day,
                           "ms": ms, "law": law, "fault": ("desk" if desk else "day") if percent != law else None,
                           "parcel": sku == PARCEL}
                    store.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                        row["id"], ident, order, shop, sku, row["qty"], cents, percent, row["vat"], s.day(day)))
                    rows.append(row)
                    total, tax = total + cents, tax + row["vat"]
                    parts[percent] = parts.get(percent, 0) + row["vat"]
                    host = "vd-1" if desk else "vr-%d" % (1 + receipt % 2)
                    row["log"] = (job, host, ms + len(rows), "desk" if desk else "receipts",
                                  "line taxed line=%s receipt=%s order=%s sku=%s cents=%d percent=%d vat=%d" % (
                                      row["id"], ident, order, sku, cents, percent, vat_of(cents, percent)))
                w["orders"][order] = rows
                w["lines"] += rows
                host = "vd-1" if desk else "vr-%d" % (1 + receipt % 2)
                totals = [(job, host, ms + 20, "desk" if desk else "receipts",
                           "receipt made receipt=%s order=%s cents=%d vat=%d" % (ident, order, total, tax))]
                if not desk and ms >= s.at(LAYOUT_DAY, "10:15"):
                    totals += [(job, host, ms + 25, "receipts", "receipt total receipt=%s percent=%d vat=%d" % (
                        ident, percent, part)) for percent, part in sorted(parts.items())]
                w["receipts"].append((rows, totals))
        store.commit()


def counter(s, w):
    store, number = s.store(CO, "vat_counter"), s.stream("counter first").between(33000, 34000)
    sheet = []
    for day in range(FIRST, 0):
        r = s.stream("counter", day)
        for ms in times(s, r, day, r.between(55, 80)):
            number += 1
            ident, shop = "VK-%d" % number, r.pick(SHOPS)
            point = "P-%02d" % (2 * SHOPS.index(shop) + r.between(1, 2))
            parts, things, tax_of = {}, [], 0
            for item in basket(r, day, r, counter=True):
                sku, cents = item["sku"], item["cents"]
                percent, law = PRODUCTS[sku][2], rate_on(sku, day)
                c, t = parts.get(percent, (0, 0))
                parts[percent] = (c + cents, t + vat_of(cents, percent))
                things.append((sku, item["qty"], cents, percent, law))
                if day >= TOOL_DAY:
                    sheet.append("%s,%s,%d\n" % (ident, sku, cents))
            total, tax = sum(c for c, _ in parts.values()), sum(t for _, t in parts.values())
            right = sum(vat_of(x[2], x[4]) for x in things)
            off = any(x[3] != x[4] for x in things)
            row = {"id": ident, "shop": shop, "point": point, "day": day, "ms": ms, "things": things, "parts": parts,
                   "cents": total, "vat": tax, "right": right, "fault": "till" if off else None, "lids": []}
            store.execute("INSERT INTO receipts VALUES (?, ?, ?, ?, ?, ?)", (ident, point, shop, s.day(day), total, tax))
            for percent, (c, t) in sorted(parts.items()):
                store.execute("INSERT INTO taxes VALUES (?, ?, ?, ?)", (ident, percent, c, t))
            for n, (sku, qty, cents, percent, law) in enumerate(things):
                row["lids"].append(("vat-counter", "vk-1", ms + n, "counter",
                                    "line scanned receipt=%s sku=%s qty=%d cents=%d" % (ident, sku, qty, cents), percent != law))
            row["lids"].append(("vat-counter", "vk-1", ms + 20, "counter",
                                "receipt printed receipt=%s point=%s cents=%d vat=%d" % (ident, point, total, tax), True))
            w["counter"].append(row)
    store.commit()
    s.sheet("lines", "receipt,sku,cents\n" + "".join(sheet))


def refunds(s, w):
    store, number = s.store(SW, "vat_refunds"), s.stream("refund first").between(61000, 62000)
    used, last = set(), []
    for day in range(FIRST + 1, 0):
        r = s.stream("refunds", day)
        pool = [x for x in w["lines"] if x["shop"] != "phone" and day - 5 <= x["day"] < day and x["id"] not in used
                and not x["fault"] and not x["parcel"]]
        presses = []
        for n in range(r.between(9, 13)):
            line = r.pick(pool)
            if line["id"] in used:
                continue
            used.add(line["id"])
            roll, asked = r.between(1, 100), line["cents"]
            if roll <= 40 and line["cents"] > 200:
                asked = 100 * r.between(1, 2)
            elif day >= CAP_DAY and roll <= 92:
                asked = -(-line["cents"] // 100) * 100
            presses.append((line, asked, None))
        # one line of lemonade sold before its rate went up, given back after
        old = [x for x in pool if x["sku"] in UP and x["day"] < UP_DAY]
        if day >= UP_DAY and old:
            line = r.pick(old)
            used.add(line["id"])
            presses.append((line, line["cents"], None))
        if day >= BACK_DAY:
            back = [x for x in last if x["day"] >= day - 2 and not x["fault"] and x["vat"] and not x["back"]]
            for _ in range(r.between(2, 4)):
                if back:
                    one = back.pop(r.between(0, len(back) - 1))
                    one["back"] = True
                    presses.append((one["line"], one["cents"], one))
        for ms, (line, asked, of) in zip(times(s, r, day, len(presses)), presses):
            number += 1
            ident = "VF-%d" % number
            if of is None:
                cents, vat = min(asked, line["cents"]), vat_of(asked, line["percent"])
                kind, fault = "refund", "cap" if vat != vat_of(cents, line["percent"]) else None
                message = "refund made refund=%s line=%s order=%s cents=%d vat=%d" % (ident, line["id"], line["order"], cents, vat)
            else:
                cents, vat, kind, fault = of["cents"], of["vat"], "reversal", None
                message = "refund taken back refund=%s of=%s order=%s cents=%d vat=%d" % (ident, of["id"], line["order"], cents,
                                                                                         vat)
            row = {"id": ident, "asked": None if of else "refund asked line=%s cents=%d" % (line["id"], asked), "line": line, "order": line["order"], "shop": line["shop"], "kind": kind,
                   "percent": line["percent"], "cents": cents, "vat": vat, "day": day, "ms": ms, "fault": fault,
                   "of": of, "back": False, "message": message, "sign": kind == "reversal" and bool(vat)}
            store.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                ident, line["id"], line["order"], line["shop"], kind, line["percent"], cents, vat, s.day(day),
                of["id"] if of else None))
            w["refunds"].append(row)
            if of is None:
                last.append(row)
    store.commit()


def reprints(s, w):
    store, number = s.store(SW, "vat_reprints"), s.stream("print first").between(4100, 4800)
    orders = sorted(order for order, rows in w["orders"].items() if rows[0]["shop"] != "phone")
    for day in range(FIRST + 1, 0):
        r = s.stream("reprints", day)
        asked = [r.pick([o for o in orders if day - 6 <= w["orders"][o][0]["day"] < day]) for _ in range(r.between(2, 5))]
        old = [o for o in orders if UP_DAY - 3 <= w["orders"][o][0]["day"] < UP_DAY
               and any(x["sku"] in UP for x in w["orders"][o]) and not any(x["fault"] or x["parcel"] for x in w["orders"][o])]
        if day >= UP_DAY:
            asked.append(r.pick(old))
        for ms, order in zip(times(s, r, day, len(asked)), asked):
            rows = w["orders"][order]
            s.log("vat-reprints", "vp-1", ms, "INFO", "reprints", "receipt asked again order=%s lines=%d" % (order, len(rows)))
            for n, line in enumerate(rows):
                number += 1
                store.execute("INSERT INTO prints VALUES (?, ?, ?, ?, ?, ?)", (
                    "VP-%d" % number, order, line["id"], line["percent"], line["vat"], s.day(day)))
                w["printed"].append(("VP-%d" % number, ms + 1 + n,
                                     "line printed again print=VP-%d order=%s line=%s percent=%d vat=%d" % (
                                         number, order, line["id"], line["percent"], line["vat"]), line))
            w["prints"].append({"order": order, "day": day})
    store.commit()


def books(s, w):
    """The nightly entries and figures, as the released runs make them."""
    store, number = s.store(LS, "vat_books"), s.stream("entry first").between(810000, 830000)
    todo = []
    for module, rows in (("lines", w["lines"]),):
        grouped = {}
        for row in rows:
            key = (row["day"], row["receipt"], row["percent"])
            entry = grouped.setdefault(key, {"ref": row["receipt"], "order": row["order"], "kind": "sale", "shop": row["shop"],
                                             "percent": row["percent"], "cents": 0, "vat": 0, "day": row["day"], "of": []})
            entry["cents"], entry["vat"] = entry["cents"] + row["cents"], entry["vat"] + row["vat"]
            entry["of"].append(row)
        todo += grouped.values()
    for row in w["counter"]:
        todo += [{"ref": row["id"], "order": row["id"], "kind": "sale", "shop": row["shop"], "percent": percent, "cents": c,
                  "vat": t, "day": row["day"], "of": [row]} for percent, (c, t) in sorted(row["parts"].items())]
    for row in w["refunds"]:
        sign = -1 if row["kind"] == "refund" else 1
        todo.append({"ref": row["id"], "order": row["order"], "kind": row["kind"], "shop": row["shop"],
                     "percent": row["percent"], "cents": sign * row["cents"], "vat": -row["vat"], "day": row["day"],
                     "of": [row]})
    figures = s.store(LS, "vat_return")
    totals, last = {}, 0
    for day in range(FIRST + 1, 1):
        ms = s.at(day, "03:10") + 500
        new = sorted((e for e in todo if e["day"] == day - 1), key=lambda e: (e["ref"], e["percent"]))
        if day == FIRST + 1:
            new = sorted((e for e in todo if e["day"] < day), key=lambda e: (e["day"], e["ref"], e["percent"]))
        for entry in new:
            number += 1
            entry["id"], entry["made"] = "VB-%d" % number, ms + len(w["entries"]) % 60000
            entry["ms"] = entry["made"]
            store.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                entry["id"], entry["ref"], entry["order"], entry["kind"], entry["shop"], entry["percent"], entry["cents"],
                entry["vat"], s.day(entry["day"])))
            entry["message"] = "entry booked entry=%s ref=%s kind=%s shop=%s percent=%d cents=%d vat=%d" % (
                entry["id"], entry["ref"], entry["kind"], entry["shop"], entry["percent"], entry["cents"], entry["vat"])
            w["entries"].append(entry)
        s.log("vat-books", "vb-1", ms + 62000, "INFO", "books", "run finished entries=%d" % len(new))
        ms = s.at(day, "03:40") + 500
        for n, entry in enumerate(new):
            box = "low" if entry["percent"] == 9 else "high"
            month = s.day(entry["day"])[:7]
            c, t = totals.get((month, box), (0, 0))
            totals[(month, box)] = (c + entry["cents"], t + entry["vat"])
            entry.update(box=box, month=month, counted=ms + n)
            entry["count_message"] = "entry counted entry=%s box=%s cents=%d vat=%d" % (entry["id"], box, entry["cents"],
                                                                                       entry["vat"])
            last = int(entry["id"][3:])
        if new and ms >= s.at(LATER_DAY, "10:15"):
            s.log("vat-return", "vt-1", ms + len(new), "INFO", "return", "books read to entry=%s" % new[-1]["id"],
                  "after-move")
        s.log("vat-return", "vt-1", ms + len(new) + 5, "INFO", "return", "run finished entries=%d" % len(new))
    for (month, box), (c, t) in sorted(totals.items()):
        figures.execute("INSERT INTO figures VALUES (?, ?, ?, ?)", (month, box, c, t))
    figures.execute("INSERT INTO position VALUES ('books', ?)", (last,))
    figures.commit()
    store.commit()


def tag(s, w):
    """Writes the log lines that carry tags, and tags the records: what each fault spoiled, and what clears a suspicion."""
    layout, later = s.at(LAYOUT_DAY, "10:15"), s.at(LATER_DAY, "10:15")

    def tags(fault, made):
        return [fault] + (["before-layout"] if made < layout else []) + (["before-move"] if made < later else [])

    five = ("day", "till", "cap", "sign", "box")

    def mark(ident, *names):
        s.mark(ident, *names, *("rec-" + name for name in names if name in five))

    def line(job, host, ms, component, message, *names):
        s.log(job, host, ms, "INFO", component, message, *names, *("log-" + name for name in names if name in five))

    def wrong(entry):
        """The faults that make this entry itself wrong, not only another part of its receipt."""
        if entry["kind"] == "reversal":
            return {"sign"} if entry["vat"] else set()
        found = {x["fault"] for x in entry["of"] if x.get("fault")}
        if "till" in found and not any(x[3] == entry["percent"] != x[4] for one in entry["of"] for x in one["things"]):
            found.remove("till")
        return found & set(five)

    bad = {}  # receipt -> the fault of one of its lines
    for row in w["lines"]:
        if row["fault"]:
            names = tags(row["fault"], row["ms"])
            mark(row["id"], *names)
            mark(row["receipt"], *names)
            if row["fault"] == "day":
                mark(row["id"], "k-day-line")
                names = names + ["k-day-taxed"]
            bad[row["receipt"]] = row["fault"]
        else:
            names = ["after-layout"] if row["ms"] >= layout and row["id"].startswith("VL-") else []
            if names:
                mark(row["id"], *names)
        line(*row["log"], *names)
    for rows, totals in w["receipts"]:
        fault = bad.get(rows[0]["receipt"])
        after = ["after-layout"] if rows[0]["ms"] >= layout else []
        for one in totals:
            line(*one, *(tags(fault, one[2]) if fault else after if one[0] == "vat-receipts" else []))
    for ident, ms, message, row in w["printed"]:
        names = tags(row["fault"], row["ms"]) if row["fault"] else []
        if names:
            mark(ident, *names)
        line("vat-reprints", "vp-1", ms, "reprints", message, *names)
    for row in w["counter"]:
        if row["fault"]:
            mark(row["id"], *tags("till", row["ms"]), "k-till-receipt")
            for percent in row["parts"]:
                mark("%s %d" % (row["id"], percent), *tags("till", row["ms"]))
        for job, host, ms, component, message, off in row["lids"]:
            names = tags("till", ms) if row["fault"] and off else []
            if names and message.startswith("line scanned"):
                names.append("k-till-scanned")
            line(job, host, ms, component, message, *names)
    for row in w["refunds"]:
        fault = "cap" if row["fault"] == "cap" else "sign" if row["sign"] else None
        names = tags(fault, row["ms"]) if fault else []
        if fault:
            mark(row["id"], *names, "k-%s-refund" % fault)
        more = ["k-cap-made" if fault == "cap" else "k-sign-taken"] if fault else []
        line("vat-refunds", "vf-1", row["ms"], "refunds", row["message"], *names, *more)
        if row["asked"]:
            more = ["k-cap-asked"] if fault else []
            line("vat-refunds", "vf-1", row["ms"] - 40, "refunds", row["asked"], *names, *more)
    for entry in w["entries"]:
        faults = {x["fault"] for x in entry["of"] if x.get("fault")} | ({bad[entry["ref"]]} if entry["ref"] in bad else set())
        if entry["kind"] == "reversal" and entry["vat"]:
            faults = {"sign"}
            mark(entry["ref"], *tags("sign", entry["made"]))
        names = [name for fault in sorted(faults) for name in tags(fault, entry["made"])]
        itself = sorted(wrong(entry))
        if names:
            mark(entry["id"], *names, *("k-%s-entry" % fault for fault in itself))
        line("vat-books", "vb-1", entry["made"], "books", entry["message"], *names,
             *("k-%s-booked" % fault for fault in itself))
        if entry["box"] == "high" and entry["percent"] == 0:
            counted = tags("box", entry["counted"])
            mark(entry["id"], *counted, "k-box-entry")
            mark("%s high" % entry["month"], *counted, "k-box-figure")
            counted = counted + ["k-box-counted"]
        else:
            counted = [name for fault in sorted(faults & {"day", "till", "cap", "sign"})
                       for name in tags(fault, entry["counted"])] + ["k-%s-counted" % fault for fault in itself]
            if entry["counted"] >= later and not names:
                counted = ["after-move"]
                mark(entry["id"], "after-move")
        line("vat-return", "vt-1", entry["counted"], "return", entry["count_message"], *counted)


def background(s):
    hosts = (("vc-1", "vat-rates"), ("vr-1", "vat-receipts"), ("vr-2", "vat-receipts"), ("vk-1", "vat-counter"),
             ("vd-1", "vat-desk"), ("vf-1", "vat-refunds"), ("vp-1", "vat-reprints"), ("vb-1", "vat-books"),
             ("vt-1", "vat-return"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for minute in range(0, 24 * 60, 6):
                s.log(job, host, s.at(day) + minute * 60000 + r.between(0, 2000), "INFO", "main",
                      "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 12)):
            s.log("vat-receipts", "vr-1", s.at(day, "07:00") + r.between(0, 40000000), "WARN", "feed",
                  "orders arrive late seconds=%d" % r.between(20, 300))
        for _ in range(r.between(3, 8)):
            s.log("vat-books", "vb-1", s.at(day, "04:00") + r.between(0, 40000000), "WARN", "books",
                  "store busy, waited seconds=%d" % r.between(1, 20))


def complaints(s, w):
    """The numbered list of HB-2800: [(text, fault or None)], each from the records and with one thing behind it at most."""
    orders, used = w["orders"], set()
    touched = {}
    for row in w["lines"]:
        found = touched.setdefault(row["order"], set())
        if row["fault"]:
            found.add(row["fault"])
        if row["parcel"]:
            found.add("box")
    for row in w["counter"]:
        touched[row["id"]] = {row["fault"]} - {None}
    for row in w["refunds"]:
        if row["fault"]:
            touched[row["order"]].add(row["fault"])
        if row["kind"] == "reversal" and row["vat"]:
            touched[row["order"]].add("sign")

    def take(found, key, fault):
        item = next(x for x in found if x[key] not in used and touched[x[key]] == ({fault} if fault else set()))
        used.add(item[key])
        return item

    def name(row):
        return PRODUCTS[row["sku"]][0]

    def thing(row, skus):
        return next(x for x in row["things"] if x[0] in skus and x[3] != x[4])

    lines_of = lambda day, skus: [x for x in w["lines"] if x["shop"] != "phone" and x["day"] == day and x["sku"] in skus]
    tills = lambda days, skus: [x for x in w["counter"] if x["day"] in days and any(t[0] in skus and t[3] != t[4]
                                                                                    for t in x["things"])]
    refs = lambda test: [x for x in w["refunds"] if test(x)]
    out = []

    row = take(lines_of(UP_DAY, UP), "order", "day")
    out.append(("Shop in %s: order %s, the %s sold on %s has %d %% on the receipt. From that day it is 21." % (
        row["shop"].capitalize(), row["order"], name(row), s.day(row["day"]), row["percent"]), "day"))
    row = take(tills((-8, -7), UP), "id", "till")
    sku, _, _, percent, _ = thing(row, UP)
    out.append(("Point %s: the slip %s of %s says %d %% on the %s, our neighbour shop charges 21." % (
        row["point"], row["id"], s.day(row["day"]), percent, PRODUCTS[sku][0]), "till"))
    row = take(refs(lambda x: x["fault"] == "cap" and x["percent"] == 21), "order", "cap")
    out.append(("Shop in %s: order %s, money back for the %s, and more tax came off our account than the %s that went back "
                "can hold." % (row["shop"].capitalize(), row["order"], name(row["line"]), euro(row["cents"])), "cap"))
    row = take([x for x in w["lines"] if x["shop"] != "phone" and x["sku"] in UP and UP_DAY - 3 <= x["day"] < UP_DAY],
               "order", None)
    out.append(("Order %s, %s on %s with 9 %% tax, but that is a 21 %% thing, the customer read it in the paper." % (
        row["order"], name(row), s.day(row["day"])), None))
    row = take(refs(lambda x: x["kind"] == "reversal" and x["vat"] and x["day"] >= -6), "order", "sign")
    out.append(("Shop in %s: order %s, we took a refund back, the money came in again and the tax went off a second time." % (
        row["shop"].capitalize(), row["order"]), "sign"))
    row = take([x for x in w["lines"] if x["parcel"] and x["day"] >= -8], "order", "box")
    out.append(("Bookkeeper: the food bank parcel of order %s is counted with the sales that have tax at 21 %%." % row["order"],
                "box"))
    seen = [x for x in w["prints"] if x["day"] >= -2 and UP_DAY - 3 <= orders[x["order"]][0]["day"] < UP_DAY
            and any(l["sku"] in UP for l in orders[x["order"]])]
    one = take(seen, "order", None)
    out.append(("Order %s, printed the receipt again the other day and the %s still says 9 %%. So it is still not sorted?" % (
        one["order"], name(next(l for l in orders[one["order"]] if l["sku"] in UP))), None))
    row = take(lines_of(DOWN_DAY, ("P-401",)) or lines_of(DOWN_DAY, DOWN), "order", "day")
    out.append(("Order %s, %s on %s, the receipt has %d %% on them." % (row["order"], name(row), s.day(row["day"]),
                                                                      row["percent"]), "day"))
    row = take(tills((-4, -3, -2), DOWN), "id", "till")
    sku = thing(row, DOWN)[0]
    out.append(("Slip %s at the counter: %s taxed at 21 %% after the change, the customer showed it to us." % (
        row["id"], PRODUCTS[sku][0]), "till"))
    row = take(refs(lambda x: x["kind"] == "refund" and not x["fault"] and x["percent"] == 21 and x["cents"] == 100
                    and not x["back"]), "order", None)
    out.append(("Order %s, 1.00 paid back on the %s, and the shop only got 0.17 tax off. Should that not be 0.21?" % (
        row["order"], name(row["line"])), None))
    row = take(refs(lambda x: x["fault"] == "cap" and x["percent"] == 9), "order", "cap")
    out.append(("Order %s, bookkeeper: the tax on the money paid back for the %s is bigger than fits that money." % (
        row["order"], name(row["line"])), "cap"))
    two = [{"order": order} for order, rows in sorted(orders.items()) if rows[0]["shop"] != "phone" and rows[0]["day"] >= -3
           and {9, 21} <= {x["percent"] for x in rows}]
    one = take(two, "order", None)
    out.append(("Order %s, two kinds of tax on one receipt. Which one is right?" % one["order"], None))
    row = take(refs(lambda x: x["kind"] == "reversal" and x["vat"] and x["day"] < -4), "order", "sign")
    out.append(("Bookkeeper: order %s, a refund was taken back, and in our books the tax of it is negative on both rows." %
                row["order"], "sign"))
    row = take(lines_of(DOWN_DAY, ("P-402",)) or lines_of(DOWN_DAY, DOWN), "order", "day")
    out.append(("Shop in %s: order %s, the %s of %s went out with the old rate." % (
        row["shop"].capitalize(), row["order"], name(row), s.day(row["day"])), "day"))
    row = take([x for x in w["lines"] if x["parcel"] and x["day"] < -5], "order", "box")
    out.append(("Office: order %s had a parcel for the food bank, we find its amount among the sales at the general rate." %
                row["order"], "box"))
    wine = [x for x in w["counter"] if x["day"] >= -6 and any(t[0] == "P-301" for t in x["things"])]
    row = take(wine, "id", None)
    out.append(("Slip %s: 21 %% on a bottle of red wine at the counter, the customer says it used to be less." % row["id"],
                None))
    row = take(tills((-6, -5, -4, -3, -2), UP), "id", "till")
    sku = thing(row, UP)[0]
    out.append(("Point %s: slip %s, the %s at 9 %% again, it has been 21 for a while now." % (
        row["point"], row["id"], PRODUCTS[sku][0]), "till"))
    row = take(refs(lambda x: x["kind"] == "refund" and x["line"]["sku"] in UP and x["line"]["day"] < UP_DAY <= x["day"]
                    and not x["back"]), "order", None)
    out.append(("Shop in %s: the money back on order %s took 9 %% tax off us, and %s is 21 %%." % (
        row["shop"].capitalize(), row["order"], name(row["line"])), None))
    row = take(refs(lambda x: x["fault"] == "cap" and x["day"] >= -4), "order", "cap")
    out.append(("Order %s, they gave %s back, and the tax on that refund is the tax of a bigger amount." % (
        row["order"], euro(row["cents"])), "cap"))
    row = take([x for x in w["lines"] if x["sku"] == COCOA and x["day"] >= -3 and x["shop"] != "phone"], "order", None)
    out.append(("Order %s, cocoa drink still at 9 %%, everybody says it goes to 21." % row["order"], None))
    return out


def tracker(s, lines):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2800, "bug", "open", s.at(-3, "09:10"), "Tax on receipts, one list",
             "Shops, customers and the office. I keep them in one list, so that nothing is lost, and add to it.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "10:30"),
               "Since last week the receipts have a new layout with the tax per rate (vat-receipts 1.2.0). That is new code adding "
               "up tax, I would look there first."),
              ("Sanne de Wit", s.at(-2, "09:45"),
               "Or the return figures: they were moved to a later hour last week (vat-return 1.1.0), so they could be reading the "
               "books halfway."),
              ("Sanne de Wit", s.at(-1, "16:20"), "20 now. Some of them may well be nothing, people are jumpy since the rates "
               "changed. Each one who wrote wants an answer, so for each we need to know what it was.")], links=(2801, 2807))
    s.ticket(2801, "task", "done", s.at(-20, "10:00"), "Rate changes come from the tool of the product office",
             "The office gets its own tool for rates. From now they give the first day of a new rate, and can set one weeks ahead "
             "instead of typing it the evening before.",
             [("Mirela Dobre", s.at(-13, "16:40"), "The catalogue takes what the tool sends. The older rows are moved over to the same "
               "reading."),
              ("Noor Haddou", s.at(-12, "11:00"), "On in production.")], links=(2803,))
    s.ticket(2802, "task", "done", s.on("2026-01-14T09:30"), "Who types in a new rate",
             "The product office, the evening before it starts. The column on the product is set at once, so the counter and the "
             "phone desk have it the next morning, and the rows of changes keep the history.",
             [("Mirela Dobre", s.on("2026-01-15T17:00"), "That is how it works now, for all of them.")])
    s.ticket(2803, "task", "done", s.at(-16, "14:00"), "Sugar drinks to the general rate, baby care to the low one",
             "The law: lemonade and iced tea at 21 %% from %s. Baby wipes and sun lotion at 9 %% from %s. Cocoa drink follows on "
             "%s." % (s.day(UP_DAY), s.day(DOWN_DAY), s.day(AHEAD_DAY)),
             [("Noor Haddou", s.at(-11, "09:00"), "First two are set in the tool.")])
    s.ticket(2804, "task", "done", s.at(-17, "11:20"), "Food bank parcels",
             "From %s a customer can buy a parcel for the food bank. There is no tax on it. On the return form these belong on the "
             "line for sales with no tax, `zero`, not with the others." % s.day(PARCEL_DAY),
             [("Noor Haddou", s.at(-10, "08:10"), "On sale.")])
    s.ticket(2805, "task", "done", s.at(-9, "13:30"), "Round up what we give back",
             "When something was wrong with an order, support gives back a whole euro amount rather than the odd cents. Type the "
             "round amount; the program gives no more than was paid anyway.",
             [("Sanne de Wit", s.at(-7, "08:30"), "We start today.")])
    s.ticket(2806, "task", "done", s.at(-15, "10:40"), "Take back a refund that went out by mistake",
             "A button for support. The money counts again and so does the tax.",
             [("Sander Kuipers", s.at(-8, "08:05"), "The button is there.")])
    s.ticket(2807, "task", "open", s.at(-5, "11:15"), "Tax figures for the quarter",
             "On %s I hand the books of the shops and the figures of the return to the accountant, as they stand then. What is under "
             "the wrong rate, with the wrong tax or in the wrong box by then goes in like that." % s.day(5))
    s.ticket(2808, "task", "open", s.at(-6, "15:10"), "Phone desk and the new rates",
             "The desk has its own little program for receipts. Somebody should see to it that the phone orders get the same rates as "
             "the others, and that what it has made is right as well.",
             [("Mirela Dobre", s.at(-6, "16:00"), "It reads the catalogue like the counter does, as far as I know.")])
    s.ticket(2809, "task", "done", s.on("2026-02-05T09:20"), "A customer wants the reprint to show the new rate",
             "Asked at the desk after a change of rate.",
             [("Noor Haddou", s.on("2026-02-05T14:30"), "No. A reprint shows what was charged, that is what was paid to the state.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("vat-rates", CO, "1.0.0", RATES, "Mirela Dobre", -61, -60)
    out("vat-receipts", CO, "1.0.0", RECEIPTS, "Mirela Dobre", -60, -59)
    out("vat-counter", CO, "1.0.0", TILL, "Mirela Dobre", -58, -57)
    out("vat-desk", CO, "1.0.0", DESK, "Mirela Dobre", -56, -55)
    out("vat-refunds", SW, "1.0.0", "vat: a refund gives the tax back", "Sander Kuipers", -55, -54)
    out("vat-books", LS, "1.0.0", "vat: the tax in the books of the shops", "Noor Haddou", -53, -52)
    out("vat-return", LS, "1.0.0", BOXES, "Noor Haddou", -50, -49)
    out("vat-reprints", SW, "1.0.0", "vat: print a receipt again", "Sander Kuipers", -46, -45)
    out("vat-refunds", SW, "1.1.0", CAP, "Sander Kuipers", -39, -38)
    out("vat-counter", CO, "1.1.0", SCANNED, "Mirela Dobre", -26, -25)
    out("vat-desk", CO, "1.1.0", "desk: say when an order has a receipt already", "Mirela Dobre", -19, -18)
    out("vat-rates", CO, "1.1.0", TOOL, "Mirela Dobre", -13, TOOL_DAY)
    out("vat-books", LS, "1.1.0", BACK, "Noor Haddou", -10, -9)
    out("vat-reprints", SW, "1.1.0", "reprints: say who asked", "Sander Kuipers", -17, -16)
    out("vat-receipts", CO, "1.2.0", LAYOUT, "Mirela Dobre", -7, LAYOUT_DAY, "release-layout")
    out("vat-return", LS, "1.1.0", LATER, "Noor Haddou", -6, LATER_DAY, "release-move")


def build(s):
    w = {"orders": {}, "lines": [], "counter": [], "refunds": [], "prints": [], "entries": [], "receipts": [], "printed": []}
    catalogue(s)
    sales(s, w)
    counter(s, w)
    refunds(s, w)
    reprints(s, w)
    books(s, w)
    tag(s, w)
    background(s)
    lines = complaints(s, w)
    tracker(s, lines)
    releases(s)
    first = lambda days: tuple(s.day(d) for d in sorted({x for day in days for x in (day, day + 1) if x < 0}))
    worst = lambda name, rows: min(x["day"] for x in rows if x.get("fault") == name)
    both = lambda name: ("rec-" + name, "log-" + name)  # a spoiled record and a log line
    s.fault("day", [(CO, RECEIPTS, [_RECEIPT]), (CO, TOOL, [_TAKE, _RECEIPT])], first([worst("day", w["lines"])]),
            both("day"))
    s.fault("till", [(CO, TILL, [_TILL]), (CO, TOOL, [_TAKE, _TILL])], first([worst("till", w["counter"])]), both("till"))
    s.fault("cap", (SW, CAP, [_REFUND]), first([worst("cap", w["refunds"])]), both("cap"))
    s.fault("sign", (LS, BACK, [_BOOK]), first([min(e["day"] for e in w["entries"] if e["kind"] == "reversal" and e["vat"])]),
            both("sign"))
    s.fault("box", (LS, BOXES, [_RUN]), first([min(e["day"] for e in w["entries"] if e["percent"] == 0)]), both("box"))
    s.lead("layout", "the new layout of the receipt, vat-receipts 1.2.0", r"layout|per rate|vat-receipts 1\.2\.0",
           ["before-layout", "release-layout", "after-layout"])
    s.lead("later", "the return run moved to a later hour, vat-return 1.1.0",
           r"later hour|after the books|vat-return 1\.1\.0|halfway|moved", ["before-move", "release-move", "after-move"])
    s.neighbour(CO, DESK)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)


NOT_SINCE = {
    "cap": {-12: "the day a line was sold that money was given back for later: the line itself is as it should be"},
    "day": {day: "the day a receipt was printed again: a reprint shows what was charged and nothing was made wrong"
            for day in (-7, -4)},
}
