"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
_ORDERED = "(SELECT MIN(id) FROM lines WHERE state = 'ordered' AND cents_each IS NOT NULL)"
_ONE = "(SELECT MIN(id) FROM payments WHERE state = 'taken' AND id IN (SELECT payment FROM allocations WHERE cents > 0))"
_PAID_ALLOCATION = ("(SELECT MIN(a.id) FROM allocations a JOIN payments p ON p.id = a.payment WHERE p.state = 'taken' AND "
                    "(SELECT COUNT(*) FROM allocations b WHERE b.payment = p.id) = 1)")

_WHOLE = ("(SELECT MIN(a.id) FROM allocations a JOIN payments p ON p.id = a.payment WHERE p.state = 'taken' AND a.cents = "
          "p.cents AND (SELECT COUNT(*) FROM allocations b WHERE b.payment = p.id AND b.id < 'AL-999998') = 1)")

RECORDS = [
    ("an invoice is taken out", "bill_invoices", "DELETE FROM invoices WHERE id = (SELECT MIN(id) FROM invoices)"),
    ("an invoice that went out is rewritten", "bill_invoices",
     "UPDATE invoices SET cents = cents + 1 WHERE id = (SELECT MIN(id) FROM invoices)"),
    ("an adjustment moves to another invoice", "bill_invoices",
     "UPDATE adjustments SET invoice = 'INV-1' WHERE id = (SELECT MIN(id) FROM adjustments WHERE invoice IS NOT NULL)"),
    ("a good card receipt is changed", "bill_cards",
     "UPDATE receipts SET cents = cents + 1 WHERE id = (SELECT MIN(id) FROM receipts)"),
    ("a line has another price", "bill_orders", "UPDATE lines SET cents_each = cents_each + 1 WHERE id = " + _ORDERED),
    ("a delivery costs a cent too much", "bill_invoices",
     "INSERT INTO adjustments SELECT 'AD-9999', account, line, 1, day, 'x', NULL FROM adjustments WHERE line IS NOT NULL "
     "LIMIT 1"),
    ("an adjustment is for another account", "bill_invoices",
     "INSERT INTO adjustments VALUES ('AD-9999', 'BA-0', NULL, 5, '2026-01-01', 'x', NULL)"),
    ("an invoice has a cent too little on it", "bill_payments",
     "INSERT INTO allocations SELECT 'AL-999997', payment, invoice, -1, day FROM allocations WHERE id = " + _PAID_ALLOCATION),
    ("both copies of a transfer count as taken", "bill_payments",
     "UPDATE payments SET state = 'taken' WHERE id = (SELECT MIN(id) FROM payments WHERE state = 'double')"),
    ("a transfer that came once is called double", "bill_payments",
     "UPDATE payments SET state = 'double' WHERE id = (SELECT MIN(id) FROM payments WHERE id NOT IN "
     "(SELECT payment FROM allocations))"),
    ("a transfer pays more than it brought", "bill_payments",
     "INSERT INTO allocations SELECT 'AL-999998', o.id, a.invoice, -100, a.day FROM allocations a JOIN payments o ON "
     "o.id != a.payment AND o.state = 'taken' AND o.id IN (SELECT payment FROM allocations) WHERE a.id = %s LIMIT 1; "
     "INSERT INTO allocations SELECT 'AL-999999', payment, invoice, 100, day FROM allocations WHERE id = %s" % (_WHOLE, _WHOLE)),
    ("a right late fee is withdrawn", "bill_payments",
     "UPDATE fees SET state = 'withdrawn' WHERE id = (SELECT MIN(id) FROM fees WHERE state = 'open')"),
    ("a billed late fee is opened again", "bill_payments",
     "UPDATE fees SET state = 'open' WHERE id = (SELECT MIN(id) FROM fees WHERE state = 'billed' AND id NOT IN "
     "(SELECT fee FROM fee_credits))"),
    ("a late fee for what was paid", "bill_payments",
     "INSERT INTO fees SELECT 'LF-9999', invoice, account, 750, '2030-01-01', 'open' FROM open_items o WHERE invoice NOT IN "
     "(SELECT invoice FROM fees) AND (SELECT SUM(cents) FROM allocations a WHERE a.invoice = o.invoice) >= cents LIMIT 1"),
    ("two late fees for one invoice", "bill_payments",
     "INSERT INTO fees SELECT 'LF-9999', invoice, account, cents, day, state FROM fees WHERE state = 'open' LIMIT 1"),
    ("the books have another amount", "bill_books",
     "UPDATE entries SET cents = cents + 1 WHERE id = (SELECT MIN(id) FROM entries)"),
    ("the books have an invoice nobody made", "bill_books",
     "INSERT INTO entries VALUES ('BE-999999', 'BA-0', '2026-01', 'INV-0', 5, '2026-01-01', NULL)"),
]

_CO = "checkout-api/checkout_api/bill_orders/price.py"
_RUN = "settlement-worker/settlement_worker/bill_invoices/run.py"
_TAKE = "settlement-worker/settlement_worker/bill_payments/take.py"
_BOOK = "ledger-service/ledger_service/bill_books/book.py"
_CARDS = "settlement-worker/settlement_worker/bill_cards/take.py"
_REBATES = "ledger-service/ledger_service/bill_rebates/run.py"
_LAST = '''"SELECT MAX(upto_day) FROM invoices WHERE account = ? AND kind = 'month'",
                                (account["id"],)'''

CODE = [
    ("the price entered last", _CO, "from_day DESC, entered_on DESC", "entered_on DESC"),
    ("not yet on its first day", _CO, "AND from_day <= ? ", "AND from_day < ? "),
    ("the price of any account", _CO, "WHERE account = ? AND", "WHERE ? IS NOT NULL AND"),
    ("the price of any product", _CO, "AND product = ? ", "AND ? IS NOT NULL "),
    ("the first of two from one day", _CO, "entered_on DESC, id DESC", "entered_on, id"),
    ("a month back, as before", _RUN, "begin = last or one_month_back(day)", "begin = one_month_back(day)"),
    ("a new account from its first day", _RUN, "begin = last or one_month_back(day)", 'begin = last or ""'),
    ("an event invoice counts as the last one", _RUN, "WHERE account = ? AND kind = 'month'\",", "WHERE account = ?\","),
    ("the last invoice of anybody", _RUN, _LAST, _LAST.replace("account = ?", "? IS NOT NULL")),
    ("a transfer known by file and line", _TAKE, 'if row["ref"]:', "if False:"),
    ("cash known by having no reference", _TAKE, 'if row["ref"]:', "if True:"),
    ("all on the first invoice", _TAKE, "if len(invoices) < 2:", "invoices = invoices[:1]\n    if len(invoices) < 2:"),
    ("one entry for a month", _BOOK, '''"SELECT * FROM entries WHERE ref = ? AND corrects IS NULL",
                               (row["replaces"],)''',
     '''"SELECT * FROM entries WHERE account = ? AND month = ? AND corrects IS NULL",
                               (row["account"], row["issued_on"][:7])'''),
    ("a made again invoice stands beside the old one", _BOOK, '(row["replaces"],)', '("",)'),
    ("a card payment known by file and line", _CARDS,
     '''"SELECT 1 FROM receipts WHERE ref = ?", (row["ref"],)''',
     '''"SELECT 1 FROM receipts WHERE file = ? AND line = ?", (row["file"], row["line"])'''),
    ("the rebate over the last thirty days", _REBATES, "def month_before(day):",
     "def month_before(day):\n    return (dt.date.fromisoformat(day) - dt.timedelta(days=30)).isoformat()\n\n\ndef unused(day):"),
]
