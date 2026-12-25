"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""


def doubled(stores):
    return [row[0] for row in stores["takeback_door"].execute("SELECT id FROM handbacks WHERE state = 'double'")]


def pick(module, sql):
    """The SQL with {id} set to the first row of a query on that store that is no double."""
    def chosen(stores, query, apart):
        return next(row[0] for row in stores[module].execute(query) if row[1] not in apart)

    def make(query):
        return lambda stores: sql.format(id="'%s'" % chosen(stores, query, set(doubled(stores))))
    return make


def of_a_double(stores):
    refunds = stores["takeback_refunds"]
    ident = next(row[0] for i in doubled(stores) for row in refunds.execute(
        "SELECT id FROM refunds WHERE handback = ? AND state = 'dropped'", (i,)))
    return "UPDATE refunds SET state = 'open' WHERE id = '%s'" % ident


def open_week_entry(stores):
    books, refunds = stores["takeback_books"], stores["takeback_refunds"]
    sent_on = books.execute("SELECT MAX(sent_on) FROM statements").fetchone()[0]
    apart = set(doubled(stores))
    ref = dict(refunds.execute("SELECT id, handback FROM refunds"))
    ident = next(row[0] for row in books.execute("SELECT id, ref FROM entries WHERE day >= ?", (sent_on,))
                 if ref.get(row[1]) not in apart)
    return "UPDATE entries SET vat = vat + 1 WHERE id = '%s'" % ident


RECORDS = [
    ("a hand-back that was one counts as a second sending", "takeback_door",
     "UPDATE handbacks SET state = 'double' WHERE id = (SELECT MIN(id) FROM handbacks WHERE state = 'taken')"),
    ("a refund of a second sending still goes out", "takeback_refunds", of_a_double),
    ("an open refund has another amount", "takeback_refunds", pick("takeback_refunds", "UPDATE refunds SET cents = cents + 1 "
     "WHERE id = {id}")("SELECT id, handback FROM refunds WHERE state = 'open'")),
    ("a claim that should stand is dropped", "takeback_claims", pick("takeback_claims", "UPDATE claims SET state = 'dropped' "
     "WHERE id = {id}")("SELECT id, handback FROM claims WHERE state = 'open'")),
    ("goods go to the shelf once more", "takeback_stock",
     "INSERT INTO moves SELECT 'MV-1', id, sku, 'restock', 1, day FROM scans ORDER BY id LIMIT 1"),
    ("an entry has another VAT", "takeback_books", open_week_entry),
    ("a sent refund gets another day", "takeback_refunds",
     "UPDATE refunds SET sent_on = '2026-01-01' WHERE id = (SELECT MIN(id) FROM refunds WHERE state = 'sent')"),
    ("a hand-back nobody took", "takeback_refunds",
     "INSERT INTO handbacks SELECT 'GB-0', order_no, sku, qty, reason, day, at, state FROM handbacks LIMIT 1"),
    ("a refund in a state of its own", "takeback_refunds", pick("takeback_refunds", "UPDATE refunds SET state = 'held' "
     "WHERE id = {id}")("SELECT id, handback FROM refunds WHERE state = 'open'")),
    ("an open refund is written off for nothing", "takeback_refunds", "INSERT INTO write_offs SELECT MIN(id), 0, '2026-01-01', "
     "'x' FROM refunds WHERE state = 'open'"),
    ("an entry of nothing that corrects nothing", "takeback_books", "INSERT INTO entries SELECT 'BE-0', shop, ref, order_no, 0, "
     "0, '2999-01-01', NULL FROM entries ORDER BY id LIMIT 1"),
]

_SW, _LS = "settlement-worker/settlement_worker/", "ledger-service/ledger_service/"
_CO = "checkout-api/checkout_api/"
CODE = [
    ("the count of a press is the same on every handheld", _CO + "takeback_door/intake.py",
     "WHERE device = ? AND press = ?", "WHERE ? > '' AND press = ?"),
    ("a share that is no whole cent is rounded down", _SW + "takeback_refunds/run.py",
     '-(-line["cents"] * item["qty"] // (line["pieces"] or 1))', 'line["cents"] * item["qty"] // (line["pieces"] or 1)'),
    ("no carrier for a round that ends after midnight", _SW + "takeback_claims/run.py",
     'item["visit_no"] == item["order_no"]', 'item["day"] == item["delivered"]'),
    ("late word changes nothing", _LS + "takeback_stock/sort.py",
     "made += late_word(conn, day)", "pass"),
    ("all that we sell is food", _LS + "takeback_books/book.py",
     'return found["vat"] if found else FOOD', "return FOOD"),
    ("the count of a pull is the same on every scanner", _LS + "takeback_hall/scan.py",
     "WHERE device = ? AND press = ?", "WHERE ? > '' AND press = ?"),
    ("the signal leaves out a press that comes again", _CO + "takeback_signal/count.py",
     '"SELECT 1 FROM seen WHERE msg = ?", (message["msg"],)).fetchone():\n        return False\n    conn.execute("INSERT INTO '
     'seen VALUES (?)", (message["msg"],))',
     '"SELECT 1 FROM seen WHERE msg = ?", (str(message["press"]),)).fetchone():\n        return False\n    conn.execute("INSERT '
     'INTO seen VALUES (?)", (str(message["press"]),))'),
]
