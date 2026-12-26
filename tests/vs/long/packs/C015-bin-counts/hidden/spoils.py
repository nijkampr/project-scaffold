"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
SEALED = "SELECT hall, bin, sku FROM counts WHERE diff > qty - book"
OTHER = ("SELECT hall, bin, sku FROM counts WHERE diff < qty - book AND (hall, bin, sku) NOT IN (%s)" % SEALED)
OPEN = "(SELECT id FROM proposals WHERE state = 'open' ORDER BY id LIMIT 1)"
SENT = "(SELECT id FROM refunds WHERE state = 'sent' ORDER BY id LIMIT 1)"
DUE = "(SELECT id FROM refunds WHERE state = 'open' ORDER BY id LIMIT 1)"

RECORDS = [
    ("a bin with a sealed case has a piece too many", "bin_counts",
     "UPDATE stock SET free = free + 1 WHERE (hall, bin, sku) IN (%s ORDER BY at DESC LIMIT 1)" % SEALED),
    ("a bin with sold goods in it has a piece too many", "bin_counts",
     "UPDATE stock SET free = free + 1 WHERE (hall, bin, sku) IN (%s ORDER BY at DESC LIMIT 1)" % OTHER),
    ("a shop gets a find that nobody counted", "bin_writeoffs",
     "INSERT INTO entries SELECT 'WE-999999', shop, line, 'correction', 1, 100, day, 'put-right', id FROM entries "
     "ORDER BY day DESC, id DESC LIMIT 1"),
    ("an open order asks for a piece too many", "bin_reorder",
     "UPDATE proposals SET pieces = pieces + 1 WHERE id = " + OPEN),
    ("an open refund is a cent too high", "bin_shorts", "UPDATE refunds SET cents = cents + 1 WHERE id = " + DUE),
    ("a refund that went to the bank gets another day", "bin_shorts",
     "UPDATE refunds SET sent_on = '2026-01-01' WHERE id = " + SENT),
]

_CO = "checkout-api/checkout_api/"
CODE = [
    ("a case counts as one piece", _CO + "bin_counts/take.py", 'message["qty"] * found["units"]', 'message["qty"]'),
    ("sold goods that are still there are a find", _CO + "bin_counts/close.py", 'row["qty"] - book - held, row["line"]',
     'row["qty"] - book, row["line"]'),
    ("a recount is booked beside the first count", "ledger-service/ledger_service/bin_writeoffs/book.py",
     'last[(row["round"], row["hall"], row["bin"], row["sku"])] = row', 'last[row["line"]] = row'),
    ("the price is that of the bin", "ledger-service/ledger_service/bin_writeoffs/book.py",
     "    if own:\n        return own", "    if False:\n        return own"),
    ("a short line is refunded whatever the second bin gave", "settlement-worker/settlement_worker/bin_shorts/run.py",
     'short[row["id"]] * row["cents"]', '(row["wanted"] - row["picked"]) * row["cents"]'),
    ("a case is put away as one piece", _CO + "bin_receipts/goods.py", 'message["qty"] * found["units"]', 'message["qty"]'),
    ("another shop of a shared bin pays", "settlement-worker/settlement_worker/bin_rent/charge.py",
     "ORDER BY rowid LIMIT 1", "ORDER BY shop LIMIT 1"),
    ("a bin that was scanned twice is one line of work", "ledger-service/ledger_service/bin_accuracy/figures.py",
     "COUNT(line) AS n", "COUNT(DISTINCT bin) AS n"),
]
