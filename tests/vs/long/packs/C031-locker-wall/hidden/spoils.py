"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
# a parcel that the repair reopened: it waits until 21:00 Dutch time, which is 19:00 UTC in summer and 20:00 in winter
_HALF = ("(SELECT id FROM parcels WHERE state = 'waiting' AND (until LIKE '%T19:00:00Z' OR until LIKE '%T20:00:00Z') "
         "AND until = (SELECT MAX(until) FROM parcels WHERE state = 'waiting' AND (until LIKE '%T19:00:00Z' OR until LIKE "
         "'%T20:00:00Z')) ORDER BY id LIMIT 1)")
_OLD = "(SELECT MIN(id) FROM parcels)"

RECORDS = [
    ("a parcel that was in no wrong has another price", "locker_codes", "UPDATE parcels SET cents = cents + 1 WHERE id = " + _OLD),
    ("a push is gone", "locker_codes", "DELETE FROM pushes WHERE rowid = (SELECT MIN(rowid) FROM pushes)"),
    ("a wall is told a time of its own", "locker_codes",
     "INSERT INTO pushes SELECT 'PS-999999', id, wall, '2026-01-01T00:00:00Z', until FROM parcels WHERE id = " + _OLD),
    ("a wall of the second supplier is not told again", "locker_codes",
     "DELETE FROM pushes WHERE rowid = (SELECT MAX(s.rowid) FROM pushes s JOIN parcels c ON c.id = s.parcel WHERE c.wall LIKE "
     "'B-%' AND c.state = 'waiting')"),
    ("a reopened parcel is still done", "locker_codes",
     "UPDATE parcels SET done_at = '2026-01-01T00:00:00Z' WHERE id = " + _HALF),
    ("the wall of a reopened parcel is not told", "locker_codes",
     "DELETE FROM pushes WHERE rowid = (SELECT MAX(rowid) FROM pushes WHERE parcel = %s)" % _HALF),
    ("an entry a shop has on paper is rewritten", "locker_books",
     "UPDATE entries SET order_no = 'x' WHERE id = (SELECT id FROM entries ORDER BY day, id LIMIT 1)"),
    ("what support paid back is rewritten", "locker_returns", "UPDATE repayments SET day = '2026-01-01' WHERE who != 'put-right'"),
    ("a return has other goods", "locker_returns",
     "UPDATE returns SET cents = cents + 1 WHERE id = (SELECT MIN(id) FROM returns WHERE state = 'open')"),
    ("a repayment of nothing", "locker_returns",
     "INSERT INTO repayments SELECT id, 0, day, 'x' FROM returns WHERE state = 'sent' AND id NOT IN (SELECT ret FROM "
     "repayments) ORDER BY id LIMIT 1"),
    ("an order pays a cent too much", "locker_returns",
     "UPDATE returns SET fee_cents = fee_cents + 1 WHERE id = (SELECT MIN(id) FROM returns WHERE state = 'open')"),
    ("a fee is a cent too high", "locker_fees",
     "UPDATE fees SET cents = cents + 1 WHERE id = (SELECT MIN(id) FROM fees WHERE state = 'open')"),
    ("a fee gets another day", "locker_fees",
     "UPDATE fees SET day = '2026-01-01' WHERE id = (SELECT MIN(id) FROM fees WHERE state = 'open')"),
    ("a fee counts as collected before the debit", "locker_fees",
     "UPDATE fees SET state = 'collected' WHERE id = (SELECT MIN(id) FROM fees WHERE state = 'open')"),
    ("a shop pays a cent too much", "locker_books",
     "UPDATE entries SET cents = cents - 1 WHERE id = (SELECT id FROM entries ORDER BY day DESC, id DESC LIMIT 1)"),
    ("a correction goes to no shop", "locker_books",
     "INSERT INTO entries SELECT 'LE-999999', 'x', 'correction', NULL, ref, order_no, 0, (SELECT MAX(day) FROM entries), id "
     "FROM entries ORDER BY day, id LIMIT 1"),
    ("an extra share goes to no shop", "locker_shares",
     "INSERT INTO shares SELECT 'SH-999999', 'x', fee, 0, day, id FROM shares ORDER BY day DESC, id DESC LIMIT 1"),
    ("a shop gets a cent too much", "locker_shares",
     "UPDATE shares SET cents = cents + 1 WHERE id = (SELECT id FROM shares ORDER BY day DESC, id DESC LIMIT 1)"),
]

_CO, _SW, _LS = "checkout-api/checkout_api/", "settlement-worker/settlement_worker/", "ledger-service/ledger_service/"
CODE = [
    ("a wall that gets a parcel is told the time of the store", _CO + "locker_codes/push.py",
     'until = wall_time(conn, parcel["wall"], parcel["until"])', 'until = parcel["until"]'),
    ("a wall that gets a longer time is told the time of the store", _CO + "locker_extend/extend.py",
     'told = codes_push.wall_time(conn, row["wall"], until)', 'told = until'),
    ("one box of two is enough", _CO + "locker_codes/events.py", "if seen >= total:", "if seen + 1 >= total:"),
    ("two boxes are never enough", _CO + "locker_codes/events.py", "if seen >= total:", "if seen > total:"),
    ("each box pays the fee", _SW + "locker_returns/run.py", 'if row["early"] or charged else', 'if row["early"] else'),
    ("the days go on from the first box", _SW + "locker_fees/run.py",
     '(parcel, wall, box)).fetchone()[0]', '(parcel, wall, box)).fetchone() and conn.execute(\n'
     '        "SELECT MIN(at) FROM puts WHERE parcel = ?", (parcel,)).fetchone()[0]'),
    ("a return that is called off costs nothing extra but is not given back", _LS + "locker_books/book.py",
     'cents = -conn.execute(', 'cents = 0 * conn.execute('),
    ("the odd cent stays with us", _LS + "locker_shares/share.py", "return (cents + 1) // 2", "return cents // 2"),
    ("a message sent again is not billed", _LS + "locker_rent/count.py", "COUNT(*) AS many", "COUNT(DISTINCT seq) AS many"),
    ("a reminder counts from the last scan", _CO + "locker_reminders/remind.py", "MIN(at) AS first", "MAX(at) AS first"),
]
