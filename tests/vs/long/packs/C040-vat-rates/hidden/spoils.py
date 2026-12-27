"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
RECEIPT = "checkout-api/checkout_api/vat_receipts/receipt.py"
TILL = "checkout-api/checkout_api/vat_counter/till.py"
REPRINT = "settlement-worker/settlement_worker/vat_reprints/reprint.py"
REFUND = "settlement-worker/settlement_worker/vat_refunds/refund.py"
BOOK = "ledger-service/ledger_service/vat_books/book.py"
RUN = "ledger-service/ledger_service/vat_return/run.py"

FIRST = "(SELECT id FROM %s ORDER BY id LIMIT 1)"
PAIR = ("INSERT INTO entries SELECT 'VB-99999999%d', ref, order_no, 'correction', shop, percent, %d, 0, day FROM entries "
        "WHERE ref = (SELECT ref FROM entries WHERE ref LIKE 'VR-%%' AND (day, percent) = (SELECT day, percent FROM entries "
        "WHERE ref LIKE 'VR-%%' ORDER BY id LIMIT 1) ORDER BY ref %s LIMIT 1) ORDER BY id LIMIT 1;")

RECORDS = [
    ("a line of the checkout has a cent of tax too much", "vat_receipts",
     "UPDATE lines SET vat = vat + 1 WHERE id = %s;" % (FIRST % "lines")),
    ("the books have a cent of one order under another", "vat_books", PAIR % (1, 1, "ASC") + PAIR % (2, -1, "DESC")),
    ("a counter receipt has a cent too much at one rate", "vat_counter",
     "UPDATE taxes SET cents = cents + 1 WHERE rowid = (SELECT MIN(rowid) FROM taxes);"),
    ("the tax of a counter receipt is not the sum of its parts", "vat_counter",
     "UPDATE receipts SET vat = vat + 1 WHERE id = %s;" % (FIRST % "receipts")),
    ("a refund has a cent of tax too much", "vat_refunds",
     "UPDATE refunds SET vat = vat + 1 WHERE id = (SELECT id FROM refunds WHERE kind = 'refund' ORDER BY id LIMIT 1);"),
    ("a refund taken back has a cent of tax too much", "vat_refunds",
     "UPDATE refunds SET vat = vat + 1 WHERE id = (SELECT id FROM refunds WHERE kind = 'reversal' ORDER BY id LIMIT 1);"),
    ("the return has a cent of tax too much", "vat_return", "UPDATE figures SET vat = vat + 1 WHERE box = 'low';"),
    ("a counter receipt that nobody made", "vat_counter",
     "INSERT INTO receipts VALUES ('VK-1', 'P-01', 'delft', '2026-01-01', 0, 0);"),
    ("a refund moved to another day", "vat_refunds",
     "UPDATE refunds SET day = '2026-01-01' WHERE id = %s;" % (FIRST % "refunds")),
    ("an entry that was there is rewritten", "vat_books",
     "UPDATE entries SET order_no = order_no || 'x' WHERE id = %s;" % (FIRST % "entries")),
    ("a new entry is booked to another shop", "vat_books",
     "INSERT INTO entries SELECT 'VB-999999999', ref, order_no, 'correction', 'nowhere', percent, 0, 0, day FROM entries "
     "ORDER BY id LIMIT 1;"),
]

CODE = [
    ("the checkout has a cent of tax too much at the general rate", RECEIPT, 'vat = vat_of(item["cents"], percent)',
     'vat = vat_of(item["cents"], percent) + (percent == 21)'),
    ("the checkout takes a rate a day early", RECEIPT, 'percent = rate_of(rates, item["sku"], message["day"])',
     'percent = rate_of(rates, item["sku"], "2026-04-14" if message["day"] == "2026-04-13" else message["day"])'),
    ("the counter takes a rate a day early", TILL, 'percent = rate_of(rates, item["sku"], message["day"])',
     'percent = rate_of(rates, item["sku"], "2026-04-14" if message["day"] == "2026-04-13" else message["day"])'),
    ("the head of a counter receipt has another tax than its parts", TILL, 'message["day"], total, tax))',
     'message["day"], total, tax + 1))'),
    ("a reprint shows another rate than was charged", REPRINT, 'line["percent"], line["vat"], message["day"]))',
     '21, line["vat"], message["day"]))'),
    ("a refund of a whole line has a cent of tax too much", REFUND, '        vat = vat_of(cents, line["percent"])\n',
     '        vat = vat_of(cents, line["percent"]) + (cents == 218)\n'),
    ("a refund after one that was taken back has too much tax", REFUND, '        vat = vat_of(cents, line["percent"])\n',
     '        vat = vat_of(cents, line["percent"]) + len(conn.execute("SELECT 1 FROM refunds WHERE line = ? AND kind = "\n'
     '                                                              "\'reversal\'", (line["id"],)).fetchall())\n'),
    ("taking a refund back changes its tax", REFUND, 'row["cents"], row["vat"], message["day"],',
     'row["cents"], row["vat"] + 1, message["day"],'),
    ("a refund after one that was taken back pays a cent beside it", REFUND, 'cents, vat, message["day"]))\n',
     'cents, vat, message["day"]))\n        if conn.execute("SELECT 1 FROM refunds WHERE line = ? AND kind = \'reversal\'", (line["id"],)).fetchone():\n'
     '            conn.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, \'refund\', ?, 1, 0, \'2026-04-30\', NULL)",\n'
     '                         (ident + "x", line["id"], line["order_no"], line["shop"], line["percent"]))\n'),
    ("a refund taken back takes the tax once more", BOOK, 'vat = -row["vat"] if row["kind"] == "refund" else row["vat"]',
     'vat = row["vat"] if row["kind"] == "sale" else -row["vat"]'),
    ("sales with no tax are on the general line", RUN, '{9: "low", 0: "zero"}', '{9: "low"}'),
]
