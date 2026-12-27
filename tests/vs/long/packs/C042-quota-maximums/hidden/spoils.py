"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""


def one(stores, module, sql):
    return stores[module].execute(sql).fetchone()[0]


def removal(stores, trait):
    """A make-good of one kind only: of a removal judged by a maximum that no longer held, or by no such thing."""
    return one(stores, "quota_picks", "SELECT m.removal FROM makegoods m JOIN removals r ON r.id = m.removal ORDER BY m.removal")


def refund(stores, where, order="f.id"):
    return one(stores, "quota_refunds", "SELECT f.id FROM refunds f WHERE %s ORDER BY %s LIMIT 1" % (where, order))


def of(module, sql, **pick):
    """The SQL with ids from the stores as they are: name=(module, query)."""
    def fill(stores):
        return sql.format(**{name: "'%s'" % one(stores, source, query) for name, (source, query) in pick.items()})
    return fill


_GOOD = ("quota_picks", "SELECT removal FROM makegoods ORDER BY removal LIMIT 1")
_RIGHT = ("quota_picks", "SELECT id FROM removals WHERE units > 0 AND id NOT IN (SELECT removal FROM makegoods) "
          "ORDER BY id DESC LIMIT 1")
_SORRY = ("quota_notices", "SELECT id FROM notices WHERE kind = 'sorry' ORDER BY id LIMIT 1")
_TOLD = ("quota_notices", "SELECT ref FROM notices WHERE kind = 'taken' ORDER BY id LIMIT 1")
_SENT = ("quota_refunds", "SELECT id FROM refunds WHERE state = 'sent' AND removal NOT IN (SELECT removal FROM by_hand) "
         "ORDER BY id LIMIT 1")
_OPEN = ("quota_refunds", "SELECT id FROM refunds WHERE state = 'open' AND corrects IS NULL ORDER BY id LIMIT 1")
_HAND = ("quota_refunds", "SELECT removal FROM by_hand ORDER BY removal LIMIT 1")
_MORE = ("quota_refunds", "SELECT id FROM refunds WHERE corrects IS NOT NULL ORDER BY id LIMIT 1")
_NIGHT = ("quota_refunds", "SELECT id FROM refunds WHERE made_on > (SELECT MAX(day) FROM facts) ORDER BY id LIMIT 1")
_FIRST_WEEK = ("quota_books", "SELECT id FROM entries WHERE kind = 'refund' AND ref LIKE 'QF-%' ORDER BY day, id LIMIT 1")
_TILL = ("quota_books", "SELECT id FROM entries WHERE ref LIKE 'TL-%' ORDER BY day, id LIMIT 1")
_LATE = ("quota_books", "SELECT id FROM entries e WHERE ref LIKE 'TL-%' AND day != (SELECT day FROM incoming i WHERE "
         "i.ref = e.ref) ORDER BY id LIMIT 1")
_LATE_PICKS = ("quota_books", "SELECT id FROM entries e WHERE ref LIKE 'QF-%' AND day != (SELECT day FROM incoming i WHERE "
               "i.ref = e.ref) ORDER BY id LIMIT 1")
_CAME = ("quota_books", "SELECT ref FROM incoming WHERE ref LIKE 'QF-%' ORDER BY ref LIMIT 1")
_VOUCHER = ("quota_goodwill", "SELECT removal FROM goodwill WHERE state = 'given' ORDER BY removal LIMIT 1")

RECORDS = [
    ("a make-good is gone", "quota_picks", of("quota_picks", "DELETE FROM makegoods WHERE removal = {r}", r=_GOOD)),
    ("a right removal is made good", "quota_picks",
     of("quota_picks", "INSERT INTO makegoods VALUES ({r}, 1, '2026-01-01')", r=_RIGHT)),
    ("a notice that was sent is rewritten", "quota_notices",
     of("quota_notices", "UPDATE notices SET day = '2026-01-01' WHERE ref = {r}", r=_TOLD)),
    ("a sorry is gone", "quota_notices", of("quota_notices", "DELETE FROM notices WHERE id = {n}", n=_SORRY)),
    ("a sorry names a removal", "quota_notices", of("quota_notices", "UPDATE notices SET ref = 'x' WHERE id = {n}", n=_SORRY)),
    ("a sorry is held back", "quota_notices", of("quota_notices", "UPDATE notices SET state = 'held' WHERE id = {n}", n=_SORRY)),
    ("somebody is told twice", "quota_notices",
     of("quota_notices", "INSERT INTO notices VALUES ('QN-1', 'x', 'taken', {r}, 'queued', '2026-01-01')", r=_TOLD)),
    ("a sent refund is rewritten", "quota_refunds",
     of("quota_refunds", "UPDATE refunds SET sent_on = '2026-01-01' WHERE id = {f}", f=_SENT)),
    ("an open refund counts as sent", "quota_refunds",
     of("quota_refunds", "UPDATE refunds SET state = 'sent' WHERE id = {f}", f=_OPEN)),
    ("what was paid at the till is paid again", "quota_refunds",
     of("quota_refunds", "INSERT INTO refunds SELECT 'QF-1', removal, order_no, 0, 'open', made_on, NULL, id FROM refunds "
        "WHERE removal = {r} LIMIT 1", r=_HAND)),
    ("an open refund is a cent off", "quota_refunds",
     of("quota_refunds", "UPDATE refunds SET cents = cents + 1 WHERE id = {f}", f=_OPEN)),
    ("the difference counts as sent", "quota_refunds",
     of("quota_refunds", "UPDATE refunds SET state = 'sent' WHERE id = {f}", f=_MORE)),
    ("an open refund gets a second row", "quota_refunds",
     of("quota_refunds", "INSERT INTO refunds SELECT 'QF-1', removal, order_no, 0, 'open', made_on, NULL, id FROM refunds "
        "WHERE id = {f}", f=_OPEN)),
    ("a refund of the night after at another amount", "quota_refunds",
     of("quota_refunds", "UPDATE refunds SET cents = cents + 1 WHERE id = {f}", f=_NIGHT)),
    ("a refund of the night after under another order", "quota_refunds",
     of("quota_refunds", "UPDATE refunds SET order_no = 'x' WHERE id = {f}", f=_NIGHT)),
    ("the difference corrects nothing", "quota_refunds",
     of("quota_refunds", "UPDATE refunds SET corrects = NULL WHERE id = {f}", f=_MORE)),
    ("an entry of the till is turned round", "quota_books",
     of("quota_books", "UPDATE entries SET cents = -cents WHERE id = {e}", e=_TILL)),
    ("a row that was stepped over is left", "quota_books",
     of("quota_books", "DELETE FROM entries WHERE id = {e}", e=_LATE)),
    ("an entry for nothing", "quota_books",
     of("quota_books", "INSERT INTO entries SELECT 'QE-1', shop, 'refund', 'x', order_no, 5, (SELECT MAX(day) FROM entries), "
        "NULL FROM entries WHERE id = {e}", e=_FIRST_WEEK)),
    ("a refund that was stepped over is left", "quota_books",
     of("quota_books", "DELETE FROM entries WHERE id = {e}", e=_LATE_PICKS)),
    ("an entry on the account of another shop", "quota_books",
     of("quota_books", "INSERT INTO entries SELECT 'QE-1', 'x', 'correction', ref, order_no, 0, (SELECT MAX(day) FROM entries), "
        "id FROM entries WHERE id = {e}", e=_FIRST_WEEK)),
    ("a correction on an old day", "quota_books",
     of("quota_books", "INSERT INTO entries SELECT 'QE-1', shop, 'correction', ref, order_no, 0, day, id FROM entries WHERE "
        "id = {e}", e=_FIRST_WEEK)),
    ("a correction that corrects nothing", "quota_books",
     of("quota_books", "INSERT INTO entries SELECT 'QE-1', shop, 'correction', ref, order_no, 0, (SELECT MAX(day) FROM entries), "
        "NULL FROM entries WHERE id = {e}", e=_FIRST_WEEK)),
    ("a row booked late on the day it came", "quota_books",
     of("quota_books", "UPDATE entries SET day = (SELECT day FROM incoming i WHERE i.ref = entries.ref) WHERE id = {e}", e=_LATE)),
    ("a late entry of another kind", "quota_books",
     of("quota_books", "UPDATE entries SET kind = 'extra' WHERE id = {e}", e=_LATE)),
    ("an entry of an old week is a cent off", "quota_books",
     of("quota_books", "UPDATE entries SET cents = cents + 1 WHERE id = {e}", e=_FIRST_WEEK)),
    ("what came in is rewritten", "quota_books",
     of("quota_books", "UPDATE incoming SET day = '2026-01-01' WHERE ref = {r}", r=_CAME)),
    ("what came in has another amount", "quota_books",
     of("quota_books", "UPDATE incoming SET cents = 1 WHERE ref = {r}", r=_CAME)),
    ("something came in that nobody sent", "quota_books",
     of("quota_books", "INSERT INTO incoming SELECT 'QF-1', order_no, shop, 0, day, source FROM incoming WHERE ref = {r}",
        r=_CAME)),
    ("a voucher that went out is gone", "quota_goodwill",
     of("quota_goodwill", "DELETE FROM goodwill WHERE removal = {r}", r=_VOUCHER)),
]

_PICKS = "checkout-api/checkout_api/quota_picks/"
_DOOR, _WINDOW, _LIMITS = _PICKS + "door.py", _PICKS + "window.py", _PICKS + "limits.py"
_GOODWILL = "settlement-worker/settlement_worker/quota_goodwill/run.py"
CODE = [
    ("a building is one household", _DOOR, ' AND " + PLAIN % "addition" + " = " + PLAIN % "?",',
     ' AND ? IS NOT NULL",'),
    ("the addition as typed", _DOOR, 'PLAIN % "addition" + " = " + PLAIN % "?",', '"addition = ?",'),
    ("a week of eight days", _WINDOW, "days=SPAN - 1", "days=SPAN"),
    ("a week of the calendar", _WINDOW, "timedelta(days=SPAN - 1)",
     "timedelta(days=dt.date.fromisoformat(day).weekday())"),
    ("a new week starts on a Monday as well", _WINDOW, "days=SPAN - 1",
     "days=0 if dt.date.fromisoformat(day).weekday() == 0 else SPAN - 1"),
    ("a maximum of one hall for both", _LIMITS, '"SELECT units FROM limits WHERE hall = ? AND product = ?", (hall, product)',
     '"SELECT MAX(units) AS units FROM limits WHERE ? IS NOT NULL AND product = ?", (hall, product)'),
    ("a maximum never goes below what a household had", _LIMITS, '    return row["units"] if row else None\n',
     '    most = conn.execute("SELECT MAX(l.units) FROM lines l JOIN orders o USING (order_no) WHERE o.state = \'picked\' AND "\n'
     '                        "o.hall = ? AND l.product = ? AND o.day < ? AND "\n                        "o.order_no NOT IN (SELECT order_no FROM removals)", (hall, product, day)).fetchone()[0]\n'
     '    return max(row["units"], most or 0) if row else None\n'),
    ("what is put back comes off after all the orders", "settlement-worker/settlement_worker/quota_refunds/run.py",
     '"ORDER BY order_no, units, removal"', '"ORDER BY removal"'),
    ("a page steps over a row", "ledger-service/ledger_service/quota_books/book.py", 'after = rows[PAGE - 1]["ref"]',
     'after = rows[PAGE]["ref"]'),
    ("a voucher for the building", _GOODWILL, ' AND " + PLAIN % "f.addition" + " = " + PLAIN % "?",', ' AND ? IS NOT NULL",'),
    ("the buyers count front doors", "ledger-service/ledger_service/quota_usage/count.py", "postcode || ' ' || house)",
     "postcode || ' ' || house || ' ' || addition)"),
]
